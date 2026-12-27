"""Exercise the delivered page with a clean, temporary Edge profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

edge = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft/Edge/Application/msedge.exe'
root = Path(__file__).resolve().parent
script = """<script>
const click = id => document.getElementById(id).click();
function check(ok) { if (!ok) throw Error('failed'); }
const three = () => ['next','next','next'].forEach(click);
three();
check(!el('decision').hidden && el('next').disabled && run.records.length===0);
click('reject');
check(el('status').textContent==='已终止' && el('next').disabled);
click('reset');
three();
click('approve');
click('next');
check(el('status').textContent==='已完成' && el('log').children.length===5 && run.records.length===1);
let saved;
HTMLAnchorElement.prototype.click = function () { saved = this.download; };
click('download');
check(saved==='trace-ticket.json');
el('scenario').value='blocked';
el('scenario').dispatchEvent(new Event('change'));
three();
check(el('status').textContent==='已终止' && el('log').children.length===2 && run.records.length===0);
location.href='/passed';
</script>"""
passed = threading.Event()


class BrowserCheck(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            html = (root/'index.html').read_text(encoding='utf-8')
            data = html.replace('</html>', script+'</html>').encode()
        elif self.path in ('/app.js', '/engine.js'):
            data = (root/self.path[1:]).read_bytes()
        elif self.path == '/passed':
            passed.set()
            data = b'OK'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        mime = 'application/javascript' if self.path.endswith('.js') else 'text/html'
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.end_headers()
        self.wfile.write(data)


with TemporaryDirectory(dir=root) as profile, ThreadingHTTPServer(('127.0.0.1', 0), BrowserCheck) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        resp = subprocess.run([str(edge), '--headless', '--no-first-run', '--disable-sync',
            '--disable-background-networking', '--user-data-dir='+profile, '--dump-dom',
            f'http://127.0.0.1:{server.server_port}/'], capture_output=True, timeout=35)
        if not passed.wait(4):
            raise RuntimeError(f'Edge DOM check failed, exit code {resp.returncode}')
        print('PASS Edge: wait / reject / reset / approve / download request / block')
    finally:
        server.shutdown()
        time.sleep(2)  # Let Edge release files in the temporary profile.
