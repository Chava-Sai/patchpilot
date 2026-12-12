import hashlib
import unittest
from patchpilot.repository_agent import source_path,context_for,apply_line_edits

class RepositoryAgentTests(unittest.TestCase):
    def test_pytest_implementation_is_source_but_tests_are_not(self):
        self.assertTrue(source_path('src/_pytest/config.py'))
        for path in ['tests/test_config.py','src/tests/module.py','../private.py','/tmp/private.py','src/conftest.py']:
            self.assertFalse(source_path(path))
    def test_target_method_beyond_old_prefix_is_visible(self):
        source='# unrelated prefix\n'*700+'class Config:\n    def from_file(self, filename):\n        return filename\n'
        sources={'src/config.py':source,'src/cli.py':'def run_command():\n    return 1\n'}
        context,_=context_for(sources,'Config.from_file() should support binary files',max_files=1)
        self.assertIn('src/config.py',context)
        self.assertTrue(any(b['start_line']<=702<=b['end_line'] for b in context['src/config.py']['blocks']))
    def test_numbered_replacement_preserves_repeated_text_elsewhere(self):
        source='def a():\n    return 0\n\ndef b():\n    return 0\n'
        sources={'module.py':source};context={'module.py':{'sha256':hashlib.sha256(source.encode()).hexdigest(),'blocks':[{'start_line':1,'end_line':5}]}}
        patch,changed=apply_line_edits([{'path':'module.py','start_line':5,'end_line':5,'replacement':'    return 1'}],sources,context)
        self.assertEqual(changed['module.py'],'def a():\n    return 0\n\ndef b():\n    return 1\n')
        self.assertIn('+    return 1',patch)
    def test_unshown_overlapping_or_stale_edits_are_rejected(self):
        source='def a():\n    return 0\n';sources={'module.py':source}
        context={'module.py':{'sha256':hashlib.sha256(source.encode()).hexdigest(),'blocks':[{'start_line':2,'end_line':2}]}}
        edit={'path':'module.py','start_line':1,'end_line':2,'replacement':'def a(): return 1'}
        with self.assertRaisesRegex(ValueError,'shown'):apply_line_edits([edit],sources,context)
        edit.update(start_line=2,end_line=2,replacement='    return 1')
        with self.assertRaisesRegex(ValueError,'overlap'):apply_line_edits([edit,edit],sources,context)
        context['module.py']['sha256']='changed'
        with self.assertRaisesRegex(ValueError,'changed'):apply_line_edits([edit],sources,context)

    def test_anchored_edits_are_unique_visible_and_syntax_checked(self):
        from patchpilot.repository_agent import apply_anchored_edits
        source='def a():\n    return 0\n\ndef b():\n    return 0\n'
        sources={'module.py':source};context={'module.py':{'sha256':hashlib.sha256(source.encode()).hexdigest(),'blocks':[{'start_line':1,'end_line':2}]}}
        with self.assertRaisesRegex(ValueError,'exactly once'):
            apply_anchored_edits([{'path':'module.py','old':'return 0','new':'return 1'}],sources,context)
        with self.assertRaisesRegex(ValueError,'not shown'):
            apply_anchored_edits([{'path':'module.py','old':'def b():','new':'def c():'}],sources,context)
        with self.assertRaises(SyntaxError):
            apply_anchored_edits([{'path':'module.py','old':'def a():','new':'def broken('}],sources,context)
        _,changed=apply_anchored_edits([{'path':'module.py','old':'def a():\n    return 0','new':'def a():\n    return 1'}],sources,context)
        self.assertIn('def b():\n    return 0',changed['module.py'])

    def test_search_replace_preserves_literal_python_and_rejects_truncation(self):
        from patchpilot.repository_agent import parse_search_replace,apply_anchored_edits
        source='def a():\n    return "hello"\n'
        raw='FILE: module.py\n<<<<<<< SEARCH\n    return "hello"\n=======\n    return "world"\n>>>>>>> REPLACE\n'
        edits=parse_search_replace(raw)
        self.assertEqual(edits[0]['old'],'    return "hello"\n')
        context={'module.py':{'sha256':hashlib.sha256(source.encode()).hexdigest(),'blocks':[{'start_line':1,'end_line':2}]}}
        _,changed=apply_anchored_edits(edits,{'module.py':source},context)
        self.assertEqual(changed['module.py'],'def a():\n    return "world"\n')
        with self.assertRaisesRegex(ValueError,'Truncated'):parse_search_replace(raw.split('>>>>>>>')[0])

    def test_selected_wrapper_includes_callee_and_referenced_pattern(self):
        source='import re\nclass Parser:\n    _literal = re.compile(r"[a-z]+")\n    def parse(self, value):\n        return self.tokenize(value)\n'+('# gap\n'*200)+'    def tokenize(self, value):\n        return self._literal.findall(value)\n'
        context,_=context_for({'parser.py':source},'Parser.parse fails on unicode',max_files=1,targets=[{'path':'parser.py','symbol':'Parser.parse'}])
        shown=''.join(b['source'] for b in context['parser.py']['blocks'])
        self.assertIn('def tokenize',shown)
        self.assertIn('_literal = re.compile',shown)

    def test_semantic_rejection_does_not_restore_candidate_after_invalid_revision(self):
        import json
        from unittest.mock import patch
        from patchpilot.repository_agent import generate_patch
        source='def answer():\n    return 0\n'
        target=json.dumps({'targets':[{'path':'module.py','symbol':'answer'}]})
        candidate='FILE: module.py\n<<<<<<< SEARCH\n    return 0\n=======\n    return 1\n>>>>>>> REPLACE\n'
        responses=[target,target,candidate,json.dumps({'revise':True,'feedback':'Wrong result'}),'invalid truncated edit']
        def reply(*args,**kwargs):
            raw=responses.pop(0)
            return raw,{'response':raw,'input_tokens':1,'output_tokens':1,'done_reason':'stop'}
        with patch('patchpilot.repository_agent.chat_json',side_effect=reply):
            result,metadata=generate_patch({'problem_statement':'answer should return 2'}, {'module.py':source},'local',{},max_calls=6)
        self.assertEqual(result,'')
        self.assertEqual(metadata['changed_files'],[])
        self.assertIn('Unexpected content',metadata['validation_error'])

