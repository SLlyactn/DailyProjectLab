import unittest
import json
import subprocess
import sys
from main import simulate, Cursor, CASES


class Tests(unittest.TestCase):
    def test_none(self):
        self.assertTrue(all(v['exact'] for v in simulate('none')['readers'].values()))

    def test_insert(self):
        self.assertEqual(simulate()['readers']['offset']['duplicates'],[8])

    def test_delete(self):
        self.assertEqual(simulate('delete')['readers']['offset']['missed_survivors'],[7])

    def test_anchor(self):
        self.assertTrue(simulate('anchor')['readers']['keyset']['exact'])

    def test_unseen(self):
        self.assertEqual(simulate('unseen')['readers']['keyset']['missed'],[1])

    def test_tail(self):
        self.assertEqual(simulate('tail')['readers']['keyset']['extras'],[12])

    def test_tie(self):
        self.assertEqual(simulate()['readers']['keyset']['pages'][1],[7,6,5])

    def test_mixed(self):
        self.assertTrue(simulate('mixed')['readers']['offset']['exact'])

    def test_snapshot_matrix(self):
        for case in CASES:
            for n in (2,3,4):
                self.assertTrue(simulate(case,n)['readers']['snapshot']['exact'])

    def test_size_binding(self):
        c = Cursor()
        self.assertRaises(ValueError,c.decode,c.encode((7,8),3),4)

    def test_foreign_session(self):
        self.assertRaises(ValueError,Cursor().decode,Cursor().encode((7,8),3),3)

    def test_bad_token(self):
        c = Cursor()
        for t in ('x','',None,c.encode((7,8),3)+'a'):
            self.assertRaises(ValueError,c.decode,t,3)

    def test_invalid_key(self):
        c = Cursor()
        self.assertRaises(ValueError,c.decode,c.encode((False,8),3),3)

    def test_cli(self):
        rows = json.loads(subprocess.check_output([sys.executable,'-B','main.py','insert','--json']))
        self.assertEqual(rows[0]['readers']['offset']['duplicates'],[8])
