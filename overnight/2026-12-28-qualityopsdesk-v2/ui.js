const $=id=>document.getElementById(id)
const historyList=[]
let serial=0
const profileName=p=>p==='defect'?'缺陷版':'修复版'
const fmt=v=>JSON.stringify(v)
const failures=r=>r.stages.flatMap(s=>s.checks.filter(c=>!c.ok).map(c=>c.label))
function node(tag,text,cls=''){
 const el=document.createElement(tag)
 el.textContent=text
 el.className=cls
 return el
}
async function post(path,body){
 const res=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:fmt(body)})
 const data=await res.json()
 if(!res.ok)throw Error(data.error)
 return data
}
function render(r){
 const broken=failures(r)
 $('report').hidden=false
 $('banner').className=r.ok?'pass':'fail'
 $('verdict').textContent='#'+r.id+'　'+(r.ok?'PASS · 允许通过':'FAIL · 阻止通过')+'　exit '+r.exit_code
 $('meta').textContent=profileName(r.profile)+' / '+r.suite+' / '+r.gate+'%　·　'+r.started+'　·　阶段合计区间 '+r.elapsed_ms+' ms'
 $('save').hidden=false
 $('save').download='quality-'+r.id+'.json'
 $('save').href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(r,null,2))
 $('timeline').replaceChildren()
 $('checks').replaceChildren()
 r.stages.forEach((stage,i)=>{
   const count=stage.checks.filter(c=>c.ok).length+'/'+stage.checks.length
   const title=(i+1)+'　'+stage.name+'　'+count
   const box=node('div','', 'stage '+(stage.ok?'good':'bad'))
   box.append(node('b',title),node('div',stage.ok?'✓ PASS':'× FAIL'),
     node('small','开始 +'+stage.start_ms+' ms　耗时 '+stage.duration_ms+' ms'))
   $('timeline').append(box)
   const detail=node('details','')
   detail.open=!stage.ok
   detail.append(node('summary',title))
   for(const c of stage.checks){
     detail.append(node('div',(c.ok?'✓ ':'× ')+c.label+'\n期望 '+fmt(c.expected)+'　实际 '+fmt(c.actual),'check '+(c.ok?'good':'bad')))
   }
   $('checks').append(detail)
 })
 const related=historyList.find(x=>x.id<r.id&&x.suite===r.suite&&x.gate===r.gate)
 if(related){
   const previous=failures(related)
   const resolved=previous.filter(s=>!broken.includes(s))
   const added=broken.filter(s=>!previous.includes(s))
   $('diff').textContent='同套件及门槛 #'+related.id+' → #'+r.id+'　消除 '+resolved.length+' 项失败，新增 '+added.length+' 项失败。'+
     (resolved.length?'\n已消除　'+resolved.join('、'):'')+(added.length?'\n新增　'+added.join('、'):'')
 }else $('diff').textContent='暂无同套件、同门槛的更早记录。'
 const evidence=r.stages[0].checks.find(c=>!c.ok)
 const cov=r.coverage
 let msg=broken.length?'失败检查 '+broken.length+' 项。':'所有检查通过。'
 if(evidence)msg+='\n'+evidence.label+' 期望 '+evidence.expected+'，实际 '+evidence.actual+'。核对 threshold，会员四张正好达到 100。'
 if(!cov.ok)msg+='\n漏测第 '+cov.missed.join('、')+' 行。改用完整集覆盖非法数量。'
 $('diagnosis').textContent=msg
 $('metric').textContent=cov.hit+'/'+cov.total+' 行 · '+(cov.hit*100/cov.total).toFixed(1)+'%　下限 '+cov.gate+'%'
 $('source').replaceChildren(...cov.lines.map(line=>node('pre',String(line.number).padStart(2)+' │ '+String(line.hits??'·').padStart(2)+' │ '+line.code,line.hits===null?'':line.hits?'good':'bad')))
 $('history').replaceChildren(...historyList.map(item=>{
   const b=node('button','#'+item.id+' '+profileName(item.profile)+' '+item.suite+' '+item.gate+'% '+(item.ok?'✓':'×'),item===r?'active':'')
   b.onclick=()=>render(item)
   return b
 }))
}
async function execute(fix){
 if(fix){$('profile').value='fixed';$('amount').textContent='版本已切换，可重新试算。'}
 const config={profile:$('profile').value,suite:$('suite').value,gate:Number($('gate').value)}
 const controls=document.querySelectorAll('button,select,input')
 controls.forEach(el=>el.disabled=true)
 $('notice').textContent='正在执行固定测试…'
 try{
   const r=await post('/run',config)
   r.id=++serial
   historyList.unshift(r)
   historyList.length=Math.min(10,historyList.length)
   render(r)
   updatePairs()
   $('notice').textContent=''
 }catch(e){$('notice').textContent='执行未完成，保留上次报告。'+e.message}
 finally{controls.forEach(el=>el.disabled=false)}
}
$('run').onclick=()=>execute(false)
$('fix').onclick=()=>execute(true)
for(const id of ['qty','member','profile'])$(id).onchange=()=>{$('amount').textContent='参数已变更，请重新试算。'}
$('preview').onclick=async()=>{
 const body={qty:Number($('qty').value),member:$('member').checked,profile:$('profile').value}
 $('preview').disabled=true
 try{
   const result=await post('/preview',body)
   $('amount').textContent=profileName(body.profile)+' · '+body.qty+' 张 · '+(body.member?'会员':'普通')+' → '+result.amount+' 积分'
 }catch(e){$('amount').textContent=e.message}
 finally{$('preview').disabled=false}
}
// Separate from the single-run viewer. A new execution resets the pair.
function updatePairs(){
 const opts=historyList.map(r=>new Option(Evidence.tag(r),r.id))
 $('leftRun').replaceChildren(...opts)
 $('rightRun').replaceChildren(...opts.map(x=>x.cloneNode(true)))
 $('leftRun').value=historyList[1]?.id||''
 $('rightRun').value=historyList[0].id
 $('selectors').hidden=historyList.length<2
 showPair()
}
function showPair(){
 const find=id=>historyList.find(r=>String(r.id)===$(id).value)
 const a=find('leftRun'),b=find('rightRun')
 $('pairBody').hidden=true
 $('compareMessage').textContent=''
 $('comparison').replaceChildren()
 $('pairText').value=''
 $('savePair').removeAttribute('href')
 if(!a||!b||a===b){
   $('compareMessage').textContent=historyList.length<2?'再运行一次即可比较。':'请选择两次不同的运行。'
   return
 }
 const result=Evidence.compare(a,b)
 const box=$('comparison')
 box.append(node('p','A　'+result.runLine(a)),node('p','B　'+result.runLine(b)),node('strong',result.summary))
 if(result.warning)box.append(node('output',result.warning,'check bad'))
 for(const stage of result.stages){
   const detail=node('details','')
   detail.open=stage.lines.some(c=>c.kind!=='保持通过')
   detail.append(node('summary',stage.name+'　通过数 '+stage.score))
   for(const c of stage.lines){
     const color=['回归','仍失败'].includes(c.kind)?'bad':c.kind==='恢复'?'good':'neutral'
     detail.append(node('div',c.kind+' · '+c.label+'\n'+c.detail,'check '+color))
   }
   box.append(detail)
 }
 box.append(node('output',result.coverage,'coverageDelta'))
 $('pairText').value=result.text
 $('savePair').href='data:text/plain;charset=utf-8,'+encodeURIComponent(result.text)
 $('savePair').download='quality-'+a.id+'-to-'+b.id+'.txt'
 $('pairBody').hidden=false
}
$('leftRun').onchange=$('rightRun').onchange=showPair
$('swap').onclick=()=>{
 const left=$('leftRun').value
 $('leftRun').value=$('rightRun').value
 $('rightRun').value=left
 showPair()
}
$('copyPair').onclick=async()=>{
 const text=$('pairText').value
 if(!text)return
 try{
   await navigator.clipboard.writeText(text)
   if($('pairText').value===text)$('compareMessage').textContent='已复制两轮对比报告。'
 }catch{
   $('textPanel').open=true
   $('pairText').select()
   $('compareMessage').textContent='请按 Ctrl+C 复制已选中的文字。'
 }
}
