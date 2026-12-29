import unittest
import engine as e


class Evidence(unittest.TestCase):
    def setUp(self):
        self.db = e.connect(":memory:")
        self.addCleanup(self.db.close)
        e.refresh(self.db, e.documents(e.SEED), 0)

    def proof(self, q="夜航通行证"):
        return e.retrieve(self.db, q, "evidence")

    def test_sample(self):
        self.assertEqual(len(e.search(self.db, "夜航通行证")), 3)
        r = self.proof()
        self.assertEqual((r["eligible"], r["partial"], r["rejected"]), (1,2,0))
        self.assertEqual(r["hits"][0]["evidenceLine"], 2)

    def test_no_evidence(self):
        self.assertFalse(self.proof("夜航通行证退款")["hits"])

    def test_corruption_quarantined(self):
        for expr in ["lo=2", "body='夜航通行证'", "terms='broken'", "num=99"]:
            with self.subTest(expr=expr):
                self.db.execute("UPDATE chunks SET "+expr+" WHERE doc='harbor.md' AND num=1")
                result=self.proof()
                self.assertFalse(result["hits"])
                self.assertEqual(result["rejected"],1)
                self.db.rollback()

    def test_source_replaced_even_with_matching_digest(self):
        self.db.execute("UPDATE docs SET body=?,digest=? WHERE id='harbor.md'", ("abc",e.digest("abc")))
        self.assertEqual(self.proof()["rejected"],2)

    def test_early_filter(self):
        docs={str(i)+".md":"alpha "*20 for i in range(12)}
        docs["z.md"]="Alpha Beta"
        e.refresh(self.db,e.documents(docs),1)
        self.assertFalse(any(h["id"]=="z.md" for h in e.search(self.db,"alpha beta")))
        self.assertEqual(self.proof(" alpha beta ")["hits"][0]["id"],"z.md")

    def test_update_and_delete(self):
        e.refresh(self.db,e.documents(e.NEXT),1)
        self.assertFalse(self.proof("纸质")["hits"])
        self.assertEqual(self.proof("14 天")["hits"][0]["updated"],2)

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            e.retrieve(self.db,"foo","bogus")
