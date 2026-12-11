import unittest
from calculator import mean

class MeanTests(unittest.TestCase):
    def test_nonempty_average(self):
        self.assertEqual(mean([2, 4]), 3)

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            mean([])
