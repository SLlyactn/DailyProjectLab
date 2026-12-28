"""Local UI with two fixed operations. No shell, plugins or arbitrary targets."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Lock

from orders import price
from pipeline import GATES, PROFILES, SUITES

ROOT = Path(__file__).resolve().parent
HOST, PORT = '127.0.0.1', 18811
URL = f'http://{HOST}:{PORT}'
busy = Lock()
PAGES = {'/compare.js': ('compare.js', 'text/javascript'), '/': ('index.html', 'text/html'), '/ui.js': ('ui.js', 'text/javascript'),
         '/style.css': ('style.css', 'text/css')}


def launch(config):
    if (type(config) is not dict or set(config) != {'profile','suite','gate'}
            or config['profile'] not in PROFILES or config['suite'] not in SUITES
            or type(config['gate']) is not int or config['gate'] not in GATES):
        raise ValueError('无效流水线预设')
    if not busy.acquire(blocking=False):
        raise ValueError('另一轮正在运行，请稍后再试')
    try:
        process = subprocess.run(
            [sys.executable, '-E', '-s', '-B', str(ROOT/'pipeline.py'),
             '--profile', config['profile'], '--suite', config['suite'],
             '--gate', str(config['gate'])],
            cwd=ROOT, shell=False, capture_output=True, timeout=10,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        )
        if process.returncode not in (0, 1) or not process.stdout:
            raise RuntimeError('runner error')
        report = json.loads(process.stdout)
        if report['ok'] != (process.returncode == 0):
            raise RuntimeError('inconsistent exit code')
        report['exit_code'] = process.returncode
        return report
    finally:
        busy.release()


def preview(config):
    if (type(config) is not dict or set(config) != {'qty','member','profile'}
            or config['profile'] not in PROFILES or type(config['member']) is not bool):
        raise ValueError('无效订单')
    return {'amount':price(config['qty'], config['member'], config['profile']=='defect')}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, kind='application/json', status=200):
        self.send_response(status)
        self.send_header('Content-Type', kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',
                         "default-src 'self'; object-src 'none'; frame-ancestors 'self'")
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path not in PAGES:
            return self.send_error(404)
        name, kind = PAGES[self.path]
        self.reply((ROOT/name).read_bytes(), kind)

    def do_POST(self):
        if (self.path not in ('/run','/preview') or self.headers.get('Host') != f'{HOST}:{PORT}'
                or self.headers.get('Origin') != URL
                or self.headers.get('Content-Type') != 'application/json'):
            # Drain small rejected request bodies before closing on Windows.
            length = self.headers.get('Content-Length', '')
            if length.isascii() and length.isdigit() and len(length) <= 3 and 0 < int(length) <= 256:
                self.connection.settimeout(1)
                try:
                    self.rfile.read(int(length))
                except OSError:
                    return
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 256:
                raise ValueError('请求长度无效')
            config = json.loads(self.rfile.read(size))
            result = launch(config) if self.path == '/run' else preview(config)
            self.reply(json.dumps(result).encode())
        except (ValueError, RecursionError) as e:
            self.reply(json.dumps({'error':str(e)}).encode(), status=400)
        except (RuntimeError, subprocess.TimeoutExpired, OSError):
            self.reply(b'{"error":"Runner unavailable"}', status=500)


if __name__ == '__main__':
    with ThreadingHTTPServer((HOST,PORT), Handler) as server:
        print(URL+' / Ctrl+C to stop', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
