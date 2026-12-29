"""Loopback-only, sequential demo server. No directory browsing or arbitrary file reads."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import os
import sqlite3
import webbrowser

import engine as e

ROOT = Path(__file__).resolve().parent
ADDRESS = ("127.0.0.1", 18781)
HOST = "%s:%d" % ADDRESS
URL = "http://" + HOST
FILES = {"/": ("index.html", "text/html"), "/ui.js": ("ui.js", "text/javascript"),
         "/style.css": ("style.css", "text/css")}


class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, status=200, mime="application/json"):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.reply({}, 403)
        if self.path == "/state":
            return self.reply(dict(e.state(self.server.db), ephemeral=self.server.ephemeral))
        if self.path in FILES:
            name, mime = FILES[self.path]
            return self.reply((ROOT/name).read_bytes(), mime=mime)
        self.reply({}, 404)

    def do_POST(self):
        if (self.headers.get("Host") != HOST or self.headers.get("Origin") != URL
                or self.headers.get_content_type() != "application/json"):
            return self.reply({}, 403)
        db = self.server.db
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if not 0 < size <= 1500000:
                return self.reply({"error": "输入体积超限"}, 413)
            p = json.loads(self.rfile.read(size))
            if not isinstance(p, dict):
                raise ValueError("需要 JSON 对象")
            if self.path == "/refresh":
                r = e.refresh(db, p.get("docs"), p.get("rev"), p.get("fault") is True)
                return self.reply(dict(e.state(db), report=r))
            if self.path == "/search":
                return self.reply(dict(rev=e.revision(db), **e.retrieve(db, p.get("query"), p.get("mode","loose"))))
            if self.path == "/diff":
                return self.reply(e.compare(e.snapshot(db, p.get("start")), e.snapshot(db, p.get("end"))))
            self.reply({}, 404)
        except (ValueError, RecursionError) as ex:
            self.reply(dict(error=str(ex)), 400)
        except sqlite3.Error:
            self.reply(dict(error="SQLite 操作失败，请检查数据库或稍后重试"), 503)


if __name__ == "__main__":
    test = os.environ.get("INDEXPULSE_EPHEMERAL") == "1"
    with HTTPServer(ADDRESS, Handler) as server:
        server.ephemeral = test
        db = server.db = e.connect(":memory:" if test else ROOT/"corpus.sqlite")
        try:
            if not e.revision(db):
                e.refresh(db, e.documents(e.SEED), 0)
            print("IndexPulse", URL, " · Ctrl+C to stop", flush=True)
            if not test:
                webbrowser.open(URL)
            if test:
                from threading import Timer
                timer = Timer(55, server.shutdown)
                timer.daemon = True
                timer.start()
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            db.close()
