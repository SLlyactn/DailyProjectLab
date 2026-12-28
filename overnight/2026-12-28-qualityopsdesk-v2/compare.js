'use strict'
const Evidence = (() => {
  const json = JSON.stringify
  const tag = r => '#'+r.id+' · '+r.profile+' / '+r.suite+' / '+r.gate+'%'
  const reason = r => {
    const blocked = r.stages.filter(s=>!s.ok).map(s=>s.name+'（'+s.checks.filter(c=>!c.ok).length+' 项失败）')
    return 'exit '+r.exit_code+' · '+(blocked.length?'阻止通过 · '+blocked.join('、'):'通过 · 全阶段达标')
  }
  function index(items,field){
    const result = new Map(items.map(o=>[o[field],o]))
    if(result.size!==items.length)throw Error('检查标识重复，无法安全对齐')
    return result
  }
  function kind(a,b){
    if(!a)return '仅 B 执行'
    if(!b)return '仅 A 执行'
    if(json(a.expected)!==json(b.expected))return '标准变更'
    if(!a.ok&&b.ok)return '恢复'
    if(a.ok&&!b.ok)return '回归'
    if(!b.ok)return '仍失败'
    return json(a.actual)===json(b.actual)?'保持通过':'通过值变化'
  }
  function describe(c){
    return c?(c.ok?'通过':'失败')+' · 期望 '+json(c.expected)+' / 实际 '+json(c.actual):'未执行'
  }
  function stageDiff(left,right){
    const a=index(left.checks,'label'), b=index(right.checks,'label')
    const lines=Array.from(new Set([...a.keys(),...b.keys()]),label=>{
      const x=a.get(label),y=b.get(label)
      return {label,kind:kind(x,y),detail:describe(x)+' → '+describe(y)}
    })
    const score=s=>s.checks.filter(c=>c.ok).length+'/'+s.checks.length
    return {name:left.name,score:score(left)+' → '+score(right),lines}
  }
  function compare(a,b){
    if(!a||!b||a.id===b.id)throw Error('请选择两次不同的运行')
    const left=index(a.stages,'name'),right=index(b.stages,'name')
    if(left.size!==right.size||[...left.keys()].some(k=>!right.has(k)))throw Error('阶段不一致，无法比较')
    const stages=[...left].map(([k,s])=>stageDiff(s,right.get(k)))
    const x=a.coverage,y=b.coverage
    const before=new Set(x.missed),after=new Set(y.missed)
    const delta=(y.hit/y.total-x.hit/x.total)*100
    const label=c=>c.hit+'/'+c.total+' ('+(100*c.hit/c.total).toFixed(1)+'%) ≥ '+c.gate+'% '+(c.ok?'成立':'不成立')
    const ids=xs=>xs.length?xs.join('、'):'无'
    const impact=stages.flatMap(s=>s.lines)
    const count=k=>impact.filter(c=>c.kind===k).length
    const summary='恢复 '+count('恢复')+'　回归 '+count('回归')+'　仍失败 '+count('仍失败')+'　仅 A '+count('仅 A 执行')+'　仅 B '+count('仅 B 执行')+'　标准变更 '+count('标准变更')
    const warning=[
      a.suite!==b.suite?'套件不同，单侧检查不计作恢复或回归。':'',
      a.gate!==b.gate?'覆盖下限改变，门禁翻转不等于代码或覆盖改善。':''
    ].filter(Boolean).join(' ')
    const coverage=label(x)+' → '+label(y)+'\n变化 '+(delta>0?'+':'')+delta.toFixed(1)+' 个百分点 · 新覆盖行 '+ids([...before].filter(n=>!after.has(n)))+' · 新漏测行 '+ids([...after].filter(n=>!before.has(n)))+' · 仍漏测 '+ids([...before].filter(n=>after.has(n)))
    const runLine=r=>tag(r)+' · '+r.started+' · '+reason(r)
    const command=r=>'python -B pipeline.py --profile '+r.profile+' --suite '+r.suite+' --gate '+r.gate
    const text=['QualityOpsDesk v2 | A → B','A '+runLine(a),'B '+runLine(b),summary,warning,
      ...stages.flatMap(s=>[s.name+' · 通过数 '+s.score,...s.lines.filter(c=>c.kind!=='保持通过').map(c=>'  '+c.kind+' · '+c.label+' · '+c.detail)]),
      '定价单测覆盖',coverage,'在本版本目录按顺序复验',command(a),command(b)
    ].filter(Boolean).join('\n')
    return {summary,warning,stages,coverage,text,runLine}
  }
  return {compare,tag,reason}
})()
if(typeof module!=='undefined')module.exports=Evidence
