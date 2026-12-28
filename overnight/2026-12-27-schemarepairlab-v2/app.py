from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import lab

HOST,PORT='127.0.0.1',18816
ROOT=Path(__file__).resolve().parent
PAGES={'/':('index.html','text/html'), '/style.css':('style.css','text/css'),
       '/ui.js':('ui.js','text/javascript')}
RUNS={f'/runs/{mode}/{n}':(mode,n) for mode in lab.MODES for n in range(6)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        if self.headers.get('Host')!=f'{HOST}:{PORT}':
            return self.send_error(403)
        if self.path in RUNS:
            data=json.dumps(lab.run(*RUNS[self.path])).encode()
            kind='application/json'
        elif self.path in PAGES:
            name,kind=PAGES[self.path]
            data=(ROOT/name).read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)


if __name__=='__main__':
    with ThreadingHTTPServer((HOST,PORT),Handler) as server:
        print(f'http://{HOST}:{PORT}/  Ctrl+C to stop',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
