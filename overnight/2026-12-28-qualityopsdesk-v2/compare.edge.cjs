'use strict'
const {spawn}=require('node:child_process')
const {once}=require('node:events')
const path=require('node:path'), os=require('node:os'), fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright')
const url='http://127.0.0.1:18811/'
async function run(){
 const server=spawn('python',['-B','app.py'],{cwd:__dirname,windowsHide:true})
 let browser
 try{
   const ready=await Promise.race([once(server.stdout,'data'),once(server,'exit')])
   assert(String(ready[0]).includes('18811'))
   browser=await chromium.launch({channel:'msedge',headless:true})
   console.log('Edge',browser.version())
   for(const width of [1280,360]){
     const ctx=await browser.newContext({viewport:{width,height:850},acceptDownloads:true})
     const page=await ctx.newPage()
     const errors=[]
     page.setDefaultTimeout(6000)
     page.on('pageerror',e=>errors.push(e.message))
     await ctx.route('**/*',route=>route.request().url().startsWith(url)?route.continue():route.abort())
     await page.goto(url)
     const el=s=>page.locator('#'+s)
     const click=s=>el(s).click()
     const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
     async function go(id,n,code){
       await click(id)
       await page.waitForFunction(([n,c])=>{
         const t=document.getElementById('verdict').textContent
         return t.startsWith('#'+n+'　')&&t.endsWith('exit '+c)
       },[n,code])
       await fit()
     }
     await go('run',1,1)
     assert(await el('pairBody').isHidden())
     await go('fix',2,0)
     assert.match(await el('comparison').innerText(),/恢复 4/)
     assert.equal(await page.locator('#comparison details').count(),3)
     await click('swap')
     assert.match(await el('comparison').innerText(),/回归 4/)
     await el('suite').selectOption('smoke')
     await go('run',3,1)
     assert.match(await el('comparison').innerText(),/仅 A 4/)
     await el('gate').selectOption('80')
     await go('run',4,0)
     assert.match(await el('comparison').innerText(),/标准变更 1/)
     await el('rightRun').selectOption('3')
     assert(await el('pairBody').isHidden())
     await el('leftRun').selectOption('1')
     await el('rightRun').selectOption('2')
     await fit()
     const text=await el('pairText').inputValue()
     assert.match(text,/恢复 4/)
     assert.match(text,/实际 100 → 通过 · 期望 90 .*实际 90/)
     assert.equal(text.match(/python -B pipeline.py/g).length,2)
     await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:undefined}))
     await click('copyPair')
     assert(await el('pairText').evaluate(x=>x.selectionStart===0&&x.selectionEnd===x.value.length))
     await fit()
     const [file]=await Promise.all([page.waitForEvent('download'),click('savePair')])
     assert.equal(file.suggestedFilename(),'quality-1-to-2.txt')
     assert.equal(fs.readFileSync(await file.path(),'utf8'),text)
     await file.delete()
     assert.deepEqual(errors,[])
     await ctx.close()
     console.log('PASS',width,'exits 1/0/1/0, swap, non-adjacent history, selection fallback, downloaded bytes',Buffer.byteLength(text))
   }
 }finally{
   if(server.exitCode===null){
     const closed=once(server,'exit')
     server.kill()
     await closed
   }
   if(browser)await browser.close()
 }
}
run().catch(e=>{console.error(e);process.exitCode=1})
