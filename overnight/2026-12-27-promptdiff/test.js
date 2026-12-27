const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const run = (...args) => spawnSync(process.execPath,['compare.js',...args],{encoding:'utf8'});
function fixture(t, edit) {
  const dir = fs.mkdtempSync(path.resolve('test-'));
  t.after(() => fs.rmSync(dir,{recursive:true,force:true}));
  const s = structuredClone(require('./suite.json'));
  edit(s);
  const file = path.join(dir,'fixture.json');
  fs.writeFileSync(file, JSON.stringify(s));
  return {file, html:path.join(dir,'report.html')};
}
test('equal totals still expose a regression', () => {
  const d = JSON.parse(run('--json').stdout);
  assert.equal(d.baseline,2);
  assert.equal(d.candidate,2);
  assert.equal(d.regressions,1);
  assert.equal(d.fixes,1);
  assert.deepEqual(d.rows.map(r=>r.status),['回归','修复','稳定通过','持续失败']);
  assert.equal(d.rows[0].candidate.errors.length,2);
  assert.equal(d.rows[1].baseline.errors[0],'无效 JSON');
});
test('gate blocks regressions only', t => {
  assert.equal(run('--gate').status,1);
  const {file} = fixture(t,s=>s.cases[0].candidate=s.cases[0].baseline);
  assert.equal(run('--suite',file,'--gate').status,0);
});
test('duplicate ID is invalid input', t => {
  const {file} = fixture(t,s=>s.cases.push(s.cases[0]));
  assert.equal(run('--suite',file).status,2);
  assert.equal(run('--html').status,2);
});
test('structured output rejects extra fields', t => {
  const {file} = fixture(t,s=>s.cases[0].candidate='{"category":"入场","answer":"30 分钟","bonus":true}');
  const d = JSON.parse(run('--suite',file,'--json').stdout);
  assert.match(d.rows[0].candidate.errors[0],/字符串/);
});
test('HTML escapes fields, and never overwrites', t => {
  const {file,html} = fixture(t,s=>s.cases[0].question='<b>示例</b>');
  assert.equal(run('--suite',file,'--html',html).status,0);
  const page = fs.readFileSync(html,'utf8');
  assert.ok(page.includes('&lt;b&gt;示例&lt;/b&gt;'));
  assert.ok(!page.includes('<b>示例</b>'));
  assert.equal(run('--html',html).status,2);
  assert.equal(fs.readFileSync(html,'utf8'),page);
});
test('CLI report matches reference snapshot', t => {
  const {html} = fixture(t,()=>{});
  assert.equal(run('--html',html).status,0);
  const read = file => fs.readFileSync(file,'utf8').replaceAll('\r\n','\n');
  assert.equal(require('node:crypto').createHash('sha256').update(read(html)).digest('hex'),
    'e5ad6306900acff4d5716d5e46a9394f6f2555eec09b51baa9698424591ab32d');
});
test('portable JSON preserves non-ASCII and surrogate pairs', t => {
  const {file} = fixture(t,s=>s.cases[0].question='规则 📚');
  const result = run('--suite',file,'--json');
  assert.doesNotMatch(result.stdout,/[^\x00-\x7f]/);
  assert.equal(JSON.parse(result.stdout).rows[0].question,'规则 📚');
});
