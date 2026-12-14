/* Backend updates never reload this page or touch unsaved creative work. */
(() => {
  class BackendReloadStatus {
    constructor(node, language = () => window.app?.lang || 'zh', clock = () => Date.now()) {
      this.node = node;
      this.language = language;
      this.clock = clock;
      this.lastRevision = null;
      this.completedUntil = 0;
      this.pending = false;
    }
    render(info) {
      const zh = this.language() === 'zh';
      if (this.lastRevision && info.source_revision !== this.lastRevision) this.completedUntil = this.clock() + 6000;
      this.lastRevision = info.source_revision;
      let message = '';
      if (info.auto_reload) {
        if (info.reload_state === 'failed') message = zh ? '新版后端加载失败，当前版本继续运行。修正代码后会自动重试，当前草稿保留。' : 'The update could not load. The current backend and your draft remain available; corrected code will be retried automatically.';
        else if (info.reload_state === 'waiting') message = zh ? `后端更新等待中：正在让 ${info.active_requests} 个请求完成，新请求会稍候处理。` : `Backend update waiting for ${info.active_requests} request(s) to finish. New requests will wait briefly.`;
        else if (info.restart_required || info.reload_state === 'preparing') message = zh ? '正在准备后端更新，当前生成请求继续运行，页面不会自动刷新。' : 'Preparing a backend update. Current requests continue, and this page will stay open.';
        else if (this.clock() < this.completedUntil) message = zh ? '后端已自动更新，当前页面与草稿已保留。' : 'Backend updated automatically. This page and your draft were preserved.';
      }
      this.node.textContent = message;
      this.node.hidden = !message;
    }
    async poll() {
      if (this.pending) return;
      this.pending = true;
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 2000);
      try {
        const response = await fetch('/api/runtime', {cache: 'no-store', signal: controller.signal});
        if (response.ok) this.render(await response.json());
      } catch (_) {
        // A status check does not retry generation or overwrite draft notices.
      } finally {
        clearTimeout(timeout);
        this.pending = false;
      }
    }
    start() { this.poll(); this.interval = setInterval(() => this.poll(), 3000); }
    stop() { clearInterval(this.interval); }
  }
  window.BackendReloadStatus = BackendReloadStatus;
  window.addEventListener('DOMContentLoaded', () => {
    const node = document.getElementById('backendUpdateStatus');
    if (!node) return;
    const status = new BackendReloadStatus(node);
    status.start();
    window.addEventListener('pagehide', () => status.stop(), {once: true});
  });
})();
