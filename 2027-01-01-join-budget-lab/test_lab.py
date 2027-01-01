import unittest
from itertools import product

from lab import plan


class Checks(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(plan([], [])["largest"])

    def test_unmatched_duplicate(self):
        self.assertEqual(plan(["a"], ["b", "b"])["violations"], {"right": ["b"]})

    def test_left(self):
        self.assertFalse(plan("aa", "a", "1:m")["allowed"])

    def test_both(self):
        self.assertEqual(len(plan("aa", "aa", "1:1")["violations"]), 2)

    def test_budget_boundary(self):
        self.assertTrue(plan("aa", "aa", "m:m", budget=4)["allowed"])

    def test_explosion(self):
        self.assertTrue(plan("a"*10000, "a"*10000, "m:m")["over"])

    def test_skip(self):
        self.assertTrue(plan([], [None, None], nulls="skip")["allowed"])

    def test_tie(self):
        self.assertEqual(plan("ba", "ab")["largest"], ("b", 1))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            plan([], [], budget=-1)

    def test_nested_loop_oracle(self):
        keys = list(product(("a", "b", None), repeat=3))
        for a, b, policy in product(keys, keys, ("match", "skip")):
            expected = sum(x == y and (policy == "match" or x is not None)
                           for x in a for y in b)
            self.assertEqual(plan(a, b, nulls=policy)["rows"], expected)
