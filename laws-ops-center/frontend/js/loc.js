/* LOC Client — Sprint 3: Trend Analytics + Chart.js */

const LOC = {
  user: null,
  token: null,
  refreshTimer: null,
  charts: {},

  init() {
    this.token = localStorage.getItem("loc_token");
    this.user = JSON.parse(localStorage.getItem("loc_user") || "null");
    if (this.token && this.user) this.showApp();
    else this.showLogin();
  },

  async login(username, password) {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) throw new Error("Login failed");
    const data = await res.json();
    this.token = data.token;
    this.user = { username: data.user, role: data.role };
    localStorage.setItem("loc_token", data.token);
    localStorage.setItem("loc_user", JSON.stringify(this.user));
    this.showApp();
  },

  logout() {
    this.token = null; this.user = null;
    localStorage.removeItem("loc_token"); localStorage.removeItem("loc_user");
    if (this.refreshTimer) clearInterval(this.refreshTimer);
    Object.values(this.charts).forEach(c => c.destroy());
    this.charts = {};
    this.showLogin();
  },

  async api(path) {
    const res = await fetch("/api" + path, {
      headers: { Authorization: "Bearer " + this.token },
    });
    if (res.status === 401) { this.showLogin(); return null; }
    return await res.json();
  },

  currentPage: "executive",

  navigate(page) {
    this.currentPage = page;
    document.querySelectorAll(".nav-item").forEach((el) => {
      el.classList.toggle("active", el.dataset.page === page);
    });
    this.loadPage(page);
  },

  showLogin() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
    document.getElementById("app").innerHTML = `
      <div class="login-container">
        <div class="login-card">
          <div class="login-logo">L</div>
          <h1>LAWS Operations Center</h1>
          <p>Read-only monitoring for LAWS V2 Shadow Operation</p>
          <form id="loginForm">
            <input class="login-input" id="loginUser" placeholder="Username" value="operator">
            <input class="login-input" id="loginPass" type="password" placeholder="Password" value="ops2026">
            <button class="login-btn" type="submit">Sign In</button>
            <div id="loginError" class="text-red" style="display:none;margin-top:12px;"></div>
          </form>
        </div>
      </div>`;
    document.getElementById("loginForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await this.login(
          document.getElementById("loginUser").value,
          document.getElementById("loginPass").value
        );
      } catch (err) {
        const el = document.getElementById("loginError");
        el.textContent = err.message;
        el.style.display = "block";
      }
    });
  },

  showApp() {
    document.getElementById("app").innerHTML = `
      <div class="topbar">
        <div class="topbar-brand">
          <div class="logo">L</div>
          <span>LAWS OPERATIONS CENTER</span>
          <span class="shadow-badge" id="shadowBadge">Day 1</span>
        </div>
        <div class="topbar-status">
          <span id="topbarStatus"><span class="status-dot green"></span>Connected</span>
          <span id="topbarRefresh" class="text-muted" style="font-size:11px;"></span>
          <span id="topbarUser">${this.user.username}</span>
          <button class="logout-btn" onclick="LOC.logout()">Logout</button>
        </div>
      </div>
      <nav class="sidebar">
        <div class="sidebar-section">
          <div class="sidebar-label">Operations</div>
          <div class="nav-item active" data-page="executive" onclick="LOC.navigate('executive')"><span class="icon">\u25C9</span> Executive</div>
          <div class="nav-item" data-page="pipeline" onclick="LOC.navigate('pipeline')"><span class="icon">\u2721</span> Pipeline</div>
          <div class="nav-item" data-page="services" onclick="LOC.navigate('services')"><span class="icon">\u25A6</span> Services</div>
          <div class="nav-item" data-page="infrastructure" onclick="LOC.navigate('infrastructure')"><span class="icon">\u25A6</span> Infrastructure</div>
          <div class="nav-item" data-page="stations" onclick="LOC.navigate('stations')">\u25CF Stations</div>
          <div class="nav-item" data-page="timeline" onclick="LOC.navigate('timeline')">\u25AB Timeline</div>><span class="icon">\u25CF</span> Stations</div>
        </div>
        <div class="sidebar-section">
          <div class="sidebar-label">Monitoring</div>
          <div class="nav-item" data-page="resources" onclick="LOC.navigate('resources')">\u25A6 Resources</div>
          <div class="nav-item" data-page="export" onclick="LOC.navigate('export')">\u25C8 Export</div>
        </div>
        <div class="sidebar-section">
          <div class="sidebar-label">Analytics</div>
          <div class="nav-item" data-page="analytics" onclick="LOC.navigate('analytics')"><span class="icon">\u25AB</span> Trend</div>
        </div>
        <div class="sidebar-section">
          <div class="sidebar-label">Governance</div>
          <div class="nav-item" data-page="governance" onclick="LOC.navigate('governance')"><span class="icon">\u25C8</span> Governance</div>
          <div class="nav-item" data-page="observations" onclick="LOC.navigate('observations')"><span class="icon">\u25B3</span> Observations</div>
        </div>
      </nav>
      <main class="main" id="mainContent">
        <div class="loading-center"><div class="spinner"></div></div>
      </main>`;
    this.startAutoRefresh();
    this.navigate("executive");
  },

  startAutoRefresh() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
    let count = 0;
    this.refreshTimer = setInterval(() => {
      count++;
      const el = document.getElementById("topbarRefresh");
      if (el) el.textContent = "auto-refresh " + count;
      if (["executive", "services", "analytics", "stations", "resources"].includes(this.currentPage)) {
        this.loadPage(this.currentPage);
      }
    }, 15000);
  },

  async loadPage(page) {
    const main = document.getElementById("mainContent");
    main.innerHTML = '<div class="loading-center"><div class="spinner"></div></div>';
    try {
      switch (page) {
        case "executive": await this.renderExecutive(main); break;
        case "pipeline": await this.renderPipeline(main); break;
        case "services": await this.renderServices(main); break;
        case "infrastructure": await this.renderInfrastructure(main); break;
        case "analytics":
        case "stations":
        case "timeline":
        case "resources":
        case "export": await this.renderAnalytics(main); break;
        case "governance": await this.renderGovernance(main); break;
        case "observations": await this.renderObservations(main); break;
        default: main.innerHTML = '<p class="text-muted">Page not found</p>';
      }
    } catch (err) {
      main.innerHTML = '<div class="card"><p class="text-red">Error: ' + err.message + "</p></div>";
    }
  },

  async renderExecutive(el) {
    const [exec, health] = await Promise.all([this.api("/executive"), this.api("/health")]);
    const shadowDay = this._shadowDay();
    this._updateTopbar(shadowDay, health.db);
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">System Health</div><div class="kpi-value ${health.db ? "text-green" : "text-red"}">${health.db ? "100" : "0"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Shadow Day</div><div class="kpi-value">${shadowDay} / 30</div></div>
        <div class="kpi-card"><div class="kpi-label">Pipeline Success</div><div class="kpi-value text-green">${exec?.success_rate ?? "\u2014"}%</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Runs</div><div class="kpi-value">${(exec?.total_runs ?? 0).toLocaleString()}</div></div>
        <div class="kpi-card"><div class="kpi-label">Predictions</div><div class="kpi-value">${(exec?.total_predictions ?? 0).toLocaleString()}</div></div>
        <div class="kpi-card"><div class="kpi-label">Services Up</div><div class="kpi-value ${exec?.services_up === exec?.services_total ? "text-green" : "text-red"}">${exec?.services_up ?? 0}/${exec?.services_total ?? 0}</div></div>
      </div>
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><div class="card-title">Last Pipeline Runs</div></div>
          <table class="data-table">
            <thead><tr><th>Time</th><th>Status</th><th>Error</th></tr></thead>
            <tbody>${(exec?.last_runs || []).map((r) => '<tr><td class="text-mono">' + this._timeAgo(r.created_at) + '</td><td>' + this._statusBadge(r.status) + '</td><td class="text-muted">' + (r.error || "\u2014") + "</td></tr>").join("")}</tbody>
          </table>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Pipeline Success Rate</div><span class="text-mono text-green">${exec?.success_rate ?? "\u2014"}%</span></div>
          <div class="big-number"><div class="big-number-value text-green">${exec?.success_rate ?? "\u2014"}%</div><div class="text-muted">of ${(exec?.total_runs ?? 0).toLocaleString()} total runs</div></div>
        </div>
      </div>`;
  },

  async renderPipeline(el) {
    const data = await this.api("/pipeline");
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total Runs</div><div class="kpi-value">${(data?.total ?? 0).toLocaleString()}</div></div>
        <div class="kpi-card"><div class="kpi-label">Last Hour</div><div class="kpi-value">${data?.last_hour_count ?? 0}</div></div>
        ${(data?.by_status || []).map((s) => '<div class="kpi-card"><div class="kpi-label">' + s.status + '</div><div class="kpi-value">' + s.cnt + "</div></div>").join("")}
      </div>
      <div class="card">
        <div class="card-header"><div class="card-title">Recent Pipeline Runs</div></div>
        <div class="table-wrapper">
          <table class="data-table">
            <thead><tr><th>Run ID</th><th>Worker</th><th>Created</th><th>Status</th><th>Latency</th><th>Error</th></tr></thead>
            <tbody>${(data?.recent || []).map((r) => '<tr><td class="text-mono" style="font-size:11px;">' + (r.run_id?.slice(0, 16) ?? "\u2014") + '</td><td>' + (r.worker ?? "\u2014") + '</td><td class="text-mono">' + this._timeAgo(r.created_at) + '</td><td>' + this._statusBadge(r.status) + '</td><td class="text-mono">' + (r.latency_ms ? Math.round(r.latency_ms) + "ms" : "\u2014") + '</td><td class="text-muted">' + (r.error || "\u2014") + "</td></tr>").join("")}</tbody>
          </table>
        </div>
      </div>`;
  },

  async renderServices(el) {
    const data = await this.api("/services");
    el.innerHTML = `
      <div class="page-header"><div class="card-title">Service Status</div><span class="status-badge ${data?.all_healthy ? "healthy" : "error"}">${data?.all_healthy ? "All Healthy" : "Issues Detected"}</span></div>
      <div class="service-grid" style="margin-top:16px;">
        ${(data?.services || []).map((s) => '<div class="service-item"><div class="service-dot" style="background:' + (s.status === "up" ? "var(--green)" : "var(--red)") + ";box-shadow:0 0 8px " + (s.status === "up" ? "var(--green)" : "var(--red)") + ';"></div><div><div class="service-name">' + s.name + '</div><div class="service-detail">' + s.desc + '</div></div><div style="margin-left:auto;font-size:12px;font-weight:600;color:' + (s.status === "up" ? "var(--green)" : "var(--red)") + ';">' + s.status.toUpperCase() + "</div></div>").join("")}
      </div>`;
  },

  async renderAnalytics(el) {
    const [hourly, daily, worker, sla] = await Promise.all([
      this.api("/trend/hourly"),
      this.api("/trend/daily"),
      this.api("/trend/worker"),
      this.api("/trend/sla"),
    ]);

    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">SLA 24h</div><div class="kpi-value text-green">${sla?.uptime_24h?.value ?? "\u2014"}%</div></div>
        <div class="kpi-card"><div class="kpi-label">SLA 7d</div><div class="kpi-value text-green">${sla?.pipeline_sla_7d?.value ?? "\u2014"}%</div></div>
        <div class="kpi-card"><div class="kpi-label">Shadow Period</div><div class="kpi-value">${sla?.shadow_day ?? 1} / ${sla?.shadow_total ?? 30}</div></div>
        <div class="kpi-card"><div class="kpi-label">Predictions Today</div><div class="kpi-value">${sla?.predictions_today ?? 0}</div></div>
      </div>
      <div class="grid-2">
        <div class="card"><div class="card-header"><div class="card-title">Hourly Pipeline Runs (24h)</div></div><canvas id="chartHourly" height="200"></canvas></div>
        <div class="card"><div class="card-header"><div class="card-title">Daily Pipeline Runs (30d)</div></div><canvas id="chartDaily" height="200"></canvas></div>
      </div>
      <div class="grid-2" style="margin-top:16px;">
        <div class="card"><div class="card-header"><div class="card-title">Worker Performance</div></div><canvas id="chartWorker" height="200"></canvas></div>
        <div class="card">
          <div class="card-header"><div class="card-title">SLA Summary</div></div>
          <div class="big-number"><div class="big-number-value text-green">${sla?.uptime_24h?.value ?? "\u2014"}%</div><div class="text-muted">24h uptime target 99.9%</div></div>
        </div>
      </div>`;

    // Render charts
    this._renderChart("chartHourly", "bar", hourly?.trend || [], {
      labels: "hour", datasets: [
        { label: "Success", data: "success", backgroundColor: "rgba(16,185,129,0.6)" },
        { label: "Failed", data: "failed", backgroundColor: "rgba(239,68,68,0.6)" },
      ]
    });
    this._renderChart("chartDaily", "bar", daily?.trend || [], {
      labels: "day", datasets: [
        { label: "Success", data: "success", backgroundColor: "rgba(16,185,129,0.6)" },
        { label: "Failed", data: "failed", backgroundColor: "rgba(239,68,68,0.6)" },
      ]
    });
    this._renderChart("chartWorker", "doughnut", worker?.workers || [], {
      labels: "worker", datasets: [
        { label: "Total", data: "total", backgroundColor: ["rgba(59,130,246,0.7)", "rgba(16,185,129,0.7)", "rgba(245,158,11,0.7)", "rgba(139,92,246,0.7)"] },
      ]
    });
  },

  // https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js
  _renderChart(canvasId, type, data, opts) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (this.charts[canvasId]) this.charts[canvasId].destroy();

    if (!data || !data.length) {
      ctx.fillStyle = "#666";
      ctx.font = "14px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("No data yet", canvas.width / 2, canvas.height / 2);
      return;
    }

    const labels = data.map((d) => {
      const v = d[opts.labels] || "";
      if (type === "doughnut") return v;
      return typeof v === "string" && v.length > 10 ? v.slice(5, 16) : String(v).slice(0, 12);
    });

    this.charts[canvasId] = new Chart(ctx, {
      type: type,
      data: {
        labels: labels,
        datasets: opts.datasets.map((ds) => ({
          label: ds.label,
          data: data.map((d) => d[ds.data] ?? 0),
          backgroundColor: ds.backgroundColor || "rgba(16,185,129,0.6)",
          borderColor: ds.borderColor || "transparent",
          borderWidth: 1,
        })),
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: "#94a3b8", font: { size: 11 } } } },
        scales: type !== "doughnut" ? {
          x: { ticks: { color: "#64748b", font: { size: 10 } }, grid: { color: "rgba(255,255,255,0.05)" } },
          y: { ticks: { color: "#64748b", font: { size: 10 } }, grid: { color: "rgba(255,255,255,0.05)" }, beginAtZero: true },
        } : undefined,
      },
    });
  },

  async renderInfrastructure(el) {
    el.innerHTML = '<div class="card" style="text-align:center;padding:40px;"><p class="text-muted">Infrastructure metrics coming in Sprint 4</p></div>';
  },

  async renderGovernance(el) {
    const [gov, evidence, decisions] = await Promise.all([
      this.api("/governance/summary"),
      this.api("/governance/evidence"),
      this.api("/governance/decisions"),
    ]);
    const ev = evidence?.evidence || [];
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Evidence Passed</div><div class="kpi-value text-green">${gov?.evidence?.passed ?? 0}/${gov?.evidence?.total ?? 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Open Observations</div><div class="kpi-value text-red">${gov?.observations?.open ?? 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Closed Observations</div><div class="kpi-value text-green">${gov?.observations?.closed ?? 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Decisions</div><div class="kpi-value">${decisions?.total_decisions ?? 0}</div></div>
      </div>
      <div class="card" style="margin-top:16px;">
        <div class="card-header"><div class="card-title">Evidence Chain (ORR)</div></div>
        <table class="data-table">
          <thead><tr><th>ID</th><th>Category</th><th>Check</th><th>Status</th><th>Detail</th></tr></thead>
          <tbody>${ev.map(e => '<tr><td class="text-mono">' + e.id + '</td><td>' + e.category + '</td><td>' + e.check + '</td><td>' + this._statusBadge(e.status === 'pass' ? 'SUCCESS' : e.status === 'warning' ? 'PARTIAL' : 'FAILED') + '</td><td class="text-muted" style="font-size:12px;">' + e.detail + '</td></tr>').join('')}</tbody>
        </table>
      </div>`;

    // Update observations nav label
    const navObs = document.querySelector('[data-page="observations"]');
    if (navObs && gov?.observations?.open > 0) {
      navObs.innerHTML = '<span class="icon">\u25B3</span> Observations <span class="status-badge error" style="font-size:10px;margin-left:4px;">' + gov.observations.open + '</span>';
    }
  },

  async renderObservations(el) {
    const [obs, decisions] = await Promise.all([
      this.api("/governance/observations"),
      this.api("/governance/decisions"),
    ]);
    const obsList = obs?.observations || [];
    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total</div><div class="kpi-value">${obsList.length}</div></div>
        <div class="kpi-card"><div class="kpi-label">Open</div><div class="kpi-value text-red">${obsList.filter(o => o.status === 'open').length}</div></div>
        <div class="kpi-card"><div class="kpi-label">Closed</div><div class="kpi-value text-green">${obsList.filter(o => o.status === 'closed').length}</div></div>
        <div class="kpi-card"><div class="kpi-label">Critical</div><div class="kpi-value text-red">${obsList.filter(o => o.severity === 'critical').length}</div></div>
      </div>
      <div class="card" style="margin-top:16px;">
        <div class="card-header"><div class="card-title">Observation Register</div></div>
        <table class="data-table">
          <thead><tr><th>ID</th><th>Severity</th><th>Area</th><th>Description</th><th>Status</th><th>Date</th></tr></thead>
          <tbody>${obsList.map(o => '<tr><td class="text-mono">' + o.id + '</td><td><span class="status-badge ' + (o.severity === 'critical' ? 'error' : 'healthy') + '">' + o.severity + '</span></td><td>' + o.area + '</td><td style="font-size:12px;">' + o.description + '</td><td>' + (o.status === 'open' ? '<span class="status-badge warning">OPEN</span>' : '<span class="status-badge healthy">CLOSED</span>') + '</td><td>' + o.date + '</td></tr>').join('')}</tbody>
        </table>
      </div>`;
  },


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

  _shadowDay() {
    const start = new Date("2026-07-23T00:00:00+07:00");
    return Math.floor((Date.now() - start) / 86400000) + 1;

  _updateTopbar(day, dbOk) {
    const badge = document.getElementById("shadowBadge");
    if (badge) badge.textContent = "Day " + day;
    const statusEl = document.getElementById("topbarStatus");
    if (statusEl) {
      statusEl.innerHTML = '<span class="status-dot ' + (dbOk ? "green" : "red") + '"></span>' + (dbOk ? "Connected" : "DB Error");
    }
  },

  _statusBadge(status) {
    const cls = status === "SUCCESS" ? "healthy" : status === "FAILED" ? "error" : "warning";
    return '<span class="status-badge ' + cls + '">' + status + "</span>";
  },

  _timeAgo(iso) {
    if (!iso) return "\u2014";
    const d = new Date(iso);
    const diff = (Date.now() - d.getTime()) / 1000;
    if (diff < 60) return Math.floor(diff) + "s ago";
    if (diff < 3600) return Math.floor(diff / 60) + "m ago";
    if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
    return Math.floor(diff / 86400) + "d ago";
  },
};

document.addEventListener("DOMContentLoaded", () => LOC.init());
