#!/usr/bin/env python3
"""Update loc.js — add Sprint 5 page methods (station map, timeline, resources, export)."""
import os

p = r"d:\opt\pimes\laws-ops-center\frontend\js\loc.js"
data = open(p, encoding="utf-8").read()

# New methods to inject
new_methods = r"""
  async renderStations(el) {
    const data = await this.api('/stations/health');
    const stations = data?.stations || {};
    const codes = data?.codes || [];
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total Stations</div><div class="kpi-value">${codes.length}</div></div>
        <div class="kpi-card"><div class="kpi-label">Active</div><div class="kpi-value text-green">${Object.keys(stations).length}</div></div>
        <div class="kpi-card"><div class="kpi-label">Healthy</div><div class="kpi-value text-green">${Object.keys(stations).length}</div></div>
      </div>
      <div class="card" style="margin-top:16px;">
        <div class="card-header"><div class="card-title">Station Map — Indonesia</div></div>
        <div style="position:relative;width:100%;height:500px;background:#0f172a;border-radius:8px;overflow:hidden;">
          <svg viewBox="95 -12 30 25" style="width:100%;height:100%;" id="stationMap">
            <path d="M95,-5 L98,-8 L100,-6 L103,-9 L106,-8 L108,-6 L110,-7 L112,-5 L115,-7 L118,-4 L120,-6 L122,-3 L125,-4 L126,-1 L124,2 L122,1 L120,3 L118,2 L116,4 L114,3 L112,5 L110,3 L108,5 L106,4 L104,6 L102,5 L100,7 L98,5 L96,6 L95,3 Z" fill="#1e293b" stroke="#334155" stroke-width="0.2"/>
${Object.entries(stations).map(([code, s]) => {
  const x = (s.lon + 95) * 0.32;
  const y = (12 - s.lat) * 0.32;
  return `<circle cx="${x}" cy="${y}" r="4" fill="#10b981" stroke="#0f172a" stroke-width="1.5" class="station-dot" data-code="${code}" onclick="LOC.showStation('${code}')" style="cursor:pointer;"/>`;
}).join('')}
          </svg>
        </div>
        <div id="stationDetail" style="margin-top:12px;"></div>
      </div>`;
  },

  async showStation(code) {
    const el = document.getElementById('stationDetail');
    el.innerHTML = '<div class="loading-center"><div class="spinner"></div></div>';
    const data = await this.api('/stations/' + code);
    const s = data?.info || {};
    const preds = data?.predictions || [];
    el.innerHTML = `
      <div class="card-header"><div class="card-title">${code} — ${s.name || 'Unknown'}</div><span class="text-muted">${s.region || ''}</span></div>
      <div class="grid-2">
        <div>
          <div class="table-wrapper">
            <table class="data-table">
              <caption style="caption-side:top;text-align:left;padding:8px 0;font-weight:600;">Recent Predictions</caption>
              <thead><tr><th>Time</th><th>Prob</th><th>Conf</th><th>Latency</th></tr></thead>
              <tbody>${preds.map(p => '<tr><td class="text-mono">' + this._timeAgo(p.created_at) + '</td><td>' + (p.probability ?? '-') + '</td><td>' + (p.confidence ?? '-') + '</td><td class="text-mono">' + (p.latency_ms ? Math.round(p.latency_ms) + 'ms' : '-') + '</td></tr>').join('')}</tbody>
            </table>
          </div>
        </div>
        <div>
          <div class="big-number"><div class="big-number-value">${data.predictions_count}</div><div class="text-muted">Predictions</div></div>
        </div>
      </div>`;
  },

  async renderTimeline(el) {
    const data = await this.api('/governance/timeline');
    const events = data?.events || [];
    el.innerHTML = `
      <div class="page-header"><div class="card-title">Governance Timeline</div><span class="status-badge healthy">${events.length} events</span></div>
      <div class="timeline" style="margin-top:16px;">
${events.map((e, i) => `
        <div class="timeline-item">
          <div class="timeline-marker ${e.type === 'milestone' ? 'milestone' : 'observation'}"></div>
          <div class="timeline-content">
            <div class="timeline-date">${e.date}</div>
            <div class="timeline-event">${e.event}</div>
            <div class="timeline-detail text-muted">${e.detail || ''}</div>
          </div>
        </div>`).join('')}
      </div>`;
  },

  async renderResources(el) {
    const data = await this.api('/resource');
    const r = data?.resource || {};
    const cpuPct = r.cpu_idle != null ? (100 - r.cpu_idle).toFixed(1) : '--';
    const memTotal = r.mem_total_mb || 0;
    const memUsed = r.mem_used_mb || 0;
    const memPct = memTotal > 0 ? (memUsed / memTotal * 100).toFixed(1) : 0;
    const diskPct = r.disk_use_pct || '0%';
    const uptimeDays = r.uptime ? (parseFloat(r.uptime) / 86400).toFixed(1) : '--';
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">CPU Usage</div><div class="kpi-value ${parseFloat(cpuPct) > 80 ? 'text-red' : 'text-green'}">${cpuPct}%</div><div class="text-muted" style="font-size:11px;">idle: ${r.cpu_idle != null ? r.cpu_idle.toFixed(1) + '%' : '--'}</div></div>
        <div class="kpi-card"><div class="kpi-label">Memory</div><div class="kpi-value ${parseFloat(memPct) > 80 ? 'text-red' : 'text-green'}">${memPct}%</div><div class="text-muted" style="font-size:11px;">${r.mem_used_mb || 0} MB / ${r.mem_total_mb || 0} MB</div></div>
        <div class="kpi-card"><div class="kpi-label">Disk</div><div class="kpi-value ${parseInt(diskPct) > 80 ? 'text-red' : 'text-green'}">${diskPct}</div><div class="text-muted" style="font-size:11px;">${r.disk_used || ''} / ${r.disk_size || ''}</div></div>
        <div class="kpi-card"><div class="kpi-label">Uptime</div><div class="kpi-value">${uptimeDays}d</div></div>
      </div>
      <div class="grid-2" style="margin-top:16px;">
        <div class="card">
          <div class="card-header"><div class="card-title">CPU</div></div>
          <div class="gauge-container">
            <div class="gauge" style="--pct: ${cpuPct}; --color: ${parseFloat(cpuPct) > 80 ? 'var(--red)' : parseFloat(cpuPct) > 50 ? 'var(--yellow)' : 'var(--green)'};">
              <div class="gauge-fill"></div>
              <div class="gauge-label">${cpuPct}%</div>
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Memory</div></div>
          <div class="gauge-container">
            <div class="gauge" style="--pct: ${memPct}; --color: ${parseFloat(memPct) > 80 ? 'var(--red)' : parseFloat(memPct) > 50 ? 'var(--yellow)' : 'var(--green)'};">
              <div class="gauge-fill"></div>
              <div class="gauge-label">${memPct}%</div>
            </div>
          </div>
        </div>
      </div>`;
  },

  async renderExport(el) {
    el.innerHTML = `
      <div class="card" style="text-align:center;padding:40px;">
        <div class="card-header"><div class="card-title">Audit Export</div></div>
        <p class="text-muted" style="margin:20px 0;">Download evidence chain and observation register for audit trail.</p>
        <div style="display:flex;gap:16px;justify-content:center;">
          <a href="/api/export/evidence" class="login-btn" style="text-decoration:none;display:inline-block;">Download CSV</a>
        </div>
      </div>`;
  },
"""

# Insert new methods right before "_shadowDay"
marker = "  _shadowDay()"
if marker in data:
    data = data.replace(marker, new_methods + "\n" + marker)
    print("Inserted Sprint 5 methods before _shadowDay")
else:
    print("ERROR: _shadowDay not found!")
    # Try inserting before "}"
    idx = data.rfind("};")
    if idx > 0:
        data = data[:idx] + new_methods + "\n" + data[idx:]
        print("Inserted before final };")

open(p, "w", encoding="utf-8").write(data)
print("Lines:", len(data.splitlines()))
print("Done")
