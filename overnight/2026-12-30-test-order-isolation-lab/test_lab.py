import unittest
import lab


def last(*order):
    return lab.replay(order)[-1]["passed"]


class TestOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyze()

    def test_standalone(self):
        self.assertTrue(all(self.r["standalone"].values()))

    def test_header(self):
        self.assertFalse(last("translate","header"))

    def test_reverse(self):
        self.assertTrue(last("header","translate"))

    def test_reset(self):
        self.assertTrue(last("translate","restore","header"))

    def test_cache_only(self):
        self.assertTrue(last("enable_cache","render"))

    def test_preview_only(self):
        self.assertTrue(last("preview","render"))

    def test_joint(self):
        self.assertFalse(last("preview","enable_cache","render"))

    def test_minimal(self):
        self.assertEqual(lab.minimize(["header","preview","translate","enable_cache"],"render"),["preview","enable_cache"])

    def test_not_reproduced(self):
        self.assertRaises(ValueError,lab.minimize,["preview"],"render")

    def test_snapshot(self):
        self.assertEqual(lab.replay(["translate","restore"])[0]["after"]["locale"],"fr")

    def test_isolated(self):
        self.assertEqual(lab.analyze(isolated=True)["failed_orders"],0)

    def test_header_frequency(self):
        self.assertEqual(self.r["failures"]["header"],240)

    def test_render_frequency(self):
        self.assertEqual(self.r["failures"]["render"],120)

    def test_order_count(self):
        self.assertLess(self.r["failed_orders"],360)

    def test_repeat(self):
        self.assertEqual(lab.analyze(32,42),lab.analyze(32,42))

    def test_limit(self):
        self.assertRaises(ValueError,lab.analyze,721)

    def test_unknown(self):
        self.assertRaises(ValueError,lab.replay,["external"])
