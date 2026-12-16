/* Local series workspace. Project snapshots contain creative work, never settings/keys. */
const SERIES_WORDS = {
  zh: {
    project_actions:'作品管理',episode_actions:'本集操作',episode_list_actions:'剧集目录操作',artwork_actions:'成稿操作',editor_content:'编辑内容',
    backup_hint:'备份包含角色、故事与成稿，建议定期留存。',manage_cast:'管理角色',page_settings:'画风与画面设置',
    story_next:'先编排分镜，再绘制成稿',version_policy:'生成新版时',render_details:'版本详情',

    idea_label:'本集故事',generating_script:'正在按提示词编排分镜…',panel_count_label:'格数', panel_count_hint:'6 格以上推荐网格排版；12 格的单格和文字会更小，也可以拆成多页。', sound_mode_label:'场景音效', sound_auto:'按场景自动生成', sound_none:'不画拟声词',
    bubble_speaker:'说话人（不印在图里）',bubble_speech:'对白',bubble_thought:'心理活动',bubble_whisper:'轻声',bubble_shout:'喊话',bubble_text_hint:'只填实际台词，无需姓名或“内心独白”等前缀',add_bubble:'＋ 添加气泡',remove_bubble:'删除气泡',sfx_placeholder:'💥 拟声词 / 音效 (可留空)',
    works:'作品', new_work:'新建作品', delete_work:'删除作品', save_now:'立即保存', save_copy:'另存副本', export_work:'导出备份', import_work:'导入备份',
    episodes:'剧集', next_episode:'＋ 新增一集', episode_tab:'故事', storyboard_tab:'分镜', bible_tab:'角色',
    local_note:'自动保存在本机',
    duplicate_episode:'复制本集', episode_title:'本集标题',
    move_episode_up:'↑ 上移本集', move_episode_down:'↓ 下移本集', episode_moved:'已移至第 {position} 集。', episode_order_busy:'任务进行中，完成后可调整剧集顺序。',
    work_name:'作品名称',
    import_render:'导入成稿', imported_render:'手动导入', render_versions:'成稿版本', fit_preview:'整页预览', untitled:'未命名作品', saving:'正在保存…', saved:'已保存到本机', unsaved:'待保存',
    no_versions:'尚未出图', preview_state:'排版预览', draft:'草稿', ready:'已有成稿', working:'正在生成，请稍候再切换。',
    demo_script:'排版示例剧本：尚未调用 AI。配置 API 密钥后再生成正式剧情。',
    demo_image:'排版预览：这张图用于检查分镜，未调用图像模型。',
    save_error:'保存失败，草稿仍留在当前页面。请重试、导出备份或另存副本。',
    conflict:'另一窗口已更新作品。当前草稿未覆盖，请导出备份或另存副本后重新打开。',
    restored:'已导入为新作品，原作品未覆盖。', import_error:'导入失败：请选择本工具导出的完整 JSON 备份。',
    input_names:'分镜已生成，可直接修改画面、镜头、台词和音效。', full_episode:'每集最多保留 20 个成稿版本，请复制本集后继续。',
    max_episodes:'一部作品最多 100 集，请导出备份后新建作品。', nothing:'请先创建作品。',
    step1_title:'角色与设定', step1_hint:'为人物添加照片和外貌设定，在各集沿用。三视图可帮助整理角色造型。',
    step2_title:'写下这一集', step3_title:'分镜编辑', step3_hint:'逐格调整画面、镜头与对白。满意后，绘制这一页。',
    preview_title:'本集成稿', gen_script_btn:'生成分镜', gen_comic_btn:'生成本集漫画', reroll_btn:'重新出图', cancel_gen_btn:'⏹ 中断生成', cancelled_notice:'已手动中断生成，可直接微调后重试。',
    delete_version:'删除本版', prune_versions:'仅保留本版', prune_project:'清理旧版',
    prune_mode_keep_prev:'清理旧稿，留上版对照', prune_mode_replace:'仅保留最新版', prune_mode_keep_all:'保留全部（最多20版）',
  },
  en: {
    project_actions:'Project',episode_actions:'Episode actions',episode_list_actions:'Episode list actions',artwork_actions:'Artwork actions',editor_content:'Edit content',
    backup_hint:'Keep a backup of your cast, stories and artwork.',manage_cast:'Manage cast',page_settings:'Style & page settings',
    story_next:'Plan the panels, then render the page',version_policy:'When creating a version',render_details:'Version details',

    idea_label:'Episode story / Prompt',generating_script:'Planning panels and balloons…',panel_count_label:'Panels',panel_count_hint:'Grid layout is recommended for 6+ panels. Twelve panels make text smaller; splitting pages is also available.',sound_mode_label:'Scene sounds',sound_auto:'Automatic from scene',sound_none:'No sound lettering',
    bubble_speaker:'Speaker (not printed)',bubble_speech:'Speech',bubble_thought:'Thought',bubble_whisper:'Whisper',bubble_shout:'Shout',bubble_text_hint:'Actual words only; no speaker/type prefixes',add_bubble:'+ Add balloon',remove_bubble:'Remove balloon',sfx_placeholder:'💥 Comic SFX (optional)',
    works:'My series', new_work:'+ New series', delete_work:'Delete series', save_now:'Save', save_copy:'Save a copy', export_work:'Export backup', import_work:'Import',
    episodes:'Episodes', next_episode:'+ Add episode', episode_tab:'Story', storyboard_tab:'Storyboard', bible_tab:'Characters',
    local_note:'Saved on this computer',
    duplicate_episode:'Duplicate', episode_title:'Episode title',
    move_episode_up:'↑ Move up', move_episode_down:'↓ Move down', episode_moved:'Moved to position {position}.', episode_order_busy:'Wait for the running task before reordering episodes.',
    work_name:'Series name',
    import_render:'Import artwork', imported_render:'Imported artwork', render_versions:'Render versions', fit_preview:'Fit page', untitled:'Untitled series', saving:'Saving…', saved:'Saved locally', unsaved:'Unsaved',
    no_versions:'No render yet', preview_state:'Layout preview', draft:'Draft', ready:'Rendered', working:'Generation is running. Please wait before switching.',
    demo_script:'Example storyboard only: no AI call was made. Configure an API key to generate your story.',
    demo_image:'Layout preview only: no image model was called.',
    save_error:'Save failed. Your draft remains on this page. Retry, export or save a copy.',
    conflict:'Another window updated this series. Export your draft or save a copy before reopening.',
    restored:'Imported as a new series. Existing work was preserved.', import_error:'Import failed: choose a complete JSON backup exported by this tool.',
    input_names:'Storyboard ready. Edit any panel scene, camera, dialogue, or SFX below.', full_episode:'Each episode supports 20 render versions. Duplicate this episode to continue.',
    max_episodes:'Each series supports 100 episodes. Export a backup and create another series.', nothing:'Create a series first.',
    step1_title:'Character library & reference photos', step1_hint:'Add photos and appearance notes to reuse your cast across episodes. A 3-view sheet can help define each character.',
    step2_title:'Write this episode', step3_title:'Storyboard', step3_hint:'Refine each scene, camera shot and line of dialogue, then render the page.',
    preview_title:'Episode artwork', gen_script_btn:'Create storyboard', gen_comic_btn:'Render episode', reroll_btn:'New version', cancel_gen_btn:'⏹ Stop generation', cancelled_notice:'Generation cancelled. Edit settings and retry when ready.',
    delete_version:'Delete version', prune_versions:'Keep selected only', prune_project:'Prune old versions',
    prune_mode_keep_prev:'Keep previous for comparison', prune_mode_replace:'Keep latest only', prune_mode_keep_all:'Keep all (up to 20)',
  }
};
Object.assign(I18N.zh, SERIES_WORDS.zh);
Object.assign(I18N.en, SERIES_WORDS.en);

