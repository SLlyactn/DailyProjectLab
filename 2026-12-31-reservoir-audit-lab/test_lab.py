import unittest
from random import Random
from unittest.mock import patch

from lab import audit, sample


class ReservoirTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(sample([], 2, self.fail), [])

    def test_zero(self):
        self.assertEqual(sample(iter("abc"), 0, self.fail), [])

    def test_negative(self):
        with self.assertRaises(ValueError):
            sample([], -1, self.fail)

    def test_short(self):
        self.assertEqual(sample("aa", 4, self.fail), [(1, "a"), (2, "a")])

    def test_replace_and_restore_order(self):
        self.assertEqual(sample(iter("abc"), 2, lambda n: 0), [(2, "b"), (3, "c")])

    def test_skip_boundary(self):
        self.assertEqual(sample("abc", 2, lambda n: n - 1), [(1, "a"), (2, "b")])

    def test_draw_bounds(self):
        calls = []
        sample(range(6), 2, lambda i: calls.append(i) or 0)
        self.assertEqual(calls, [3, 4, 5, 6])

    def test_seed(self):
        def run():
            return sample(iter(range(100)), 7, Random(9).randrange)
        self.assertEqual(run(), run())
        self.assertEqual(len(set(run())), 7)

    def test_exact_counts(self):
        self.assertEqual(audit(5, 2), dict(paths=60, subsets=10, expected=10,
                                          least=6, most=6, uniform=True))

    def test_all_small_capacities(self):
        for n in range(7):
            for k in range(n + 2):
                self.assertTrue(audit(n, k)["uniform"], (n, k))

    def test_detect_bias(self):
        with patch("lab.sample", return_value=[(1, "a")]):
            self.assertFalse(audit(3, 1)["uniform"])

    def test_guard(self):
        with self.assertRaises(ValueError):
            audit(9, 2)
