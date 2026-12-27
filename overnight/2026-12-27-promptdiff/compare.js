'use strict';
const fs = require('node:fs');
const path = require('node:path');
const nonempty = s => typeof s === 'string' && s.trim().length > 0;
const fields = ['baseline', 'candidate'];

function validate(suite) {
  if (!fields.every(f => nonempty(suite[f]) && suite[f].includes('{{question}}'))
      || !Array.isArray(suite.cases) || !suite.cases.length) {
    throw Error('两版模板需包含 {{question}}，用例不能为空');
  }
  const seen = new Set();
  for (const c of suite.cases) {
    if (!['id','question','category'].every(k => nonempty(c[k])) || seen.has(c.id)
        || !fields.every(k => typeof c[k] === 'string')
        || !['required','forbidden'].every(k => Array.isArray(c[k]) && c[k].every(nonempty))
        || !c.required.length || c.required.some(t => c.forbidden.includes(t))) {
      throw Error('用例 ID 重复，或响应、标注字段有误');
    }
    seen.add(c.id);
  }
}

function grade(c, key, template) {
  const prompt = template.replaceAll('{{question}}', () => c.question);
  const raw = c[key];
  const errors = [];
  let value;
  try { value = JSON.parse(raw); } catch { errors.push('无效 JSON'); }
  if (!errors.length) {
    if (!value || typeof value !== 'object' || Array.isArray(value) ||
        Object.keys(value).length !== 2 || !nonempty(value.category) || !nonempty(value.answer)) {
      errors.push('应仅有非空字符串 category、answer');
    } else {
      if (c.category !== value.category) errors.push('分类应为 '+c.category);
      for (const t of c.required) if (!value.answer.includes(t)) errors.push('缺少「'+t+'」');
      for (const t of c.forbidden) if (value.answer.includes(t)) errors.push('禁用「'+t+'」');
    }
  }
  return {prompt, raw, errors, pass:errors.length === 0};
}

function compare(suite) {
  validate(suite);
  const rows = suite.cases.map(c => {
    const a = grade(c,'baseline',suite.baseline);
    const b = grade(c,'candidate',suite.candidate);
    const status = a.pass ? (b.pass ? '稳定通过' : '回归') : (b.pass ? '修复' : '持续失败');
    return {id:c.id, question:c.question, baseline:a, candidate:b, status};
  });
  const count = fn => rows.filter(fn).length;
  return {total:rows.length, baseline:count(r=>r.baseline.pass), candidate:count(r=>r.candidate.pass),
    regressions:count(r=>r.status==='回归'), fixes:count(r=>r.status==='修复'), rows};
}

function escapeHtml(value) {
  return value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
    .replaceAll('"','&quot;').replaceAll("'",'&#39;');
}
function cell(result, title) {
  return '<section><b>'+title+'</b><pre>'+escapeHtml(result.raw)+'</pre><p class="'+
    (result.pass?'pass':'fail')+'">'+(result.pass?'✓ 通过':escapeHtml(result.errors.join(' · ')))+
    '</p><details><summary>查看展开后的提示词</summary>'+escapeHtml(result.prompt)+'</details></section>';
}
function report(data) {
  const cards = data.rows.map(row =>
    '<article class="'+(row.status==='回归'?'regression':'other')+'"><h2><span>'+
    row.status+'</span> '+escapeHtml(row.id)+' · '+escapeHtml(row.question)+'</h2><div>'+
    cell(row.baseline,'基线 A')+cell(row.candidate,'候选 B')+'</div></article>').join('');
  return `<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PromptDiff · 回归对照</title><style>
*{box-sizing:border-box}body{max-width:1000px;margin:0 auto;padding:4%;font:16px/1.65 system-ui,"Microsoft Yahei",sans-serif;color:#242b44;background:#f4f5fa}
header{padding:24px;background:#192144;color:#f5f8ff;border-radius:16px;margin-bottom:18px}
h1,h2,p{margin:0 0 8px}h1{font-size:28px}h2{font-size:17px}article{background:white;border:1px solid #dce0ed;border-radius:14px;margin:16px 0;padding:18px;overflow-wrap:anywhere}
article div{display:grid;grid-template-columns:1fr 1fr;gap:18px}section{min-width:0;padding:12px 0}
span{font-size:14px;background:#e8eaff;color:#3c4695;padding:4px 8px;border-radius:6px;margin-right:8px}
pre{font:14px/1.7 Consolas,monospace;white-space:pre-wrap;padding:12px;background:#f5f7fa;border-radius:8px}
.regression span{color:#9a3412;background:#ffedd5}.regression{border-color:#efac77}
.pass{color:#08684c}.fail{color:#a2271a}summary,label{cursor:pointer;color:#3c4695}
#focus:checked~.other{display:none}
@media(max-width:640px){article div{grid-template-columns:1fr;gap:0}}
</style><body><header><h1>PromptDiff　/　回归对照</h1>
<p>基线通过 ${data.baseline}/${data.total}　候选通过 ${data.candidate}/${data.total}　回归 ${data.regressions}　修复 ${data.fixes}</p>
<small>离线回放 · 响应为人工构造样例 · 仅按指定字段与词项检查</small></header>
<input id="focus" type="checkbox"><label for="focus">只看新增回归</label>${cards}</body></html>`;
}

function main(args) {
  let input = path.join(__dirname, 'suite.json');
  let html, gate = false, json = false;
  for (let i=0; i<args.length; i++) {
    const arg = args[i];
    if (arg === '--gate') gate = true;
    else if (arg === '--json') json = true;
    else if (['--suite','--html'].includes(arg) && args[i+1] && !args[i+1].startsWith('--')) {
      if (arg === '--suite') input = args[++i];
      else html = args[++i];
    } else throw Error('用法 node compare.js [--suite 文件] [--html 新文件] [--json] [--gate]');
  }
  const result = compare(JSON.parse(fs.readFileSync(input,'utf8').replace(/^\uFEFF/,'')));
  if (html) fs.writeFileSync(html, report(result), {flag:'wx'});
  if (json) {
    // ASCII JSON survives PowerShell pipes even with legacy console encodings.
    const output = JSON.stringify(result,null,2).replace(/[\u007f-\uffff]/g,
      ch => '\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
    console.log(output);
  }
  else {
    console.log('基线通过 '+result.baseline+'/'+result.total+'  候选通过 '+result.candidate+'/'+result.total+
        '  回归 '+result.regressions+'  修复 '+result.fixes);
    for (const r of result.rows) console.log(r.id,r.status,r.question,r.candidate.errors.join(' / '));
  }
  if (gate && result.regressions) process.exitCode = 1;
}
try { main(process.argv.slice(2)); }
catch (err) { console.error(err.message); process.exitCode = 2; }
