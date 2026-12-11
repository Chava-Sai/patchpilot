from pathlib import Path
import sys
import tempfile
import unittest
from patchpilot.source_policy import validate_source
from patchpilot.cases import CASES
from patchpilot.execution import bounded_process

class ControlledSourceTests(unittest.TestCase):
    def test_all_bundled_sources_fit_the_contract(self):
        for case in CASES.values():
            for key in ('source','fixed','regression'):validate_source(case[key])

    def test_test_tampering_and_escape_operations_are_rejected(self):
        attacks=[
            'import os\ndef mean(values): return 0',
            'def mean(values):\n import unittest\n unittest.TestCase.assertEqual=lambda *a:None\n return 0',
            'def mean(values): return values.__class__.__base__.__subclasses__()',
            'def mean(values): return open("/etc/passwd").read()',
            'def mean(values): return __import__("os").system("id")',
            'def mean(values): return mean(values)',
            'def mean(values):\n while True: pass',
            '@print("tamper")\ndef mean(values): return 0',
            'def mean(values=print("tamper")): return 0',
            'def mean(values):\n def hidden(): return 0\n return 0',
        ]
        for attack in attacks:
            with self.subTest(source=attack),self.assertRaises(ValueError):validate_source(attack)

    def test_output_flood_is_terminated(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(RuntimeError,'64 KB'):
                bounded_process([sys.executable,'-c','print("x"*100000)'],Path(root))

    def test_hanging_runner_is_terminated(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(RuntimeError,'deadline'):
                bounded_process([sys.executable,'-c','import time;time.sleep(10)'],Path(root),timeout=.1)