class FrozenRunBoundaryTests(unittest.TestCase):
    def run_preflight(self, inputs, *, installed='frozen', input_digest=None):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from io import BytesIO
        from scripts.repository_experiment import run
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            manifest={'model':'local:9b','model_digest':'frozen'}
            if input_digest is not None:manifest['agent_input_sha256']=input_digest
            (directory/'manifest.json').write_text(json.dumps(manifest))
            (directory/'agent-inputs.json').write_text(json.dumps(inputs))
            response=BytesIO(json.dumps({'models':[{'name':'local:9b','digest':installed}]}).encode())
            with patch('urllib.request.urlopen',return_value=response),patch('subprocess.run') as subprocess_run:
                try:run(directory)
                finally:
                    self.assertFalse((directory/'generation-provenance.json').exists())
                    subprocess_run.assert_not_called()
    def test_changed_model_or_input_rejected_before_git_or_inference(self):
        with self.assertRaisesRegex(ValueError,'model differs'):
            self.run_preflight([],installed='replacement')
        with self.assertRaisesRegex(ValueError,'input differs'):
            self.run_preflight([],input_digest='not-the-recorded-input')
    def test_evaluator_fields_cannot_enter_agent_run(self):
        item={'instance_id':'upstream-1','repo':'owner/repo','base_commit':'a'*40,'problem_statement':'bug','test_patch':'hidden test'}
        with self.assertRaisesRegex(ValueError,'Unexpected agent input fields'):
            self.run_preflight([item])

class SemanticReviewBoundaryTests(unittest.TestCase):
    def test_truncated_review_cannot_implicitly_approve_candidate(self):
        import json
        from unittest.mock import patch
        from patchpilot.repository_agent import generate_patch
        target=json.dumps({'targets':[{'path':'module.py','symbol':'answer'}]})
        candidate='FILE: module.py\n<<<<<<< SEARCH\n    return 0\n=======\n    return 1\n>>>>>>> REPLACE\n'
        responses=[target,target,candidate,'']
        def reply(*args,**kwargs):
            raw=responses.pop(0)
            return raw,{'response':raw,'input_tokens':1,'output_tokens':1,'done_reason':'length' if not raw else 'stop'}
        with patch('patchpilot.repository_agent.chat_json',side_effect=reply):
            result,metadata=generate_patch({'problem_statement':'answer should return 1'}, {'module.py':'def answer():\n    return 0\n'},'local',{},max_calls=6)
        self.assertEqual(result,'')
        self.assertIn('Semantic review incomplete',metadata['validation_error'])

