from contextlib import closing
import http.client
import json
import threading
import unittest

from app import Handler, HOST, PORT, URL, ThreadingHTTPServer, busy, launch, preview
from orders import Orders, price
from pipeline import run


class Pricing(unittest.TestCase):
    def test_ordinary(self):
        self.assertEqual(price(4, False, False),100)

    def test_below(self):
        self.assertEqual(price(3, True, False),75)

    def test_boundary(self):
        self.assertEqual(price(4, True, False),90)

    def test_above(self):
        self.assertEqual(price(5, True, True),115)

    def test_regression(self):
        self.assertEqual(price(4, True, True),100)

    def test_invalid_quantity(self):
        for q in (0,6,-1,True,2.5,'4'):
            with self.assertRaises(ValueError):
                price(q, True, False)

    def test_preview(self):
        self.assertEqual(preview(dict(profile='fixed',qty=4,member=True)),{'amount':90})
        with self.assertRaises(ValueError):
            preview(dict(profile='other',qty=4,member=True))


class Transactions(unittest.TestCase):
    def setUp(self):
        self.store = Orders(False)
        self.addCleanup(self.store.close)
        self.store.place('a',4,True)

    def test_idempotent(self):
        self.assertEqual(self.store.place('a',4,True),90)
        self.assertEqual(self.store.snapshot(),(2,1,90))

    def test_collision(self):
        with self.assertRaisesRegex(ValueError,'conflict'):
            self.store.place('a',4,False)

    def test_rollback_and_reuse(self):
        with self.assertRaisesRegex(ValueError,'sold out'):
            self.store.place('b',3,False)
        self.assertEqual(self.store.snapshot(),(2,1,90))
        self.store.place('b',2,False)
        self.assertEqual(self.store.snapshot(),(0,2,140))

    def test_isolation(self):
        with closing(Orders(False)) as other:
            self.assertEqual(other.snapshot(),(6,0,None))


class Gates(unittest.TestCase):
    def test_red_despite_coverage(self):
        r=run('defect','full',100)
        self.assertEqual([s['ok'] for s in r['stages']],[False,False,True])
        self.assertEqual(r['coverage']['hit'],9)

    def test_smoke_missed_raise(self):
        r=run('fixed','smoke',100)
        self.assertEqual([s['ok'] for s in r['stages']],[True,True,False])
        missed=[x for x in r['coverage']['lines'] if x['hits']==0]
        self.assertEqual(len(missed),1)
        self.assertIn('raise',missed[0]['code'])

    def test_lower_threshold(self):
        self.assertTrue(run('fixed','smoke',80)['ok'])

    def test_bad_preset(self):
        for options in [dict(profile='wrong'),dict(gate=88),dict(gate=True),
                        dict(suite='custom'),dict(command='unsupported')]:
            config=dict(profile='fixed',suite='full',gate=100)
            config.update(options)
            with self.assertRaises(ValueError):
                launch(config)

    def test_busy(self):
        with busy:
            with self.assertRaises(ValueError):
                launch(dict(profile='fixed',suite='full',gate=100))

    def test_timeline(self):
        r=run('fixed','full',100)
        offsets=[s['start_ms'] for s in r['stages']]
        self.assertEqual(offsets,sorted(offsets))
        self.assertTrue(all(s['duration_ms']>=0 for s in r['stages']))
        self.assertGreaterEqual(r['elapsed_ms'],offsets[-1])

    def test_child_exit(self):
        for profile,code in [('defect',1),('fixed',0)]:
            r=launch(dict(profile=profile,suite='full',gate=100))
            self.assertEqual(r['exit_code'],code)
            self.assertEqual(r['ok'],code==0)


class LocalAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer((HOST,PORT),Handler)
        cls.worker=threading.Thread(target=cls.server.serve_forever)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.worker.join()
        cls.server.server_close()

    def request(self,path,body,origin=URL):
        with closing(http.client.HTTPConnection(HOST,PORT,timeout=12)) as con:
            con.request('POST',path,json.dumps(body),{'Origin':origin,'Content-Type':'application/json'})
            response=con.getresponse()
            return response.status,response.read()

    def test_origin(self):
        self.assertEqual(self.request('/run',{},'null')[0],403)

    def test_fixed_paths(self):
        self.assertEqual(self.request('/other',{})[0],403)

    def test_bad_payload(self):
        self.assertEqual(self.request('/run',dict(args=[]))[0],400)

    def test_real_api(self):
        status,raw=self.request('/run',dict(profile='fixed',suite='full',gate=100))
        self.assertEqual(status,200)
        self.assertEqual(json.loads(raw)['exit_code'],0)
