const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

const scope = { window: { SeriesStudioApp: class {} }, I18N: { zh: {}, en: {} }, document: {}, structuredClone };
vm.createContext(scope);
vm.runInContext(fs.readFileSync('static/episodes.js', 'utf8'), scope);
const { deleteEpisodePermanent, referenceUses, draftArchivePlan, deleteDrafts } = scope.window.EpisodeTools;
const methods = scope.window.SeriesStudioApp.prototype;
const plain = x => JSON.parse(JSON.stringify(x));

function project() {
  return {
    id: 'work',
    name: '长篇',
    characters: [{ id: 'w', name: '王鹏', image_base64: 'photo' }],
    chapters: [{ id: 'chapter', title: '第一章', approved_designs: [] }],
    episodes: [
      { id: 'one', title: '第一页', renders: [] },
      {
        id: 'two',
        title: '第二页',
        idea: '手改故事',
        script: { panels: [{ scene_description: '手改分镜', bubbles: [{ speaker: '王鹏', text: '原台词' }] }] },
        renders: [{ id: 'v1', result: { image_url: 'original pixels' } }],
        selected_render_id: 'v1',
        base_render_id: 'v1',
      },
      { id: 'three', title: '第三页', renders: [] },
    ],
  };
}

test('deleteEpisodePermanent removes episode permanently without creating trash and preserves shared cast', () => {
  const p = project();
  p.deleted_episodes = [{ episode: { id: 'stale' } }];
  const charsBefore = plain(p.characters);
  assert.equal(deleteEpisodePermanent(p, 'two'), 'three');
  assert.deepEqual(p.episodes.map(e => e.id), ['one', 'three']);
  assert.equal('deleted_episodes' in p, false);
  assert.deepEqual(plain(p.characters), charsBefore);
});

test('legacy reference metadata no longer blocks deleting episodes', () => {
  const p = project();
  p.style_reference = { episode_id: 'two', render_id: 'v1' };
  assert.equal(referenceUses(p, 'two').length, 0);
  assert.equal(deleteEpisodePermanent(p, 'two'), 'three');
});

test('the final episode cannot be deleted', () => {
  const p = project();
  deleteEpisodePermanent(p, 'three');
  deleteEpisodePermanent(p, 'two');
  assert.throws(() => deleteEpisodePermanent(p, 'one'), /episode_last/);
  assert.deepEqual(p.episodes.map(e => e.id), ['one']);
});

function appFixture() {
  const a = Object.create(methods);
  Object.assign(a, {
    project: project(),
    activeEpisodeId: 'two',
    lang: 'zh',
    busy: () => false,
    t: key => scope.I18N.zh[key] || key,
    renderEpisodeControls() {},
    renderEpisode() {},
    showEditorTab() {},
    markDirty() {},
    flushSave: async () => true,
    say(message) { this.notice = message; },
    eui: { deleteEpisodeDialog: { close() {} }, deleteEpisodeStatus: {} },
  });
  return a;
}

test('failed pre-save and running generation leave all episodes untouched', async () => {
  for (const busy of [false, true]) {
    const a = appFixture();
    const before = JSON.stringify(a.project);
    a.busy = () => busy;
    a.flushSave = async () => false;
    await a.mutateEpisode('delete', 'two');
    assert.equal(JSON.stringify(a.project), before);
  }
});

test('double delete during a delayed save deletes exactly one episode', async () => {
  const a = appFixture();
  let release;
  let calls = 0;
  const gate = new Promise(resolve => { release = resolve; });
  a.flushSave = async () => { if (++calls === 1) await gate; return true; };
  const first = a.mutateEpisode('delete', 'two');
  await a.mutateEpisode('delete', 'two');
  release();
  await first;
  assert.deepEqual(a.project.episodes.map(e => e.id), ['one', 'three']);
  assert.equal(a.episodeMutationPending, false);
});

