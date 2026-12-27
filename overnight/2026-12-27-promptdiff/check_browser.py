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
const all = [...document.querySelectorAll('article')];
if (all.length!==4 || all.some(a=>!a.offsetHeight)) throw Error('initial');
document.querySelector('input').click();
if (all.filter(a=>a.offsetHeight).length!==1 || !all[0].offsetHeight) throw Error('filter');
all[0].querySelector('summary').click();
if (!all[0].querySelector('details').open) throw Error('details');
location.href='/passed';
</script>"""
passed = threading.Event()


class BrowserCheck(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            html = report.read_text(encoding='utf-8')
            data = html.replace('</html>', script+'</html>').encode()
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
    report = Path(profile) / 'sample.html'
    subprocess.run(['node', 'compare.js', '--html', str(report)], cwd=root, check=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        resp = subprocess.run([str(edge), '--headless', '--no-first-run', '--disable-sync',
            '--disable-background-networking', '--user-data-dir='+profile, '--dump-dom',
            f'http://127.0.0.1:{server.server_port}/'], capture_output=True, timeout=35)
        if not passed.wait(4):
            raise RuntimeError(f'Edge DOM check failed, exit code {resp.returncode}')
        print('PASS Edge: sample report / regression filter / prompt expansion')
    finally:
        server.shutdown()
        time.sleep(2)  # Let Edge release files in the temporary profile.
