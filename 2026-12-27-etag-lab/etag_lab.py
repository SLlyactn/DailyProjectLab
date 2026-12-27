"""Loopback-only model catalog with conditional GET and HEAD."""
import argparse
import hashlib
import json
import re
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


def catalog(limit):
    return json.dumps({"model": "fictional-lark", "max_output": limit},
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def etag(body):
    return '"' + hashlib.sha256(body).hexdigest() + '"'


# A comma inside quotes is part of the opaque tag, not a separator.
TAG = re.compile(r'(?:W/)?("[!\x23-\x7e\x80-\xff]*")')


def matches(value, current):
    value = value.strip(" \t")
    if value == "*":
        return True
    pos = 0
    hit = False
    while pos < len(value):
        if value[pos] in " \t,":
            pos += 1
            continue
        match = TAG.match(value, pos)
        if not match:
            return False
        hit |= match[1] == current
        pos = match.end()
        while pos < len(value) and value[pos] in " \t":
            pos += 1
        if pos < len(value) and value[pos] != ",":
            return False
    return hit


class CatalogHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/catalog":
            self.send_error(404)
            return
        body = self.server.body
        tag = etag(body)
        condition = ",".join(self.headers.get_all("If-None-Match", []))
        unchanged = matches(condition, tag)
        self.send_response(304 if unchanged else 200)
        self.send_header("ETag", tag)
        self.send_header("Cache-Control", "private, no-cache")
        if not unchanged:
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not unchanged and self.command == "GET":
            self.wfile.write(body)

    do_HEAD = do_GET

    def log_message(self, *args):
        pass


@contextmanager
def running():
    with HTTPServer(("127.0.0.1", 0), CatalogHandler) as server:
        server.body = catalog(512)
        worker = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join()


def request(server, condition=None, method="GET", path="/catalog"):
    client = HTTPConnection(*server.server_address, timeout=3)
    try:
        headers = {} if condition is None else {"If-None-Match": condition}
        client.request(method, path, headers=headers)
        response = client.getresponse()
        return response.status, response.headers, response.read()
    finally:
        client.close()


def demo():
    with running() as server:
        tag = cached = None
        for label, limit in [("cold", 512), ("repeat", 512), ("updated", 1024)]:
            server.body = catalog(limit)
            status, headers, body = request(server, tag)
            if status == 200:
                cached = body
            elif status != 304 or cached is None or headers["ETag"] != tag:
                raise RuntimeError("unexpected cache response")
            tag = headers["ETag"]
            print(label, status, f"body={len(body)}", f"max_output={json.loads(cached)['max_output']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", type=int, metavar="PORT", help="serve a fixed catalog")
    args = parser.parse_args()
    if args.serve is None:
        demo()
    else:
        with HTTPServer(("127.0.0.1", args.serve), CatalogHandler) as server:
            server.body = catalog(512)
            print(f"http://127.0.0.1:{server.server_port}/catalog", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