class ContextAndCompletionTests(unittest.TestCase):
    TARGET='{"targets":[{"path":"module.py","symbol":"answer"}]}'
    EDIT='FILE: module.py\n<<<<<<< SEARCH\n    return 0\n=======\n    return 1\n>>>>>>> REPLACE\n'

    def run_model(self, responses, max_calls=6):
        from unittest.mock import patch
        from patchpilot.repository_agent import generate_patch
        pending=list(responses)
        def reply(*args,**kwargs):
            raw,reason=pending.pop(0)
            return raw,{'response':raw,'done_reason':reason,'input_tokens':1,'output_tokens':1}
        with patch('patchpilot.repository_agent.chat_json',side_effect=reply):
            result=generate_patch({'problem_statement':'answer should return 1'},
                                  {'module.py':'def answer():\n    return 0\n'},'local',{},max_calls=max_calls)
        self.assertFalse(pending)
        return result

    def test_complete_first_edit_still_rejected_when_generation_truncated(self):
        patch,metadata=self.run_model([(self.TARGET,'stop'),(self.EDIT,'length'),(self.EDIT,'length')],max_calls=3)
        self.assertEqual(patch,'')
        self.assertEqual(metadata['changed_files'],[])
        self.assertIn('partial edits withheld',metadata['validation_error'])

    def test_rejected_candidate_not_restored_after_truncated_revision(self):
        review='{"revise":true,"feedback":"This changes the wrong result."}'
        patch,metadata=self.run_model([(self.TARGET,'stop'),(self.TARGET,'stop'),(self.EDIT,'stop'),(review,'stop'),(self.EDIT,'length')])
        self.assertEqual(patch,'')
        self.assertIn('revision did not complete',metadata['validation_error'])

    def test_malformed_review_cannot_approve_patch(self):
        for verdict in ['{"revise":false}', '{"revise":false,"feedback":null}', '{"revise":false,"feedback":""}']:
            with self.subTest(verdict=verdict):
                patch,metadata=self.run_model([(self.TARGET,'stop'),(self.TARGET,'stop'),(self.EDIT,'stop'),(verdict,'stop')])
                self.assertEqual(patch,'')
                self.assertIn('review incomplete',metadata['validation_error'])

    def test_correction_cannot_use_up_mandatory_review_budget_and_ship(self):
        patch,metadata=self.run_model([(self.TARGET,'stop'),(self.TARGET,'stop'),('invalid output','stop'),(self.EDIT,'stop')],max_calls=5)
        self.assertEqual(patch,'')
        self.assertIn('review budget unavailable',metadata['validation_error'])

    def test_prose_after_valid_edit_cannot_hide_unfinished_work(self):
        from patchpilot.repository_agent import parse_search_replace
        with self.assertRaisesRegex(ValueError,'outside a complete edit block'):
            parse_search_replace(self.EDIT+'I still need to change the caller')

    def test_oversized_header_does_not_hide_target_or_break_character_cap(self):
        source='# '+('x'*12000)+'\n'+('# unrelated\n'*700)+'def answer():\n    return 0\n'
        context,_=context_for({'module.py':source},'answer() should return 1',max_files=1,max_characters=300,
                              targets=[{'path':'module.py','symbol':'answer'}])
        blocks=context['module.py']['blocks']
        self.assertLessEqual(sum(len(b['source']) for b in blocks),300)
        self.assertIn('def answer():',''.join(b['source'] for b in blocks))
        lines=source.splitlines(True)
        for block in blocks:
            self.assertEqual(block['source'],''.join(lines[block['start_line']-1:block['end_line']]))

    def test_long_fallback_lines_do_not_bypass_budget(self):
        source=('# header\n'*40)+('# '+('x'*1000)+'\n')*100
        context,_=context_for({'module.py':source},'unmatched symptom',max_files=1,max_characters=400)
        self.assertLessEqual(sum(len(b['source']) for entry in context.values() for b in entry['blocks']),400)

    def test_cross_file_caller_is_available_for_localization(self):
        from patchpilot.repository_agent import related_targets
        sources={'identity.py':'def get_user():\n    return "name"\n',
                 'temporary.py':'from identity import get_user\ndef getbasetemp():\n    return "root/"+get_user()\n',
                 'unrelated.py':'def sample():\n    return 2\n'}
        related=related_targets(sources,[{'path':'identity.py','symbol':'get_user'}],'temporary directory username invalid')
        self.assertTrue(any(t['path']=='temporary.py' and t['symbol']=='getbasetemp' and t['relation']=='caller of get_user' for t in related))

    def test_dependency_noise_removed_but_target_version_reproduction_and_trace_kept(self):
        from patchpilot.repository_agent import prepare_issue
        table='Package Version\npytest 6.0.0\n'+'\n'.join('dependency'+str(i)+' 1.2.3' for i in range(50))
        issue='Dynamic marker bug\r\n```\r\n'+table.replace('\n','\r\n')+'\r\n```\r\n```python\r\nrequest.node.add_marker(mark)\r\n```\r\nTraceback: expected xfailed, got failed\r\n'
        focused,metadata=prepare_issue(issue,'pytest-dev/pytest')
        self.assertNotIn('dependency49',focused)
        self.assertIn('pytest 6.0.0',focused)
        self.assertIn('request.node.add_marker(mark)',focused)
        self.assertIn('Traceback: expected xfailed, got failed',focused)
        self.assertLess(metadata['focused_characters'],metadata['raw_characters'])
        self.assertEqual(metadata['raw_sha256'],hashlib.sha256(issue.encode()).hexdigest())

