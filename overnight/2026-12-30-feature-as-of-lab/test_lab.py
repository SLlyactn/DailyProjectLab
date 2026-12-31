import sqlite3
import unittest
from main import build, materialize, demo, SAMPLES, EVENTS


class Checks(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        build(self.db)
        self.r={i['sid']:i for i in materialize(self.db)['rows']}

    def test_late_arrival(self):
        self.assertEqual(self.r['early']['as_of']['value'],40)
        self.assertTrue(self.r['early']['future_revision'])

    def test_before_correction(self):
        self.assertEqual(self.r['late']['as_of']['value'],80)

    def test_correction_boundary(self):
        item=next(x for x in materialize(self.db,6)['rows'] if x['sid']=='fixed')
        self.assertEqual((item['as_of']['revision'],item['as_of']['value']),(2,82))

    def test_missing_preserved(self):
        self.assertEqual(self.r['none']['as_of']['state'],'missing')
        self.assertEqual(len(self.r),len(SAMPLES))

    def test_no_future_event(self):
        self.assertIsNone(self.r['before']['as_of']['occurred'])

    def test_ttl(self):
        self.assertEqual(self.r['edge']['as_of']['value'],7)
        self.assertIsNone(self.r['stale']['as_of']['value'])
        self.assertEqual(self.r['stale']['as_of']['state'],'stale')

    def test_no_resurrection(self):
        last=next(x['as_of'] for x in materialize(self.db,20)['rows'] if x['sid']=='retract')
        self.assertEqual(last['state'],'retracted')
        self.assertIsNone(last['value'])

    def test_stale_can_hide_future_dependency(self):
        self.assertFalse(self.r['fixed']['changed'])
        self.assertTrue(self.r['fixed']['future_revision'])

    def test_bad_clocks(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO events VALUES('Z',9,8,1,2)")

    def test_duplicate_revision(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO events VALUES(?,?,?,?,?)',EVENTS[0])

    def test_input_order(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        build(db,SAMPLES[::-1],EVENTS[::-1])
        self.assertEqual(materialize(db),materialize(self.db))

    def test_idempotent(self):
        self.assertEqual(materialize(self.db),materialize(self.db))
        self.assertEqual(self.db.execute('SELECT count(*) FROM snapshots').fetchone()[0],16)

    def test_transaction(self):
        old=list(self.db.execute('SELECT * FROM snapshots ORDER BY sid,clock'))
        self.db.execute("""CREATE TRIGGER stop BEFORE INSERT ON snapshots
          WHEN NEW.clock='event_only' BEGIN SELECT RAISE(ABORT,'test'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            materialize(self.db,20)
        self.assertEqual(old,list(self.db.execute('SELECT * FROM snapshots ORDER BY sid,clock')))

    def test_invalid_ttl(self):
        for t in [-1,False,2.2]:
            with self.assertRaises(ValueError): materialize(self.db,t)

    def test_persistent(self):
        self.assertEqual(demo(5)['persisted'],16)

    def test_revision_beats_late_old_version(self):
        self.db.execute("INSERT INTO events VALUES('N',10,13,3,0)")
        self.db.execute("INSERT INTO events VALUES('N',10,14,2,99)")
        r=next(x for x in materialize(self.db)['rows'] if x['sid']=='edge')
        self.assertEqual(r['as_of']['value'],0)
