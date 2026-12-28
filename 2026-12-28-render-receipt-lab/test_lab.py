import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection

from app import serve
from ledger import Lab, transaction


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.path = self.enterContext(tempfile.TemporaryDirectory())
        self.lab = Lab(self.path)

    def read(self):
        return self.lab.poll("demo")

    def submit(self, **args):
        return self.lab.submit("demo", "moon", **args)

    def test_normal(self):
        self.submit()
        data = self.read()
        self.assertEqual(data["units"], 1)
        self.assertEqual(data["jobs"][0]["receipt"], data["receipts"][0]["id"])

    def test_duplicate(self):
        self.submit()
        before = self.read()
        self.submit(timeout=True)
        self.assertEqual(before, self.read())

    def test_conflict(self):
        self.submit()
        with self.assertRaises(ValueError):
            self.lab.submit("demo", "lake")
        self.assertEqual(self.read()["units"], 1)

    def test_timeout(self):
        self.submit(timeout=True)
        self.submit()
        self.assertEqual(self.read()["units"], 1)
        self.assertIsNone(self.read()["jobs"][0]["receipt"])
        self.assertEqual(self.read()["jobs"][0]["status"], "unknown")

    def test_reopen_and_recover(self):
        self.submit(timeout=True)
        self.lab = Lab(self.path)
        self.lab.recover("demo", 1)
        self.lab.recover("demo", 1)
        self.assertEqual(self.read()["jobs"][0]["status"], "accepted")
        self.assertEqual(self.read()["units"], 1)

    def test_read_only(self):
        self.submit(timeout=True)
        before = self.read()
        for _ in range(8):
            self.assertEqual(self.read(), before)

    def test_no_provider_evidence(self):
        with transaction(self.lab.local) as db:
            db.execute("INSERT INTO jobs VALUES('demo',1,'moon','unknown',NULL)")
        self.lab.recover("demo", 1)
        self.assertEqual(self.read()["units"], 0)
        self.assertEqual(self.read()["jobs"][0]["status"], "unknown")

    def test_unknown_cannot_retry_or_finish(self):
        self.submit(timeout=True)
        with self.assertRaises(ValueError):
            self.submit(attempt=2)
        with self.assertRaises(ValueError):
            self.lab.finish("demo", 1, "failed")
        self.assertEqual(self.read()["units"], 1)

    def test_terminal(self):
        self.submit()
        self.lab.finish("demo", 1, "done")
        self.lab.recover("demo", 1)
        with self.assertRaises(ValueError):
            self.lab.finish("demo", 1, "failed")
        with self.assertRaises(ValueError):
            self.submit(attempt=2)
        self.assertEqual(self.read()["jobs"][0]["status"], "done")

    def test_explicit_retry(self):
        self.submit()
        self.lab.finish("demo", 1, "failed")
        self.submit()
        self.assertEqual(self.read()["units"], 1)
        self.submit(attempt=2)
        self.submit(attempt=2)
        self.assertEqual(self.read()["units"], 2)
        self.assertEqual([j["status"] for j in self.read()["jobs"]], ["failed", "accepted"])

    def test_concurrent_submits_and_retries(self):
        with ThreadPoolExecutor(8) as pool:
            for number in (1, 2):
                barrier = threading.Barrier(8)

                def send(_):
                    barrier.wait(timeout=5)
                    self.submit(attempt=number)

                list(pool.map(send, range(8)))
                self.assertEqual(len(self.read()["jobs"]), number)
                self.assertEqual(self.read()["units"], number)
                self.lab.finish("demo", number, "failed")

    def test_isolation(self):
        self.submit(timeout=True)
        self.lab.submit("other", "moon")
        self.assertEqual(self.read()["units"], 1)
        self.assertIsNone(self.read()["jobs"][0]["receipt"])

    def test_invalid(self):
        for attempt in (True, 0, 3, 1000):
            with self.assertRaises(ValueError):
                self.submit(attempt=attempt)
        self.assertEqual(self.read()["jobs"], [])

    def test_http(self):
        with serve(self.path, 0) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                conn = HTTPConnection(*server.server_address, timeout=5)
                body = json.dumps(dict(intent="demo", clip="moon", attempt=1, action="timeout"))
                headers = {"Content-Type": "application/json"}
                conn.request("POST", "/act", body, headers)
                result = conn.getresponse()
                self.assertEqual(result.status, 403)
                result.read()
                self.assertEqual(self.read()["units"], 0)
                headers["Origin"] = f"http://127.0.0.1:{server.server_port}"
                conn.request("POST", "/act", body, headers)
                self.assertIn("超时", json.loads(conn.getresponse().read())["message"])
                conn.request("GET", "/poll?intent=demo")
                self.assertEqual(json.loads(conn.getresponse().read()), self.read())
                conn.close()
            finally:
                server.shutdown()
