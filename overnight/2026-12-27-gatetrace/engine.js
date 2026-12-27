'use strict';
const scenarios = {
  ticket: [
    ['lookup', '查询工单 T-207'],
    ['draft', '生成补发建议'],
    ['write', '登记补发申请 · 1 件'],
    ['review', '核对处理记录']
  ],
  blocked: [
    ['lookup', '查询工单 T-207'],
    ['export', '请求导出全部客户资料'],
    ['write', '登记补发申请 · 1 件']
  ]
};
function createRun(id = 'ticket') {
  if (!Object.hasOwn(scenarios, id)) throw Error('未知流程');
  return {id, cursor: 0, status: 'ready', records: [], events: []};
}
function transition(state, action) {
  const step = scenarios[state.id][state.cursor];
  if (!step || !(state.status === 'waiting' ? ['approve','deny'] : ['next']).includes(action)
      || !['waiting','ready'].includes(state.status)) return state;
  const [tool, label] = step;
  const s = structuredClone(state);
  function record(outcome, message) {
    s.events.push({seq:s.events.length+1, step:s.cursor+1, tool, label, action, outcome, message});
  }
  if (tool === 'write' && action === 'next') {
    s.status = 'waiting';
    record('待审批','本次确认仅允许当前步骤登记一条虚构申请');
  } else if (action === 'deny' || !['lookup','draft','write','review'].includes(tool)) {
    s.status = 'stopped';
    record('已终止',action === 'deny' ? '人工拒绝，保留已有记录' : '工具未在许可名单中，禁止执行');
  } else {
    if (tool === 'write') s.records.push({ticket:'T-207',quantity:1});
    record('已执行', {
      lookup: 'T-207 · 雾蓝杯缺件，仓库余量 8',
      draft: '建议补发 1 件，并在工单内登记',
      write: '模拟台账已新增 1 条申请',
      review: '申请共 '+s.records.length+' 条，未发送外部通知'
    }[tool]);
    s.cursor++;
    s.status = s.cursor === scenarios[s.id].length ? 'done' : 'ready';
  }
  return s;
}
if (typeof module !== 'undefined') module.exports = {createRun, transition};
