import unittest
from scripts.swebench_experiment import build_patch
class ResearchBoundaryTests(unittest.TestCase):
    def test_edit_must_name_selected_source_and_match_once(self):
        for edit in [{'path':'tests/test.py','old':'a','new':'b'},{'path':'module.py','old':'missing','new':'b'},{'path':'module.py','old':'a','new':'b'}]:
            with self.assertRaises(ValueError):build_patch([edit],{'module.py':'aa'})
    def test_only_requested_literal_text_changes(self):
        self.assertEqual(build_patch([{'path':'module.py','old':'return 0','new':'return 1'}],{'module.py':'def value():\n    return 0\n'}),{'module.py':'def value():\n    return 1\n'})
