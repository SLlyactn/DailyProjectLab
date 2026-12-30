import json
import subprocess
import sys
import unittest
from pathlib import Path

from main import compare, replay


class AlertTests(unittest.TestCase):
    def test_demo(self):
        report = compare(20, 20, 100)
        self.assertEqual(report["immediate"]["opened"], [0, 20, 60])
        self.assertEqual(report["immediate"]["resolved"], [10, 50, 90])
        self.assertEqual(report["windowed"]["opened"], [40])
        self.assertEqual(report["windowed"]["resolved"], [110])

    def test_exact_threshold_is_clear(self):
        self.assertEqual(replay([(0, 100)], 0)[0]["state"], "inactive")

    def test_pending_reset(self):
        rows = replay([(0, 101), (19, 99), (20, 101), (39, 101), (40, 101)])
        self.assertEqual([r["event"] for r in rows], ["watch", "cancel", "watch", "-", "open"])

    def test_irregular_evaluations(self):
        rows = replay([(0, 200), (2, 200), (3, 200), (23, 200)])
        self.assertEqual([r["state"] for r in rows], ["pending"] * 3 + ["firing"])

    def test_no_synthetic_resolution(self):
        self.assertEqual(replay([(0, 150), (30, 0)], 0, 5)[-1]["state"], "firing")

    def test_hold_boundary(self):
        rows = replay([(0, 101), (1, 0), (20, 0), (21, 0)], 0, 20)
        self.assertEqual(rows[-2]["first_clear"], 1)
        self.assertEqual(rows[-1]["event"], "resolve")

    def test_rebound_restarts_hold(self):
        rows = replay([(0, 120), (2, 50), (3, 120), (6, 0), (7, 0), (11, 0)], 0, 5)
        self.assertIsNone(rows[2]["first_clear"])
        self.assertEqual(rows[4]["state"], "firing")
        self.assertEqual(rows[-1]["event"], "resolve")

    def test_zero_windows(self):
        rows = replay([(0, 110), (1, 100)], 0, 0)
        self.assertEqual([r["event"] for r in rows], ["open", "resolve"])

    def test_empty(self):
        self.assertEqual(replay([]), [])

    def test_order(self):
        for second in [0, 1]:
            with self.assertRaises(ValueError):
                replay([(1, 10), (second, 11)])

    def test_invalid_inputs(self):
        for value in (-1, 0.5, True, None):
            with self.assertRaises(ValueError):
                replay([(0, value)])
            with self.assertRaises(ValueError):
                replay([], keep=value)

    def test_cli(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("main.py"))]
        raw = subprocess.check_output(cmd + ["--keep", "0", "--json"])
        self.assertEqual(json.loads(raw)["windowed"]["opened"], [40, 80])
        invalid = subprocess.run(cmd + ["--wait", "-1"], capture_output=True)
        self.assertEqual(invalid.returncode, 2)
