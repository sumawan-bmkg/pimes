/* PIMES V9.5 App JavaScript — Client-side Real-Time Auto-Sync Engine */
const PIMES = {
  _syncRegistry: new Map(),
  _globalController: null,
  _isTabVisible: !document.hidden,

  async api(path, options = {}) {
    try {
      const r = await fetch(path, {
        ...options,
        headers: { 'Accept': 'application/json', ...(options.headers || {}) }
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return await r.json();
    } catch(e) {
      if (e.name !== 'AbortError') {
        console.warn(`[PIMES Sync] API warning: ${path}`, e.message);
      }
      return null;
    }
  },

  /* Register periodic background task with visibility & abort control */
  registerAutoSync(name, fn, intervalSec = 10) {
    if (this._syncRegistry.has(name)) {
      clearInterval(this._syncRegistry.get(name).timer);
    }

    let isRunning = false;
    const runTask = async () => {
      if (isRunning) return;
      isRunning = true;
      try {
        await fn();
      } catch (err) {
        console.warn(`[AutoSync: ${name}] error:`, err);
      } finally {
        isRunning = false;
      }
    };

    // Initial run
    runTask();

    // Setup interval
    const timer = setInterval(() => {
      const activeInterval = this._isTabVisible ? intervalSec : Math.max(intervalSec * 3, 30);
      runTask();
    }, intervalSec * 1000);

    this._syncRegistry.set(name, { timer, fn, intervalSec });
  },

  /* Global Live Database Freshness Monitor */
  initGlobalSyncMonitor() {
    document.addEventListener('visibilitychange', () => {
      this._isTabVisible = !document.hidden;
      if (this._isTabVisible) {
        // Tab just became active: trigger immediate refresh on all registered tasks
        for (const [name, task] of this._syncRegistry.entries()) {
          task.fn();
        }
      }
    });

    const updateFreshness = async () => {
      const data = await this.api('/api/system/freshness');
      const elStatus = document.getElementById('dbStatus');
      const elPulse = document.querySelector('.nav-pulse');
      
      if (!elStatus) return;

      if (data && data.status === 'success') {
        const cls = data.freshness_classification;
        const timeStr = data.timestamp_wib.split(' ')[1];
        
        if (cls === 'FRESH') {
          elStatus.innerHTML = `<span style="color:var(--green);">● LIVE POSTGRESQL</span> <small style="color:var(--fg3); font-size:0.7rem;">(${timeStr})</small>`;
          if (elPulse) elPulse.style.background = 'var(--green)';
        } else if (cls === 'STALE') {
          elStatus.innerHTML = `<span style="color:var(--yellow);">● STALE (${data.freshness_seconds}s)</span> <small style="color:var(--fg3); font-size:0.7rem;">(${timeStr})</small>`;
          if (elPulse) elPulse.style.background = 'var(--yellow)';
        } else {
          elStatus.innerHTML = `<span style="color:var(--red);">● DEGRADED</span> <small style="color:var(--fg3); font-size:0.7rem;">(${timeStr})</small>`;
          if (elPulse) elPulse.style.background = 'var(--red)';
        }
      } else {
        elStatus.innerHTML = `<span style="color:var(--red);">● RECONNECTING...</span>`;
        if (elPulse) elPulse.style.background = 'var(--red)';
      }
    };

    updateFreshness();
    setInterval(updateFreshness, 10000);
  },

  probClass(p) {
    if (p === null || p === undefined) return 'prob-low';
    if (p < 0.4) return 'prob-low';
    if (p < 0.7) return 'prob-mid';
    if (p < 0.9) return 'prob-high';
    return 'prob-critical';
  },

  probBadge(p) {
    if (p === null || p === undefined) return '<span class="badge badge-gray">N/A</span>';
    const pct = (p * 100).toFixed(1);
    if (p < 0.4) return `<span class="badge badge-green">${pct}%</span>`;
    if (p < 0.7) return `<span class="badge badge-yellow">${pct}%</span>`;
    if (p < 0.9) return `<span class="badge badge-red">${pct}%</span>`;
    return `<span class="badge badge-red">${pct}%</span>`;
  },

  formatDate(iso) {
    if (!iso) return '—';
    try {
      return new Date(iso).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' });
    } catch { return iso; }
  },

  truncate(s, n) {
    if (!s) return '—';
    s = String(s);
    return s.length > n ? s.slice(0, n) + '…' : s;
  },

  renderPagination(containerId, data, loadFn) {
    const c = document.getElementById(containerId);
    if (!c) return;
    const { page, total_pages, total } = data;
    let html = `<span>${total} records</span>`;
    html += `<button onclick="void(0)" ${page<=1?'disabled':''} data-page="${page-1}">‹ Prev</button>`;
    const start = Math.max(1, page - 2);
    const end = Math.min(total_pages, page + 2);
    for (let i = start; i <= end; i++) {
      html += `<button class="${i===page?'active':''}" data-page="${i}">${i}</button>`;
    }
    html += `<button onclick="void(0)" ${page>=total_pages?'disabled':''} data-page="${page+1}">Next ›</button>`;
    c.innerHTML = html;
    c.querySelectorAll('button').forEach(b => {
      b.addEventListener('click', () => {
        const p = parseInt(b.dataset.page);
        if (p && loadFn) loadFn(p);
      });
    });
  },

  emptyState(msg) {
    return `<div class="empty-state"><h3>Tidak ada data tersedia</h3><p>${msg}</p></div>`;
  },

  loadingState() {
    return '<div class="loading"><div class="spinner"></div><p>Memuat data dari production database…</p></div>';
  },

  dataSourceBar() {
    return `<div class="data-source"><span>Source: Production PostgreSQL (pocc) — READ-ONLY</span><span>Generated: ${new Date().toISOString()}</span></div>`;
  }
};

// Start Global Monitor on Page Load
document.addEventListener('DOMContentLoaded', () => {
  PIMES.initGlobalSyncMonitor();
});
