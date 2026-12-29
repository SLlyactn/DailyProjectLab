const test=require('node:test'),a=require('node:assert/strict')
const {replay,cases,level}=require('./game')
const run=(actions,seed=42)=>replay({version:1,seed,actions})
const end=(s,seed)=>run(s,seed).frames.at(-1).fixed
test('start',()=>a.deepEqual([end('').x,end('').y,end('').stage],[0,2,'playing']))
test('boundary',()=>a.equal(end('L').x,0))
test('rock blocks movement',()=>a.equal(end('UURR').x,1))
test('dash checks intermediate wall',()=>a.equal(end('UURX').x,1))
test('shield picked once',()=>a.equal(end('RLR').pickup,1))
test('dash cooldown',()=>{a.equal(end('XX').x,2);a.equal(end('XWX').x,2);a.equal(end('XWWX').x,4)})
test('last valid tick',()=>{const r=run('RXR');a.equal(r.firstTick,null);a.equal(r.frames[3].fixed.stage,'playing');a.equal(r.frames[3].remaining,1)})
test('intentional defect tick',()=>{const r=run('RRRRRR');a.equal(r.firstTick,4);a.equal(r.firstChecks[0].expected,'lost');a.equal(r.firstChecks[0].actual,'playing');a.equal(r.frames.at(-1).fault.stage,'won');a.equal(r.fixedFailures,0)})
test('late fails both',()=>{const r=run('RWRRR');a.equal(r.firstTick,null);a.equal(r.frames.at(-1).fault.stage,'lost')})
test('dash cannot tunnel through trap',()=>a.equal(end('RWRRX').x,4))
test('no shield',()=>a.equal(end('URRRDR').stage,'lost'))
test('safe route and locked win',()=>{const s=end('RXRRRLL');a.equal(s.stage,'won');a.equal(s.x,6)})
test('game over cannot move',()=>a.equal(end('RRRRLL').x,4))
test('timeout',()=>a.equal(end('W'.repeat(14)).stage,'timeout'))
test('goal on final tick wins',()=>a.equal(end('W'.repeat(9)+'RXRRR').stage,'won'))
test('alternate maps',()=>{a.notDeepEqual(level(42),level(73));a.equal(end('LDDDRR',73).x,1)})
test('invalid input rejected',()=>{for(const bad of ['O','W'.repeat(15),null,[],1])a.throws(()=>run(bad));a.throws(()=>run('',9));a.throws(()=>replay({version:1,actions:'R',seed:42,extra:1}))})
test('deterministic replay',()=>{for(const c of Object.values(cases)){const r=run(c.actions,c.seed);a.deepEqual(r,replay(JSON.parse(JSON.stringify(r.input))));a.equal(r.fixedFailures,0)}})
test('500 generated paths preserve bounds, terminal lock, and fixed checks',()=>{
 let x=12
 for(let i=0;i<500;i++){
   let actions=''
   for(let j=0;j<14;j++){x=(Math.imul(x,1664525)+1013904223)>>>0;actions+='LRUDXW'[x%6]}
   const r=run(actions,i%2?42:73)
   a.equal(r.fixedFailures,0,actions)
   for(const k of ['fixed','fault'])for(const f of r.frames){
     const s=f[k]
     a(s.x>=0&&s.x<=6&&s.y>=0&&s.y<=4)
     a(!r.board.walls.some(([x,y])=>x===s.x&&y===s.y))
     if(f.t&&r.frames[f.t-1][k].stage!=='playing'){
       const prev=r.frames[f.t-1][k]
       a.deepEqual([s.stage,s.x,s.y],[prev.stage,prev.x,prev.y])
     }
   }
 }
})
test('six independent regression checkpoints',()=>{
 const suite=require('./game').suite()
 a.deepEqual(suite.filter(c=>!c.fault.pass).map(c=>c.name),['expiry'])
 a.equal(suite.filter(c=>c.fixed.pass).length,6)
 a.deepEqual(suite[0].fault.actual,[4,2,'playing'])
})
