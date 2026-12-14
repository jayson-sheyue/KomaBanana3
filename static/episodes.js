(() => {
  const words = {
    zh: {
      delete_episode: '删除本集',
      confirm_delete_episode: '永久删除本集',
      cancel_delete_episode: '取消',
      delete_episode_title: '永久删除本集？',
      episode_deleted: '已永久删除本集，存储空间已释放。',
      episode_delete_unsaved: '变更尚未保存，请重试保存或导出备份；内容仍保留在当前页面记忆中。',
      episode_missing: '找不到这集，请刷新作品。',
      episode_last: '作品至少保留一集。可先新增空白集，再删除这一集。',
      episode_task_busy: '任务进行中，完成后可删除剧集。',
      episode_reference_used: '这集仍被用作以下参考，请先在「章节与出版」改选或解除基准：',
      episode_style_use: '全书画风',
      episode_identity_use: '人物整页造型',
      episode_design_use: '单人造型',
      episode_delete_detail: '本集故事、分镜及全部成稿版本将直接永久删除（无回收站）。共享角色照片与其他剧集保留。',
    },
    en: {
      delete_episode: 'Delete episode',
      confirm_delete_episode: 'Delete permanently',
      cancel_delete_episode: 'Cancel',
      delete_episode_title: 'Permanently delete this episode?',
      episode_deleted: 'Episode permanently deleted.',
      episode_delete_unsaved: 'Changes are not saved. Retry Save or export a backup; your draft remains in this tab.',
      episode_missing: 'Episode not found. Reload the work.',
      episode_last: 'Keep at least one episode. Add a blank episode before deleting this one.',
      episode_task_busy: 'Wait for the running task before deleting episodes.',
      episode_reference_used: 'This episode is still used by these references. Change or remove them in Chapters & publishing first:',
      episode_style_use: 'Book style',
      episode_identity_use: 'Full-page actor design',
      episode_design_use: 'Character design',
      episode_delete_detail: 'The story, storyboard and all renders will be deleted permanently. Shared cast photos and other episodes remain.',
    },
  };
  for (const lang of ['zh', 'en']) Object.assign(I18N[lang], words[lang]);
  Object.assign(I18N.zh, {
    batch_delete_episodes: '批量删除草稿',
    batch_delete_title: '清理后续草稿',
    batch_delete_hint: '默认勾选当前集之后、尚无任何成稿版本的草稿。当前集、前面的剧集、已有成稿及参考基准自动保留。可取消勾选需要保留的草稿；确认后将直接永久删除（不进回收站）。',
    batch_select_all: '全选可清理草稿',
    batch_clear_selection: '取消全选',
    batch_confirm: '永久删除选中 {count} 集',
    batch_summary: '已选 {count} 集',
    batch_empty: '没有可清理的后续草稿。',
    batch_current: '保留：当前正在编辑',
    batch_earlier: '保留：当前集之前',
    batch_rendered: '保留：已有成稿版本',
    batch_reference: '保留：人物或画风参考',
    batch_eligible: '后续草稿',
    batch_selection_stale: '清理范围已变化，已阻止删除。请关闭后重新打开批量删除。',
    batch_deleted: '已永久删除 {count} 集草稿，当前集与已有成稿保留。',
  });
  Object.assign(I18N.en, {
    batch_delete_episodes: 'Bulk delete drafts',
    batch_delete_title: 'Clean up future drafts',
    batch_delete_hint: 'Selects drafts after the current episode with no render versions. The current episode, earlier episodes, rendered pages and reference sources remain protected. Uncheck any drafts you want to keep, then permanently delete the selection.',
    batch_select_all: 'Select eligible drafts',
    batch_clear_selection: 'Clear selection',
    batch_confirm: 'Permanently delete {count} episodes',
    batch_summary: '{count} episodes selected',
    batch_empty: 'No eligible future drafts.',
    batch_current: 'Keep: currently editing',
    batch_earlier: 'Keep: earlier episode',
    batch_rendered: 'Keep: has render versions',
    batch_reference: 'Keep: actor or style reference',
    batch_eligible: 'Future draft',
    batch_selection_stale: 'The cleanup scope changed; nothing was deleted. Close and reopen bulk deletion.',
    batch_deleted: 'Permanently deleted {count} draft episodes. Current and rendered episodes are preserved.',
  });
  const fail = code => { throw new Error(code); };
  function referenceUses() {
    return [];
  }
  function deleteEpisodePermanent(project, id) {
    const index = project.episodes.findIndex(e => e.id === id);
    if (index < 0) fail('episode_missing');
    if (project.episodes.length === 1) fail('episode_last');
    if (referenceUses(project, id).length) fail('episode_reference_used');
    project.episodes.splice(index, 1);
    delete project.deleted_episodes;
    return project.episodes[Math.min(index, project.episodes.length - 1)].id;
  }
  function draftArchivePlan(project, protectedId) {
    const current = project.episodes.findIndex(e => e.id === protectedId);
    if (current < 0) fail('episode_missing');
    return project.episodes.map((episode, index) => ({
      episode,
      index,
      reason: episode.id === protectedId
        ? 'batch_current'
        : episode.renders?.length
          ? 'batch_rendered'
          : referenceUses(project, episode.id).length
            ? 'batch_reference'
            : index < current
              ? 'batch_earlier'
              : '',
    }));
  }
  function deleteDrafts(project, ids, protectedId) {
    const selected = new Set(ids);
    const plan = draftArchivePlan(project, protectedId);
    if (!ids.length || selected.size !== ids.length || ids.some(id => !plan.some(row => row.episode.id === id && !row.reason))) {
      fail('batch_selection_stale');
    }
    project.episodes = project.episodes.filter(e => !selected.has(e.id));
    delete project.deleted_episodes;
    return selected.size;
  }
  window.EpisodeTools = {
    referenceUses,
    deleteEpisodePermanent,
    draftArchivePlan,
    deleteDrafts,
  };
  window.SeriesStudioApp = class EpisodeManagerStudioApp extends window.SeriesStudioApp {
    constructor() {
      super();
      this.eui = Object.fromEntries([
        'deleteEpisodeBtn', 'deleteEpisodeDialog', 'deleteEpisodeName', 'deleteEpisodeDetail',
        'deleteEpisodeStatus', 'confirmDeleteEpisodeBtn', 'cancelDeleteEpisodeBtn',
        'batchDeleteEpisodesBtn', 'batchDeleteDialog', 'batchDeleteList', 'batchDeleteSummary',
        'batchDeleteStatus', 'batchSelectAllBtn', 'batchClearBtn', 'confirmBatchDeleteBtn',
        'cancelBatchDeleteBtn',
      ].map(id => [id, document.getElementById(id)]));
      this.eui.deleteEpisodeBtn.onclick = () => this.openDeleteEpisode();
      this.eui.cancelDeleteEpisodeBtn.onclick = () => this.eui.deleteEpisodeDialog.close();
      this.eui.confirmDeleteEpisodeBtn.onclick = () => this.mutateEpisode('delete', this.pendingDeleteEpisodeId);
      this.eui.batchDeleteEpisodesBtn.onclick = () => this.openBatchDelete();
      this.eui.cancelBatchDeleteBtn.onclick = () => this.eui.batchDeleteDialog.close();
      this.eui.batchSelectAllBtn.onclick = () => this.selectBatchDrafts(true);
      this.eui.batchClearBtn.onclick = () => this.selectBatchDrafts(false);
      this.eui.confirmBatchDeleteBtn.onclick = () => this.mutateEpisode('bulk-delete', [...this.batchSelectedIds]);
      this.renderEpisodeControls();
    }
    renderEpisodeList() { super.renderEpisodeList(); this.renderEpisodeControls(); }
    refreshBusyUI() { super.refreshBusyUI(); this.renderEpisodeControls(); }
    applyLanguage() {
      super.applyLanguage();
      this.renderEpisodeControls();
      if (this.eui?.batchDeleteDialog?.open) this.renderBatchDelete();
    }
    renderEpisodeControls() {
      this.renderEpisodeOrderControls?.();
      if (!this.eui) return;
      const u = this.eui;
      const disabled = !this.project || this.busy() || !!this.episodeMutationPending;
      u.deleteEpisodeBtn.disabled = disabled;
      u.batchDeleteEpisodesBtn.disabled = disabled;
      u.deleteEpisodeBtn.title = this.busy() ? this.t('episode_task_busy') : this.episode()?.title || '';
      u.confirmDeleteEpisodeBtn.disabled = disabled || !!this.deleteEpisodeBlock(this.pendingDeleteEpisodeId);
      if (u.batchDeleteDialog?.open) this.updateBatchSummary();
    }
    deleteEpisodeBlock(id) {
      if (!this.project?.episodes.some(e => e.id === id)) return this.t('episode_missing');
      if (this.busy()) return this.t('episode_task_busy');
      if (this.project.episodes.length === 1) return this.t('episode_last');
      const uses = referenceUses(this.project, id);
      if (uses.length) return this.t('episode_reference_used') + '\n' + uses.map(use => `${use.name} · ${this.t(use.kind)}`).join('\n');
      return '';
    }
    openDeleteEpisode() {
      if (!this.project || this.busy() || this.episodeMutationPending) return;
      const e = this.episode();
      const u = this.eui;
      this.pendingDeleteEpisodeId = e.id;
      u.deleteEpisodeName.textContent = e.title;
      u.deleteEpisodeDetail.textContent = this.t('episode_delete_detail') + (this.lang === 'zh' ? `（含 ${e.renders.length} 个成稿版本）` : ` (${e.renders.length} render versions)`);
      u.deleteEpisodeStatus.textContent = this.deleteEpisodeBlock(e.id);
      this.renderEpisodeControls();
      u.deleteEpisodeDialog.showModal();
    }
    openBatchDelete() {
      if (!this.project || this.busy() || this.episodeMutationPending) return;
      this.batchProtectedEpisodeId = this.activeEpisodeId;
      this.batchSelectedIds = new Set(draftArchivePlan(this.project, this.batchProtectedEpisodeId).filter(row => !row.reason).map(row => row.episode.id));
      this.eui.batchDeleteStatus.textContent = '';
      this.renderBatchDelete();
      this.eui.batchDeleteDialog.showModal();
    }
    renderBatchDelete() {
      const u = this.eui;
      u.batchDeleteList.replaceChildren();
      for (const { episode, index, reason } of draftArchivePlan(this.project, this.batchProtectedEpisodeId)) {
        const label = document.createElement('label');
        const input = document.createElement('input');
        const text = document.createElement('span');
        const state = document.createElement('small');
        label.className = 'batch-episode-row';
        input.type = 'checkbox';
        input.value = episode.id;
        input.dataset.eligible = reason ? 'false' : 'true';
        input.disabled = !!reason;
        input.checked = !reason && this.batchSelectedIds.has(episode.id);
        input.onchange = () => {
          if (input.checked) this.batchSelectedIds.add(episode.id);
          else this.batchSelectedIds.delete(episode.id);
          this.updateBatchSummary();
        };
        text.textContent = `${String(index + 1).padStart(2, '0')} · ${episode.title}`;
        state.textContent = this.t(reason || 'batch_eligible');
        text.append(state);
        label.append(input, text);
        u.batchDeleteList.append(label);
      }
      this.updateBatchSummary();
    }
    selectBatchDrafts(select) {
      if (this.episodeMutationPending || this.busy()) return;
      this.eui.batchDeleteList.querySelectorAll('input[data-eligible="true"]').forEach(input => {
        input.checked = select;
        if (select) this.batchSelectedIds.add(input.value);
        else this.batchSelectedIds.delete(input.value);
      });
      this.updateBatchSummary();
    }
    updateBatchSummary() {
      const u = this.eui;
      const count = this.batchSelectedIds?.size || 0;
      const locked = this.busy() || !!this.episodeMutationPending;
      u.batchDeleteSummary.textContent = this.t('batch_summary').replace('{count}', count);
      u.confirmBatchDeleteBtn.textContent = this.t('batch_confirm').replace('{count}', count);
      u.confirmBatchDeleteBtn.disabled = locked || !count;
      u.batchSelectAllBtn.disabled = locked;
      u.batchClearBtn.disabled = locked;
      u.batchDeleteList.querySelectorAll('input').forEach(input => {
        input.disabled = locked || input.dataset.eligible !== 'true';
      });
      if (!u.batchDeleteList.querySelector('input[data-eligible="true"]')) u.batchDeleteStatus.textContent = this.t('batch_empty');
    }
    async mutateEpisode(action, id) {
      if (!this.project || this.busy() || this.episodeMutationPending) return;
      const projectId = this.project.id;
      this.episodeMutationPending = true;
      this.renderEpisodeControls();
      try {
        if (!(await this.flushSave()) || this.project.id !== projectId) return;
        if (this.busy()) return this.say(this.t('episode_task_busy'));
        let count = 0;
        if (action === 'bulk-delete') {
          if (this.activeEpisodeId !== this.batchProtectedEpisodeId) fail('batch_selection_stale');
          count = deleteDrafts(this.project, id, this.batchProtectedEpisodeId);
          this.eui.batchDeleteDialog.close();
        } else if (action === 'delete') {
          const reason = this.deleteEpisodeBlock(id);
          if (reason) {
            this.eui.deleteEpisodeStatus.textContent = reason;
            return;
          }
          this.activeEpisodeId = deleteEpisodePermanent(this.project, id);
          this.eui.deleteEpisodeDialog.close();
        }
        this.renderEpisode();
        this.showEditorTab('episode');
        this.markDirty();
        const saved = await this.flushSave();
        const key = saved
          ? (action === 'bulk-delete' ? 'batch_deleted' : 'episode_deleted')
          : 'episode_delete_unsaved';
        this.say(this.t(key).replace('{count}', count));
      } catch (error) {
        const message = this.t(error.message) || error.message;
        if (action === 'bulk-delete') this.eui.batchDeleteStatus.textContent = message;
        this.say(message);
      } finally {
        this.episodeMutationPending = false;
        this.renderEpisodeControls();
      }
    }
  };
})();
