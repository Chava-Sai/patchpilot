import base64
import io
import json
import os
from pathlib import Path
import queue
import tempfile
import time
import unittest
from unittest.mock import patch
from patchpilot import server, github
from patchpilot.cases import CASES
from patchpilot.core import candidate_source, generate
from patchpilot.execution import checked_result


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for target, value in [('DB', Path(self.temp.name)/'runs.db'), ('JOBS', queue.Queue(maxsize=1))]:
            p = patch.object(server, target, value); p.start(); self.addCleanup(p.stop)
        p = patch.dict(os.environ, {'PATCHPILOT_REPOSITORIES': 'owner/sample'}); p.start(); self.addCleanup(p.stop)

    def test_duplicate_is_stable_even_when_queue_full(self):
        data = {'strategy':'fixed'}
        identifier = server.submit(data, issue_key='owner/sample#1')
        self.assertEqual(identifier, server.submit(data, issue_key='owner/sample#1'))
        self.assertEqual(server.JOBS.qsize(), 1)
        with self.assertRaisesRegex(ValueError, 'full'):
            server.submit(data)

    def test_invalid_repository_never_enters_queue(self):
        with self.assertRaises(ValueError):
            server.submit({'repository':'other/repo','issue_number':1,'model':'local'})
        self.assertTrue(server.JOBS.empty())

    def test_repository_cannot_use_scripted_host_path(self):
        with self.assertRaises(ValueError):
            server.submit({'repository':'owner/sample','issue_number':1,'strategy':'fixed'})

    def test_ai_requires_local_execution_configuration(self):
        for payload in [[], {'model':'local','backend':'fixture'}, {'backend':'docker'}]:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                server.submit(payload)


class ModelTests(unittest.TestCase):
    def test_prompt_excludes_reference_fix_and_evaluation(self):
        case = {**CASES['mean-empty'], 'fixed':'REFERENCE_SECRET', 'reproduction':'TEST_SECRET', 'regressions':['REGRESSION_SECRET']}
        response = {'done':True,'done_reason':'stop','message':{'content':json.dumps({'source':'def mean(values):\n    return 1'})},'eval_count':8,'prompt_eval_count':20}
        with patch('patchpilot.core.urllib.request.urlopen', side_effect=[io.BytesIO(json.dumps({'models':[{'name':'local','digest':'abc'}]}).encode()), io.BytesIO(json.dumps(response).encode())]) as fetch:
            source, tokens = generate(case, 'local')
        prompt = fetch.call_args_list[1].args[0].data.decode()
        from patchpilot.source_policy import ALLOWED_BUILTINS, ALLOWED_METHODS
        instruction = json.loads(prompt)['messages'][0]['content']
        for operation in ALLOWED_BUILTINS + ALLOWED_METHODS:
            self.assertIn(operation, instruction)
        schema = json.loads(prompt)['format']
        self.assertEqual(schema['required'], ['source'])
        self.assertFalse(schema['additionalProperties'])
        for secret in ['REFERENCE_SECRET','TEST_SECRET','REGRESSION_SECRET']:
            self.assertNotIn(secret, prompt)
        self.assertEqual(tokens['model_digest'], 'abc')
        self.assertTrue(source.endswith('\n'))

    def test_incomplete_response_with_parseable_source_is_rejected(self):
        case = CASES['mean-empty']
        content = json.dumps({'source': case['fixed']})
        for done, reason in [(False, 'stop'), (True, 'length'), (True, None), (None, 'stop')]:
            with self.subTest(done=done, reason=reason), self.assertRaisesRegex(ValueError, 'Partial edits'):
                candidate_source({'done': done, 'done_reason': reason, 'message': {'content': content}}, case['source'])

    def test_ambiguous_or_incompatible_source_is_withheld(self):
        case = CASES['mean-empty']
        fixed = json.dumps(case['fixed'])
        for content in ['{"source":'+fixed+',"source":'+fixed+'}', '[]', '{"source":null}',
                        json.dumps({'source': case['fixed'], 'other': 'untrusted'}),
                        json.dumps({'source': CASES['chunk-tail']['fixed']}),
                        json.dumps({'source': 'import math'}), json.dumps({'source': ' '})]:
            with self.subTest(content=content), self.assertRaises(ValueError):
                candidate_source({'done': True, 'done_reason': 'stop', 'message': {'content': content}}, case['source'])

    def test_remote_model_fails_before_generation(self):
        with patch('patchpilot.core.urllib.request.urlopen', return_value=io.BytesIO(json.dumps({'models':[{'name':'remote','remote_host':'example.com'}]}).encode())) as fetch:
            with self.assertRaises(ValueError): generate(CASES['mean-empty'],'remote')
        self.assertEqual(fetch.call_count, 1)

    def test_abnormal_runner_exit_is_not_a_bug(self):
        for passed, log in [(False, 'OOMKilled'), (True, ''), (False, 'ImportError')]:
            with self.assertRaises(RuntimeError): checked_result(passed, log, time.monotonic())


class PublishingTests(unittest.TestCase):
    def run_record(self):
        return {'status':'ready_for_review','review':'pending','kind':'ai','repository':'owner/sample','base_branch':'main','base_commit':'abc','id':'test','candidate_source':'fixed','issue_number':1,'model':'local','backend':'kubernetes','seconds':1}

    @patch.dict(os.environ, {'PATCHPILOT_REPOSITORIES':'owner/sample'})
    def test_stale_base_never_writes(self):
        with patch.object(github, 'api', return_value={'sha':'new'}) as api:
            with self.assertRaisesRegex(ValueError, 'changed'): github.publish_draft(self.run_record())
        self.assertEqual(api.call_count, 1)

    def test_rejected_or_unverified_patch_never_publishes(self):
        for change in [{'review':'rejected'},{'status':'regression_detected'},{'kind':'scripted_demo'}]:
            with patch.object(github, 'api') as api, self.assertRaises(ValueError):
                github.publish_draft({**self.run_record(), **change})
            api.assert_not_called()

    @patch.dict(os.environ, {'PATCHPILOT_REPOSITORIES':'owner/sample'})
    def test_only_draft_pull_request_is_created(self):
        responses = [{'sha':'abc'}, [], [], {}, {'sha':'blob','content':base64.b64encode(b'old').decode()}, {}, {'html_url':'https://github.com/owner/sample/pull/2'}]
        with patch.object(github, 'api', side_effect=responses) as api:
            record = github.publish_draft(self.run_record())
        self.assertTrue(api.call_args.args[1]['draft'])
        self.assertTrue(api.call_args.args[0].endswith('/pulls'))
        self.assertFalse(any('/merge' in c.args[0] for c in api.call_args_list))
        self.assertEqual(record['review'],'pending')

    @patch.dict(os.environ, {'PATCHPILOT_REPOSITORIES':'owner/sample'})
    def test_existing_pr_is_reused(self):
        with patch.object(github, 'api', side_effect=[{'sha':'abc'}, [{'html_url':'https://github.com/owner/sample/pull/2'}]]) as api:
            record = github.publish_draft(self.run_record())
        self.assertEqual(api.call_count, 2)
        self.assertIn('/pull/2', record['pull_request_url'])
