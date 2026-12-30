import unittest
from main import DATA, audit, preview

A,B,C,D,E,F,G,H,I,J,K = DATA


class Checks(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(audit([A,B]),[dict(kind='exact',ids=['A','B'],raw_equal=True)])

    def test_normalized(self):
        self.assertFalse(audit([A,B._replace(text='ＲOTOR  Speed warning ')])[0]['raw_equal'])

    def test_near(self):
        self.assertEqual(audit([C,D])[0]['overlap'],6)
        self.assertEqual(audit([C,D],90),[])

    def test_boundary(self):
        x = A._replace(text='a b c d')
        y = B._replace(text='a b c d e')
        self.assertEqual(audit([x,y],80)[0]['kind'],'near')
        self.assertFalse(audit([x,y],81))

    def test_same_split(self):
        self.assertFalse(audit([A,A._replace(id='X')]))

    def test_multiple(self):
        self.assertEqual([v['kind'] for v in audit([A,B._replace(group=A.group)])],['group','exact'])

    def test_end_exclusive(self):
        self.assertEqual(audit([A._replace(day=11)])[0]['kind'],'window')
        self.assertFalse(audit([J,K]))

    def test_future(self):
        self.assertEqual(audit([H])[0]['lag'],1)
        self.assertFalse(audit([I]))

    def test_invalid_holdout(self):
        self.assertEqual(preview([A,B._replace(ready=18)])['kept'],['A'])

    def test_priority(self):
        self.assertEqual(preview([E,F])['kept'],['F'])
        self.assertEqual(preview([A,B])['kept'],['B'])

    def test_invalid(self):
        for rows in [[A,A],[A._replace(text=' ')],[A._replace(group='')],[A._replace(split='unknown')]]:
            with self.assertRaises(ValueError):
                audit(rows)

    def test_permutation(self):
        self.assertEqual(preview(),preview(DATA[::-1]))

    def test_integrity(self):
        for threshold in [60,80,90,100]:
            r = preview(threshold=threshold)
            self.assertFalse(r['after'])
            self.assertCountEqual(r['kept']+[c['id'] for c in r['changes']],[s.id for s in DATA])
            self.assertFalse(preview([s for s in DATA if s.id in r['kept']],threshold)['changes'])

    def test_empty_warning(self):
        self.assertEqual(preview([A,B])['empty'],['test','train'])

    def test_no_mutation(self):
        rows = list(DATA)
        preview(rows)
        self.assertEqual(tuple(rows),DATA)