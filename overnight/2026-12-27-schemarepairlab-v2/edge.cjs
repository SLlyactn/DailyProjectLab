'use strict'
const {spawn}=require('node:child_process')
const {once}=require('node:events')
const path=require('node:path'),os=require('node:os'),fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright')
const url='http://127.0.0.1:18816/'
async function run(){
 const server=spawn('python',['-B','app.py'],{cwd:__dirname,windowsHide:true})
 let browser
 try{
   const ready=await Promise.race([once(server.stdout,'data'),once(server,'exit')])
   assert(String(ready[0]).includes('18816'))
   browser=await chromium.launch({channel:'msedge',headless:true})
   console.log('Edge',browser.version())
   for(const width of [1280,360]){
     const ctx=await browser.newContext({viewport:{width,height:850},acceptDownloads:true})
     const page=await ctx.newPage(),errors=[]
     page.setDefaultTimeout(7000)
     page.on('pageerror',e=>errors.push(e.message))
     await ctx.route(/^https?:/,route=>{
       if(route.request().url().startsWith(url))return route.continue()
       errors.push('external request');return route.abort()
     })
     await page.goto(url)
     const el=s=>page.locator('#'+s),click=id=>el(id).click()
     const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
     async function execute(mode,n){
       await el('mode').selectOption(mode)
       await el('budget').selectOption(String(n))
       await click('run')
       await page.waitForFunction(()=>!document.getElementById('run').disabled)
       assert.equal(await el('error').textContent(),'')
       await fit()
     }
     async function save(){
       const [file]=await Promise.all([page.waitForEvent('download'),click('save')])
       const raw=fs.readFileSync(await file.path(),'utf8')
       await file.delete()
       return JSON.parse(raw)
     }
     await el('save').waitFor()
     const first=await save()
     assert.equal(first.attempts,3)
     assert.equal(first.value.priority,3)
     assert.match(await el('changes').innerText(),/string "3" → integer 3/)
     const steps=page.locator('#steps button')
     await steps.first().click()
     assert.match(await el('issues').innerText(),/第 1 行第 2 列/)
     await steps.nth(1).click()
     assert.match(await el('issues').innerText(),/priority/)
     await fit()
     await execute('repair',1)
     const failed=await save()
     assert.equal(failed.value,null)
     assert.equal(failed.decision,'人工复核')
     await el('mode').selectOption('clean')
     await click('replay')
     await page.waitForFunction(()=>!document.getElementById('run').disabled)
     assert.match(await el('reason').innerText(),/复验一致/)
     assert.deepEqual(await save(),failed)
     await execute('multi',2)
     await steps.first().click()
     assert.equal(await page.locator('#issues .issue').count(),3)
     await fit()
     await execute('repeat_key',2)
     assert.match(await el('issues').innerText(),/重复键/)
     await execute('stuck',5)
     assert.equal(await steps.count(),6)
     await execute('clean',0)
     assert.equal(await steps.count(),1)
     assert.deepEqual(errors,[])
     await ctx.close()
     console.log('PASS',width,'download success / review / replay identical')
   }
 }finally{
   if(server.exitCode===null&&server.pid){
     const stopped=once(server,'exit')
     server.kill()
     await stopped
   }
   if(browser)await browser.close()
 }
}
run().catch(e=>{console.error(e);process.exitCode=1})
