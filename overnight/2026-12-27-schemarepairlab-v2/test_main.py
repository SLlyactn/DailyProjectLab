import unittest
import main as app


class Checks(unittest.TestCase):
    def test_bounds(self):
        for n in [1,5]:
            self.assertEqual(app.validate('{"title":"工单","priority":%d}' % n)["priority"], n)

    def test_no_coercion(self):
        for raw in ["true","null","3.0",'"1"',"0","6","NaN","Infinity"]:
            with self.assertRaises(ValueError):
                app.validate('{"title":"x","priority":'+raw+'}')

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            app.validate('{"title":"x","priority":1,"priority":3}')

    def test_shape(self):
        for raw in ["[]","{}",'{"title":"x","priority":1,"extra":0}',"{} trailing"]:
            with self.assertRaises(ValueError):
                app.validate(raw)

    def test_title(self):
        for title in [" ", "x"*61, None, "\ud800"]:
            with self.assertRaises(ValueError):
                app.validate(app.json.dumps(dict(title=title, priority=1)))

    def test_feedback(self):
        r = app.extract(app.mock("repair"), 2)
        self.assertEqual((r["attempts"],r["value"]["priority"]), (3,3))
        self.assertIn("integer", r["errors"][1])

    def test_stop(self):
        self.assertEqual(app.extract(app.mock("clean"), 5)["attempts"], 1)

    def test_cap(self):
        calls = []
        r = app.extract(lambda error: calls.append(error) or "{}", 1)
        self.assertIsNone(r["value"])
        self.assertEqual(calls, [None,r["errors"][0]])

    def test_budget(self):
        with self.assertRaises(ValueError):
            app.extract(app.mock("clean"), 6)
