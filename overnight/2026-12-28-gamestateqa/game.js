'use strict'
const Game=(()=>{
 const directions={L:[-1,0],R:[1,0],U:[0,-1],D:[0,1],X:[1,0],W:[0,0]}
 const cases={
   expiry:{seed:42,actions:'RRRRRR'},
   safe:{seed:42,actions:'RXRRR'},
   late:{seed:42,actions:'RWRRR'},
   block:{seed:73,actions:'LDDDRR'},
   cooldown:{seed:73,actions:'XXWDX'},
   timeout:{seed:42,actions:'W'.repeat(14)}
 }
 function level(seed){
   if(![42,73].includes(seed))throw Error('只支持内置地图 42 / 73')
   const gap=seed%2?4:0
   return {seed,gap,walls:[[4,1],[4,3],[4,4-gap],[2,gap],[5,4-gap]],shield:[1,2],trap:[4,2],exit:[6,2]}
 }
 function initial(){return {x:0,y:2,stage:'playing',pickup:null,ready:1,event:'起点',contact:false}}
 function step(board,prev,action,t,bug){
   if(!Object.hasOwn(directions,action))throw Error('未知动作')
   const s={...prev,event:'移动',contact:false}
   if(s.stage!=='playing')return {...s,event:'终局锁定'}
   const [dx,dy]=directions[action]
   if(action==='W')s.event='原地等待'
   else if(action==='X'&&t<s.ready)s.event='冲刺冷却'
   else{
     if(action==='X'){s.ready=t+3;s.event='向右冲刺'}
     for(let n=0;n<(action==='X'?2:1);n++){
       const x=s.x+dx,y=s.y+dy
       if(x<0||x>6||y<0||y>4){s.event='边界碰撞';break}
       if(board.walls.some(([a,b])=>x===a&&y===b)){s.event='岩壁碰撞';break}
       s.x=x;s.y=y
       if(x===1&&y===2&&s.pickup===null){s.pickup=t;s.event='拾取护盾'}
       if(x===4&&y===2){
         s.contact=true
         // Deliberate boundary fault: one extra tick of protection on entry.
         const deadline=s.pickup===null?-1:s.pickup+3
         if(bug?t<=deadline:t<deadline)s.event='护盾抵挡'
         else{s.stage='lost';s.event='触雷失败';break}
       }
       if(x===6&&y===2){s.stage='won';s.event='抵达出口';break}
     }
   }
   if(t===14&&s.stage==='playing'){s.stage='timeout';s.event='超时'}
   return s
 }
 function parse(log){
   if(!log||typeof log!=='object'||Object.keys(log).sort().join()!=='actions,seed,version'||
      log.version!==1||typeof log.actions!=='string'||!/^[LRUDXW]{0,14}$/.test(log.actions))
     throw Error('只接受本项目 v1 重放 JSON，最多 14 个动作')
   level(log.seed)
   return {version:1,seed:log.seed,actions:log.actions}
 }
 function replay(log){
   const input=parse(log),board=level(input.seed)
   const frames=[{t:0,action:'-',fault:initial(),fixed:initial(),checks:[],differences:[]}]
   // Oracle counts down independently of the collision deadline.
   let remaining=0
   for(const action of input.actions){
     const prev=frames.at(-1),t=prev.t+1
     const fault=step(board,prev.fault,action,t,true)
     const fixed=step(board,prev.fixed,action,t,false)
     remaining=Math.max(0,remaining-1)
     if(prev.fixed.pickup===null&&fixed.pickup!==null)remaining=3
     const checks=[]
     function check(name,expected,field){
       checks.push({name,field,expected,actual:fault[field],fixed:fixed[field],
         faultPass:fault[field]===expected,fixedPass:fixed[field]===expected})
     }
     if(prev.fixed.stage==='playing'&&action!=='W'&&!(action==='X'&&t<prev.fixed.ready)){
       const [dx,dy]=directions[action]
       const nx=prev.fixed.x+dx,ny=prev.fixed.y+dy
       if(nx<0||nx>6||ny<0||ny>4||board.walls.some(([x,y])=>x===nx&&y===ny))
         check('首步碰撞不得穿越',dx?prev.fixed.x:prev.fixed.y,dx?'x':'y')
     }
     if(fixed.contact){
       check('入雷格需持有效护盾',remaining>0?(t===14?'timeout':'playing'):'lost','stage')
     }
     if(prev.fixed.stage!=='playing')check('终局状态保持',prev.fixed.stage,'stage')
     if(action==='X'&&t<prev.fixed.ready&&prev.fixed.stage==='playing')check('冷却期位置不变',prev.fixed.x,'x')
     if(fixed.x===6&&fixed.y===2)check('出口通关','won','stage')
     if(t===14&&prev.fixed.stage==='playing'&&!fixed.contact&&!(fixed.x===6&&fixed.y===2))check('时间耗尽','timeout','stage')
     const differences=['stage','x','y','pickup','ready','event'].filter(k=>fault[k]!==fixed[k])
       .map(k=>({field:k,fault:fault[k],fixed:fixed[k]}))
     frames.push({t,action,fault,fixed,remaining,checks,differences})
   }
   const first=frames.find(f=>f.differences.length)
   const all=frames.flatMap(f=>f.checks)
   return {input,board,rule:'拾取当拍及之后两拍有效，进入雷格时检查。终局后不再移动。',firstTick:first?.t??null,firstDifference:first?.differences||[],
     firstChecks:first?.checks||[],frames,assertions:all.length,
     faultFailures:all.filter(c=>!c.faultPass).length,fixedFailures:all.filter(c=>!c.fixedPass).length}
 }
 // Hand-authored checkpoints, never derived from the candidate run.
 const expected={
   expiry:[4,4,2,'lost'],safe:[5,6,2,'won'],late:[5,4,2,'lost'],
   block:[6,1,4,'playing'],cooldown:[5,3,3,'playing'],timeout:[14,0,2,'timeout']
 }
 function suite(){
   return Object.entries(cases).map(([name,c])=>{
     const r=replay({version:1,...c})
     const [t,x,y,stage]=expected[name]
     const frame=r.frames[t]
     const evaluate=key=>{
       const s=frame[key]
       return {actual:[s.x,s.y,s.stage],pass:s.x===x&&s.y===y&&s.stage===stage&&r[key+'Failures']===0}
     }
     return {name,t,expected:[x,y,stage],fault:evaluate('fault'),fixed:evaluate('fixed'),firstTick:r.firstTick}
   })
 }
 return {cases,level,parse,replay,suite}
})()
if(typeof module!=='undefined')module.exports=Game
