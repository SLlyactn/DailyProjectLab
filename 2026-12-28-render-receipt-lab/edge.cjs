const { chromium } = require('playwright')
const { spawn } = require('node:child_process')
const { once } = require('node:events')
const assert = require('node:assert/strict')

async function run() {
  const program = [
    'import tempfile',
    'from app import serve',
    'with tempfile.TemporaryDirectory() as folder, serve(folder, 0) as server:',
    '    print(server.server_port, flush=True)',
    '    import threading',
    '    threading.Thread(target=server.serve_forever, daemon=True).start()',
    '    input()',
    '    server.shutdown()'
  ]
  const child = spawn('python', ['-B', '-c', program.join('\n')], {
    cwd: __dirname, windowsHide: true, stdio: ['pipe', 'pipe', 'inherit']
  })
  let browser
  try {
    const [port] = await once(child.stdout, 'data')
    browser = await chromium.launch({channel:'msedge', headless:true})
    for (const width of [1280, 360]) {
      const page = await browser.newPage({viewport:{width,height:850}})
      page.setDefaultTimeout(5000)
      await page.goto('http://127.0.0.1:' + String(port).trim() + '/')
      async function check(state, units) {
        await page.waitForSelector('#poll:enabled')
        assert.equal(await page.textContent('#status'), state)
        assert.equal(await page.textContent('#units'), units + ' 模拟点')
      }
      await check('未提交', 0)
      await page.click('#timeout')
      await check('待对账', 1)
      await page.click('#submit')
      await check('待对账', 1)
      await page.click('#poll')
      await check('待对账', 1)
      await page.reload()
      await check('待对账', 1)
      await page.click('#recover')
      await check('已受理', 1)
      await page.click('#failed')
      await check('已失败', 1)
      await page.click('#retry')
      await check('已受理', 2)
      await page.click('#done')
      await check('已完成', 2)
      assert.equal(await page.locator('#receipts li').count(), 2)
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
      await page.selectOption('#clip','lake')
      await check('未提交', 0)
      await page.click('#submit')
      await check('已受理', 1)
      await page.click('#fresh')
      await check('未提交', 0)
      console.log('PASS', width, 'timeout, duplicate, poll, reload, recovery, retry, success, fresh')
      await page.close()
    }
  } finally {
    child.stdin.end('\n')
    if (browser) await browser.close()
  }
}
run().catch(e => { console.error(e); process.exitCode = 1 })
