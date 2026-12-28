const {test}=require('node:test')
const assert=require('node:assert/strict')
const {compare}=require('./compare.js')
function run(id,profile,suite,gate){
 const result=require('node:child_process').spawnSync('python',['-B','pipeline.py','--profile',profile,'--suite',suite,'--gate',String(gate)],{cwd:__dirname,encoding:'utf8',windowsHide:true})
 assert([0,1].includes(result.status))
 const data=JSON.parse(result.stdout)
 assert.equal(data.ok,result.status===0)
 return {...data,exit_code:result.status,id}
}
const red=run(1,'defect','full',100),green=run(2,'fixed','full',100)
const short=run(3,'fixed','smoke',100),low=run(4,'fixed','smoke',80)
const missingLine=short.coverage.lines.find(x=>x.code.includes('raise ValueError')).number
const lines=r=>r.stages.flatMap(s=>s.lines)
test('four recoveries aligned by stage',()=>{
 const r=compare(red,green)
 assert.deepEqual(r.stages.map(s=>s.lines.filter(x=>x.kind==='恢复').length),[1,3,0])
 assert.match(r.text,/实际 100 → 通过 · 期望 90 \/ 实际 90/)
})
test('swap gives regressions',()=>assert.equal(lines(compare(green,red)).filter(x=>x.kind==='回归').length,4))
test('smaller suite has omitted checks',()=>{
 const r=compare(green,short)
 assert.equal(lines(r).filter(x=>x.kind==='仅 A 执行').length,4)
 assert.match(r.coverage,new RegExp('新漏测行 '+missingLine))
 assert.match(r.warning,/套件不同/)
})
test('reintroduced lines',()=>assert.match(compare(short,green).coverage,new RegExp('新覆盖行 '+missingLine)))
test('gate change is not repair',()=>{
 const r=compare(short,low)
 assert.match(r.summary,/恢复 0.*标准变更 1/)
 assert.match(r.coverage,/变化 0.0 个百分点/)
 assert.match(r.text,/exit 1 · 阻止通过 · 行覆盖门槛/)
 assert.match(r.text,/exit 0 · 通过/)
})
test('same id rejected',()=>assert.throws(()=>compare(red,red)))
test('report includes two reproducible commands',()=>{
 const r=compare(red,low)
 assert.match(r.text,/--profile defect --suite full --gate 100/)
 assert.match(r.text,/--profile fixed --suite smoke --gate 80/)
})
test('order-independent assertion alignment',()=>{
 const other=structuredClone(green)
 other.id=9
 other.stages.reverse()
 other.stages.forEach(s=>s.checks.reverse())
 assert(lines(compare(green,other)).every(c=>c.kind==='保持通过'))
})
test('unresolved failures remain visible',()=>{
 const r=compare(red,{...red,id:11})
 assert.match(r.summary,/仍失败 4/)
 assert.match(r.text,/仍失败 · 同单重试/)
})
test('refuse ambiguous duplicate assertion',()=>{
 const b=structuredClone(red)
 b.stages[0].checks.push(b.stages[0].checks[0])
 assert.throws(()=>compare(green,b))
})
