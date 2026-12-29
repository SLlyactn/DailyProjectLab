'use strict'
const $=id=>document.getElementById(id)
const names={L:'←',R:'→',U:'↑',D:'↓',X:'右冲',W:'等待','-':'起点'}
const states={playing:'进行中',won:'通关',lost:'失败',timeout:'超时'}
let result,index=0,timer
function stop(){
 clearInterval(timer);timer=null;$('play').textContent='从头回放'
}
function board(id,s,t){
 const map=result.board,grid=$(id)
 grid.replaceChildren()
 const shield=s.pickup===null?0:Math.max(0,s.pickup+3-t)
 for(let y=0;y<5;y++)for(let x=0;x<7;x++){
   const cell=document.createElement('div')
   cell.className='cell'
   const here=([i,j])=>x===i&&y===j
   const kind=map.walls.some(here)?'wall':here(map.trap)?'trap':here(map.exit)?'goal':s.pickup===null&&here(map.shield)?'shield':'floor'
   cell.classList.add(kind)
   cell.textContent={wall:'▧',trap:'✳',goal:'◎',shield:'◇',floor:'·'}[kind]
   if(x===s.x&&y===s.y){
     const ship=document.createElement('span')
     ship.className='ship'
     cell.append(ship)
     if(shield)cell.classList.add('active')
     if(s.stage==='lost')cell.classList.add('lost')
   }
   grid.append(cell)
 }
 $(id+'State').textContent=states[s.stage]
 $(id+'Info').textContent='('+s.x+','+s.y+') '+s.event+'\n规则护盾 '+shield+' · 冷却 '+Math.max(0,s.ready-t-1)
}
function draw(n){
 index=n
 const frame=result.frames[n],end=result.frames.length-1
 $('tick').textContent='T '+n+' / '+end+'　'+names[frame.action]
 $('seek').value=n
 $('prev').disabled=n===0;$('next').disabled=n===end
 $('play').disabled=!end
 $('first').disabled=result.firstTick===null
 for(const id of ['fault','fixed'])board(id,frame[id],n)
 for(const b of $('timeline').children)b.setAttribute('aria-current',String(Number(b.dataset.t)===n))
 const lines=frame.checks.map(c=>c.name+' · '+c.field+'\n预期 '+c.expected+'　缺陷版 '+c.actual+' '+(c.faultPass?'✓':'×')+'　修复版 '+c.fixed+' '+(c.fixedPass?'✓':'×'))
 $('checks').textContent=(lines.join('\n')||'本拍无专项断言')+'\n'+(frame.differences.map(d=>d.field+'　'+d.fault+' / '+d.fixed).join('\n')||'两版状态一致')
 for(const b of $('controls').children)b.disabled=n>=14||[frame.fault,frame.fixed].every(s=>s.stage!=='playing')
}
function setLog(log){
 const report=Game.replay(log)
 stop();result=report
 $('seed').value=report.input.seed
 $('message').textContent=''
 $('seek').max=result.frames.length-1
 $('timeline').replaceChildren()
 for(const f of report.frames){
   const b=document.createElement('button')
   b.textContent=f.t+' '+names[f.action]
   b.dataset.t=f.t
   if(f.t===report.firstTick)b.className='split'
   b.onclick=()=>{stop();draw(f.t)}
   $('timeline').append(b)
 }
 const first=report.firstChecks.find(c=>!c.faultPass)
 $('summary').className=report.firstTick===null?'good':'bad'
 $('summary').textContent=(report.firstTick===null?'当前日志无偏差':'首次偏差 T'+report.firstTick)+
   (first?'\n'+first.name+' · '+first.field+'\n预期 '+first.expected+' / 缺陷版 '+first.actual+' / 修复版 '+first.fixed:'')+
   '\n共 '+report.assertions+' 条断言 · 缺陷版失败 '+report.faultFailures+' · 修复版失败 '+report.fixedFailures
 $('steps').textContent='种子 '+log.seed+' · 从起点按顺序输入\n'+([...log.actions].map(a=>names[a]).join(' ')||'尚无动作')+'\n'+report.rule
 for(const [id,data] of [['log',report.input],['report',report]]){
   const a=$(id)
   a.download='gap-'+id+'-'+log.seed+'.json'
   a.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(data,null,2))
 }
 draw(report.firstTick??report.frames.length-1)
}
function action(a){
 const t=index
 if($(a).disabled)return
 const {seed,actions}=result.input
 setLog({version:1,seed,actions:actions.slice(0,t)+a})
 draw(t+1)
 if(t<actions.length)$('message').textContent='已从第 '+t+' 拍分支，旧后续动作已舍弃。'
}
for(const b of $('controls').children)b.onclick=()=>action(b.id)
window.addEventListener('keydown',e=>{
 if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||e.target.matches('input,select'))return
 const code={ArrowRight:'R',ArrowLeft:'L',ArrowUp:'U',ArrowDown:'D',KeyX:'X',KeyW:'W'}[e.code]
 if(code){e.preventDefault();action(code)}
})
$('reset').onclick=$('seed').onchange=()=>setLog({version:1,seed:Number($('seed').value),actions:''})
$('load').onclick=()=>setLog({version:1,...Game.cases[$('example').value]})
$('first').onclick=()=>{stop();draw(result.firstTick)}
$('seek').oninput=()=>{stop();draw($('seek').valueAsNumber)}
$('prev').onclick=()=>{stop();draw(index-1)}
$('next').onclick=()=>{stop();draw(index+1)}
$('play').onclick=()=>{
 if(timer){stop();return}
 draw(0);$('play').textContent='暂停'
 timer=setInterval(()=>{draw(index+1);if(index===result.frames.length-1)stop()},450)
}
$('file').onchange=async()=>{
 const file=$('file').files[0]
 $('file').value=''
 if(!file)return
 try{
   if(file.size>1024)throw Error()
   const log=Game.parse(JSON.parse(await file.text()))
   setLog(log)
   $('message').textContent='已从动作日志重新计算 '+log.actions.length+' 拍。'
 }catch{$('message').textContent='未载入。请选择本项目导出的重放序列，当前记录保留。'}
}
$('load').click()
$('suite').onclick=()=>{
 const rows=Game.suite()
 const count=k=>rows.filter(row=>row[k].pass).length
 $('score').textContent='缺陷版 '+count('fault')+'/6　·　修复版 '+count('fixed')+'/6'
 $('matrix').replaceChildren()
 for(const row of rows){
   const b=document.createElement('button')
   const title=Array.from($('example').options).find(o=>o.value===row.name).text
   b.textContent=title+' · T'+row.t+'　预期 '+row.expected.join(', ')+'　缺陷版 '+(row.fault.pass?'✓':'×')+'　修复版 '+(row.fixed.pass?'✓':'×')
   b.onclick=()=>{
     $('example').value=row.name
     $('load').click()
     $('arena').scrollIntoView({block:'start'})
   }
   $('matrix').append(b)
 }
}
