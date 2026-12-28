import json
import unittest
import main
import lab
from app import RUNS


class Diagnostics(unittest.TestCase):
    def test_position(self):
        first=lab.run('repair',2)['steps'][0]['issues'][0]
        self.assertEqual((first['path'],first['line'],first['column']),('$',1,2))

    def test_feedback(self):
        steps=lab.run('repair',2)['steps']
        self.assertEqual([s['feedback'] for s in steps],[None,steps[0]['error'],steps[1]['error']])

    def test_no_false_diff(self):
        self.assertIsNone(lab.run('repair',2)['steps'][1]['changes'])

    def test_typed_diff(self):
        self.assertEqual(lab.run('repair',2)['steps'][2]['changes'],
                         [dict(path='$.priority',before='string "3"',after='integer 3')])

    def test_boolean_not_one(self):
        self.assertEqual(len(lab.changes({'priority':True},{'priority':1})),1)
        self.assertIn('boolean',lab.run('boolean',1)['steps'][0]['issues'][0]['actual'])

    def test_missing_paths(self):
        r=lab.run('stuck',5)
        self.assertEqual({x['path'] for x in r['steps'][0]['issues']},{'$.title','$.priority'})
        self.assertEqual(r['steps'][-1]['changes'],[])
        self.assertEqual(r['attempts'],6)

    def test_duplicate(self):
        r=lab.run('repeat_key',2)
        self.assertIsNone(r['value'])
        self.assertIn('priority',r['steps'][0]['issues'][0]['actual'])
        self.assertIsNone(r['steps'][1]['changes'])

    def test_multiple(self):
        steps=lab.run('multi',2)['steps']
        self.assertEqual([len(x['issues']) for x in steps],[3,1,0])
        self.assertIn('缺失',[x['after'] for x in steps[1]['changes']])

    def test_early_stop(self):
        r=lab.run('clean',5)
        self.assertEqual((r['attempts'],r['steps'][0]['remaining']),(1,5))

    def test_limit(self):
        self.assertIsNone(lab.run('limit',0)['value'])
        self.assertEqual(lab.run('limit',1)['value']['priority'],5)

    def test_untrusted_presets(self):
        for mode,n in [('unknown',1),('clean',True),('clean',6),('clean',-1)]:
            with self.assertRaises(ValueError):
                lab.run(mode,n)

    def test_repeat(self):
        self.assertEqual(lab.run('multi',2),lab.run('multi',2))

    def test_all_presets_revalidate(self):
        self.assertEqual(len(RUNS),42)
        for mode,n in RUNS.values():
            r=lab.run(mode,n)
            self.assertLessEqual(r['attempts'],n+1)
            for s in r['steps']:
                if s['passed']:
                    self.assertEqual(main.validate(s['raw']),r['value'])
                else:
                    with self.assertRaises(ValueError):
                        main.validate(s['raw'])
            self.assertEqual(json.loads(json.dumps(r)),r)

    def test_cli_parity(self):
        for mode in ('repair','clean','stuck'):
            for n in range(6):
                original=main.extract(main.mock(mode),n)
                report=lab.run(mode,n)
                self.assertEqual(report['value'],original['value'])
                self.assertEqual(report['attempts'],original['attempts'])
                self.assertEqual([s['error'] for s in report['steps'] if s['error']],original['errors'])
