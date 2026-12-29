const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs/promises");
(async()=>{
  const browser=await chromium.launch({channel:"msedge"});
  try{
    const p=await browser.newPage();
    p.setDefaultTimeout(4000);
    const url="http://127.0.0.1:18781/";
    assert.equal((await (await p.request.get(url+"state")).json()).ephemeral,true);
    await p.goto(url);
    const q=p.locator("#q"),cards=p.locator("#results article");
    const wait=s=>p.getByText(s,{exact:false}).first().waitFor();
    await wait("复用 0 块");
    await p.setViewportSize({width:320,height:820});
    await q.fill("夜航通行证");await q.press("Enter");
    await wait("符合 3 块");assert.equal(await cards.count(),3);
    await p.selectOption("#mode","evidence");await wait("排除部分匹配 2 块");
    assert.equal(await cards.count(),1);
    const widths=[320,375,768,1024,1280];
    for(const width of widths){
      await p.setViewportSize({width,height:820});
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
    }
    await p.setViewportSize({width:320,height:820});
    await p.getByText("已核验 L2",{exact:false}).click();
    assert.match(await p.locator("dialog .ins").innerText(),/夜航通行证/);
    await p.click("dialog button");
    const download=p.waitForEvent("download");await p.click("#export");
    const data=JSON.parse(await fs.readFile(await (await download).path(),"utf8")).retrieval;
    assert.equal(data.hits[0].evidenceLine,2);
    await q.fill("夜航通行证退款");await q.press("Enter");await wait("没有命中");
    await p.click("#sample");await p.click("#fail");await wait("事务已回滚");
    await p.click("#apply");await wait("复用 4 块");
    await q.fill("14 天");await q.press("Enter");await wait("已核验 L2");
    console.log(browser.version(),widths,data.mode,data.eligible,data.partial,"PASS");
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
