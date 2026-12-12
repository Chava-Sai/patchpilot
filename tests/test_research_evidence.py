import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from patchpilot.research_evidence import seal_predictions


class CandidateSealTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.study=Path(self.temporary.name)
        self.manifest={'instances':[{'instance_id':'repo-1'}],'prediction_label':'local-v5'}
        self.write('manifest.json',self.manifest)
        self.write('agent-inputs.json',[{'instance_id':'repo-1'}])
        self.write('generation-provenance.json',{'manifest_sha256':self.sha('manifest.json'),'agent_input_sha256':self.sha('agent-inputs.json')})
        self.write('generation.json',[{'instance_id':'repo-1','status':'patch_generated'}])
        self.prediction={'instance_id':'repo-1','model_name_or_path':'local-v5','model_patch':'candidate patch\n'}
        self.write_prediction()
        (self.study/'repo-1.patch').write_text(self.prediction['model_patch'])
    def write(self,name,data):
        (self.study/name).write_text(json.dumps(data))
    def sha(self,name):
        return hashlib.sha256((self.study/name).read_bytes()).hexdigest()
    def write_prediction(self):
        (self.study/'predictions.jsonl').write_text(json.dumps(self.prediction)+'\n')
    def test_same_candidates_can_be_verified_without_rewriting_seal(self):
        expected=seal_predictions(self.study)
        original=(self.study/'candidate-seal.json').read_bytes()
        self.assertEqual(seal_predictions(self.study),expected)
        self.assertEqual((self.study/'candidate-seal.json').read_bytes(),original)
    def test_manifest_or_input_changes_are_rejected(self):
        self.write('agent-inputs.json',[{'instance_id':'replacement'}])
        with self.assertRaisesRegex(ValueError,'inputs changed'):seal_predictions(self.study)
        self.write('manifest.json',{'instances':[]})
        with self.assertRaisesRegex(ValueError,'Manifest changed'):seal_predictions(self.study)
    def test_unknown_issue_cannot_change_the_evaluation_denominator(self):
        self.prediction['instance_id']='extra-issue';self.write_prediction()
        with self.assertRaisesRegex(ValueError,'IDs or order'):seal_predictions(self.study)
    def test_patch_and_prediction_must_be_identical(self):
        (self.study/'repo-1.patch').write_text('manually repaired patch')
        with self.assertRaisesRegex(ValueError,'artifact differs'):seal_predictions(self.study)
    def test_candidate_cannot_be_replaced_after_sealing_even_if_files_agree(self):
        seal_predictions(self.study)
        self.prediction['model_patch']='replacement patch\n';self.write_prediction()
        (self.study/'repo-1.patch').write_text(self.prediction['model_patch'])
        with self.assertRaisesRegex(ValueError,'changed after sealing'):seal_predictions(self.study)
    def test_unexpected_fields_and_labels_are_rejected(self):
        self.prediction['model_name_or_path']='reference';self.write_prediction()
        with self.assertRaisesRegex(ValueError,'label or patch type'):seal_predictions(self.study)
        self.prediction['model_name_or_path']='local-v5';self.prediction['test_patch']='hidden';self.write_prediction()
        with self.assertRaisesRegex(ValueError,'Unexpected prediction'):seal_predictions(self.study)
    def test_usage_or_journal_changes_after_sealing_are_detected(self):
        seal_predictions(self.study)
        self.write('generation.json',[{'instance_id':'repo-1','input_tokens':0}])
        with self.assertRaisesRegex(ValueError,'changed after sealing'):seal_predictions(self.study)

class CanonicalInputAuditTests(unittest.TestCase):
    def test_wrong_body_or_evaluator_fields_cannot_pass_audit(self):
        from patchpilot.research_evidence import validate_agent_records
        original={'instance_id':'repo-1','repo':'owner/repo','base_commit':'a'*40,'problem_statement':'original issue'}
        instances=[{'instance_id':'repo-1'}];canonical={'repo-1':original}
        validate_agent_records([original],instances,canonical)
        with self.assertRaisesRegex(ValueError,'canonical fields'):
            validate_agent_records([{**original,'problem_statement':'replacement issue'}],instances,canonical)
        with self.assertRaisesRegex(ValueError,'Unexpected agent input'):
            validate_agent_records([{**original,'test_patch':'hidden'}],instances,canonical)
    def test_missing_or_reordered_attempts_cannot_pass_audit(self):
        from patchpilot.research_evidence import validate_agent_records
        with self.assertRaisesRegex(ValueError,'IDs or order'):
            validate_agent_records([], [{'instance_id':'required-case'}], {})
