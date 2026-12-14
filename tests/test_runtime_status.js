const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const scope = {window:{addEventListener(){}}, AbortController, setTimeout, clearTimeout, setInterval, clearInterval};
vm.createContext(scope);
vm.runInContext(fs.readFileSync('static/runtime-status.js','utf8'), scope);
const Status = scope.window.BackendReloadStatus;

test('update status explains draining, rollback and successful update without reloading the page', () => {
  const node = {};let now = 0;
  const status = new Status(node, () => 'zh', () => now);
  status.render({auto_reload:true, source_revision:'v1', reload_state:'watching'});
  assert.equal(node.hidden,true);
  status.render({auto_reload:true, source_revision:'v1', reload_state:'waiting', active_requests:2});
  assert.match(node.textContent,/2 个请求完成/);
  status.render({auto_reload:true, source_revision:'v1', reload_state:'failed'});
  assert.match(node.textContent,/当前版本继续运行/);
  status.render({auto_reload:true, source_revision:'v2', reload_state:'watching'});
  assert.match(node.textContent,/后端已自动更新/);
  now = 7000;
  status.render({auto_reload:true, source_revision:'v2', reload_state:'watching'});
  assert.equal(node.hidden,true);
});

test('English update messages and non-supervised servers are handled explicitly', () => {
  const node = {};const status = new Status(node, () => 'en');
  status.render({auto_reload:true, source_revision:'v1', reload_state:'preparing'});
  assert.match(node.textContent,/Current requests continue/);
  status.render({auto_reload:false, source_revision:'v1'});
  assert.equal(node.hidden,true);
});

test('polls do not overlap or retry any generation request', async () => {
  const node = {};const status = new Status(node);
  let release;const gate = new Promise(resolve=>release=resolve);const calls=[];
  scope.fetch = async (url) => {calls.push(url);await gate;return {ok:true,json:async()=>({auto_reload:true,source_revision:'v1',reload_state:'watching'})};};
  const first = status.poll();await status.poll();
  assert.deepEqual(calls,['/api/runtime']);
  release();await first;assert.equal(status.pending,false);
});
