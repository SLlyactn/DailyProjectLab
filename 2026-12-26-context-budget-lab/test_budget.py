import json
import subprocess
import sys
import unittest
from pathlib import Path

from budget import choose, demo, encode, expand, pack


class BudgetTests(unittest.TestCase):
    def test_evidence_and_order(self):
        events = demo()
        blocks = pack(events)
        self.assertEqual([(i, n) for i, n, *_ in blocks],
                         [(1, 18), (19, 1), (20, 1), (21, 12), (33, 1), (34, 1)])
        self.assertEqual(expand(json.loads(encode(blocks))), events)
        self.assertEqual([b[2] for b in blocks if b[1] == 1],
                         ["ERROR", "ERROR", "WARN", "RESULT"])

    def test_unknown_and_near_match(self):
        events = [("X", "a")] * 2 + [("INFO", "a"), ("INFO", "a ")]
        self.assertEqual(len(pack(events)), 4)
        self.assertEqual(choose(events, 1000)[0], "raw")

    def test_empty(self):
        self.assertEqual(choose([], 2), ("raw", b"[]", 2, True))

    def test_utf8_boundary(self):
        events = [("INFO", "雪\n雪")] * 8
        size = len(encode(pack(events)))
        self.assertTrue(choose(events, size)[3])
        self.assertFalse(choose(events, size - 1)[3])
        self.assertEqual(choose(events, size)[1], choose(events, 0)[1])

    def test_invalid_ranges(self):
        for block in ([2, 1, "INFO", "a"], [1, 0, "ERROR", "b"]):
            with self.assertRaises(ValueError):
                expand([block])

    def test_cli(self):
        def run(*args):
            return subprocess.run([sys.executable, Path(__file__).with_name("budget.py"), *args],
                                  capture_output=True)

        normal = run()
        self.assertEqual(normal.returncode, 0)
        self.assertEqual(normal.stdout, encode(pack(demo())))
        small = run("--budget", "1")
        self.assertEqual(small.returncode, 1)
        self.assertIn(b"OVER", small.stderr)
        self.assertEqual(small.stdout, normal.stdout)
        self.assertEqual(run("--restore").stdout, encode(demo()))
        self.assertEqual(run("--budget", "-1").returncode, 2)