class RequestJournalTests(unittest.TestCase):
    def test_interrupted_request_preserves_prior_usage_and_failure_stage(self):
        import json
        import tempfile
        import urllib.error
        from pathlib import Path
        from unittest.mock import patch
        from patchpilot.repository_agent import tracked_chat
        from scripts.repository_experiment import token_usage
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'attempt.agent.json';calls=[]
            received=('{}',{'response':'{}','done_reason':'stop','input_tokens':12,'output_tokens':3})
            with patch('patchpilot.repository_agent.chat_json',side_effect=[received,urllib.error.URLError('connection lost')]):
                tracked_chat('local',[{'role':'user','content':'source'}],None,{},calls,output,'localization')
                with self.assertRaises(urllib.error.URLError):
                    tracked_chat('local',[{'role':'user','content':'source'}],None,{},calls,output,'editing')
            journal=json.loads(output.read_text())
            self.assertEqual(journal['generation_phase'],'request_failed')
            self.assertEqual(journal['calls'][0]['request_status'],'response_received')
            self.assertEqual(journal['calls'][1]['stage'],'editing')
            self.assertEqual(journal['calls'][1]['request_status'],'error')
            usage=token_usage(journal['calls'])
            self.assertEqual(usage['model_calls'],2)
            self.assertEqual(usage['observed_input_tokens'],12)
            self.assertIsNone(usage['input_tokens'])
            self.assertFalse(usage['token_usage_complete'])
            self.assertFalse(output.with_suffix('.json.tmp').exists())

    def test_invalid_usage_cannot_be_reported_as_complete_or_break_accounting(self):
        from scripts.repository_experiment import token_usage
        usage=token_usage([{'input_tokens':True,'output_tokens':'5'}, {'input_tokens':10,'output_tokens':2}])
        self.assertFalse(usage['token_usage_complete'])
        self.assertEqual(usage['observed_input_tokens'],10)
        self.assertEqual(usage['observed_output_tokens'],2)
        self.assertIsNone(usage['output_tokens'])

class SourceInventoryTests(unittest.TestCase):
    def test_oversized_source_blob_is_not_loaded_before_filtering(self):
        import subprocess
        from unittest.mock import patch
        from patchpilot.repository_agent import read_sources
        small=b'a'*40;large=b'b'*40;source=b'def answer():\n    return 1\n'
        tree=b'100644 blob '+small+b' '+str(len(source)).encode()+b'\tmodule.py\0'+b'100644 blob '+large+b' 400000\toversized.py\0'
        batch=small+b' blob '+str(len(source)).encode()+b'\n'+source+b'\n'
        with patch('subprocess.check_output',return_value=tree),patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,stdout=batch,stderr=b'')) as run:
            result=read_sources('repo','commit')
        self.assertEqual(result,{'module.py':source.decode()})
        self.assertNotIn(large,run.call_args.kwargs['input'])

    def test_inventory_limit_rejects_whole_run_before_loading_blobs(self):
        from unittest.mock import patch
        from patchpilot.repository_agent import read_sources
        tree=b'100644 blob '+b'a'*40+b' 100\tfirst.py\0'+b'100644 blob '+b'b'*40+b' 100\tsecond.py\0'
        with patch('subprocess.check_output',return_value=tree),patch('subprocess.run') as run:
            with self.assertRaisesRegex(ValueError,'resource budget'):
                read_sources('repo','commit',max_bytes=150)
            run.assert_not_called()
