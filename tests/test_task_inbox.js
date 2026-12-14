const {test} = require('node:test');
const assert = require('node:assert/strict');
const {TaskInbox} = require('../static/task-inbox.js');
const memory = () => ({value:null,getItem(){return this.value;},setItem(key,value){this.value=value;}});

test('refresh marks an unfinished request unconfirmed without resubmitting it', () => {
  const storage=memory();let now=1000;
  const first=new TaskInbox({storage,now:()=>now});
  first.start('comic',{projectId:'work',episodeId:'page'},'request');
  first.update('request','waiting');now=5000;
  const restored=new TaskInbox({storage,now:()=>now});
  assert.equal(restored.items.length,1);
  assert.equal(restored.items[0].status,'interrupted');
  assert.equal(restored.items[0].phase,'interrupted');
  assert.equal(restored.items[0].unread,true);
  assert.equal(restored.items[0].episodeId,'page');
});
test('completion is terminal and clear cannot remove a running task', () => {
  const tasks=new TaskInbox();
  tasks.start('script',{},'one');tasks.start('comic',{},'two');
  tasks.finish('one','error','model_error',403);
  tasks.finish('one','success','done');tasks.update('one','waiting');
  assert.equal(tasks.items.find(t=>t.id==='one').status,'error');
  assert.equal(tasks.items.find(t=>t.id==='one').code,403);
  tasks.clear();assert.deepEqual(tasks.items.map(t=>t.id),['two']);
});
test('autosave coalesces by series and does not add unread success notifications', () => {
  const tasks=new TaskInbox();
  for(let i=0;i<5;i++) {tasks.start('save',{projectId:'one'},'save:one');tasks.finish('save:one','success','saved');}
  assert.equal(tasks.items.length,1);assert.equal(tasks.items[0].unread,false);
  tasks.start('save',{},'save:one');tasks.finish('save:one','error','save_failed');
  assert.equal(tasks.items[0].unread,true);tasks.read();assert.equal(tasks.items[0].unread,false);
});
test('history is bounded and persists no arbitrary request or error payload', () => {
  const storage=memory(),tasks=new TaskInbox({storage});
  for(let i=0;i<45;i++) {
    tasks.start('comic',{projectName:'作品',api_key:'private-placeholder',prompt:'private-story'},'task'+i);
    tasks.finish('task'+i,'success','done');
  }
  assert.equal(tasks.items.length,40);
  assert.ok(!storage.value.includes('private-placeholder'));
  assert.ok(!storage.value.includes('private-story'));
  const restored=new TaskInbox({storage});assert.equal(restored.items.length,40);
});
test('storage denial and malformed history do not prevent task tracking', () => {
  const blocked={getItem(){throw Error('denied');},setItem(){throw Error('denied');}};
  const tasks=new TaskInbox({storage:blocked});tasks.start('script',{},'id');tasks.finish('id','success','done');
  assert.equal(tasks.items[0].status,'success');
  assert.equal(new TaskInbox({storage:{getItem:()=>'{broken',setItem(){}}}).items.length,0);
});
test('update supports live per-panel progress counts and clears cleanly on finish', () => {
  const tasks=new TaskInbox();
  tasks.start('comic',{episodeId:'ep1'},'job1');
  tasks.update('job1','waiting',{done:3,total:8});
  assert.match(tasks.phaseLabel(tasks.items[0]),/3 \/ 8/);
  tasks.finish('job1','success','done');
  assert.equal(tasks.items[0].progress,null);
  assert.doesNotMatch(tasks.phaseLabel(tasks.items[0]),/3 \/ 8/);
});
