"use strict";
const $ = id => document.getElementById(id);
function node(tag, text, cls="") {
  const n = document.createElement(tag);
  n.textContent = text; n.className = cls;
  return n;
}
let current, draft, index, searchResult, diffResult, busy = false;
async function api(path, body) {
  const response = await fetch("/"+path, body === undefined ? {} : {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error || "请求失败");
  return result;
}
function status(msg, err=false) {
  $("message").textContent = msg;
  $("message").className = err ? "err" : "";
}
async function guard(task) {
  if (busy) return;
  busy = true;
  document.querySelector("main").inert = true;
  try { await task(); } catch(e) { status(e.message,true); }
  finally { document.querySelector("main").inert = false; busy = false; }
}
function loadDraft(docs,i=0) {
  draft = docs.map(({id, body}) => ({id, body}));
  $("docs").replaceChildren(...draft.map((d,i) => new Option(d.id || "未命名",i)));
  for (let id of ["name","body","remove","docs"]) $(id).disabled = !draft.length;
  edit(Math.max(0, Math.min(i,draft.length-1)));
}
function edit(i) {
  index = i; $("docs").value = i;
  const doc = draft[i];
  $("name").value = doc?.id || ""; $("body").value = doc?.body || "";
  const base = current.docs.find(d => d.id === doc?.id);
  $("meta").textContent = !doc ? "空库草稿" : base && base.body === doc.body ?
    "V"+base.updated+" · "+base.count+" 块 · SHA256 "+base.sha.slice(0,12) : "草稿待提交";
}
$("docs").onchange = e => edit(+e.target.value);
for (const id of ["name","body"]) $(id).oninput = () => {
  draft[index][id === "name" ? "id" : "body"] = $(id).value;
  $("docs").selectedOptions[0].text = draft[index].id || "未命名";
  $("meta").textContent = "草稿待提交";
};
$("add").onclick = () => {
  let j=1;
  while(draft.some(d=>d.id==="note"+j+".md")) j++;
  loadDraft([...draft,{id:"note"+j+".md",body:""}],draft.length);
  $("body").focus();
};
$("remove").onclick = () => loadDraft(draft.filter((_,i)=>i!==index),index);
for(const [id,key] of [["sample","demo"],["reset","seed"]]) $(id).onclick = () => {
  loadDraft(current[key]); status("已替换草稿，提交后才会改变索引。");
};
function renderStats() {
  const r=current.report;
  $("checkpoint").textContent="V"+r.rev+" / 最近一次运行 · 完整重建已核对";
  $("health").textContent="SQLite · "+(current.issues.join(" / ") || "无孤儿引用");
  $("total").textContent=current.docs.length+" 篇文档 · 复用 "+r.reused+" 块";
  $("edits").textContent="新增 "+r.added+"　修改 "+r.updated+"　删除 "+r.removed+"　未变 "+r.unchanged;
  $("bars").replaceChildren();
  for(const [label,count] of [["全量重算",r.full],["增量重算",r.recomputed]]) {
    const line=node("div","","bar"), meter=node("meter","");
    meter.max=Math.max(1,r.full); meter.value=count;
    meter.setAttribute("aria-label",label);
    line.append(label,meter,count+" 块"); $("bars").append(line);
  }
}
async function search() {
  $("results").replaceChildren(); searchResult=null;
  const query=$("q").value;
  $("proof").textContent="";
  const result=await api("search",{query,mode:$("mode").value});
  if (result.rev!==current.rev) throw Error("索引已更新，请重新加载");
  searchResult={query,...result};
  $("proof").textContent="扫描 "+result.scanned+" 块 · 符合 "+result.eligible+" 块（最多展示 10 块）"+
    (result.mode==="evidence"?" · 排除部分匹配 "+result.partial+" 块 · 来源异常 "+result.rejected+" 块":"");
  if(!result.hits.length) $("results").append(node("p","没有命中当前版本。"));
  for(const h of result.hits) {
    const card=node("article","");
    const cite=node("button",h.id+(h.evidenceLine?" · 已核验 L"+h.evidenceLine:" · L"+h.lo+"–"+h.hi)+" / #"+h.chunk);
    cite.onclick=()=>{
      const source=current.docs.find(d=>d.id===h.id);
      const dialog=node("dialog","");
      const close=node("button","关闭");
      close.onclick=()=>dialog.close(); dialog.onclose=()=>dialog.remove();
      dialog.append(close,node("h2",h.id+" · 修订 V"+h.updated));
      source.body.split("\n").forEach((line,i)=>dialog.append(node("pre",(i+1)+"  "+line,
        (h.evidenceLine?i+1===h.evidenceLine:i+1>=h.lo&&i+1<=h.hi)?"ins":"")));
      document.body.append(dialog); dialog.showModal();
    };
    const info=node("details","");
    info.append(node("summary","得分 "+h.score.toFixed(3)+" · 查看词项贡献"),
      node("div",Object.entries(h.weights).map(([k,v])=>k+" "+v.toFixed(3)).join(" + ")),
      node("div","文档 V"+h.updated+" · SHA256 "+h.sha));
    card.append(cite,node("p",h.body),info);
    $("results").append(card);
  }
}
async function diff() {
  const start=+$("start").value,end=+$("end").value;
  const changes=await api("diff",{start,end});
  diffResult={start,end,changes};
  $("changes").replaceChildren();
  if(!changes.length) $("changes").append("两个版本内容一致。");
  for(const d of changes) {
    const box=node("div",d.kind+" · "+d.id,"delta");
    for(const line of d.lines) box.append(node("pre",line,line.startsWith("+")?"ins":line.startsWith("-")?"del":""));
    $("changes").append(box);
  }
}
async function show(data) {
  current=data; loadDraft(current.docs); renderStats();
  $("version").textContent="索引 V"+current.rev;
  for(const id of ["start","end"]) {
    $(id).replaceChildren(...Array.from({length:current.rev+1},(_,i)=>new Option("V"+i,i)));
    $(id).value=current.rev-(id==="start"?1:0);
    $(id).onchange=()=>guard(diff);
  }
  await diff();
  if (!/[a-z0-9\u4e00-\u9fff]/i.test($("q").value)) $("q").value="通行证";
  await search();
}
for (const id of ["apply","fail"]) $(id).onclick=()=>guard(async()=>{
  if (!draft.length && id==="apply" && !confirm("草稿为空，确认删除全部当前文档？历史版本仍会保留。")) return;
  const old=current.rev;
  const result=await api("refresh",{docs:draft,rev:old,fault:id==="fail"});
  status(result.rev===old?"内容未变，未创建新版本。":"已提交 V"+result.rev+"，出处已刷新。");
  await show(result);
});
$("mode").onchange=()=>guard(search);
$("query").onsubmit=e=>{e.preventDefault();guard(search);};
$("export").onclick=()=>{
  const data={revision:current.rev,documents:current.docs,work:current.report,audit:current.issues,
              retrieval:searchResult,comparison:diffResult};
  const a=node("a","");
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  a.download="indexpulse-v"+current.rev+".json"; a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
guard(async()=>{await show(await api("state")); status("试一试「载入变更样例」→「模拟中断」→「提交增量刷新」。");});
