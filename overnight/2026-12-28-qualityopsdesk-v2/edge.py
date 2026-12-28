from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import os

ROOT = Path(__file__).resolve().parent
EDGE = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft/Edge/Application/msedge.exe'
CHECK = """<!doctype html><meta charset=utf-8><script>
async function run(f){
 const d=f.contentDocument, get=id=>d.getElementById(id), click=id=>get(id).click()
 const ok=(b,msg)=>{if(!b)throw Error(msg)}
 const fit=()=>ok(d.documentElement.scrollWidth<=f.clientWidth,'overflow')
 try{
 fit()
 async function execute(id){
   click(id)
   while(get(id).disabled)await new Promise(r=>setTimeout(r,15))
   ok(!get('notice').textContent,'request')
   fit()
 }
 const evidence=()=>JSON.parse(decodeURIComponent(get('save').href.split(',')[1]))
 await execute('preview')
 ok(get('amount').textContent.includes('100'),'bug preview')
 await execute('run')
 const red=evidence()
 ok(red.exit_code===1&&red.coverage.hit===9&&red.stages.length===3,'red exit')
 ok(get('checks').querySelectorAll('.bad').length===4&&get('diagnosis').textContent.includes('90'),'proof')
 await execute('fix')
 const green=evidence()
 ok(green.exit_code===0&&green.stages.every(s=>s.ok),'green exit')
 ok(get('diff').textContent.includes('4'),'comparison')
 await execute('preview')
 ok(get('amount').textContent.includes('90'),'fix preview')
 get('history').lastElementChild.click()
 ok(evidence().exit_code===1&&get('profile').value==='fixed','history')
 get('suite').value='smoke'
 await execute('run')
 ok(evidence().exit_code===1&&get('source').querySelectorAll('.bad').length===1,'coverage')
 get('gate').value=80
 await execute('run')
 ok(evidence().exit_code===0,'lower gate')
 get('gate').value=100;get('suite').value='full'
 await execute('run')
 ok(evidence().exit_code===0&&get('history').children.length===5,'repeat')
 f.after('PASS-'+f.width)
 }catch(e){f.after('FAIL '+e.message)}finally{await fetch('/done')}
}
</script>"""

def test_edge(src, server):
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for width in (1200, 360):
            html = CHECK + '<img src="/hold">' + f'<iframe width="{width}" height="900" onload="run(this)" src="{src}"></iframe>'
            server.done.clear()
            server.check = html.encode()
            url = src + 'check'
            args = [str(EDGE), '--headless=new', '--no-first-run', '--disable-background-networking',
                    '--disable-extensions', '--user-data-dir='+tmp+'/profile','--dump-dom',url]
            dom = subprocess.check_output(args, timeout=30, stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW).decode('utf8')
            print(width,dom.split('</iframe>')[-1].encode('ascii','replace'))
            assert 'PASS-'+str(width) in dom


if __name__ == '__main__':
    from threading import Thread, Event
    from app import ThreadingHTTPServer, Handler, HOST, PORT

    class CheckHandler(Handler):
        def do_GET(self):
            if self.path == '/check':
                self.send_response(200)
                self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Content-Length',str(len(self.server.check)))
                self.end_headers()
                self.wfile.write(self.server.check)
                return
            if self.path == '/hold':
                self.server.done.wait(12)
                return self.reply(b'')
            if self.path == '/done':
                self.server.done.set()
                return self.reply(b'{}')
            super().do_GET()

    with ThreadingHTTPServer((HOST,PORT), CheckHandler) as server:
        server.done = Event()
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            test_edge(f'http://{HOST}:{PORT}/', server)
        finally:
            server.shutdown()
            thread.join()