test('failed result save reports unsaved state cleanly', async () => {
  const a = appFixture();
  let calls = 0;
  a.flushSave = async () => ++calls === 1;
  await a.mutateEpisode('delete', 'two');
  assert.match(a.notice, /尚未保存/);
  assert.equal(a.episodeMutationPending, false);
});

function batchProject() {
  const p = project();
  p.episodes.push(
    { id: 'four', title: '后续草稿四', idea: '预填的故事', renders: [] },
    { id: 'five', title: '后续已出图', renders: [{ id: 'old', result: { status: 'demo_preview', image_url: 'keep even previews' } }] },
    { id: 'six', title: '后续草稿六', renders: [] },
  );
  return p;
}

test('bulk defaults protect current, earlier and any rendered version', () => {
  const p = batchProject();
  const plan = draftArchivePlan(p, 'three');
  assert.deepEqual(plain(plan.filter(row => !row.reason).map(row => row.episode.id)), ['four', 'six']);
  assert.equal(plan.find(row => row.episode.id === 'one').reason, 'batch_earlier');
  assert.equal(plan.find(row => row.episode.id === 'two').reason, 'batch_rendered');
  assert.equal(plan.find(row => row.episode.id === 'three').reason, 'batch_current');
  assert.equal(plan.find(row => row.episode.id === 'five').reason, 'batch_rendered');
});

test('bulk delete removes selected future drafts permanently without trash', () => {
  const p = batchProject();
  assert.equal(deleteDrafts(p, ['four', 'six'], 'three'), 2);
  assert.deepEqual(p.episodes.map(e => e.id), ['one', 'two', 'three', 'five']);
  assert.equal('deleted_episodes' in p, false);
});

test('bulk delete rejects stale or protected selections atomically', () => {
  for (const ids of [['four', 'three'], ['four', 'five'], ['four', 'one'], ['four', 'gone'], ['four', 'four'], []]) {
    const p = batchProject();
    const before = JSON.stringify(p);
    assert.throws(() => deleteDrafts(p, ids, 'three'), /batch_selection_stale/);
    assert.equal(JSON.stringify(p), before);
  }
  const p = batchProject();
  p.episodes.find(e => e.id === 'four').renders.push({ id: 'new-result' });
  const before = JSON.stringify(p);
  assert.throws(() => deleteDrafts(p, ['four', 'six'], 'three'), /batch_selection_stale/);
  assert.equal(JSON.stringify(p), before);
});

test('bulk mutation keeps the current hand-edited episode and serializes one result save', async () => {
  const a = appFixture();
  a.project = batchProject();
  a.activeEpisodeId = 'three';
  a.batchProtectedEpisodeId = 'three';
  a.eui.batchDeleteDialog = { close() {} };
  a.eui.batchDeleteStatus = {};
  let saves = 0;
  a.flushSave = async () => { saves++; return true; };
  const current = a.project.episodes.find(e => e.id === 'three');
  current.idea = '当前尚未生图的手改';
  await a.mutateEpisode('bulk-delete', ['four', 'six']);
  assert.equal(saves, 2);
  assert.equal(a.activeEpisodeId, 'three');
  assert.equal(a.project.episodes.find(e => e.id === 'three').idea, '当前尚未生图的手改');
  assert.match(a.notice, /永久删除 2 集/);
  assert.equal(a.episodeMutationPending, false);
});

test('changing the active page during the draft-save wait invalidates bulk deletion', async () => {
  const a = appFixture();
  a.project = batchProject();
  a.batchProtectedEpisodeId = 'three';
  a.activeEpisodeId = 'three';
  a.eui.batchDeleteStatus = {};
  a.flushSave = async () => { a.activeEpisodeId = 'four'; return true; };
  const before = JSON.stringify(a.project);
  await a.mutateEpisode('bulk-delete', ['four', 'six']);
  assert.equal(JSON.stringify(a.project), before);
  assert.match(a.eui.batchDeleteStatus.textContent, /范围已变化/);
});
