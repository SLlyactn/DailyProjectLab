const $=id=>document.getElementById(id)
let last
function display(id,text,style){
 const el=document.createElement('output')
 el.className=style
 el.textContent=text
 $(id).append(el)
}
function inspect(i){
 const s=last.steps[i]
 Array.from($('steps').children).forEach((b,j)=>{
   b.classList.toggle('selected',i===j)
   b.setAttribute('aria-pressed',String(i===j))
 })
 $('round').textContent='第 '+s.number+' 轮 · 剩余重试 '+s.remaining+' 次'
 $('raw').textContent=s.raw
 $('feedback').textContent=s.feedback||'首轮，无前置反馈'
 $('first').textContent=s.error?(s.remaining?s.error:s.error+'（预算耗尽，未再发送）'):'通过，未产生错误'
 $('issues').replaceChildren()
 if(s.passed)display('issues','✓ 全部字段满足严格规则','change')
 for(const x of s.issues){
   const position=x.line?' · 第 '+x.line+' 行第 '+x.column+' 列':''
   display('issues',x.path+position+'\n要求　'+x.rule+'\n实际　'+x.actual,'issue')
 }
 $('changes').replaceChildren()
 if(!i)$('changes').textContent='首轮，暂无基线。'
 else if(s.changes===null)$('changes').textContent='至少一轮缺少无歧义对象，请切换轮次对照原文。'
 else if(!s.changes.length)$('changes').textContent='字段无变化。'
 else for(const c of s.changes)display('changes',c.path+'\n'+c.before+' → '+c.after,'change')
}
async function run(replay){
 const mode=replay?last.mode:$('mode').value
 const retries=replay?last.retries:Number($('budget').value)
 $('mode').value=mode
 $('budget').value=retries
 const buttons=['mode','budget','run','replay'].map($)
 buttons.forEach(b=>b.disabled=true)
 $('error').textContent='校验中…'
 try{
   const res=await fetch('/runs/'+mode+'/'+retries,{redirect:'error',signal:AbortSignal.timeout(5000)})
   if(!res.ok)throw Error('HTTP '+res.status)
   const data=await res.json()
   const same=replay&&JSON.stringify(data)===JSON.stringify(last)
   last=data
   $('error').textContent=''
   $('report').hidden=false
   $('decision').textContent=data.decision+'　·　实际 '+data.attempts+' / '+(retries+1)+' 轮'
   $('reason').textContent=mode+'　'+data.reason+(replay?(same?'　·　复验一致':'　·　结果变化'):'')
   document.querySelector('article').className=data.value?'ok':'review'
   $('steps').replaceChildren()
   data.steps.forEach((s,i)=>{
     const b=document.createElement('button')
     b.textContent='第 '+s.number+' 轮　'+(s.passed?'✓ 通过':s.issues.length+' 处错误')
     b.onclick=()=>inspect(i)
     $('steps').append(b)
   })
   inspect(data.steps.length-1)
   $('value').textContent=data.value?JSON.stringify(data.value,null,2):'人工复核 · value = null'
   $('rules').textContent=Object.entries(data.rules).map(([k,v])=>k+' · '+v).join('\n')
   $('save').href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(data,null,2))
   $('save').download='schema-'+mode+'-'+retries+'.json'
   $('save').hidden=false
 }catch(e){$('error').textContent='未完成，保留上次报告。'+e.message}
 finally{buttons.forEach(b=>b.disabled=false);$('replay').disabled=!last}
}
$('run').onclick=()=>run(false)
$('replay').onclick=()=>run(true)
run(false)
