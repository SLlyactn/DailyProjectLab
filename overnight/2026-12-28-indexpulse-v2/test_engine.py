import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import engine as e


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.db = e.connect(":memory:")
        self.addCleanup(self.db.close)
        self.first = e.refresh(self.db, e.documents(e.SEED), 0)

    def update(self, docs=e.NEXT, **args):
        return e.refresh(self.db, e.documents(docs), 1, **args)

    def test_initial(self):
        self.assertEqual((self.first["full"], self.first["recomputed"]), (7, 7))
        self.assertEqual(e.audit(self.db), [])

    def test_work_and_identity(self):
        before = self.db.execute("SELECT rowid FROM chunks WHERE doc='cargo.md'").fetchall()
        report = self.update()
        self.assertEqual([report[k] for k in ("added","updated","removed","unchanged","full","recomputed","reused")],
                         [1,1,1,2,7,3,4])
        self.assertEqual(before, self.db.execute("SELECT rowid FROM chunks WHERE doc='cargo.md'").fetchall())

    def test_noop_crlf(self):
        r = self.update({k:v.replace("\n","\r\n") for k,v in e.SEED.items()})
        self.assertEqual((r["rev"], r["recomputed"]), (1, 0))

    def test_rollback_and_retry(self):
        before = list(self.db.iterdump())
        with self.assertRaisesRegex(ValueError, "回滚"):
            self.update(fault=True)
        self.assertEqual(before, list(self.db.iterdump()))
        self.assertEqual(self.update()["rev"], 2)

    def test_delete_all_then_noop(self):
        self.assertEqual(self.update({})["full"], 0)
        self.assertFalse(e.search(self.db, "夜航"))
        self.assertEqual(e.refresh(self.db, [], 2)["rev"], 2)

    def test_stale_writer(self):
        self.update()
        with self.assertRaisesRegex(ValueError, "版本"):
            self.update(e.SEED)
        self.assertEqual(e.snapshot(self.db, 2), e.NEXT)

    def test_revision_diff_and_deleted_citations(self):
        self.update()
        delta = e.compare(e.snapshot(self.db,1), e.snapshot(self.db,2))
        self.assertEqual({d["kind"] for d in delta}, {"新增","删除","修改"})
        self.assertFalse(e.search(self.db,"纸质"))
        self.assertIn("7 天",e.snapshot(self.db,1)["harbor.md"])

    def test_exact_lines_and_weights(self):
        self.update()
        for h in e.search(self.db, "夜航"):
            self.assertEqual("\n".join(e.NEXT[h["id"]].splitlines()[h["lo"]-1:h["hi"]]),h["body"])
            self.assertAlmostEqual(h["score"], sum(h["weights"].values()))
        self.assertEqual(e.search(self.db, "蓝线")[0]["lo"],4)

    def test_orphan_detection_and_full_oracle(self):
        self.db.execute("PRAGMA foreign_keys=OFF")
        self.db.execute("INSERT INTO chunks VALUES('bad',1,1,1,'x','{}')")
        self.db.commit()
        self.assertIn("孤儿",e.audit(self.db)[0])
        with self.assertRaisesRegex(ValueError, "校验"):
            self.update(e.SEED)

    def test_corrupt_cached_content(self):
        with self.db:
            self.db.execute("UPDATE chunks SET body='wrong' WHERE doc='cargo.md'")
        with self.assertRaisesRegex(ValueError, "校验"):
            self.update()
        self.assertEqual(e.revision(self.db), 1)

    def test_reopen_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.sqlite"
            db = e.connect(path)
            e.refresh(db, e.documents(e.NEXT), 0)
            db.close()
            db = e.connect(path)
            try:
                self.assertEqual(e.snapshot(db,1),e.NEXT)
                self.assertIn("14 天",e.search(db,"14")[0]["body"])
            finally:
                db.close()

    def test_invalid_input_keeps_db(self):
        doc = {"id":"x.md","body":"abc"}
        for batch in [[doc,doc],[dict(doc,id="../x.txt")],[dict(doc,body=" ")],
                      [dict(doc,body="x"*5001)], [None], {}]:
            with self.assertRaises(ValueError):
                e.refresh(self.db,batch,1)
        with self.assertRaises(ValueError):
            e.search(self.db, "   ")
        self.assertEqual(e.revision(self.db),1)
