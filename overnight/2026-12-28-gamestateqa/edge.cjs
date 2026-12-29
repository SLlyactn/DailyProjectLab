const {spawn}=require('node:child_process')
const {once}=require('node:events')
const fs=require('node:fs')
const a=require('node:assert/strict'),game=require('./game')
const {chromium}=require('playwright')
const url='http://127.0.0.1:18821/'
async function test(){
 const server=spawn('python',['-B','app.py'],{cwd:__dirname,windowsHide:true})
 let browser
 try{
   const ready=await Promise.race([once(server.stdout,'data'),once(server,'exit')])
   a(String(ready[0]).includes('18821'))
   browser=await chromium.launch({channel:'msedge',headless:true})
   console.log('Edge',browser.version())
   for(const width of [1280,360]){
     const ctx=await browser.newContext({viewport:{width,height:900},acceptDownloads:true})
     const page=await ctx.newPage(),errors=[]
     page.setDefaultTimeout(6000)
     page.on('pageerror',e=>errors.push(e.message))
     await ctx.route(/^https?:/,r=>{
       if(r.request().url().startsWith(url))return r.continue()
       errors.push('external request');return r.abort()
     })
     await page.goto(url)
     const el=s=>page.locator('#'+s),click=id=>el(id).click()
     const fit=async()=>a(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
     async function download(id){
       const [file]=await Promise.all([page.waitForEvent('download'),click(id)])
       const bytes=fs.readFileSync(await file.path())
       await file.delete()
       return bytes
     }
     await fit()
     a.equal(await page.locator('#fixed .cell').count(),35)
     await click('reset')
     await page.keyboard.press('ArrowRight')
     for(let i=0;i<5;i++)await click('R')
     a.equal(await el('faultState').innerText(),'通关')
     a.equal(await el('fixedState').innerText(),'失败')
     await click('first')
     a.match(await el('tick').innerText(),/T 4 /)
     a.match(await el('checks').innerText(),/预期 lost.*缺陷版 playing.*修复版 lost/)
     const bytes=await download('log')
     const report=JSON.parse(await download('report'))
     a.deepEqual(report,game.replay(JSON.parse(bytes)))
     a.equal(report.firstTick,4)
     await click('prev');await click('W')
     a.equal(JSON.parse(await download('log')).actions,'RRRW')
     await click('reset')
     await el('file').setInputFiles({name:'round.json',mimeType:'application/json',buffer:bytes})
     await page.waitForFunction(()=>document.getElementById('message').textContent.includes('重新计算'))
     a.deepEqual(JSON.parse(await download('report')),report)
     await click('play')
     await page.waitForFunction(()=>document.getElementById('tick').textContent.includes('T 6 / 6'))
     await click('suite')
     a.match(await el('score').innerText(),/5\/6.*6\/6/)
     await fit()
     await page.locator('#matrix button').nth(1).click()
     a.equal(await el('fixedState').innerText(),'通关')
     a.equal(await el('faultState').innerText(),'通关')
     await el('seed').selectOption('73')
     await click('L')
     a.match(await el('fixedInfo').innerText(),/边界碰撞/)
     await el('file').setInputFiles({name:'bad.json',mimeType:'application/json',buffer:Buffer.from('{}')})
     await page.waitForFunction(()=>document.getElementById('message').textContent.includes('未载入'))
     a.equal(JSON.parse(await download('log')).actions,'L')
     await fit()
     a.deepEqual(errors,[])
     await ctx.close()
     console.log('PASS',width,'T4, report equality, downloaded replay, 5/6 vs 6/6')
   }
 }finally{
   if(server.exitCode===null&&server.pid){
     const closed=once(server,'exit')
     server.kill()
     await closed
   }
   if(browser)await browser.close()
 }
}
test().catch(e=>{console.error(e);process.exitCode=1})
