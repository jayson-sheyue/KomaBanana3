/* Small local task journal. Stores status and result IDs, never request bodies or keys. */
(() => {
  const WORDS = {
    zh: {
      title:'任务', empty:'暂无任务消息', clear:'清除已结束', close:'收起', view:'查看',
      idle:'暂无进行中的任务', active:'项任务进行中', unread:'条未读', history:'最近 40 条 · 仅保存在此浏览器',
      script:'生成分镜', revise:'整页分镜改稿', review_ready:'改稿提案已保存，等待你预览并应用', comic:'生成漫画', edit:'局部修图', cover:'生成封面', book:'导出合订本', save:'保存作品', import:'导入备份', artwork:'导入成稿', export:'导出备份', copy:'另存副本',
      preparing:'正在保存生成前的草稿', waiting:'已提交，等待模型返回', saving:'正在保存到本机',
      reading:'正在读取文件', importing:'正在导入到本机', exporting:'正在准备备份文件', lettering:'正在本机精确排字（不调用模型）',
      done:'已完成并保存到本机', saved:'已保存到本机', exported:'已交给浏览器下载，请检查下载列表',
      demo:'排版示例已保存，尚未调用模型', failed:'操作未完成，请检查页面提示后重试',
      cancelled:'已手动中断生成，草稿与已出分格已保留',
      model_error:'模型请求失败，原有分镜与成稿已保留；请查看页面错误提示',
      save_failed:'保存失败，草稿仍在当前页面；请重试保存或导出备份',
      result_unsaved:'结果已返回，但保存失败；请先重试保存或导出备份，勿关闭页面',
      conflict:'另一窗口更新了作品；当前草稿保留，请导出备份或另存副本',
      interrupted:'页面曾刷新或关闭，无法确认最终结果；请查看作品，勿直接重复提交',
      running:'进行中', success:'已完成', error:'未完成', warning:'请留意', interrupted_status:'待确认',
      elapsed:'耗时', seconds:'秒',
    },
    en: {
      title:'Tasks', empty:'No task messages yet', clear:'Clear finished', close:'Close', view:'View',
      idle:'No tasks running', active:'tasks running', unread:'unread', history:'Last 40 · Stored in this browser only',
      script:'Generate storyboard', revise:'Revise storyboard', review_ready:'Proposal saved; review and apply when ready', comic:'Render comic', edit:'Repair region', cover:'Generate cover', book:'Export book', save:'Save series', import:'Import backup', artwork:'Import artwork', export:'Export backup', copy:'Save a copy',
      preparing:'Saving the draft before generation', waiting:'Submitted; waiting for the model', saving:'Saving locally',
      reading:'Reading file', importing:'Importing locally', exporting:'Preparing backup file', lettering:'Typesetting exact text locally (no model call)',
      done:'Completed and saved locally', saved:'Saved locally', exported:'Handed to browser download; check Downloads',
      demo:'Layout example saved; no model was called', failed:'Not completed; check the page message before retrying',
      cancelled:'Cancelled by user; draft and completed panels preserved',
      model_error:'Model request failed; existing storyboard and artwork retained. See the page error.',
      save_failed:'Save failed. Draft remains on this page; retry saving or export a backup.',
      result_unsaved:'Result returned but save failed. Retry saving or export before closing the page.',
      conflict:'Another window updated this series. Export the draft or save a copy.',
      interrupted:'Page was reloaded or closed; final result is unknown. Check the series before resubmitting.',
      running:'Running', success:'Completed', error:'Not completed', warning:'Attention', interrupted_status:'Unconfirmed',
      elapsed:'Elapsed', seconds:'s',
    },
  };
  const KINDS = ['script','revise','comic','edit','cover','book','save','import','artwork','export','copy'];
  const STATES = ['running','success','error','warning','interrupted'];
  class TaskInbox {
    constructor({storage, now = () => Date.now(), onChange = () => {}} = {}) {
      this.storage = storage;
      this.now = now;
      this.onChange = onChange;
      this.items = [];
      this.lang = 'zh';
      this.open = false;
      try {
        const parsed = JSON.parse(storage?.getItem('koma_task_inbox_v1') || '[]');
        if (Array.isArray(parsed)) this.items = parsed.filter(item => item && typeof item.id === 'string' && KINDS.includes(item.kind) && STATES.includes(item.status)).slice(0,40).map(item => ({
          id:item.id, kind:item.kind, status:item.status === 'running' ? 'interrupted' : item.status,
          phase:item.status === 'running' ? 'interrupted' : (WORDS.en[item.phase] ? item.phase : 'failed'),
          projectId:String(item.projectId || '').slice(0,100), episodeId:String(item.episodeId || '').slice(0,100),
          projectName:String(item.projectName || '').slice(0,160), episodeTitle:String(item.episodeTitle || '').slice(0,200),
          started:Number(item.started) || now(), updated:item.status === 'running' ? now() : Number(item.updated) || now(),
          unread:item.status === 'running' || !!item.unread,
          code:Number.isInteger(item.code) ? item.code : null,
        }));
      } catch (_) { /* A blocked storage area must not prevent using the studio. */ }
      this.persist();
    }
    text(key) { return (WORDS[this.lang] || WORDS.zh)[key] || key; }
    persist() {
      try { this.storage?.setItem('koma_task_inbox_v1', JSON.stringify(this.items)); } catch (_) {}
    }
    changed() { this.persist(); this.render(); this.onChange(this.items); }
    start(kind, context = {}, id = crypto.randomUUID()) {
      const item = {id, kind, status:'running', phase:'preparing', progress:null,
        projectId:context.projectId || '', episodeId:context.episodeId || '',
        projectName:context.projectName || '', episodeTitle:context.episodeTitle || '',
        started:this.now(), updated:this.now(), unread:false, code:null};
      this.items = [item, ...this.items.filter(old => old.id !== id)];
      // Keep in-flight entries even when pruning old terminal records.
      const active = this.items.filter(old => old.status === 'running');
      this.items = [...active, ...this.items.filter(old => old.status !== 'running').slice(0,Math.max(0,40-active.length))];
      this.changed(); return id;
    }
    update(id, phase, progress = null) {
      const item = this.items.find(item => item.id === id && item.status === 'running');
      if (!item) return;
      item.phase = phase;
      if (progress && Number.isFinite(progress.total) && progress.total > 0) {
        item.progress = { done: Math.max(0, Number(progress.done) || 0), total: Number(progress.total) };
      } else if (progress === null && phase !== 'waiting') {
        item.progress = null;
      }
      item.updated = this.now(); this.changed();
    }
    link(id, context) {
      const item = this.items.find(item => item.id === id);
      if (!item) return;
      for (const key of ['projectId','episodeId','projectName','episodeTitle']) item[key] = context[key] || '';
      this.changed();
    }
    finish(id, status, phase, code) {
      const item = this.items.find(item => item.id === id && item.status === 'running');
      if (!item) return;
      Object.assign(item, {status, phase, progress:null, updated:this.now(), unread:!this.open && (item.kind !== 'save' || status !== 'success'), code:Number.isInteger(code) ? code : null});
      this.changed();
    }
    read() { this.items.forEach(item => {item.unread = false;}); this.changed(); }
    clear() { this.items = this.items.filter(item => item.status === 'running'); this.changed(); }
    bind(onView) {
      this.nodes = Object.fromEntries(['taskInboxToggle','taskInboxPanel','taskInboxList','taskInboxSummary','taskInboxBadge','taskInboxClear','taskInboxClose'].map(id => [id, document.getElementById(id)]));
      this.onView = onView;
      this.nodes.taskInboxToggle.onclick = () => this.setOpen(!this.open);
      this.nodes.taskInboxClose.onclick = () => this.setOpen(false);
      this.nodes.taskInboxClear.onclick = () => this.clear();
      document.addEventListener('keydown', event => {if (event.key === 'Escape' && this.open) {this.setOpen(false);this.nodes.taskInboxToggle.focus();}});
      document.addEventListener('click', event => { if (this.open && !this.nodes.taskInboxPanel.contains(event.target) && !this.nodes.taskInboxToggle.contains(event.target)) this.setOpen(false); });
      // Update clocks without rebuilding buttons and losing keyboard focus.
      this.timer = setInterval(() => {
        this.nodes.taskInboxList.querySelectorAll('[data-task-clock]').forEach(node => {
          const item=this.items.find(item => item.id === node.dataset.taskClock);
          if (item?.status === 'running') node.textContent=this.clockText(item);
        });
      },1000);
      this.render();
    }
    setOpen(value) { this.open = value; if(value) this.read(); else this.render(); }
    setLanguage(lang) { this.lang = lang; this.render(); }
    clockText(item) {
      const seconds=Math.max(0,Math.floor(((item.status === 'running' ? this.now() : item.updated)-item.started)/1000));
      return `${new Date(item.started).toLocaleTimeString(this.lang === 'zh' ? 'zh-CN' : 'en-US',{hour:'2-digit',minute:'2-digit'})} · ${this.text('elapsed')} ${seconds} ${this.text('seconds')}`;
    }
    phaseLabel(item) {
      const base = this.text(item.phase);
      if (item.status === 'running' && item.progress?.total > 0) {
        const frac = `${item.progress.done} / ${item.progress.total}`;
        return this.lang === 'zh'
          ? `${base}（已完成 ${frac} 格）`
          : `${base} (${frac} panels)`;
      }
      return base + (item.code ? ` (HTTP ${item.code})` : '');
    }
    render() {
      if (!this.nodes) return;
      const n = this.nodes, active = this.items.filter(item => item.status === 'running'), unread = this.items.filter(item => item.unread).length;
      n.taskInboxPanel.hidden = !this.open;
      n.taskInboxToggle.setAttribute('aria-expanded', String(this.open));
      n.taskInboxToggle.setAttribute('aria-label', `${this.text('title')} · ${active.length} ${this.text('active')} · ${unread} ${this.text('unread')}`);
      n.taskInboxBadge.textContent = String(active.length || unread);
      n.taskInboxBadge.hidden = !active.length && !unread;
      n.taskInboxSummary.textContent = active.length ? `${active.length} ${this.text('active')} · ${this.phaseLabel(active[0])}` : unread ? `${unread} ${this.text('unread')}` : this.text('idle');
      n.taskInboxClear.textContent = this.text('clear'); n.taskInboxClose.textContent = this.text('close');
      n.taskInboxClear.disabled = !this.items.some(item => item.status !== 'running');
      n.taskInboxPanel.querySelector('h2').textContent = this.text('title');
      n.taskInboxToggle.querySelector('strong').textContent = this.text('title');
      n.taskInboxPanel.querySelector('.task-inbox-note').textContent = this.text('history');
      const make = (tag, text, cls) => {const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;};
      const cards = [...this.items].sort((a,b) => (b.status === 'running') - (a.status === 'running') || b.started - a.started).map(item => {
        const card = make('li','',`task-message task-${item.status}`);
        const top = make('div','','task-message-heading');
        top.append(make('strong', this.text(item.kind)), make('span',this.text(item.status === 'interrupted' ? 'interrupted_status' : item.status),'task-status'));
        const scope = [item.projectName,item.episodeTitle].filter(Boolean).join(' / ');
        const phaseText = this.phaseLabel(item);
        const phase = make('p', phaseText);
        card.append(top, make('p',scope,'task-scope'), phase);
        const bottom = make('div','','task-message-footer');
        const clock=make('small',this.clockText(item));clock.dataset.taskClock=item.id;bottom.append(clock);
        if (item.status === 'running') {
          const progress=make('progress','');
          if (item.progress?.total > 0) { progress.max = item.progress.total; progress.value = item.progress.done; }
          progress.setAttribute('aria-label', phaseText);
          card.append(progress);
        }
        if (item.projectId && item.episodeId) {const view=make('button',this.text('view'),'btn btn-sm');view.type='button';view.onclick=()=>this.onView(item);bottom.append(view);}
        card.append(bottom); return card;
      });
      n.taskInboxList.replaceChildren(...(cards.length ? cards : [make('li',this.text('empty'),'task-empty')]));
    }
  }
  if (typeof window !== 'undefined') window.TaskInbox = TaskInbox;
  if (typeof module !== 'undefined') module.exports = {TaskInbox};
})();
