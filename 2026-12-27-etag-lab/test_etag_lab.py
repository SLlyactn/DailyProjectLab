import subprocess
import sys
import unittest
from pathlib import Path

from etag_lab import catalog, etag, request, running


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.server = self.enterContext(running())
        self.tag = etag(catalog(512))

    def test_first_response(self):
        status, headers, body = request(self.server)
        self.assertEqual((status, body), (200, catalog(512)))
        self.assertEqual(headers["ETag"], self.tag)
        self.assertEqual(int(headers["Content-Length"]), len(body))

    def test_revalidation(self):
        for value in [self.tag, "*", "W/" + self.tag, '"x,y", W/' + self.tag]:
            with self.subTest(value=value):
                status, headers, body = request(self.server, value)
                self.assertEqual((status, body), (304, b""))
                self.assertEqual(headers["ETag"], self.tag)
                self.assertEqual(headers["Cache-Control"], "private, no-cache")
                self.assertNotIn("Content-Length", headers)

    def test_changed_representation(self):
        self.server.body = catalog(1024)
        status, headers, body = request(self.server, self.tag)
        self.assertEqual((status, body), (200, catalog(1024)))
        self.assertNotEqual(headers["ETag"], self.tag)

    def test_malformed_and_stale(self):
        for value in ['"other"', self.tag + "oops", self.tag + ", broken", ""]:
            self.assertEqual(request(self.server, value)[0], 200)

    def test_head(self):
        status, headers, body = request(self.server, method="HEAD")
        self.assertEqual((status, body), (200, b""))
        self.assertEqual(int(headers["Content-Length"]), len(catalog(512)))
        self.assertEqual(request(self.server, self.tag, "HEAD")[0], 304)

    def test_missing_resource(self):
        self.assertEqual(request(self.server, "*", path="/missing")[0], 404)

    def test_cli(self):
        output = subprocess.check_output(
            [sys.executable, Path(__file__).with_name("etag_lab.py")], text=True)
        self.assertEqual(output.splitlines(), [
            f"cold 200 body={len(catalog(512))} max_output=512",
            "repeat 304 body=0 max_output=512",
            f"updated 200 body={len(catalog(1024))} max_output=1024",
        ])
