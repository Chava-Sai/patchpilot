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
            return raw,{'response':raw,'input_tokens':1,'output_tokens':1}
        with patch('patchpilot.repository_agent.chat_json',side_effect=reply):
            result,metadata=generate_patch({'problem_statement':'answer should return 2'}, {'module.py':source},'local',{},max_calls=6)
        self.assertEqual(result,'')
        self.assertEqual(metadata['changed_files'],[])
        self.assertIn('No valid edit blocks',metadata['validation_error'])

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
