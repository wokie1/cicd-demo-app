import unittest


class BrokenTest(unittest.TestCase):
    def test_failure(self):
        self.assertEqual(2 + 2, 5)