window.SeriesStudioApp = class SeriesStudioApp extends ComicStudioApp {
  constructor() {
    super();
    this.project = null;
    this.activeEpisodeId = null;
    this.changeCounter = 0;
    this.savedCounter = 0;
    this.saving = null;
    this.saveTimer = null;
    this.conflicted = false;
    this.editorTab = 'episode';
    this.emptyCanvas = this.el.canvasViewport.innerHTML;
    this.ui = Object.fromEntries(['seriesSelect','newSeriesBtn','deleteSeriesBtn','saveState','retrySaveBtn','saveCopyBtn','exportSeriesBtn','importSeriesBtn','importSeriesInput','episodeList','episodeCount','newEpisodeBtn','duplicateEpisodeBtn','moveEpisodeUpBtn','moveEpisodeDownBtn','episodeTitle','episodeNumber','seriesName','generationNotice','renderVersionSelect','fitPreview','importRenderBtn','importRenderInput','panelCountSelect','soundEffectMode','panelCountInfo'].map(id => [id, document.getElementById(id)]));
    let taskStorage; try { taskStorage = window.localStorage; } catch (_) {}
    this.tasks = new window.TaskInbox({storage:taskStorage});
    this.tasks.setLanguage(this.lang);
    this.tasks.bind(item => this.openTaskResult(item));
    this.bindSeriesEvents();
    this.showEditorTab('episode');
    this.boot();
  }

  async api(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(data.detail)
        ? data.detail.map(item => (typeof item === 'string' ? item : item?.msg || JSON.stringify(item))).join('; ')
        : (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data));
      const error = new Error(detail);
      error.status = response.status;
      throw error;
    }
    return data;
  }
  json(method, body) { return {method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)}; }
  episode() { return this.project?.episodes.find(e => e.id === this.activeEpisodeId); }
  activeTasks() { return this.runningTasks || (this.runningTasks = new Map()); }
  episodeTasks(episodeId = this.activeEpisodeId, kind = null) {
    return [...this.activeTasks().values()].filter(t => t.episodeId === episodeId && (!kind || t.kind === kind));
  }
  episodeStarting(episodeId = this.activeEpisodeId, kind = null) {
    return this.episodeTasks(episodeId, kind).some(t => t.starting && !Number.isInteger(t.panelIndex));
  }
  panelBusy(episodeId = this.activeEpisodeId, panelIndex) {
    return this.episodeTasks(episodeId, 'comic').some(t => t.panelIndex === panelIndex);
  }
  busy() { return this.activeTasks().size > 0 || !!this.isGeneratingScript || !!this.isGeneratingComic; }
  pageBusy(episodeId = this.activeEpisodeId) {
    if (this.activeTasks().size > 0) return this.episodeTasks(episodeId).length > 0;
    return this.busy() && (!this.busyEpisodeId || this.busyEpisodeId === episodeId);
  }
  say(message) { this.ui.generationNotice.textContent = message; }
  taskContext() {
    return {projectId:this.project?.id, projectName:this.project?.name, episodeId:this.activeEpisodeId, episodeTitle:this.episode()?.title};
  }
  async openTaskResult(item) {
    if (this.busy() && this.project?.id !== item.projectId) {this.say(this.t('working'));return;}
    if (!(await this.flushSave())) return;
    if (this.project?.id !== item.projectId) await this.openSeries(item.projectId);
    if (this.project?.id !== item.projectId || !this.project.episodes.some(e => e.id === item.episodeId)) return;
    this.switchEpisode(item.episodeId);
    this.showEditorTab(['script','comic','artwork'].includes(item.kind) && this.currentScript ? 'storyboard' : 'episode');
    this.tasks.setOpen(false);
  }

  async boot() {
    try {
      await this.refreshLibrary();
      let id = localStorage.getItem('koma_active_series');
      if (!this.library.some(p => p.id === id)) id = this.library[0]?.id;
      if (!id) return await this.newSeries();
      await this.openSeries(id, true);
    } catch (error) { this.ui.saveState.textContent = this.t('save_error') + ' ' + error.message; }
  }
  async refreshLibrary() {
    this.library = await this.api('/api/series');
    this.ui.seriesSelect.replaceChildren(...this.library.map(p => new Option(p.name, p.id)));
    if (this.project) this.ui.seriesSelect.value = this.project.id;
  }
  async newSeries() {
    if (this.busy() || !(await this.flushSave())) return;
    try {
      const project = await this.api('/api/series', this.json('POST', {name:this.t('untitled'), characters:[], style:'realistic_bw', layout:'grid', episodes:[this.blankEpisode(1)]}));
      await this.refreshLibrary();
      this.installProject(project);
      this.showEditorTab('episode');
    } catch (error) { this.say(error.message); }
  }
  async deleteSeries() {
    if (!this.project || this.busy()) return;
    const id = this.project.id, name = this.project.name;
    const msg = this.lang === 'zh'
      ? `确定永久删除整部作品「${name}」吗？\n\n这会清除本作品的角色库、全部剧集分镜和历史成稿，无法撤销（如需留档请先点击「导出备份」）。`
      : `Permanently delete the entire series "${name}"?\n\nThis removes all characters, episodes, and renders in this work and cannot be undone (export a backup first if needed).`;
    if (!confirm(msg)) return;
    clearTimeout(this.saveTimer);
    this.changeCounter = this.savedCounter;
    try {
      await this.api('/api/series/' + encodeURIComponent(id), {method:'DELETE'});
      if (localStorage.getItem('koma_active_series') === id) localStorage.removeItem('koma_active_series');
      this.project = null;
      await this.refreshLibrary();
      if (this.library.length) {
        await this.openSeries(this.library[0].id, true);
      } else {
        await this.newSeries();
      }
    } catch (error) {
      this.say(error.message);
    }
  }
  installProject(project) {
    if(this.busy() && this.project && project.id!==this.project.id){this.say(this.t('working'));return;}
    clearTimeout(this.saveTimer);
    if (project && 'deleted_episodes' in project) delete project.deleted_episodes;
    this.project = project;
    this.conflicted = false;
    this.changeCounter = this.savedCounter = 0;
    this.activeEpisodeId = project.episodes[0].id;
    localStorage.setItem('koma_active_series', project.id);
    this.ui.seriesSelect.value = project.id;
    this.ui.seriesName.value = project.name;
    this.characters = project.characters;
    this.el.styleSelect.value = project.style;
    this.el.layoutSelect.value = project.layout;
    this.renderCharacters();
    this.renderEpisode();
    this.ui.saveState.textContent = this.t('saved');
  }
  async openSeries(id, initial = false) {
    if (this.busy() || (!initial && !(await this.flushSave()))) {
      if (this.project) this.ui.seriesSelect.value = this.project.id;
      return;
    }
    try { this.installProject(await this.api('/api/series/' + encodeURIComponent(id))); }
    catch (error) { this.say(error.message); }
  }
  blankEpisode(number) {
    return {id:crypto.randomUUID(), title:this.lang === 'zh' ? `第 ${number} 集` : `Episode ${number}`, panel_count:8, sound_effect_mode:'auto', idea:'', ending:'', script:null, renders:[], selected_render_id:null, use_previous_image:true};
  }
  async newEpisode(duplicate = false) {
    if (!this.project) return;
    if (this.project.episodes.length >= 100) return this.say(this.t('max_episodes'));
    this.capture();
    const episode = duplicate ? structuredClone(this.episode()) : this.blankEpisode(this.project.episodes.length + 1);
    if (duplicate) { episode.id = crypto.randomUUID(); episode.title += this.lang === 'zh' ? '（副本）' : ' (copy)'; }
    this.project.episodes.push(episode);
    this.activeEpisodeId = episode.id;
    this.renderEpisode();
    this.showEditorTab('episode');
    this.markDirty();
    await this.flushSave();
  }
  switchEpisode(id) {
    if (id === this.activeEpisodeId || !this.project?.episodes.some(e=>e.id===id)) return;
    this.capture();
    this.activeEpisodeId = id;
    this.renderEpisode();
    this.showEditorTab('episode');
  }
  renderEpisodeOrderControls() {
    const index = this.project?.episodes.findIndex(e => e.id === this.activeEpisodeId) ?? -1;
    const blocked = index < 0 || this.busy() || this.conflicted || this.episodeMutationPending || this.episodeReorderPending;
    if (this.ui?.moveEpisodeUpBtn) {
      this.ui.moveEpisodeUpBtn.disabled = !!blocked || index === 0;
      this.ui.moveEpisodeDownBtn.disabled = !!blocked || index === this.project.episodes.length - 1;
      const title = this.busy() ? this.t('episode_order_busy') : this.episode()?.title || '';
      this.ui.moveEpisodeUpBtn.title = title;
      this.ui.moveEpisodeDownBtn.title = title;
    }
  }
  async moveEpisode(direction) {
    if (!this.project || this.busy() || this.conflicted || this.episodeMutationPending || this.episodeReorderPending || ![-1, 1].includes(direction)) return;
    const project = this.project;
    const episodeId = this.activeEpisodeId;
    const index = project.episodes.findIndex(e => e.id === episodeId);
    const target = index + direction;
    if (index < 0 || target < 0 || target >= project.episodes.length) return;
    this.capture();
    this.episodeReorderPending = true;
    try {
      const [episode] = project.episodes.splice(index, 1);
      project.episodes.splice(target, 0, episode);
      this.markDirty();
      this.renderEpisodeList();
      const saved = await this.flushSave();
      if (this.project === project && this.activeEpisodeId === episodeId) {
        this.say(saved ? this.t('episode_moved').replace('{position}', target + 1) : this.t('save_error'));
      }
    } catch (error) {
      this.say(error.message);
    } finally {
      this.episodeReorderPending = false;
      this.renderEpisodeOrderControls();
    }
  }
  renderEpisodeList() {
    this.renderEpisodeOrderControls();
    if (!this.project) return;
    this.ui.episodeCount.textContent = String(this.project.episodes.length);
    const list=this.ui.episodeList, scrollTop=list.scrollTop, scrollLeft=list.scrollLeft;
    this.ui.episodeList.replaceChildren(...this.project.episodes.map((episode, index) => {
      const button = document.createElement('button');
      button.className = 'episode-item' + (episode.id === this.activeEpisodeId ? ' active' : '');
      button.disabled = false;
      button.setAttribute('aria-current', episode.id === this.activeEpisodeId ? 'true' : 'false');
      const number = document.createElement('span'); number.className = 'episode-index'; number.textContent = String(index + 1).padStart(2, '0');
      const label = document.createElement('span'); label.className = 'episode-label'; label.textContent = episode.title;
      const state = document.createElement('small');
      const count = this.episodeTasks(episode.id).length;
      state.textContent = count ? (this.lang==='zh'?`出图/处理中 (${count})…`:`Running (${count})…`) : this.t(episode.renders.some(v => ['success','imported'].includes(v.result.status)) ? 'ready' : episode.renders.length ? 'preview_state' : 'draft');
      label.append(document.createElement('br'), state);
      button.append(number, label); button.onclick = () => this.switchEpisode(episode.id);
      return button;
    }));
    if(Number.isFinite(scrollTop))list.scrollTop=scrollTop;
    if(Number.isFinite(scrollLeft))list.scrollLeft=scrollLeft;
    this.updateEpisodeFolio();
  }
  updateEpisodeFolio() {
    const episode=this.episode();
    if(!episode||!this.project)return;
    const number=String(this.project.episodes.indexOf(episode)+1).padStart(2,'0');
    const chapter=this.project.chapters?.find(c=>c.id===episode.chapter_id);
    if(this.ui.episodeNumber)this.ui.episodeNumber.textContent=`EP. ${number}${chapter?.title?' · '+chapter.title:''}`;
    const plate=typeof document?.getElementById==='function'?document.getElementById('plateFolio'):null;
    if(plate)plate.textContent=`PLATE ${number}`;
  }
  fitEpisodeTitle() {
    const title=this.ui?.episodeTitle;
    if(!title?.style||!title.offsetWidth)return;
    title.style.height='auto';
    title.style.height=`${title.scrollHeight}px`;
  }
  renderEpisode() {
    const episode = this.episode();
    if (!episode) return;
    this.ui.episodeTitle.value = episode.title;
    this.ui.panelCountSelect.value = String(episode.panel_count || episode.script?.panels.length || 4);
    this.ui.soundEffectMode.value = episode.sound_effect_mode || 'auto';
    this.el.storyIdeaInput.value = episode.idea;
    this.currentScript = episode.script;
    this.currentComicResult = episode.renders.find(v => v.id === episode.selected_render_id)?.result || null;
    this.el.storyboardList.replaceChildren();
    if (this.currentScript) this.renderStoryboard();
    this.renderEpisodeList(); this.renderVersions(); this.renderPreview(); this.updatePanelCountInfo();
    this.say(this.currentScript?.source === 'demo' ? this.t('demo_script') : '');
    this.showEditorTab(this.editorTab);
    this.refreshBusyUI();
  }
  renderVersions() {
    const episode = this.episode();
    const options = episode.renders.map((v, index) => {
      const date = new Date(v.created_at);
      const validDate = !Number.isNaN(date.getTime());
      const kind = v.result.status === 'imported' ? this.t('imported_render') : v.result.status !== 'success' ? this.t('preview_state') : '';
      const time = validDate ? date.toLocaleTimeString(this.lang === 'zh' ? 'zh-CN' : 'en-GB', {hour:'2-digit', minute:'2-digit'}) : '';
      const option = new Option([`V${index + 1}`, kind || time].filter(Boolean).join(' · '), v.id);
      option.title = [`V${index + 1}`, v.model, validDate ? date.toLocaleString(this.lang === 'zh' ? 'zh-CN' : 'en-GB') : ''].filter(Boolean).join(' · ');
      return option;
    });
    this.ui.renderVersionSelect.replaceChildren(...(options.length ? options : [new Option(this.t('no_versions'),'')]));
    this.ui.renderVersionSelect.value = episode.selected_render_id || '';
    const selected = episode.renders.find(v => v.id === episode.selected_render_id);
    this.ui.renderVersionSelect.title = options.find(option => option.value === episode.selected_render_id)?.title || this.t('no_versions');
    if (typeof document?.getElementById === 'function') {
      const details = document.getElementById('renderDetails'), info = document.getElementById('renderModelInfo');
      if (details) details.hidden = !selected;
      if (info) info.textContent = selected ? options.find(option => option.value === selected.id)?.title || '' : '';
    }
    const delBtn = typeof document?.getElementById === 'function' ? document.getElementById('deleteVersionBtn') : null;
    if (delBtn) { delBtn.hidden = !episode.renders.length; delBtn.disabled = !episode.selected_render_id || this.episodeTasks(episode.id, 'comic').length > 0; }
    const pruneBtn = typeof document?.getElementById === 'function' ? document.getElementById('pruneVersionsBtn') : null;
    if (pruneBtn) {
      const extra = Math.max(0, episode.renders.length - 1);
      pruneBtn.hidden = extra <= 0;
      pruneBtn.disabled = extra <= 0 || this.episodeTasks(episode.id, 'comic').length > 0;
      pruneBtn.textContent = this.lang === 'zh' ? `仅保留本版（清理 ${extra} 版）` : `🧹 Keep selected (-${extra})`;
    }
    const pruneProjBtn = typeof document?.getElementById === 'function' ? document.getElementById('pruneProjectBtn') : null;
    if (pruneProjBtn && this.project) {
      const totalExtra = this.project.episodes.reduce((acc, ep) => acc + Math.max(0, (ep.renders?.length || 0) - (ep.selected_render_id ? 1 : 0)), 0);
      pruneProjBtn.textContent = totalExtra > 0
        ? (this.lang === 'zh' ? `清理旧版（${totalExtra}）` : `🗜️ Prune old (${totalExtra})`)
        : this.t('prune_project');
      pruneProjBtn.disabled = this.busy() || totalExtra === 0;
    }
  }
  renderInUse(episodeId, renderId) {
    if (!this.project) return false;
    const refs = [this.project.style_reference, ...(this.project.chapters || []).flatMap(c => [c.identity_reference, ...(c.approved_designs || []).map(d => d.source)])];
    return refs.some(r => r && r.episode_id === episodeId && r.render_id === renderId);
  }
  getAutoPruneMode() {
    if (['keep_prev', 'replace', 'keep_all'].includes(this.autoPruneMode)) return this.autoPruneMode;
    let stored = '';
    try { stored = window?.localStorage?.getItem?.('koma_auto_prune_mode') || ''; } catch (_) {}
    const mode = ['keep_prev', 'replace', 'keep_all'].includes(stored) ? stored : 'keep_prev';
    this.autoPruneMode = mode;
    return mode;
  }
  setAutoPruneMode(mode) {
    const valid = ['keep_prev', 'replace', 'keep_all'].includes(mode) ? mode : 'keep_prev';
    this.autoPruneMode = valid;
    try { window?.localStorage?.setItem?.('koma_auto_prune_mode', valid); } catch (_) {}
    const sel = typeof document?.getElementById === 'function' ? document.getElementById('autoPruneSelect') : null;
    if (sel) sel.value = valid;
  }
  canAddRenderVersion(episode) {
    const renders = episode?.renders || [];
    const pending = this.episodeTasks(episode?.id, 'comic').length;
    const mode = this.getAutoPruneMode();
    if (mode === 'keep_all') return renders.length + pending < 20;
    const inUseCount = renders.filter(v => this.renderInUse(episode.id, v.id)).length;
    const retainedOld = Math.min(renders.length, (mode === 'keep_prev' ? 1 : 0) + inUseCount);
    return retainedOld + pending < 20;
  }
  commitNewRender(episode, version) {
    const prevSelectedId = episode.selected_render_id;
    const prevRender = (episode.renders || []).find(v => v.id === prevSelectedId);
    episode.renders.push(version);
    episode.selected_render_id = version.id;
    const mode = this.getAutoPruneMode();
    if (mode === 'keep_all') return 0;
    const keepIds = new Set([version.id]);
    for (const v of episode.renders) {
      if (this.renderInUse(episode.id, v.id)) keepIds.add(v.id);
    }
    const keepPrevBackup = mode === 'keep_prev' && prevSelectedId && prevRender
      && (prevRender.result?.status !== 'demo_preview' || version.result?.status === 'demo_preview');
    if (keepPrevBackup) keepIds.add(prevSelectedId);
    const removed = episode.renders.filter(v => !keepIds.has(v.id)).length;
    if (removed > 0) {
      episode.renders = episode.renders.filter(v => keepIds.has(v.id));
      if (episode.base_render_id && !keepIds.has(episode.base_render_id)) episode.base_render_id = null;
    }
    return removed;
  }
  async deleteCurrentVersion() {
    const episode = this.episode();
    if (!this.project || !episode || !episode.renders.length || this.episodeTasks(episode.id, 'comic').length) return;
    const targetId = episode.selected_render_id || episode.renders.at(-1)?.id;
    const idx = episode.renders.findIndex(v => v.id === targetId);
    if (idx < 0) return;
    if (this.renderInUse(episode.id, targetId)) return this.say(this.lang === 'zh' ? '该版本正被参考引用，无法删除。' : 'Version is referenced and cannot be deleted.');
    if (!confirm(this.lang === 'zh' ? `确定删除当前选中的 V${idx + 1} 成稿版本吗？删除后可大幅释放保存空间。` : `Delete render V${idx + 1}?`)) return;
    episode.renders.splice(idx, 1);
    if (episode.base_render_id === targetId) episode.base_render_id = null;
    const next = episode.renders[Math.min(idx, episode.renders.length - 1)] || null;
    episode.selected_render_id = next?.id || null;
    this.currentComicResult = next?.result || null;
    this.renderVersions(); this.renderPreview(); if (this.currentScript) this.renderStoryboard(); this.renderEpisodeList();
    this.markDirty();
    const ok = await this.flushSave();
    this.say(ok ? (this.lang === 'zh' ? '已删除该版本并保存到本机。' : 'Version deleted and saved.') : this.t('save_error'));
  }
  async pruneEpisodeVersions() {
    const episode = this.episode();
    if (!this.project || !episode || episode.renders.length <= 1 || this.episodeTasks(episode.id, 'comic').length) return;
    const keepId = episode.selected_render_id || episode.renders.at(-1)?.id;
    const removable = episode.renders.filter(v => v.id !== keepId && !this.renderInUse(episode.id, v.id));
    if (!removable.length) return;
    if (!confirm(this.lang === 'zh' ? `确定清理本集未选中的 ${removable.length} 个历史版本，仅保留当前展示版本吗？` : `Delete ${removable.length} unselected versions from this episode?`)) return;
    const keepSet = new Set([keepId, ...episode.renders.filter(v => this.renderInUse(episode.id, v.id)).map(v => v.id)]);
    episode.renders = episode.renders.filter(v => keepSet.has(v.id));
    if (episode.base_render_id && !keepSet.has(episode.base_render_id)) episode.base_render_id = null;
    this.renderVersions(); this.renderPreview(); this.renderEpisodeList();
    this.markDirty();
    const ok = await this.flushSave();
    this.say(ok ? (this.lang === 'zh' ? `已清理 ${removable.length} 个旧版本，作品体积已大幅瘦身！` : `Pruned ${removable.length} old versions.`) : this.t('save_error'));
  }
  async pruneProjectVersions() {
    if (!this.project || this.busy()) return;
    const targets = [];
    for (const ep of this.project.episodes) {
      if (!ep.renders?.length) continue;
      const keepId = ep.selected_render_id || ep.renders.at(-1)?.id;
      for (const v of ep.renders) {
        if (v.id !== keepId && !this.renderInUse(ep.id, v.id)) targets.push({ ep, id: v.id });
      }
    }
    if (!targets.length) return this.say(this.lang === 'zh' ? '各集均已仅保留当前版本，无需清理。' : 'No unselected versions to prune.');
    if (!confirm(this.lang === 'zh' ? `将清理全作 ${targets.length} 个未选中的历史版本（每集当前选中成稿完整保留）。确定瘦身并保存吗？` : `Remove ${targets.length} unselected versions across the entire series (current selected artwork per episode is preserved)?`)) return;
    for (const ep of this.project.episodes) {
      if (!ep.renders?.length) continue;
      const keepId = ep.selected_render_id || ep.renders.at(-1)?.id;
      const keepSet = new Set([keepId, ...ep.renders.filter(v => this.renderInUse(ep.id, v.id)).map(v => v.id)]);
      ep.renders = ep.renders.filter(v => keepSet.has(v.id));
      ep.selected_render_id = keepId;
      if (ep.base_render_id && !keepSet.has(ep.base_render_id)) ep.base_render_id = null;
    }
    const cur = this.episode();
    this.currentComicResult = cur?.renders.find(v => v.id === cur.selected_render_id)?.result || null;
    this.renderVersions(); this.renderPreview(); if (this.currentScript) this.renderStoryboard(); this.renderEpisodeList();
    this.markDirty();
    const ok = await this.flushSave();
    this.say(ok ? (this.lang === 'zh' ? `全作瘦身完成，共清理 ${targets.length} 个历史废版并保存到本机！` : `Pruned ${targets.length} versions across the series.`) : this.t('save_error'));
  }
  liveProgressMap() { return this.livePanelProgress || (this.livePanelProgress = new Map()); }
  renderPreview() {
    this.el.canvasViewport.replaceChildren();
    const evidence = document.getElementById('referenceEvidence');
    if (evidence) {
      const manifest = this.currentComicResult?.reference_manifest || [];
      const cast = manifest.filter(item => item.kind === 'character');
      const faces = manifest.filter(item => item.kind === 'identity' && item.usage === 'primary_face');
      evidence.hidden = !this.currentComicResult;
      evidence.textContent = manifest.length
        ? (this.lang === 'zh' ? '角色参考：' : 'Cast references: ') + ([...new Set(cast.map(item => item.character_name))].join('、') || (this.lang === 'zh' ? '无角色照片' : 'No cast photos')) + (faces.length ? (this.lang==='zh'?'；人脸基准：':'; Face anchors: ')+[...new Set(faces.map(item=>item.character_name))].join('、') : '')
        : (this.lang === 'zh' ? '此版本没有参考记录。' : 'No reference details recorded for this version.');
      evidence.title = manifest.map(item => `${item.character_name || item.kind}: ${item.image_sha256}`).join('\n');
    }
    const live = this.liveProgressMap().get(this.episode()?.id);
    if (live && typeof document?.createElement === 'function') {
      const wrap = document.createElement('div');
      wrap.className = 'live-panel-progress';
      const banner = document.createElement('p');
      banner.className = 'live-progress-banner' + (live.failed && !live.aborted ? ' is-error' : '');
      if (live.failed && live.aborted) {
        banner.textContent = this.lang === 'zh'
          ? `已手动中断（已画好的 ${live.done} / ${live.count} 格无字原画已保留）。可直接微调设置后点「仅补绘未完成分格」或「放弃预览」。`
          : `Paused (${live.done} / ${live.count} panels kept). Edit settings, then Resume or Discard.`;
      } else if (live.failed) {
        const failedNum = Number.isInteger(live.failedIndex) ? live.failedIndex + 1 : live.done + 1;
        banner.textContent = this.lang === 'zh'
          ? `已完成 ${live.done} / ${live.count} 格无字原画；第 ${failedNum} 格出图失败：${live.errorMsg || '请求失败'}。已完成分格已保留，可直接点击「仅补绘未完成分格」继续。`
          : `Rendered ${live.done} / ${live.count} panels; panel ${failedNum} failed (${live.errorMsg || 'request failed'}). Completed panels are preserved — click Resume below.`;
      } else {
        banner.textContent = live.composing
          ? (this.lang === 'zh' ? `已完成 ${live.done} / ${live.count} 格无字原画，正在拼版与排印高清中文气泡…` : `All ${live.done} panels ready; composing page & typesetting balloons…`)
          : (this.lang === 'zh' ? `正在逐格精绘（已完成 ${live.done} / ${live.count} 格）· 先画好的分格会实时显示在下方：` : `Rendering panels (${live.done} / ${live.count}) — completed panels appear live below:`);
      }
      const grid = document.createElement('div');
      const cols = live.layout === 'vertical' ? 1 : (live.count === 12 ? 3 : 2);
      grid.className = 'live-panel-grid';
      grid.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
      for (let i = 0; i < live.count; i++) {
        const isFailed = Boolean(live.failed && !live.aborted && !live.artworks[i] && live.failedIndex === i);
        const cell = document.createElement('div');
        cell.className = 'live-panel-cell' + (live.artworks[i] ? ' is-ready' : (isFailed ? ' is-failed' : ' is-pending'));
        if (live.artworks[i]) {
          const img = document.createElement('img');
          img.src = live.artworks[i];
          img.alt = `Panel ${i + 1}`;
          const tag = document.createElement('span');
          tag.className = 'live-panel-badge';
          tag.textContent = `#${i + 1} ✓`;
          cell.append(img, tag);
        } else {
          const ph = document.createElement('div');
          ph.className = 'live-panel-placeholder';
          if (isFailed) {
            ph.textContent = this.lang === 'zh' ? `第 ${i + 1} 格\n出图失败` : `Panel ${i + 1}\nFailed`;
          } else if (live.failed) {
            ph.textContent = this.lang === 'zh' ? `第 ${i + 1} 格\n等待补绘` : `Panel ${i + 1}\nQueued`;
          } else {
            ph.textContent = this.lang === 'zh' ? `第 ${i + 1} 格\n精绘中…` : `Panel ${i + 1}\nRendering…`;
          }
          cell.append(ph);
        }
        grid.append(cell);
      }
      wrap.append(banner, grid);
      const actions = document.createElement('div');
      actions.className = 'live-progress-actions';
      if (live.failed) {
        const retryBtn = document.createElement('button');
        retryBtn.type = 'button';
        retryBtn.className = 'btn btn-sm btn-jump-primary';
        retryBtn.textContent = this.lang === 'zh' ? '🔄 仅补绘未完成分格' : '🔄 Resume remaining panels';
        retryBtn.onclick = () => this.retryFailedPanels(live.episodeId || this.episode()?.id);
        const discardBtn = document.createElement('button');
        discardBtn.type = 'button';
        discardBtn.className = 'btn btn-sm';
        discardBtn.textContent = this.lang === 'zh' ? '✖️ 放弃预览' : '✖️ Discard';
        discardBtn.onclick = () => this.discardLiveProgress(live.episodeId || this.episode()?.id);
        actions.append(retryBtn, discardBtn);
      } else {
        const stopBtn = document.createElement('button');
        stopBtn.type = 'button';
        stopBtn.className = 'btn btn-sm btn-cancel-gen';
        stopBtn.textContent = this.lang === 'zh'
          ? (live.done > 0 ? `⏹ 中断继续出图（保留已绘 ${live.done} 格）` : '⏹ 中断生图')
          : (live.done > 0 ? `⏹ Stop (keep ${live.done} panel(s))` : '⏹ Stop');
        stopBtn.onclick = () => this.cancelActiveTasks(live.episodeId || this.episode()?.id);
        actions.append(stopBtn);
      }
      wrap.append(actions);
      this.el.canvasViewport.append(wrap);
    } else if (this.currentComicResult?.image_url) {
      const img = document.createElement('img'); img.src = this.currentComicResult.image_url;
      img.alt = this.episode().title; img.className = 'comic-render-image'; this.el.canvasViewport.append(img);
    } else {
      const message = document.createElement('div'); message.className = 'empty-stage-box';
      const paper = document.createElement('span'); paper.className = 'empty-page-illustration'; paper.setAttribute('aria-hidden', 'true');
      for (let i = 0; i < 3; i++) paper.append(document.createElement('i'));
      const heading = document.createElement('h3'); heading.textContent = this.lang === 'zh' ? '这一集，等你开场' : 'Your next episode starts here';
      const hint = document.createElement('p'); hint.className = 'empty-stage-copy'; hint.textContent = this.lang === 'zh' ? '写下本集故事 → 调整分镜与气泡 → 生成漫画。' : 'Write your story → review the panels → render your comic.';
      message.append(paper, heading, hint); this.el.canvasViewport.append(message);
    }
    this.el.downloadBtn.style.display = this.currentComicResult ? 'inline-flex' : 'none';
    this.el.rerollBtn.style.display = this.currentComicResult && this.currentScript ? 'inline-flex' : 'none';
    if (this.el.reletterComicBtn) {
      const canReletter = !!(this.currentComicResult?.panel_artworks?.length && this.currentScript?.panels?.length === this.currentComicResult.panel_artworks.length);
      this.el.reletterComicBtn.style.display = canReletter ? 'inline-flex' : 'none';
    }
    this.el.copyPromptBtn.style.display = this.currentComicResult?.revised_prompt ? 'inline-flex' : 'none';
  }
  capture() {
    if (!this.project) return;
    this.project.name = this.ui.seriesName.value.trim() || this.t('untitled');
    this.project.characters = this.characters;
    this.project.style = this.el.styleSelect.value || this.project.style;
    this.project.layout = this.el.layoutSelect.value || this.project.layout;
    const episode = this.episode();
    episode.title = this.ui.episodeTitle.value.trim() || (this.lang === 'zh' ? '未命名集' : 'Untitled episode');
    episode.idea = this.el.storyIdeaInput.value;
    episode.panel_count = Number(this.ui.panelCountSelect.value);
    episode.sound_effect_mode = this.ui.soundEffectMode.value;
    episode.script = this.currentScript;
    this.updateEpisodeFolio();
  }
  markDirty() {
    if (!this.project) return;
    this.capture(); this.changeCounter++;
    this.ui.saveState.textContent = this.t(this.conflicted ? 'conflict' : 'unsaved');
    clearTimeout(this.saveTimer);
    if (!this.conflicted) this.saveTimer = setTimeout(() => this.flushSave(), 600);
  }
  async flushSave() {
    clearTimeout(this.saveTimer);
    if (!this.project) return true;
    if (this.conflicted) return false;
    if (this.saving) return this.saving;
    const task = this.savedCounter < this.changeCounter ? this.tasks?.start('save',this.taskContext(),'save:' + this.project.id) : null;
    this.tasks?.update(task,'saving');
    this.saving = (async () => {
      while (this.savedCounter < this.changeCounter) {
        this.capture();
        const version = this.changeCounter;
        const targetId = this.project.id;
        this.ui.saveState.textContent = this.t('saving');
        try {
          const saved = await this.api('/api/series/' + targetId, this.json('PUT', this.project));
          this.project.revision = saved.revision;
          this.project.updated_at = saved.updated_at;
          this.savedCounter = version;
        } catch (error) {
          this.conflicted = error.status === 409;
          this.ui.saveState.textContent = this.conflicted
            ? this.t('conflict')
            : (error?.message ? `${this.lang === 'zh' ? '保存失败：' : 'Save failed: '}${error.message}` : this.t('save_error'));
          this.ui.saveState.title = error?.message || '';
          if (!this.conflicted && error?.message) {
            this.say?.(this.lang === 'zh' ? `保存失败：${error.message}` : `Save failed: ${error.message}`);
          }
          this.tasks?.finish(task,'error',this.conflicted ? 'conflict' : 'save_failed',error.status);
          return false;
        }
      }
      this.ui.saveState.textContent = this.t('saved');
      this.ui.saveState.title = '';
      this.tasks?.finish(task,'success','saved');
      const option = [...this.ui.seriesSelect.options].find(o => o.value === this.project.id);
      if (option) option.textContent = this.project.name;
      return true;
    })();
    try { return await this.saving; } finally { this.saving = null; }
  }
  async saveCopy() {
    if (!this.project || this.busy()) return;
    if (this.saving) await this.saving;
    this.capture();
    const task = this.tasks?.start('copy',this.taskContext());
    this.tasks?.update(task,'importing');
    try {
      const snapshot = structuredClone(this.project); snapshot.name += this.lang === 'zh' ? '（副本）' : ' (copy)';
      const copy = await this.api('/api/series/import', this.json('POST', {schema_version:1,project:snapshot}));
      await this.refreshLibrary(); this.installProject(copy);
      this.tasks?.link(task,this.taskContext());
      this.tasks?.finish(task,'success','done');
    } catch (error) { this.say(error.message);this.tasks?.finish(task,'error','failed',error.status); }
  }
  exportBackup() {
    if (!this.project) return;
    this.capture();
    const task = this.tasks?.start('export',this.taskContext());
    this.tasks?.update(task,'exporting');
    try {
    const blob = new Blob([JSON.stringify({schema_version:1,project:this.project},null,2)],{type:'application/json'});
    const url = URL.createObjectURL(blob); const a = document.createElement('a');
    a.href = url; a.download = `${this.project.name.replace(/[/\\:*?"<>|]/g,'_')}.koma.json`; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    this.tasks?.finish(task,'success','exported');
    } catch (error) { this.say(error.message);this.tasks?.finish(task,'error','failed'); }
  }
  async importRender(file) {
    if (!file || !this.project || this.busy()) return;
    if (this.episode().renders.length >= 20) return this.say(this.t('full_episode'));
    if (!['image/png','image/jpeg','image/webp','image/gif'].includes(file.type) || file.size > 16 * 1024 * 1024) return this.say(this.lang === 'zh' ? '成稿须为小于 16 MB 的 PNG、JPEG、WebP 或 GIF。' : 'Artwork must be a PNG, JPEG, WebP or GIF below 16 MB.');
    const projectId = this.project.id, episodeId = this.activeEpisodeId;
    const task = this.tasks?.start('artwork',this.taskContext());
    this.tasks?.update(task,'reading');
    const reader = new FileReader();
    reader.onload = async () => {
      if (this.project.id !== projectId) {this.tasks?.finish(task,'error','failed');return;}
      try {
      const episode = this.project.episodes.find(e => e.id === episodeId);
      const version = {id:crypto.randomUUID(),created_at:new Date().toISOString(),model:this.t('imported_render'),platform:'local',result:{status:'imported',image_url:reader.result,revised_prompt:'',panels_meta:[]}};
      episode.renders.push(version); episode.selected_render_id = version.id;
      if (episodeId === this.activeEpisodeId) {this.currentComicResult = version.result;this.renderVersions();this.renderPreview();}
      this.renderEpisodeList();this.markDirty();this.tasks?.update(task,'saving');
      const saved = await this.flushSave();
      this.tasks?.finish(task,saved ? 'success' : 'error',saved ? 'done' : 'result_unsaved');
      } catch (error) {this.say(error.message);this.tasks?.finish(task,'error','failed');}
    };
    reader.onerror = reader.onabort = () => {this.tasks?.finish(task,'error','failed');this.say(this.t('import_error'));};
    reader.readAsDataURL(file);
    this.ui.importRenderInput.value = '';
  }
  async importBackup(file) {
    if (!file || this.busy() || !(await this.flushSave())) return;
    if (file.size > 1024 * 1024 * 1024) return this.say(this.t('import_error') + ' (1 GB limit)');
    const task = this.tasks?.start('import');
    this.tasks?.update(task,'reading');
    try {
      const backup = JSON.parse(await file.text());
      this.tasks?.update(task,'importing');
      const project = await this.api('/api/series/import', this.json('POST', backup));
      await this.refreshLibrary(); this.installProject(project); this.say(this.t('restored'));
      this.tasks?.link(task,this.taskContext());
      this.tasks?.finish(task,'success','done');
    } catch (error) { this.say(this.t('import_error') + ' ' + error.message);this.tasks?.finish(task,'error','failed',error.status); }
    finally { this.ui.importSeriesInput.value = ''; }
  }
  showEditorTab(tab) {
    if (tab === 'storyboard' && !this.currentScript) tab = 'episode';
    const changed = this.editorTab !== tab;
    this.editorTab = tab;
    document.querySelectorAll('[data-editor-pane]').forEach(node => {
      node.hidden = node.dataset.editorPane !== tab || (node.id === 'scriptReviewCard' && !this.currentScript);
      if (node.id === 'scriptReviewCard') node.style.display = node.hidden ? 'none' : 'block';
    });
    document.querySelectorAll('[data-editor-tab]').forEach(button => {
      button.disabled = button.dataset.editorTab === 'storyboard' && !this.currentScript;
      button.classList.toggle('active',button.dataset.editorTab === tab);
      button.setAttribute('aria-selected',String(button.dataset.editorTab === tab));
    });
    if (changed) {
      const editor = document.querySelector?.('.studio-left');
      if (editor) editor.scrollTop = 0;
    }
    if(tab==='episode')this.fitEpisodeTitle();
  }
  syncTaskFlags() {
    const tasks = [...this.activeTasks().values()];
    this.isGeneratingScript = tasks.some(t => t.kind === 'script');
    this.isGeneratingComic = tasks.some(t => t.kind === 'comic');
    this.busyEpisodeId = tasks.at(-1)?.episodeId || null;
  }
  beginTask(kind, episodeId, meta = {}) {
    const token = Symbol(kind);
    const controller = typeof AbortController === 'function' ? new AbortController() : null;
    this.activeTasks().set(token, { kind, episodeId, starting: true, controller, aborted: false, ...meta });
    this.syncTaskFlags();
    this.refreshBusyUI();
    return token;
  }
  taskSignal(token) { return this.activeTasks().get(token)?.controller?.signal || null; }
  isTaskAborted(token, error = null) {
    return Boolean(this.activeTasks().get(token)?.aborted || this.taskSignal(token)?.aborted || error?.name === 'AbortError');
  }
  cancelActiveTasks(episodeId = null) {
    let cancelled = 0;
    for (const entry of this.activeTasks().values()) {
      if (episodeId && entry.episodeId !== episodeId) continue;
      entry.aborted = true;
      try { entry.controller?.abort(); } catch (_) {}
      cancelled += 1;
    }
    if (!cancelled && typeof this.cancelCoverTask === 'function') this.cancelCoverTask();
    return cancelled;
  }
  markTaskWaiting(token) {
    const entry = this.activeTasks().get(token);
    if (entry) { entry.starting = false; this.refreshBusyUI(); }
  }
  endTask(token) {
    this.activeTasks().delete(token);
    this.syncTaskFlags();
    this.refreshBusyUI();
  }
  setBusy(kind, value) {
    if(value&&!this.busy())this.busyEpisodeId=this.activeEpisodeId;
    this[kind === 'script' ? 'isGeneratingScript' : 'isGeneratingComic'] = value;
    if(!this.busy())this.busyEpisodeId=null;
    this.refreshBusyUI();
  }
  refreshBusyUI() {
    const locked=this.pageBusy(),busy=this.busy();
    const scriptBusyHere=this.episodeTasks(this.activeEpisodeId,'script').length>0;
    const comicCountHere=this.episodeTasks(this.activeEpisodeId,'comic').length;
    const comicStartingHere=this.episodeStarting(this.activeEpisodeId,'comic');
    if (typeof document.querySelectorAll === 'function') {
      document.querySelectorAll('[data-editor-pane="episode"] input,[data-editor-pane="episode"] textarea,[data-editor-pane="episode"] select,[data-editor-pane="episode"] button,#scriptReviewCard input,#scriptReviewCard textarea,#scriptReviewCard select,#scriptReviewCard button').forEach(el=>el.disabled=locked);
      document.querySelectorAll('[data-editor-pane="bible"] input,[data-editor-pane="bible"] textarea,[data-editor-pane="bible"] select,[data-editor-pane="bible"] button,#styleSelect,#layoutSelect,#seriesSelect,#newSeriesBtn,#deleteSeriesBtn,#importSeriesBtn,#saveCopyBtn,#importRenderBtn').forEach(el=>el.disabled=busy);
      document.querySelectorAll('[data-add-bubble]').forEach(button=>button.disabled=locked||this.currentScript?.panels[Number(button.dataset.addBubble)]?.bubbles?.length>=6);
    }
    if (this.el?.genScriptBtn) {
      this.el.genScriptBtn.disabled=locked;
      const blockComic=!this.currentScript||scriptBusyHere||comicStartingHere;
      this.el.genComicBtn.disabled=blockComic;
      this.el.rerollBtn.disabled=blockComic;
      if (this.el.reletterComicBtn) this.el.reletterComicBtn.disabled = blockComic || !this.currentComicResult?.panel_artworks?.length;
      if (typeof document.querySelectorAll === 'function') {
        document.querySelectorAll('[data-reroll-panel]').forEach(btn => {
          const pIdx = Number(btn.dataset.rerollPanel);
          const isRerolling = this.panelBusy(this.activeEpisodeId, pIdx);
          btn.disabled = scriptBusyHere || comicStartingHere || isRerolling;
          btn.textContent = isRerolling
            ? (this.lang === 'zh' ? `⏳ 第 ${pIdx + 1} 格重绘中…` : `⏳ Re-rolling #${pIdx + 1}…`)
            : this.t('reroll_panel_btn');
        });
      }
      this.el.genScriptBtn.textContent=scriptBusyHere?this.t('generating_script'):this.t('gen_script_btn');
      this.el.genComicBtn.textContent=comicCountHere?(this.lang==='zh'?`💥 并行再出一版（${comicCountHere} 个出图中…）`:`💥 Render another (${comicCountHere} running…)`):this.t('gen_comic_btn');
      this.el.rerollBtn.textContent=comicCountHere?(this.lang==='zh'?`🎲 并行再抽一版（${comicCountHere} 个出图中）`:`🎲 Re-roll (${comicCountHere} running)`):this.t('reroll_btn');
      const cancelComicBtn = typeof document.getElementById === 'function' ? document.getElementById('cancelComicBtn') : null;
      if (cancelComicBtn) { cancelComicBtn.hidden = !comicCountHere; cancelComicBtn.disabled = !comicCountHere; }
      const cancelStageBtn = typeof document.getElementById === 'function' ? document.getElementById('cancelStageBtn') : null;
      if (cancelStageBtn) { cancelStageBtn.style.display = comicCountHere ? 'inline-flex' : 'none'; cancelStageBtn.disabled = !comicCountHere; }
    }
    const notice=typeof document.getElementById === 'function' ? document.getElementById('backgroundWorkNotice') : null;
    if(notice){
      notice.hidden=!busy;
      const titles=[...new Set([...this.activeTasks().values()].map(t=>this.project?.episodes.find(e=>e.id===t.episodeId)?.title).filter(Boolean))];
      const total=this.activeTasks().size;
      const msg = this.lang==='zh'?`正在处理 ${total} 个任务（${titles.join('、')||'当前作品'}）。如想微调参数，可随时点击右侧「中断生成」。`:`Running ${total} task(s) (${titles.join(', ')||'current work'}). Click Stop to cancel and edit settings.`;
      const textNode = typeof document.getElementById === 'function' ? document.getElementById('backgroundWorkText') : null;
      if (textNode) textNode.textContent = msg;
      else notice.textContent = msg;
      const cancelTaskBtn = typeof document.getElementById === 'function' ? document.getElementById('cancelTaskBtn') : null;
      if (cancelTaskBtn) { cancelTaskBtn.hidden = !busy; cancelTaskBtn.disabled = !busy; }
    }
    if (typeof document.querySelectorAll === 'function') {
      this.renderEpisodeList();
    }
  }
  async generateScript() {
    if (!this.project || this.pageBusy()) return;
    this.capture();
    if (!this.episode().idea.trim()) return this.say(this.lang === 'zh' ? '先写下本集故事。' : 'Write this episode’s idea first.');
    if (this.currentScript && !confirm(this.lang === 'zh' ? '重新编写会替换本集分镜，已有成稿版本会保留。继续吗？' : 'Replace this storyboard? Existing render versions will be kept.')) return;
    const episode=this.episode();
    const payload = structuredClone({panel_count:episode.panel_count || 4, prompt:episode.idea, characters:this.pageCharacters?.() || this.characters, style:this.project.style, language:this.lang, api_key:this.apiKey || undefined, model:this.getTextModel(), platform:this.platform, project_id:this.projectId || undefined, location:this.location});
    const token=this.beginTask('script',episode.id);
    const task = this.tasks?.start('script',this.taskContext());
    const signal = this.taskSignal(token);
    try {
      this.markDirty(); if (!(await this.flushSave())) { this.tasks?.finish(task,'error','save_failed'); return; }
      if (this.isTaskAborted(token)) { this.tasks?.finish(task,'warning','cancelled'); return; }
      this.markTaskWaiting(token);
      if(this.activeEpisodeId===episode.id)this.say('');
      this.tasks?.update(task,'waiting');
      const script = await this.api('/api/script/generate',{...this.json('POST',payload), signal});
      episode.script = script;if(script.source!=='demo')episode.title=script.title;
      if(this.activeEpisodeId===episode.id){this.currentScript=script;if(script.source!=='demo')this.ui.episodeTitle.value=script.title;this.renderStoryboard();this.showEditorTab('storyboard');this.say(script.source==='demo'?this.t('demo_script'):this.t('input_names'));}
      this.renderEpisodeList();
      this.tasks?.update(task,'saving');
      this.markDirty(); const saved = await this.flushSave();
      this.tasks?.finish(task,saved ? (script.source === 'demo' ? 'warning' : 'success') : 'error',saved ? (script.source === 'demo' ? 'demo' : 'done') : 'result_unsaved');
    } catch (error) {
      if (this.isTaskAborted(token, error)) {
        if(this.activeEpisodeId===episode.id)this.say(this.t('cancelled_notice'));
        this.tasks?.finish(task,'warning','cancelled');
      } else {
        if(this.activeEpisodeId===episode.id)this.say(error.message);
        this.tasks?.finish(task,'error','model_error',error.status);
      }
    }
    finally { this.endTask(token); }
  }
  delayMs(ms, signal = null) {
    if (signal?.aborted) {
      const err = new Error('Aborted'); err.name = 'AbortError';
      return Promise.reject(err);
    }
    return new Promise((resolve, reject) => {
      const onAbort = () => {
        clearTimeout(timer);
        const err = new Error('Aborted'); err.name = 'AbortError';
        reject(err);
      };
      const timer = setTimeout(() => {
        if (signal && typeof signal.removeEventListener === 'function') signal.removeEventListener('abort', onAbort);
        resolve();
      }, ms);
      if (signal && typeof signal.addEventListener === 'function') signal.addEventListener('abort', onAbort, { once: true });
    });
  }
  isRateLimitError(error) {
    return Boolean(error && (error.status === 429 || /\b429\b|RESOURCE_EXHAUSTED|Too Many Requests/i.test(String(error.message || ''))));
  }
  async requestPanelWithRetry(payload, onRetry, signal = null) {
    const delays = Array.isArray(this.retryDelays) ? this.retryDelays : [3000, 6000];
    let attempt = 0;
    while (true) {
      if (signal?.aborted) { const err = new Error('Aborted'); err.name = 'AbortError'; throw err; }
      try {
        return await this.api('/api/comic/panel', { ...this.json('POST', payload), signal });
      } catch (error) {
        if (error?.name === 'AbortError' || signal?.aborted) throw error;
        if (attempt >= delays.length || !this.isRateLimitError(error)) throw error;
        const waitMs = delays[attempt];
        attempt += 1;
        if (typeof onRetry === 'function') onRetry(attempt, delays.length, waitMs, error);
        if (waitMs > 0) await this.delayMs(waitMs, signal);
      }
    }
  }
  discardLiveProgress(episodeId = this.activeEpisodeId) {
    if (!episodeId) return;
    this.liveProgressMap().delete(episodeId);
    if (this.activeEpisodeId === episodeId) this.renderPreview();
  }
  async retryFailedPanels(episodeId = this.activeEpisodeId) {
    const episode = this.project?.episodes?.find(e => e.id === episodeId) || this.episode();
    const live = episode ? this.liveProgressMap().get(episode.id) : null;
    if (!this.project || !episode || !live) return;
    if (this.episodeTasks(episode.id, 'script').length || this.episodeStarting(episode.id, 'comic')) return;
    if (!this.canAddRenderVersion(episode)) return this.say(this.t('full_episode'));
    const token = this.beginTask('comic', episode.id);
    const task = this.tasks?.start('comic', this.taskContext());
    return this._runPanelSequence(episode, live, token, task);
  }
  async _runPanelSequence(episode, live, token, task) {
    let currentIdx = -1;
    const signal = this.taskSignal(token);
    try {
      this.markDirty();
      if (!(await this.flushSave())) {
        if (live.done === 0 && this.liveProgressMap().get(episode.id) === live) this.liveProgressMap().delete(episode.id);
        this.tasks?.finish(task, 'error', 'save_failed');
        return;
      }
      if (this.isTaskAborted(token)) {
        if (live.done === 0 && this.liveProgressMap().get(episode.id) === live) this.liveProgressMap().delete(episode.id);
        this.tasks?.finish(task, 'warning', 'cancelled');
        return;
      }
      this.markTaskWaiting(token);
      live.failed = false;
      live.aborted = false;
      live.failedIndex = null;
      live.errorMsg = '';
      this.liveProgressMap().set(episode.id, live);
      if (this.activeEpisodeId === episode.id) {
        this.renderPreview();
        this.say(live.done > 0
          ? (this.lang === 'zh' ? `正在继续补绘未完成分格（已完成 ${live.done} / ${live.count} 格）…` : `Resuming remaining panels (${live.done} / ${live.count})…`)
          : this.t('generating_comic'));
      }
      this.tasks?.update(task, 'waiting', { done: live.done, total: live.count });

      for (let idx = 0; idx < live.count; idx++) {
        if (this.isTaskAborted(token)) { const err = new Error('Aborted'); err.name = 'AbortError'; throw err; }
        if (live.artworks[idx]) continue;
        currentIdx = idx;
        const panelResp = await this.requestPanelWithRetry({
          panel: live.panelsSnapshot[idx],
          page_panels: live.panelsSnapshot,
          characters: live.pageCast,
          aspect_ratio: '4:3',
          ...live.baseCommon,
        }, (attempt, maxAttempts, waitMs) => {
          const secs = Math.max(1, Math.round(waitMs / 1000));
          this.tasks?.update(task, 'waiting', { done: live.done, total: live.count });
          if (this.activeEpisodeId === episode.id) {
            this.say(this.lang === 'zh'
              ? `第 ${idx + 1} 格触发限流（429），${secs} 秒后自动第 ${attempt}/${maxAttempts} 次重试…`
              : `Rate limited on panel ${idx + 1} (429), retrying (${attempt}/${maxAttempts}) in ${secs}s…`);
          }
        }, signal);
        live.artworks[idx] = panelResp.image_url;
        live.updatedPanels[idx] = panelResp.panel_meta || live.panelsSnapshot[idx];
        if (panelResp.status !== 'success') live.allLive = false;
        for (const m of (panelResp.reference_manifest || [])) {
          live.manifests.set(`${m.kind}:${m.usage||''}:${m.character_id}:${m.image_sha256}`, m);
        }
        if (episode.script && Array.isArray(episode.script.panels) && episode.script.panels[idx]) {
          if (panelResp.panel_meta?.scene_description_en && !episode.script.panels[idx].scene_description_en) {
            episode.script.panels[idx].scene_description_en = panelResp.panel_meta.scene_description_en;
          }
          if (panelResp.panel_meta?.shot_type_en && !episode.script.panels[idx].shot_type_en) {
            episode.script.panels[idx].shot_type_en = panelResp.panel_meta.shot_type_en;
          }
        }
        live.done = live.artworks.filter(Boolean).length;
        this.tasks?.update(task, 'waiting', { done: live.done, total: live.count });
        if (this.activeEpisodeId === episode.id) {
          this.renderPreview();
          this.say(this.lang === 'zh'
            ? `正在逐格精绘（已完成 ${live.done} / ${live.count} 格）…`
            : `Rendering panels (${live.done} / ${live.count})…`);
        }
        if (panelResp.status === 'success' && live.done < live.count) {
          const paceMs = this.panelPaceMs ?? 450;
          if (paceMs > 0) await this.delayMs(paceMs, signal);
        }
      }

      if (this.isTaskAborted(token)) { const err = new Error('Aborted'); err.name = 'AbortError'; throw err; }
      live.composing = true;
      this.tasks?.update(task, 'lettering', { done: live.count, total: live.count });
      if (this.activeEpisodeId === episode.id) {
        this.renderPreview();
        this.say(this.lang === 'zh' ? '正在拼版与排印高清对白气泡…' : 'Composing page & typesetting balloons…');
      }
      const result = await this.api('/api/comic/compose', {
        ...this.json('POST', {
          title: episode.title,
          panels: live.updatedPanels,
          panel_artworks: live.artworks,
          layout: live.layout,
          sound_effect_mode: episode.sound_effect_mode || 'auto',
          language: this.lang,
          style: live.baseCommon.style,
          status: live.allLive ? 'success' : 'demo_preview',
          reference_manifest: [...live.manifests.values()],
        }),
        signal,
      });
      if (this.liveProgressMap().get(episode.id) === live) this.liveProgressMap().delete(episode.id);
      const version = {
        id: crypto.randomUUID(),
        created_at: new Date().toISOString(),
        model: live.baseCommon.model,
        platform: live.baseCommon.platform,
        result,
      };
      const pruned = this.commitNewRender(episode, version);
      if (this.activeEpisodeId === episode.id) {
        this.currentComicResult = result;
        this.renderVersions();
        this.renderPreview();
        if (this.currentScript) this.renderStoryboard();
        this.say(result.status === 'success'
          ? (pruned > 0 ? (this.lang === 'zh' ? `已生成最新成稿，并自动清理 ${pruned} 版旧废稿。` : `Rendered new version and auto-pruned ${pruned} old draft(s).`) : '')
          : this.t('demo_image'));
      }
      this.renderEpisodeList();
      this.tasks?.update(task, 'saving');
      this.markDirty();
      const saved = await this.flushSave();
      this.tasks?.finish(task, saved ? (result.status === 'success' ? 'success' : 'warning') : 'error', saved ? (result.status === 'success' ? 'done' : 'demo') : 'result_unsaved');
    } catch (error) {
      const aborted = this.isTaskAborted(token, error);
      if (live.done > 0) {
        live.composing = false;
        live.failed = true;
        live.aborted = aborted;
        live.failedIndex = aborted ? null : (currentIdx >= 0 ? currentIdx : live.artworks.findIndex(item => !item));
        live.errorMsg = aborted ? '' : error.message;
        this.liveProgressMap().set(episode.id, live);
      } else if (this.liveProgressMap().get(episode.id) === live) {
        this.liveProgressMap().delete(episode.id);
      }
      if (this.activeEpisodeId === episode.id) {
        this.renderPreview();
        this.say(aborted ? this.t('cancelled_notice') : error.message);
      }
      this.tasks?.finish(task, aborted ? 'warning' : 'error', aborted ? 'cancelled' : 'model_error', aborted ? null : error.status);
    } finally {
      this.endTask(token);
    }
  }
  async generateComic() {
    const episode=this.episode();
    if (!this.project || !this.currentScript || !episode) return;
    if (this.episodeTasks(episode.id,'script').length || this.episodeStarting(episode.id,'comic')) return;
    if (!this.canAddRenderVersion(episode)) return this.say(this.t('full_episode'));
    this.capture();
    const pageCast = structuredClone(this.pageCharacters?.() || []);
    if (this.characters.some(c => c.image_base64) && pageCast.every(c => !c.image_base64)) {
      const ok = confirm(this.lang === 'zh' ? '本集尚未勾选任何带参考照的角色，确定不传参考照片直接出图吗？' : 'No character reference photos are selected for this episode. Render without reference photos?');
      if (!ok) return;
    }
    const panelsSnapshot = structuredClone(this.currentScript.panels || []);
    const baseCommon = {
      style:this.project.style,
      api_key:this.apiKey || undefined,
      model:this.selectedModel,
      text_model:this.getTextModel(),
      platform:this.platform,
      project_id:this.projectId || undefined,
      location:this.location,
    };
    const token=this.beginTask('comic',episode.id);
    const task = this.tasks?.start('comic',this.taskContext());
    if (panelsSnapshot.length) {
      const live = {
        episodeId: episode.id,
        count: panelsSnapshot.length,
        done: 0,
        artworks: new Array(panelsSnapshot.length),
        updatedPanels: new Array(panelsSnapshot.length),
        panelsSnapshot,
        pageCast,
        baseCommon,
        manifests: new Map(),
        allLive: true,
        layout: this.project.layout,
        composing: false,
        failed: false,
        failedIndex: null,
        errorMsg: '',
      };
      return this._runPanelSequence(episode, live, token, task);
    }
    const legacyPayload = structuredClone({
      title:episode.title, panels:panelsSnapshot, panel_count:panelsSnapshot.length, sound_effect_mode:episode.sound_effect_mode || 'auto', language:this.lang, characters:pageCast, layout:this.project.layout,
      aspect_ratio:this.imageAspectRatio(panelsSnapshot.length,this.project.layout), ...baseCommon,
    });
    const legacySignal = this.taskSignal(token);
    try {
      this.markDirty(); if (!(await this.flushSave())) { this.tasks?.finish(task,'error','save_failed'); return; }
      if (this.isTaskAborted(token)) { this.tasks?.finish(task,'warning','cancelled'); return; }
      this.markTaskWaiting(token);
      if(this.activeEpisodeId===episode.id)this.say(this.t('generating_comic'));
      this.tasks?.update(task,'waiting', null);
      const result = await this.api('/api/comic/generate',{...this.json('POST',legacyPayload), signal: legacySignal});
      const version = {id:crypto.randomUUID(),created_at:new Date().toISOString(),model:baseCommon.model,platform:baseCommon.platform,result};
      const pruned = this.commitNewRender(episode, version);
      if(this.activeEpisodeId===episode.id){this.currentComicResult=result;this.renderVersions();this.renderPreview();if(this.currentScript)this.renderStoryboard();this.say(result.status==='success'?(pruned>0?(this.lang==='zh'?`已生成最新成稿，并自动清理 ${pruned} 版旧废稿。`:`Rendered new version and auto-pruned ${pruned} old draft(s).`):''):this.t('demo_image'));}
      this.renderEpisodeList();
      this.tasks?.update(task,'saving');
      this.markDirty(); const saved = await this.flushSave();
      this.tasks?.finish(task,saved ? (result.status === 'success' ? 'success' : 'warning') : 'error',saved ? (result.status === 'success' ? 'done' : 'demo') : 'result_unsaved');
    } catch (error) {
      if (this.isTaskAborted(token, error)) {
        if(this.activeEpisodeId===episode.id)this.say(this.t('cancelled_notice'));
        this.tasks?.finish(task,'warning','cancelled');
      } else {
        if(this.activeEpisodeId===episode.id)this.say(error.message);
        this.tasks?.finish(task,'error','model_error',error.status);
      }
    } finally {
      this.endTask(token);
    }
  }
  async _serializeEpisodeCompose(episodeId, work) {
    if (!this._composeQueues) this._composeQueues = new Map();
    const prev = this._composeQueues.get(episodeId) || Promise.resolve();
    const next = prev.catch(() => {}).then(() => work());
    this._composeQueues.set(episodeId, next);
    try {
      return await next;
    } finally {
      if (this._composeQueues.get(episodeId) === next) {
        this._composeQueues.delete(episodeId);
      }
    }
  }
  async rerollPanel(panelIndex) {
    const episode = this.episode();
    const baseResult = this.currentComicResult;
    if (!this.project || !this.currentScript || !episode || !baseResult?.panel_artworks?.[panelIndex]) return;
    if (this.episodeTasks(episode.id, 'script').length || this.episodeStarting(episode.id, 'comic') || this.panelBusy(episode.id, panelIndex)) return;
    if (!this.canAddRenderVersion(episode)) return this.say(this.t('full_episode'));
    this.capture();
    const pageCast = structuredClone(this.pageCharacters?.() || []);
    const panelsSnapshot = structuredClone(this.currentScript.panels || []);
    const artworksSnapshot = [...baseResult.panel_artworks];
    const common = {
      style: this.project.style,
      api_key: this.apiKey || undefined,
      model: this.selectedModel,
      text_model: this.getTextModel(),
      platform: this.platform,
      project_id: this.projectId || undefined,
      location: this.location,
    };
    const token = this.beginTask('comic', episode.id, { panelIndex });
    const task = this.tasks?.start('comic', this.taskContext());
    const signal = this.taskSignal(token);
    try {
      this.markTaskWaiting(token);
      if (this.changeCounter > this.savedCounter) {
        if (!(await this.flushSave())) { this.tasks?.finish(task, 'error', 'save_failed'); return; }
      }
      if (this.isTaskAborted(token)) { this.tasks?.finish(task, 'warning', 'cancelled'); return; }
      if (this.activeEpisodeId === episode.id) {
        this.say(this.lang === 'zh' ? `正在重绘第 ${panelIndex + 1} 格（其他格可同时点重绘）…` : `Re-rolling panel ${panelIndex + 1} (other panels stay clickable)…`);
      }
      this.tasks?.update(task, 'waiting');
      const panelResp = await this.requestPanelWithRetry({
        panel: panelsSnapshot[panelIndex],
        page_panels: panelsSnapshot,
        characters: pageCast,
        aspect_ratio: '4:3',
        ...common,
      }, (attempt, maxAttempts, waitMs) => {
        const secs = Math.max(1, Math.round(waitMs / 1000));
        if (this.activeEpisodeId === episode.id) {
          this.say(this.lang === 'zh'
            ? `第 ${panelIndex + 1} 格触发限流（429），${secs} 秒后自动第 ${attempt}/${maxAttempts} 次重试…`
            : `Rate limited on panel ${panelIndex + 1} (429), retrying (${attempt}/${maxAttempts}) in ${secs}s…`);
        }
      }, signal);
      const { composed, pruned } = await this._serializeEpisodeCompose(episode.id, async () => {
        if (this.isTaskAborted(token)) { const err = new Error('Aborted'); err.name = 'AbortError'; throw err; }
        const latestResult = episode.renders.find(v => v.id === episode.selected_render_id)?.result || baseResult;
        const mergedArtworks = [...(latestResult.panel_artworks?.length ? latestResult.panel_artworks : artworksSnapshot)];
        mergedArtworks[panelIndex] = panelResp.image_url;
        const sourcePanels = (this.activeEpisodeId === episode.id ? this.currentScript?.panels : episode.script?.panels) || panelsSnapshot;
        const mergedPanels = structuredClone(sourcePanels);
        if (panelResp.panel_meta && mergedPanels[panelIndex]) {
          mergedPanels[panelIndex] = panelResp.panel_meta;
          if (sourcePanels?.[panelIndex]) {
            if (panelResp.panel_meta.scene_description_en && !sourcePanels[panelIndex].scene_description_en) {
              sourcePanels[panelIndex].scene_description_en = panelResp.panel_meta.scene_description_en;
            }
            if (panelResp.panel_meta.shot_type_en && !sourcePanels[panelIndex].shot_type_en) {
              sourcePanels[panelIndex].shot_type_en = panelResp.panel_meta.shot_type_en;
            }
          }
        }
        const manifests = new Map((latestResult.reference_manifest || baseResult.reference_manifest || []).map(m => [`${m.kind}:${m.usage||''}:${m.character_id}:${m.image_sha256}`, m]));
        for (const m of (panelResp.reference_manifest || [])) {
          manifests.set(`${m.kind}:${m.usage||''}:${m.character_id}:${m.image_sha256}`, m);
        }
        const nextComposed = await this.api('/api/comic/compose', {
          ...this.json('POST', {
            title: episode.title,
            panels: mergedPanels,
            panel_artworks: mergedArtworks,
            layout: this.project.layout,
            sound_effect_mode: episode.sound_effect_mode || 'auto',
            language: this.lang,
            style: this.project.style,
            status: panelResp.status === 'success' ? 'success' : 'demo_preview',
            reference_manifest: [...manifests.values()],
          }),
          signal,
        });
        const version = {
          id: crypto.randomUUID(),
          created_at: new Date().toISOString(),
          model: `${common.model} · #${panelIndex + 1}`,
          platform: common.platform,
          result: nextComposed,
        };
        const removed = this.commitNewRender(episode, version);
        if (this.activeEpisodeId === episode.id) {
          this.currentComicResult = nextComposed;
          this.renderVersions();
          this.renderPreview();
          const thumb = typeof document.querySelector === 'function' ? document.querySelector(`[data-panel-thumb="${panelIndex}"]`) : null;
          if (thumb) thumb.src = nextComposed.panel_artworks?.[panelIndex] || panelResp.image_url;
          else if (this.currentScript) this.renderStoryboard();
          const prunedHint = removed > 0 ? (this.lang === 'zh' ? `（已自动清理 ${removed} 版废稿）` : ` (auto-pruned ${removed} old draft(s))`) : '';
          this.say(nextComposed.status === 'success'
            ? (this.lang === 'zh' ? `已完成第 ${panelIndex + 1} 格重绘并合并到最新成稿版本${prunedHint}。` : `Re-rolled panel ${panelIndex + 1} into a new merged version${prunedHint}.`)
            : this.t('demo_image'));
        }
        return { composed: nextComposed, pruned: removed };
      });
      this.renderEpisodeList();
      this.tasks?.update(task, 'saving');
      this.markDirty(); const saved = await this.flushSave();
      this.tasks?.finish(task, saved ? (composed.status === 'success' ? 'success' : 'warning') : 'error', saved ? (composed.status === 'success' ? 'done' : 'demo') : 'result_unsaved');
    } catch (error) {
      if (this.isTaskAborted(token, error)) {
        if (this.activeEpisodeId === episode.id) this.say(this.t('cancelled_notice'));
        this.tasks?.finish(task, 'warning', 'cancelled');
      } else {
        if (this.activeEpisodeId === episode.id) this.say(error.message);
        this.tasks?.finish(task, 'error', 'model_error', error.status);
      }
    } finally {
      this.endTask(token);
    }
  }
  async reletterComic() {
    const episode = this.episode();
    const baseResult = this.currentComicResult;
    if (!this.project || !this.currentScript || !episode || !baseResult?.panel_artworks?.length) return;
    if (!this.canAddRenderVersion(episode)) return this.say(this.t('full_episode'));
    this.capture();
    try {
      const { composed, pruned } = await this._serializeEpisodeCompose(episode.id, async () => {
        const latestResult = episode.renders.find(v => v.id === episode.selected_render_id)?.result || baseResult;
        const nextComposed = await this.api('/api/comic/compose', this.json('POST', {
          title: episode.title,
          panels: structuredClone(this.currentScript.panels),
          panel_artworks: [...(latestResult.panel_artworks?.length ? latestResult.panel_artworks : baseResult.panel_artworks)],
          layout: this.project.layout,
          sound_effect_mode: episode.sound_effect_mode || 'auto',
          language: this.lang,
          style: this.project.style,
          status: latestResult.status === 'demo_preview' ? 'demo_preview' : 'success',
          reference_manifest: latestResult.reference_manifest || [],
        }));
        const version = {
          id: crypto.randomUUID(),
          created_at: new Date().toISOString(),
          model: this.lang === 'zh' ? '仅改气泡排版' : 'Re-lettered',
          platform: this.platform,
          result: nextComposed,
        };
        const removed = this.commitNewRender(episode, version);
        this.currentComicResult = nextComposed;
        this.renderVersions();
        this.renderPreview();
        this.renderEpisodeList();
        return { composed: nextComposed, pruned: removed };
      });
      this.markDirty();
      await this.flushSave?.();
      const prunedHint = pruned > 0 ? (this.lang === 'zh' ? `，并自动清理 ${pruned} 版废稿` : `, auto-pruned ${pruned} old draft(s)`) : '';
      this.say(this.lang === 'zh' ? `已按最新台词与版式免费重排气泡${prunedHint}。` : `Updated speech balloons & layout cleanly${prunedHint}.`);
    } catch (error) {
      this.say(error.message);
    }
  }
  async loadPresets() { await super.loadPresets(); if (this.project) { this.el.styleSelect.value = this.project.style; if (!this.el.styleSelect.value && this.el.styleSelect.options.length) this.el.styleSelect.selectedIndex = 0; this.el.layoutSelect.value = this.project.layout; } }
  applyLanguage() { super.applyLanguage();this.tasks?.setLanguage(this.lang); if (this.ui && this.project) { this.renderEpisodeList(); this.renderVersions(); this.renderPreview(); this.ui.saveState.textContent = this.t(this.conflicted ? 'conflict' : this.saving ? 'saving' : this.changeCounter > this.savedCounter ? 'unsaved' : 'saved'); if (this.currentScript?.source === 'demo') this.say(this.t('demo_script')); this.refreshBusyUI(); } }
  updateCharField(...args) { super.updateCharField(...args); this.markDirty(); }
  addCharacter() {
    if (this.busy() || this.characters.length >= 12) return;
    this.characters.push({id:crypto.randomUUID(),name:this.lang === 'zh' ? `角色 ${this.characters.length + 1}` : `Character ${this.characters.length + 1}`,role_description:'',role_description_en:'',image_base64:null});
    this.renderCharacters(); this.markDirty();
  }
  removeCharacter(index) {
    if (this.busy()) return;
    if (!confirm(this.lang === 'zh' ? '从整部作品移除此角色？已有成稿不受影响。' : 'Remove this character from the series? Existing renders will remain.')) return;
    this.characters.splice(index,1); this.renderCharacters(); this.markDirty();
  }
  handleCharImageUpload(index, event) {
    const file = event.target.files[0]; if (!file || this.busy()) return;
    if (!['image/png','image/jpeg','image/webp','image/gif'].includes(file.type) || file.size > 8 * 1024 * 1024) return this.say(this.lang === 'zh' ? '请选择小于 8 MB 的 PNG、JPEG、WebP 或 GIF 图片。' : 'Choose a PNG, JPEG, WebP or GIF image below 8 MB.');
    const id = this.characters[index].id; const projectId = this.project.id; const reader = new FileReader();
    reader.onload = () => {
      if (this.project.id !== projectId) return;
      const character = this.characters.find(c => c.id === id);
      if (character) { character.image_base64 = reader.result; character.face_image_base64=null; this.renderCharacters(); this.renderPageCast?.(); this.markDirty(); }
    };
    reader.readAsDataURL(file);
  }
  defaultTurnaroundRoleName(baseName, ageStage) {
    const core = (baseName || (this.lang === 'zh' ? '角色' : 'Character'))
      .replace(/^(童年|少年|青年|成年|老年)/, '')
      .replace(/（三视图）$/, '')
      .trim() || (this.lang === 'zh' ? '角色' : 'Character');
    const zhPrefix = { child: '童年', teen: '少年', young_adult: '青年', mature: '成年', elder: '老年' };
    const enPrefix = { child: 'Child ', teen: 'Teen ', young_adult: 'Young ', mature: 'Adult ', elder: 'Older ' };
    if (this.lang === 'zh') return zhPrefix[ageStage] ? `${zhPrefix[ageStage]}${core}` : `${core}（三视图）`;
    return enPrefix[ageStage] ? `${enPrefix[ageStage]}${core}` : `${core} (3-View)`;
  }
  openFaceAnchor(index) { return window.FaceAnchorUI?.open(this,index); }
  generateTurnaround(index) {
    const char = this.characters?.[index];
    if (!this.project || !char?.image_base64) return;
    const style = this.el?.styleSelect?.value || this.project?.style || 'realistic_bw';
    const styleLabel = this.el?.styleSelect?.selectedOptions?.[0]?.textContent || style;
    const dlg = typeof document !== 'undefined' && document.getElementById?.('turnaroundDialog');
    this.turnaroundState = {
      reqId: (this.turnaroundState?.reqId || 0) + 1,
      projectId: this.project.id,
      charId: char.id,
      charName: char.name || (this.lang === 'zh' ? '角色' : 'Character'),
      roleDescription: char.role_description || '',
      roleDescriptionEn: char.role_description_en || '',
      ageStage: 'same',
      customNotes: '',
      customNameEdited: false,
      sourceImage: char.image_base64,
      style,
      styleLabel,
      resultUrl: null,
      loading: false,
    };
    if (dlg) {
      const title = document.getElementById('turnaroundHeading');
      const srcImg = document.getElementById('turnaroundSourceImg');
      const hint = document.getElementById('turnaroundStyleHint');
      const ageSel = document.getElementById('turnaroundAgeSelect');
      const notesInput = document.getElementById('turnaroundNotesInput');
      const newNameInput = document.getElementById('turnaroundNewNameInput');
      if (title) title.textContent = `${this.turnaroundState.charName} · ${this.t('turnaround_title')}`;
      if (srcImg) srcImg.src = char.image_base64;
      if (hint) hint.textContent = (this.lang === 'zh' ? '生成画风：' : 'Target style: ') + styleLabel;
      if (ageSel) ageSel.value = 'same';
      if (notesInput) notesInput.value = '';
      if (newNameInput) newNameInput.value = this.defaultTurnaroundRoleName(this.turnaroundState.charName, 'same');
      this.syncTurnaroundUI(this.lang === 'zh' ? '请先在左侧选择目标年龄段、按需填写服饰/发型补充，再点击下方「开始生成三视图」。' : 'Choose target age stage & optional notes on the left, then click "Generate 3-View Sheet".');
      dlg.showModal?.();
    } else {
      this.syncTurnaroundUI();
    }
  }
  async runTurnaround() {
    const state = this.turnaroundState;
    if (!state || !state.sourceImage) return;
    if (typeof document !== 'undefined' && document.getElementById) {
      const ageSel = document.getElementById('turnaroundAgeSelect');
      const notesInput = document.getElementById('turnaroundNotesInput');
      if (ageSel) state.ageStage = ageSel.value || 'same';
      if (notesInput) state.customNotes = notesInput.value || '';
    }
    const reqId = state.reqId + 1;
    state.reqId = reqId;
    state.loading = true;
    state.resultUrl = null;
    this.syncTurnaroundUI(this.lang === 'zh' ? '正在根据原照、目标年龄段与当前画风生成三视图（正+45°+侧），请稍候…' : 'Generating 3-view sheet for selected age stage…');
    try {
      const payload = {
        character_id: state.charId,
        character_name: state.charName,
        role_description: state.roleDescription,
        role_description_en: state.roleDescriptionEn,
        age_stage: state.ageStage || 'same',
        custom_notes: state.customNotes || '',
        image_base64: state.sourceImage,
        style: state.style,
        api_key: this.apiKey || undefined,
        model: this.selectedModel,
        text_model: this.getTextModel?.(),
        platform: this.platform,
        project_id: this.projectId || undefined,
        location: this.location,
      };
      const resp = await this.api('/api/character/turnaround', this.json('POST', payload));
      if (!this.turnaroundState || this.turnaroundState.reqId !== reqId || this.project?.id !== state.projectId) return;
      state.loading = false;
      state.resultUrl = resp.image_url;
      const doneMsg = resp.status === 'success'
        ? (this.lang === 'zh' ? '已生成白底三视图。若制作其他年龄期（如少年版），建议点击「另存为新角色」以免覆盖当前成年版本。' : '3-view sheet ready. Use "Save as New Character" for alternate ages without overwriting the original.')
        : (this.lang === 'zh' ? '当前未配置 API 密钥，仅为离线三视图占位预览；配置密钥后可生成真实人物三视图。' : 'Offline turnaround preview (no API key configured).');
      this.syncTurnaroundUI(doneMsg);
    } catch (error) {
      if (!this.turnaroundState || this.turnaroundState.reqId !== reqId) return;
      state.loading = false;
      this.syncTurnaroundUI(error.message || 'Turnaround generation failed');
    }
  }
  syncTurnaroundUI(statusText = '') {
    if (typeof document === 'undefined' || !document.getElementById) return;
    const state = this.turnaroundState;
    const statusEl = document.getElementById('turnaroundStatus');
    const resImg = document.getElementById('turnaroundResultImg');
    const reroll = document.getElementById('turnaroundRerollBtn');
    const download = document.getElementById('turnaroundDownloadBtn');
    const apply = document.getElementById('turnaroundApplyBtn');
    const saveNew = document.getElementById('turnaroundSaveNewBtn');
    if (statusEl) statusEl.textContent = statusText;
    if (resImg) {
      if (state?.resultUrl) { resImg.src = state.resultUrl; resImg.hidden = false; }
      else { resImg.hidden = true; resImg.removeAttribute('src'); }
    }
    const ready = !!(state && !state.loading && state.resultUrl);
    if (reroll) {
      reroll.disabled = !state || state.loading;
      if (this.t) reroll.textContent = this.t(state?.resultUrl ? 'turnaround_reroll' : 'turnaround_generate');
    }
    if (download) download.disabled = !ready;
    if (apply) apply.disabled = !ready;
    if (saveNew) saveNew.disabled = !ready || (this.characters?.length || 0) >= 12;
  }
  applyTurnaround() {
    const state = this.turnaroundState;
    if (!state?.resultUrl || this.project?.id !== state.projectId) return;
    const char = this.characters.find(c => c.id === state.charId);
    if (!char) return;
    char.image_base64 = state.resultUrl;
    char.face_image_base64 = null;
    this.renderCharacters();
    this.renderPageCast?.();
    this.invalidateScriptEnglish?.();
    this.markDirty();
    this.flushSave?.();
    if (typeof document !== 'undefined') document.getElementById?.('turnaroundDialog')?.close?.();
  }
  saveTurnaroundAsCharacter() {
    const state = this.turnaroundState;
    if (!state?.resultUrl || this.project?.id !== state.projectId) return;
    if (this.characters.length >= 12) {
      this.syncTurnaroundUI(this.lang === 'zh' ? '角色库最多保存 12 个角色，请先删除不需要的角色。' : 'Character library holds up to 12 characters.');
      return;
    }
    const nameInput = typeof document !== 'undefined' && document.getElementById?.('turnaroundNewNameInput');
    const fallbackName = this.defaultTurnaroundRoleName(state.charName, state.ageStage);
    const chosenName = (nameInput?.value || fallbackName).trim() || fallbackName;
    const newId = typeof crypto?.randomUUID === 'function' ? crypto.randomUUID() : `char_${Date.now()}`;
    const descParts = [state.roleDescription, state.customNotes].filter(Boolean);
    this.characters.push({
      id: newId,
      name: chosenName,
      role_description: descParts.join('；'),
      role_description_en: '',
      image_base64: state.resultUrl,
    });
    this.renderCharacters();
    this.renderPageCast?.();
    this.markDirty();
    this.flushSave?.();
    if (typeof document !== 'undefined') document.getElementById?.('turnaroundDialog')?.close?.();
  }
  downloadTurnaround() {
    const state = this.turnaroundState;
    if (!state?.resultUrl || typeof document === 'undefined') return;
    const a = document.createElement('a');
    a.href = state.resultUrl;
    a.download = `${state.charName || 'character'}-3view.png`;
    a.click();
  }
  getKanjiPhase(num, phaseStr) {
    return this.lang === 'zh' ? `第 ${num} 格` : `Panel ${num}`;
  }
  imageAspectRatio(count,layout) { return layout === 'vertical' || count === 8 ? '9:16' : count === 4 ? '1:1' : '3:4'; }
  updatePanelCountInfo() {
    if (!this.ui?.panelCountInfo) return;
    const count=this.currentScript?.panels.length;
    const target=Number(this.ui.panelCountSelect.value);
    this.ui.panelCountInfo.textContent = count && count !== target ? (this.lang==='zh' ? `当前分镜 ${count} 格；选择的 ${target} 格会在重新编写分镜后生效，现稿不裁切。` : `Current storyboard: ${count} panels. The selected ${target} applies when regenerating the storyboard; existing panels are retained.`) : '';
  }
  renderStoryboard() { super.renderStoryboard(); this.updatePanelCountInfo(); }
  updatePanelShot(...args) { super.updatePanelShot(...args); this.markDirty(); }
  updatePanelDesc(...args) { super.updatePanelDesc(...args); this.markDirty(); }
  updatePanelDialogue(...args) { super.updatePanelDialogue(...args); this.markDirty(); }
  updatePanelSfx(...args) { super.updatePanelSfx(...args); this.markDirty(); }
  displayComicResult() { this.renderPreview(); }
  bindSeriesEvents() {
    this.ui.seriesSelect.onchange = () => this.openSeries(this.ui.seriesSelect.value);
    this.ui.newSeriesBtn.onclick = () => this.newSeries();
    if (this.ui.deleteSeriesBtn) this.ui.deleteSeriesBtn.onclick = () => this.deleteSeries();
    this.ui.newEpisodeBtn.onclick = () => this.newEpisode();
    this.ui.duplicateEpisodeBtn.onclick = () => this.newEpisode(true);
    this.ui.moveEpisodeUpBtn.onclick = () => this.moveEpisode(-1);
    this.ui.moveEpisodeDownBtn.onclick = () => this.moveEpisode(1);
    this.ui.retrySaveBtn.onclick = () => this.project ? this.flushSave() : this.boot();
    this.ui.saveCopyBtn.onclick = () => this.saveCopy();
    this.ui.exportSeriesBtn.onclick = () => this.exportBackup();
    this.ui.importSeriesBtn.onclick = () => this.ui.importSeriesInput.click();
    this.ui.importSeriesInput.onchange = event => this.importBackup(event.target.files[0]);
    this.ui.importRenderBtn.onclick = () => this.ui.importRenderInput.click();
    this.ui.importRenderInput.onchange = event => this.importRender(event.target.files[0]);
    for (const id of ['seriesName','episodeTitle']) this.ui[id].addEventListener('input',() => {
      if(id==='episodeTitle'&&/[\r\n]/.test(this.ui.episodeTitle.value))this.ui.episodeTitle.value=this.ui.episodeTitle.value.replace(/[\r\n]+/g,' ');
      this.markDirty();
      if(id === 'episodeTitle'){this.renderEpisodeList();this.fitEpisodeTitle();}
    });
    this.ui.episodeTitle.addEventListener('keydown',event=>{if(event.key==='Enter')event.preventDefault();});
    window.addEventListener('resize',()=>this.fitEpisodeTitle());
    for (const node of [this.el.styleSelect,this.el.layoutSelect]) node.addEventListener('change',() => this.markDirty());
    this.ui.panelCountSelect.onchange = () => {this.markDirty();this.updatePanelCountInfo();};
    this.ui.soundEffectMode.onchange = () => this.markDirty();
    this.el.storyIdeaInput.addEventListener('input',() => this.markDirty());
    this.ui.renderVersionSelect.onchange = () => {this.episode().selected_render_id = this.ui.renderVersionSelect.value; this.currentComicResult = this.episode().renders.find(v => v.id === this.ui.renderVersionSelect.value)?.result; this.renderPreview(); if (this.currentScript) this.renderStoryboard(); this.markDirty();};
    if (this.el.reletterComicBtn) this.el.reletterComicBtn.onclick = () => this.reletterComic();
    const cancelTaskBtn = document.getElementById?.('cancelTaskBtn');
    if (cancelTaskBtn) cancelTaskBtn.onclick = () => this.cancelActiveTasks(this.episodeTasks(this.activeEpisodeId).length ? this.activeEpisodeId : null);
    const cancelComicBtn = document.getElementById?.('cancelComicBtn');
    if (cancelComicBtn) cancelComicBtn.onclick = () => this.cancelActiveTasks(this.activeEpisodeId);
    const cancelStageBtn = document.getElementById?.('cancelStageBtn');
    if (cancelStageBtn) cancelStageBtn.onclick = () => this.cancelActiveTasks(this.activeEpisodeId);
    const deleteVerBtn = document.getElementById?.('deleteVersionBtn');
    if (deleteVerBtn) deleteVerBtn.onclick = () => this.deleteCurrentVersion();
    const pruneVerBtn = document.getElementById?.('pruneVersionsBtn');
    if (pruneVerBtn) pruneVerBtn.onclick = () => this.pruneEpisodeVersions();
    const pruneProjBtn = document.getElementById?.('pruneProjectBtn');
    if (pruneProjBtn) pruneProjBtn.onclick = () => this.pruneProjectVersions();
    const autoPruneSel = document.getElementById?.('autoPruneSelect');
    if (autoPruneSel) {
      autoPruneSel.value = this.getAutoPruneMode();
      autoPruneSel.onchange = () => this.setAutoPruneMode(autoPruneSel.value);
    }
    this.ui.fitPreview.onchange = () => this.el.canvasViewport.classList.toggle('fit-preview',this.ui.fitPreview.checked);
    document.querySelectorAll('[data-editor-tab]').forEach(button => button.onclick = () => this.showEditorTab(button.dataset.editorTab));
    window.addEventListener('beforeunload',event => {if(this.changeCounter > this.savedCounter || this.busy()) {event.preventDefault(); event.returnValue='';}});
    document.addEventListener('keydown',event => {if((event.ctrlKey || event.metaKey) && event.key === 's') {event.preventDefault();this.flushSave();}});
    const tDlg = document.getElementById?.('turnaroundDialog');
    if (tDlg) {
      document.getElementById('turnaroundCloseBtn').onclick = () => { if (this.turnaroundState) this.turnaroundState.reqId += 1; tDlg.close(); };
      document.getElementById('turnaroundRerollBtn').onclick = () => this.runTurnaround();
      document.getElementById('turnaroundDownloadBtn').onclick = () => this.downloadTurnaround();
      document.getElementById('turnaroundApplyBtn').onclick = () => this.applyTurnaround();
      document.getElementById('turnaroundSaveNewBtn').onclick = () => this.saveTurnaroundAsCharacter();
      const newNameInput = document.getElementById('turnaroundNewNameInput');
      const ageSel = document.getElementById('turnaroundAgeSelect');
      if (newNameInput) newNameInput.oninput = () => { if (this.turnaroundState) this.turnaroundState.customNameEdited = !!newNameInput.value.trim(); };
      if (ageSel) ageSel.onchange = () => {
        if (!this.turnaroundState) return;
        this.turnaroundState.ageStage = ageSel.value;
        if (newNameInput && !this.turnaroundState.customNameEdited) {
          newNameInput.value = this.defaultTurnaroundRoleName(this.turnaroundState.charName, ageSel.value);
        }
      };
    }
  }
};
