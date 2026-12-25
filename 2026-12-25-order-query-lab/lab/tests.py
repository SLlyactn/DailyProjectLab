from django.test import TestCase

from .queries import measure


class OrderQueries(TestCase):
    def test_budget_and_order(self):
        for size in (1, 30, 300):
            with self.subTest(size=size):
                with self.assertNumQueries(size + 1):
                    lazy, lazy_sql = measure(size, join=False)
                with self.assertNumQueries(1):
                    joined, join_sql = measure(size, join=True)
                self.assertEqual(len(lazy_sql), size + 1)
                self.assertEqual(len(join_sql), 1)
                self.assertIn("INNER JOIN", join_sql[0])
                self.assertEqual(lazy, joined)
                self.assertEqual([n for n, _ in lazy], [f"LAB-{i:03}" for i in range(1, size + 1)])
                self.assertTrue(all(name for _, name in joined))

    def test_dashboard(self):
        for mode, count in [("lazy", 31), ("join", 1)]:
            with self.assertNumQueries(32):
                response = self.client.get("/", {"size": "30", "mode": mode})
            self.assertContains(response, "LAB-030")
            self.assertNotContains(response, "LAB-031")
            self.assertEqual(len(response.context["sql"]), count)
            self.assertTrue(response.context["equal"])

    def test_invalid_parameters(self):
        response = self.client.get("/?size=-1&mode=unknown")
        self.assertEqual(len(response.context["rows"]), 30)
        self.assertFalse(response.context["joined"])
