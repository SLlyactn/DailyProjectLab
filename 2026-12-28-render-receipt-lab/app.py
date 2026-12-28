import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from ledger import Lab

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, code=200):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    @property
    def host(self):
        return f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if self.headers.get("Host") != self.host:
            return self.send_error(403)
        if self.path == "/":
            return self.reply((ROOT / "index.html").read_bytes())
        url = urlsplit(self.path)
        if url.path != "/poll":
            return self.send_error(404)
        try:
            self.reply(self.server.lab.poll(parse_qs(url.query)["intent"][0]))
        except (KeyError, ValueError):
            self.reply({"message": "请选择有效意图"}, 400)

    def do_POST(self):
        if (self.path != "/act" or self.headers.get("Host") != self.host
                or self.headers.get("Origin") != "http://" + self.host
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        lab = self.server.lab
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 512:
                raise ValueError()
            p = json.loads(self.rfile.read(size))
            action, intent, attempt = p["action"], p["intent"], p["attempt"]
            lab.validate(intent, attempt)
            if action in ("submit", "timeout"):
                message = lab.submit(intent, p["clip"], timeout=action == "timeout")
            elif action == "retry":
                message = lab.submit(intent, p["clip"], attempt=attempt + 1)
            elif action == "recover":
                message = lab.recover(intent, attempt)
            else:
                message = lab.finish(intent, attempt, action)
            self.reply({"message": message})
        except (KeyError, ValueError, TypeError):
            self.reply({"message": "请求无效或状态已变化，请刷新后重试"}, 400)


def serve(folder=ROOT, port=18828):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.lab = Lab(folder)
    return server


if __name__ == "__main__":
    with serve() as server:
        print("http://127.0.0.1:18828/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
