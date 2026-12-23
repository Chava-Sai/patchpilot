from hashlib import sha256
import json
import unittest

from scripts.public_studies import ROOT, build_studies


class PublicStudies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = build_studies()

    def test_shipped_studies_match_grading_archive(self):
        self.assertEqual(json.loads((ROOT / 'frontend/src/studies.json').read_text()), self.rows)
        self.assertEqual(len(self.rows), 12)
        self.assertEqual(sum(row['study']['resolved'] for row in self.rows), 4)
        self.assertEqual(sum(row['status']=='ready_for_review' for row in self.rows), 3)
        for row in self.rows:
            with self.subTest(row=row['id']):
                self.assertEqual(row['study']['digest'], sha256(row['patch'].encode()).hexdigest())
                self.assertIn('Copyright', row['study']['license'])
                self.assertNotIn('repository', row)
                self.assertNotIn('pull_request_url', row)
                self.assertNotIn('token', row)
                self.assertEqual(row['review'], 'pending')

    def test_posthoc_grade_cannot_replace_model_result(self):
        row, = [r for r in self.rows if r['study'].get('revision')]
        self.assertTrue(row['study']['resolved'])
        self.assertEqual(row['status'], 'regression_detected')
        self.assertFalse(row['study']['extra']['passed'])
        self.assertNotEqual(row['patch'],row['study']['revision']['patch'])
        self.assertEqual(row['study']['revision']['probes'],26)
