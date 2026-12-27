const assert = require('node:assert/strict');
const test = require('node:test');
const {createRun,transition} = require('./engine');
const advance = (s, ...actions) => actions.reduce(transition,s);
const waiting = advance(createRun(),'next','next','next');
test('writing waits and next cannot bypass approval', () => {
  assert.equal(waiting.status,'waiting');
  assert.deepEqual(waiting.records,[]);
  assert.equal(transition(waiting,'next'),waiting);
});
test('approval covers one write only', () => {
  const s = advance(waiting,'approve','approve','next','approve');
  assert.equal(s.status,'done');
  assert.deepEqual(s.records,[{ticket:'T-207',quantity:1}]);
  assert.deepEqual(s.events.map(e=>e.seq),[1,2,3,4,5]);
  assert.equal(waiting.records.length,0);
});
test('rejection stops later execution', () => {
  const s = advance(waiting,'deny','approve','next');
  assert.equal(s.status,'stopped');
  assert.equal(s.records.length,0);
  assert.equal(s.events.at(-1).action,'deny');
});
test('unlisted tool fails closed', () => {
  const s = advance(createRun('blocked'),'approve','next','next','approve','next');
  assert.equal(s.events.length,2);
  assert.equal(s.events[1].tool,'export');
  assert.equal(s.status,'stopped');
  assert.equal(s.records.length,0);
});
test('unknown scenario is rejected', () => assert.throws(()=>createRun('__proto__')));
