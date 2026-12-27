'use strict';
const el = id => document.getElementById(id);
let run;
function render() {
  el('status').textContent = {ready:'可执行',waiting:'待审批',done:'已完成',stopped:'已终止'}[run.status];
  el('next').disabled = run.status !== 'ready';
  el('decision').hidden = run.status !== 'waiting';
  el('count').textContent = '模拟台账 · '+run.records.length+' 条';
  el('download').disabled = !run.events.length;
  el('plan').replaceChildren(...scenarios[run.id].map(([,label], i) => {
    const node = document.createElement('li');
    node.className = i === run.cursor ? 'active' : i > run.cursor ? 'future' : '';
    node.textContent = (i < run.cursor ? '✓' : i+1)+'　'+label;
    return node;
  }));
  el('log').replaceChildren(...run.events.map(e => {
    const node = document.createElement('li');
    const note = document.createElement('small');
    note.textContent = e.message;
    node.append('#'+e.seq+'　'+e.tool+' · '+e.outcome,note);
    return node;
  }));
  if (!run.events.length) el('log').textContent = '点击「执行下一步」开始记录。';
}
function reset() { run = createRun(el('scenario').value); render(); }
for (const [button, action] of [['next','next'],['approve','approve'],['reject','deny']]) {
  el(button).onclick = () => { run = transition(run, action); render(); };
}
el('scenario').onchange = el('reset').onclick = reset;
el('download').onclick = () => {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(run,null,2)], {type:'application/json'}));
  link.download = 'trace-'+run.id+'.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
};
reset();
