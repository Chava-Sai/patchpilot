import json
from pathlib import Path
import unittest

from patchpilot.adaptive import decision, edits, generate_patch
from patchpilot.offline import OPTIONS
from patchpilot.verification import probe_allowed, select_tests
from scripts.module_guard import nearby, results
from scripts.summarize_adaptive import assess, confirm, paired, summarize, wilson
from scripts.verify_adaptive import evidence


class VerificationTests(unittest.TestCase):
    def test_model_cannot_receive_evaluator_records(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected agent fields'):
            generate_patch({'test_patch': 'never'}, {}, 'unused', {}, max_calls=3, output=None)

    def test_untrusted_probe_syntax(self):
        for probe in ['from sympy import *\nassert True', 'import os\nassert True',
                      'assert open("x")', 'assert (1).__class__', 'assert unknown',
                      'from sympy import Symbol', 'assert True\nprint(1)']:
            with self.subTest(probe=probe):
                self.assertFalse(probe_allowed(probe))
        self.assertTrue(probe_allowed('from sympy import Symbol\nx = Symbol("x")\nassert x+x == 2*x'))

    def test_guard_rejects_nonunique_or_unknown_anchor(self):
        with self.assertRaisesRegex(ValueError, 'outside shown source'):
            edits('FILE: unexpected.py\n<<<<<<< SEARCH\nx\n=======\ny\n>>>>>>> REPLACE', {}, {})

    def test_verifier_requires_positive_evidence(self):
        green = dict(base_probe='fail', candidate_probe='pass', comparable=4)
        self.assertEqual(decision(green), 'review')
        for change in (dict(comparable=3), dict(base_probe='pass'), dict(lost=['old']),
                       dict(candidate_probe='timeout'), dict(base_probe='invalid')):
            self.assertEqual(decision(green | change), 'withhold')
        self.assertEqual(decision(green | dict(regressions=['old'])), 'retry')
        self.assertEqual(decision(green | dict(candidate_probe='fail')), 'retry')
        self.assertEqual(decision({}), 'withhold')

    def test_missing_is_not_passing(self):
        base = dict(tests={k: dict(status='pass') for k in 'abc'}, probe=dict(status='fail'))
        changed = dict(tests={'a': dict(status='pass'), 'b': dict(status='fail')},
                       probe=dict(status='pass'))
        score = evidence(base, changed)
        self.assertEqual((score['lost'], score['regressions'], score['comparable']), (['c'], ['b'], 1))
        self.assertFalse(confirm(dict(resolved=True, issue={'x':'PASSED'}, existing={'y':'MISSING'})))
        self.assertEqual(assess(dict(existing={'a':'PASSED'}), {})['lost'], 1)

    def test_selection_excludes_nonstandalone_functions(self):
        source = ('@slow\ndef test_slow(): pass\ndef test_param(x): pass\n'
                  + ''.join(f'def test_alpha_{i}(): pass\n' for i in range(7)))
        selection = select_tests([('sympy/pkg/tests/test_alpha.py', source)],
                                 'alpha', '--- a/sympy/pkg/alpha.py')
        self.assertEqual([name for _, name in selection], [f'test_alpha_{i}' for i in range(4)])

    def test_followup_module_paths_and_duplicate_names(self):
        choices = {'sympy/x/tests/test_cse.py','sympy/x/tests/test_printing.py'}
        self.assertEqual(nearby('--- a/sympy/x/cse_main.py\n+ def _pretty(self):', choices),
                         sorted(choices))
        self.assertEqual(nearby('--- a/sympy/x/none.py', choices), [])
        self.assertEqual(results('test_x ok [OK]\ntest_y E\ntests finished'), {'test_x':'ok','test_y':'E'})
        with self.assertRaises(ValueError):
            results('test_x ok\ntest_x F\ntests finished')

    def test_container_has_no_host_mount_or_network(self):
        for arg in ('--read-only','--network','--cap-drop','--memory','--pids-limit','--user'):
            self.assertIn(arg, OPTIONS)
        self.assertEqual(OPTIONS[OPTIONS.index('--network')+1], 'none')
        self.assertFalse({'-v','--volume','--mount','--privileged'} & set(OPTIONS))

    def test_paired_math(self):
        self.assertIsNone(paired(0,0))
        self.assertEqual(paired(1,1), 1)
        self.assertEqual(paired(4,0), 0.125)
        self.assertEqual(wilson(1,15), [0.01187,0.29817])

    def test_every_frozen_outcome_recomputes(self):
        path = Path('reports/adaptive-v6-2026-12-23')
        report = summarize(path)
        self.assertEqual(report, json.loads((path/'summary.json').read_text()))
        self.assertEqual(len(report['cases']), 15)
        self.assertEqual(report['summary']['valid_controls'], 15)
        self.assertIsNone(report['summary']['human_acceptance'])
        prior = json.loads((path/'manifest.json').read_text())['excluded_prior_ids']
        self.assertFalse(set(prior) & {r['instance_id'] for r in report['cases']})
