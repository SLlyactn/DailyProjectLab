"""Loopback static server for the bundled game only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parent
HOST,PORT='127.0.0.1',18821
PAGES={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),
       '/game.js':('game.js','text/javascript'),'/ui.js':('ui.js','text/javascript')}


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if self.headers.get('Host')!=f'{HOST}:{PORT}' or self.path not in PAGES:
            return self.send_error(404)
        name,kind=PAGES[self.path]
        data=(ROOT/name).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; connect-src 'none'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)


if __name__=='__main__':
    with ThreadingHTTPServer((HOST,PORT),Handler) as server:
        print(f'http://{HOST}:{PORT}/  Ctrl+C to stop',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
