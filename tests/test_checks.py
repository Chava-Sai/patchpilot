import base64
import hashlib
import os
import unittest
from unittest.mock import patch
from patchpilot.checks import publish_checks

@patch.dict(os.environ, {'PATCHPILOT_REPOSITORIES': 'owner/sample'})
class CheckTests(unittest.TestCase):
    def record(self):
        source='def mean(values):\n    return 1\n'
        return {'id':'run1','repository':'owner/sample','pull_request_url':'https://github.com/owner/sample/pull/2',
                'status':'ready_for_review','kind':'ai','review':'pending','candidate_source':source,
                'candidate_sha256':hashlib.sha256(source.encode()).hexdigest(),
                'events':[{'label':n,'passed':i>0} for i,n in enumerate(['Original: reproduction test','Original: regression tests','Candidate: reproduction test','Candidate: regression tests'])]}
    def responses(self, run):
        return [{'draft':True,'state':'open','merged':False,'head':{'sha':'abc','repo':{'full_name':'owner/sample'}}},
                {'content':base64.b64encode(run['candidate_source'].encode()).decode()}, {'check_runs':[]}]
    def test_exact_candidate_gets_check_and_notice_on_draft_head(self):
        run=self.record()
        with patch('patchpilot.checks.github.api',side_effect=self.responses(run)+[{'html_url':'https://github.com/check/1'}]) as api:
            publish_checks(run)
        payload=api.call_args.args[1]
        self.assertEqual(payload['head_sha'],'abc');self.assertEqual(payload['conclusion'],'success')
        self.assertEqual(payload['output']['annotations'][0]['path'],'calculator.py')
        self.assertFalse(any('/merge' in c.args[0] for c in api.call_args_list))
    def test_changed_source_never_gets_a_green_check(self):
        run=self.record();responses=self.responses(run);responses[1]['content']=base64.b64encode(b'changed').decode()
        with patch('patchpilot.checks.github.api',side_effect=responses) as api,self.assertRaisesRegex(ValueError,'differs'):
            publish_checks(run)
        self.assertEqual(api.call_count,2)
    def test_incomplete_or_rejected_evidence_is_never_published(self):
        for change in [{'events':[]},{'review':'rejected'},{'kind':'scripted_demo'}]:
            with patch('patchpilot.checks.github.api') as api,self.assertRaises(ValueError):publish_checks({**self.record(),**change})
            api.assert_not_called()
    def test_replay_reuses_existing_external_id(self):
        run=self.record();responses=self.responses(run);responses[2]={'check_runs':[{'external_id':'run1','html_url':'https://github.com/check/1'}]}
        with patch('patchpilot.checks.github.api',side_effect=responses) as api:publish_checks(run)
        self.assertEqual(api.call_count,3)

    @patch.dict(os.environ, {'GITHUB_APP_ID':'99'})
    def test_same_external_id_from_other_app_is_not_reused(self):
        run=self.record();responses=self.responses(run)
        responses[2]={'check_runs':[{'external_id':'run1','html_url':'https://github.com/other/check','app':{'id':100}}]}
        with patch('patchpilot.checks.github.api',side_effect=responses+[{'html_url':'https://github.com/own/check'}]) as api:publish_checks(run)
        self.assertEqual(api.call_count,4)
        self.assertEqual(run['check_run_url'],'https://github.com/own/check')
