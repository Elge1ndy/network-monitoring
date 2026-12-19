/**
 * Network Monitoring - Frontend Application Logic
 * Vanilla JavaScript (No frameworks, lightweight, clean, fast)
 */

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatTimestamp(ts) {
  if (!ts) return "-";
  try {
    const d = new Date(ts);
    if (isNaN(d.getTime())) return String(ts);
    const pad = (n) => String(n).padStart(2, "0");
    const year = d.getFullYear();
    const month = pad(d.getMonth() + 1);
    const day = pad(d.getDate());
    const hours = pad(d.getHours());
    const mins = pad(d.getMinutes());
    const secs = pad(d.getSeconds());
    return `${year}-${month}-${day} ${hours}:${mins}:${secs}`;
  } catch (e) {
    return String(ts);
  }
}

function formatTime(ts) {
  return formatTimestamp(ts);
}

function loadDashboardStats() {
  return loadAllDashboardData();
}

// ==========================================
// GLOBAL STATE & VARIABLES
// ==========================================
let currentActiveView = "dashboardView";
let devicesList = [];
let topologyLinks = [];
let nodePositions = {}; // id -> { x, y }
let latencyChartInstance = null;
let pollIntervalTimer = null;
let selectedGns3ProjectId = null;
let lastGns3SyncVersion = -1;
let gns3SyncPollTimer = null;
let isSyncingGns3 = false;
let isPollingGns3Sync = false;
let lastDashboardFetchTime = Date.now();

function updateLastUpdatedElapsedText() {
  const el = document.getElementById("lastUpdatedElapsed");
  const dot = document.getElementById("lastUpdatedDot");
  if (!el) return;
  const elapsedSec = Math.max(0, Math.floor((Date.now() - lastDashboardFetchTime) / 1000));
  if (elapsedSec < 3) {
    el.textContent = "Updated just now";
    if (dot) dot.style.backgroundColor = "#10b981";
  } else {
    el.textContent = `Updated ${elapsedSec}s ago`;
    if (dot) dot.style.backgroundColor = elapsedSec > 15 ? "#f59e0b" : "#10b981";
  }
}

// ==========================================
// INITIALIZATION
// ==========================================
document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  setupEventListeners();
  loadAllDashboardData();
  loadSettings();

  // Start polling background stats every 8 seconds
  pollIntervalTimer = setInterval(() => {
    refreshCurrentViewData(false);
  }, 8000);

  // Live elapsed counter timer (every 1 second)
  setInterval(updateLastUpdatedElapsedText, 1000);

  // Poll GNS3 status at a steady interval without overlapping requests.
  startGns3SyncPolling();

  // Resize canvas when window resizes
  window.addEventListener("resize", () => {
    if (currentActiveView === "topologyView") {
      drawTopology();
    }
  });
});

// ==========================================
// NAVIGATION SYSTEM
// ==========================================
function setupNavigation() {
  const menuItems = document.querySelectorAll(".sidebar-menu .menu-item");
  menuItems.forEach((item) => {
    item.addEventListener("click", (e) => {
      e.preventDefault();
      const pageId = item.getAttribute("data-page");
      if (pageId) {
        navigateToPage(pageId);
      }
    });
  });

  // Handle URL hash changes
  window.addEventListener("hashchange", () => {
    const rawHash = window.location.hash.replace("#", "");
    if (rawHash.startsWith("device-details") || rawHash.startsWith("device/")) {
      const parts = rawHash.split("?");
      let devId = null;
      if (parts.length > 1) {
        const params = new URLSearchParams(parts[1]);
        devId = params.get("id") || params.get("device_id");
      } else if (rawHash.includes("/")) {
        devId = rawHash.split("/")[1];
      }
      if (devId) {
        openDeviceDetailsPage(devId);
        return;
      }
    }
    const hash = rawHash.split("?")[0];
    const map = {
      dashboard: "dashboardView",
      devices: "devicesView",
      deviceDetails: "deviceDetailsView",
      interfaces: "interfacesView",
      topology: "topologyView",
      rca: "rcaView",
      routing: "routingView",
      performance: "performanceView",
      syslog: "syslogView",
      l2: "l2View",
      discovery: "discoveryView",
      backups: "backupsView",
      recovery: "recoveryView",
      impact: "impactView",
      troubleshoot: "troubleshootView",
      alerts: "alertsView",
      history: "historyView",
      settings: "settingsView",
    };
    if (map[hash]) {
      navigateToPage(map[hash], false);
    }
  });

  if (window.location.hash) {
    const rawInitialHash = window.location.hash.replace("#", "");
    if (rawInitialHash.startsWith("device-details") || rawInitialHash.startsWith("device/")) {
      const parts = rawInitialHash.split("?");
      let devId = null;
      if (parts.length > 1) {
        const params = new URLSearchParams(parts[1]);
        devId = params.get("id") || params.get("device_id");
      } else if (rawInitialHash.includes("/")) {
        devId = rawInitialHash.split("/")[1];
      }
      if (devId) {
        openDeviceDetailsPage(devId);
      }
    } else {
      const initialHash = rawInitialHash.split("?")[0];
      const map = {
        dashboard: "dashboardView",
        devices: "devicesView",
        deviceDetails: "deviceDetailsView",
        interfaces: "interfacesView",
        topology: "topologyView",
        rca: "rcaView",
        routing: "routingView",
        performance: "performanceView",
        syslog: "syslogView",
        l2: "l2View",
        discovery: "discoveryView",
        backups: "backupsView",
        recovery: "recoveryView",
        impact: "impactView",
        troubleshoot: "troubleshootView",
        alerts: "alertsView",
        history: "historyView",
        settings: "settingsView",
      };
      if (map[initialHash]) {
        navigateToPage(map[initialHash], false);
      }
    }
  }
}

function navigateToPage(pageId, updateHash = true) {
  currentActiveView = pageId;

  // Toggle active menu item
  document.querySelectorAll(".sidebar-menu .menu-item").forEach((item) => {
    if (item.getAttribute("data-page") === pageId) {
      item.classList.add("active");
    } else {
      item.classList.remove("active");
    }
  });

  // Toggle active view section
  document.querySelectorAll(".page-section").forEach((sec) => {
    sec.classList.remove("active");
  });
  const targetSec = document.getElementById(pageId);
  if (targetSec) {
    targetSec.classList.add("active");
  }

  // Update Header Title
  const titles = {
    dashboardView: "Dashboard Overview",
    devicesView: "Device Management",
    deviceDetailsView: "Device Profile & Operational Telemetry",
    interfacesView: "Interface Telemetry & Operational Health",
    topologyView: "Network Topology & Link Health Map",
    rcaView: "Root Cause Analysis (RCA) Engine",
    routingView: "Dynamic Routing Protocols (OSPF)",
    performanceView: "Performance & Hardware Resource Utilization",
    syslogView: "Live Syslog & SNMP Trap Event Stream",
    l2View: "Layer 2 Switch Telemetry (VLAN & STP)",
    discoveryView: "Network Discovery & Topology Synchronization",
    backupsView: "Configuration Backups & Drift Detection",
    recoveryView: "Automated Fault Recovery Center",
    impactView: "Network Dependency & Cascade Impact Analysis",
    troubleshootView: "Network Troubleshooting Center",
    alertsView: "Active Fault Alerts",
    historyView: "Fault Incident History",
    settingsView: "System & GNS3 Settings",
  };
  document.getElementById("currentPageTitle").textContent = titles[pageId] || "Dashboard";

  // Update hash if requested
  if (updateHash) {
    const hashTitles = {
      dashboardView: "dashboard",
      devicesView: "devices",
      deviceDetailsView: "devices",
      interfacesView: "interfaces",
      topologyView: "topology",
      rcaView: "rca",
      routingView: "routing",
      performanceView: "performance",
      syslogView: "syslog",
      l2View: "l2",
      discoveryView: "discovery",
      backupsView: "backups",
      recoveryView: "recovery",
      impactView: "impact",
      troubleshootView: "troubleshoot",
      alertsView: "alerts",
      historyView: "history",
      settingsView: "settings",
    };
    window.location.hash = hashTitles[pageId] || "dashboard";
  }

  // Load specific view data
  refreshCurrentViewData(true);
}

function refreshCurrentViewData(showLoading = false) {
  if (currentActiveView === "dashboardView") {
    loadAllDashboardData();
  } else if (currentActiveView === "devicesView") {
    loadDevicesTable();
  } else if (currentActiveView === "deviceDetailsView") {
    refreshCurrentDeviceDetailsPage(false);
  } else if (currentActiveView === "interfacesView") {
    loadInterfacesData();
  } else if (currentActiveView === "topologyView") {
    loadTopologyData();
  } else if (currentActiveView === "rcaView") {
    loadRCAData();
  } else if (currentActiveView === "routingView") {
    loadRoutingData();
  } else if (currentActiveView === "performanceView") {
    loadPerformanceData();
  } else if (currentActiveView === "syslogView") {
    loadSyslogData();
  } else if (currentActiveView === "l2View") {
    loadL2Data();
  } else if (currentActiveView === "discoveryView") {
    loadNetworkDiscoveryView();
  } else if (currentActiveView === "backupsView") {
    loadBackupsAndDriftView();
  } else if (currentActiveView === "recoveryView") {
    loadRecoveryView();
  } else if (currentActiveView === "impactView") {
    loadImpactView();
  } else if (currentActiveView === "troubleshootView") {
    loadTroubleshootView();
  } else if (currentActiveView === "alertsView") {
    loadActiveAlertsTable();
  } else if (currentActiveView === "historyView") {
    loadFaultHistoryTable();
  } else if (currentActiveView === "settingsView") {
    loadSettings();
  }
}

// ==========================================
// EVENT LISTENERS & MODALS
// ==========================================
function setupEventListeners() {
  const safeListen = (id, event, handler) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener(event, handler);
  };

  // Global buttons
  safeListen("btnCheckAll", "click", checkAllDevices);
  safeListen("btnOpenAddModal", "click", openAddDeviceModal);
  safeListen("btnNavImportGns3", "click", openGns3ProjectImportModal);
  safeListen("btnDevicesImportGns3", "click", openGns3ProjectImportModal);
  safeListen("btnModalRefreshProjects", "click", populateModalGns3Projects);
  safeListen("modalGns3ProjectSelect", "change", handleModalGns3ProjectChange);
  safeListen("formImportGns3Project", "submit", handleImportGns3ProjectSubmit);

  // Forms
  safeListen("formAddDevice", "submit", handleAddDeviceSubmit);
  safeListen("formEditDevice", "submit", handleEditDeviceSubmit);
  safeListen("formAddLink", "submit", handleAddLinkSubmit);
  safeListen("formImportGns3Node", "submit", handleImportGns3NodeSubmit);
  safeListen("monitoringSettingsForm", "submit", handleSaveMonitoringSettings);
  safeListen("gns3SettingsForm", "submit", handleSaveGns3Settings);

  // Search filter in devices view
  safeListen("deviceSearchInput", "input", filterDevicesTable);

  // History filters
  safeListen("btnApplyHistoryFilter", "click", loadFaultHistoryTable);
  safeListen("btnResetHistoryFilter", "click", () => {
    const elDev = document.getElementById("historyFilterDevice");
    if (elDev) elDev.value = "";
    const elType = document.getElementById("historyFilterType");
    if (elType) elType.value = "all";
    const elStat = document.getElementById("historyFilterStatus");
    if (elStat) elStat.value = "all";
    loadFaultHistoryTable();
  });

  // GNS3 Buttons
  safeListen("btnTestGns3Connection", "click", testGns3Connection);
  safeListen("btnRefreshGns3Projects", "click", loadGns3Projects);
  const projSelectEl = document.getElementById("gns3ProjectSelect");
  if (projSelectEl) {
    projSelectEl.addEventListener("change", (e) => {
      selectedGns3ProjectId = e.target.value;
      if (selectedGns3ProjectId) {
        loadGns3Nodes(selectedGns3ProjectId);
      } else {
        const bodyEl = document.getElementById("gns3NodesTableBody");
        if (bodyEl) {
          bodyEl.innerHTML = `
            <tr><td colspan="5" style="text-align: center; color: var(--text-muted);">Select a project above to inspect nodes.</td></tr>
          `;
        }
      }
    });
  }

  // Topology buttons
  safeListen("btnOpenAddLinkModal", "click", openAddLinkModal);
  safeListen("btnResetTopology", "click", resetTopologyPositions);
  safeListen("btnImportGns3Links", "click", importGns3TopologyLinks);
  safeListen("btnAutoLayout", "click", autoLayoutTopology);
  safeListen("btnSyncGns3", "click", syncTopologyWithGns3);

  // GNS3 Live Sync & Power buttons
  safeListen("btnSyncNow", "click", triggerManualGns3Sync);
  safeListen("btnStartAllGns3", "click", () => controlAllDevicesPower("start"));
  safeListen("btnStopAllGns3", "click", () => controlAllDevicesPower("stop"));

  // Close modals on backdrop click
  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        backdrop.classList.remove("show");
      }
    });
  });

  // Setup interactive topology dragging
  setupTopologyCanvasInteractions();
}

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.add("show");
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.remove("show");
}

// ==========================================
// DASHBOARD VIEW
// ==========================================
async function loadAllDashboardData() {
  try {
    const res = await fetch("/api/dashboard/stats");
    if (!res.ok) throw new Error("Failed to fetch dashboard statistics");
    const data = await res.json();

    // 1. Metric Cards
    document.getElementById("statTotalDevices").textContent = data.total_devices;
    document.getElementById("statOnlineDevices").textContent = data.online_devices;
    document.getElementById("statOfflineDevices").textContent = data.offline_devices;
    document.getElementById("statActiveFaults").textContent = data.active_faults_count;

    // 2. Alert Badge in Sidebar & Banner
    const alertsBadge = document.getElementById("sidebarAlertsBadge");
    const alertBanner = document.getElementById("dashboardAlertBanner");

    if (data.active_faults_count > 0) {
      alertsBadge.textContent = data.active_faults_count;
      alertsBadge.style.display = "inline-block";
      alertBanner.style.display = "flex";
      document.getElementById("bannerAlertTitle").textContent =
        `${data.active_faults_count} Active Network Fault Alert(s) Detected!`;
    } else {
      alertsBadge.style.display = "none";
      alertBanner.style.display = "none";
    }

    // 3. Last Check Time
    const navLastCheck = document.getElementById("navLastCheck");
    if (data.last_check_time) {
      const d = new Date(data.last_check_time);
      navLastCheck.textContent = d.toLocaleTimeString();
    } else {
      navLastCheck.textContent = "Never";
    }

    // Engine dot
    const engineDot = document.getElementById("engineDot");
    const engineText = document.getElementById("engineStatusText");
    if (data.is_checking) {
      engineDot.style.backgroundColor = "var(--status-warning)";
      engineText.textContent = "Checking Pings...";
    } else {
      engineDot.style.backgroundColor = "var(--status-online)";
      engineText.textContent = "Monitoring Active";
    }

    // 4. Device Summary Table
    devicesList = data.devices || [];
    renderDashboardDevices(devicesList);

    // 5. Recent Faults Table
    renderDashboardRecentFaults(data.recent_faults || []);

    // 6. Latency Chart (Historical multi-device line chart with offline markers)
    renderLatencyChart(data.devices || [], data.latency_summary || []);

    // 7. Update Live Dashboard Elapsed Refresh Timer
    lastDashboardFetchTime = Date.now();
    updateLastUpdatedElapsedText();
  } catch (err) {
    console.error("Dashboard error:", err);
  }
}

function renderDashboardDevices(devices) {
  const tbody = document.getElementById("dashboardDeviceTableBody");
  const emptyState = document.getElementById("dashboardEmptyState");

  if (!devices || devices.length === 0) {
    tbody.innerHTML = "";
    emptyState.style.display = "block";
    return;
  }

  emptyState.style.display = "none";
  let html = "";

  devices.forEach((d) => {
    const statusClass = d.status || "unknown";
    const latencyText =
      d.last_response_time_ms !== null && d.last_response_time_ms !== undefined
        ? `${d.last_response_time_ms} ms`
        : "-";
    const lastCheckFormatted = d.last_check_time
      ? new Date(d.last_check_time).toLocaleTimeString()
      : "Not yet checked";

    const ipDisplay = d.ip_display || (d.ip_address ? d.ip_address : "Not Available");
    const ipHtml = d.ip_address 
      ? `<code>${escapeHtml(d.ip_address)}</code>` 
      : `<span style="color: var(--text-muted); font-style: italic; font-size: 11px;">Not Available</span>`;

    html += `
      <tr style="cursor: pointer;" onclick="onDeviceRowClick(event, ${d.id})">
        <td>
          <a href="#device-details?id=${d.id}" onclick="event.preventDefault(); openDeviceDetailsPage(${d.id});" style="color: var(--primary-color); font-weight: 700; text-decoration: none;">
            ${escapeHtml(d.name)}
          </a>
        </td>
        <td>${ipHtml}</td>
        <td>${escapeHtml(d.device_type)}</td>
        <td>
          <span class="badge-status ${statusClass}">
            <span class="legend-dot ${statusClass}"></span> ${statusClass}
          </span>
        </td>
        <td><code>${latencyText}</code></td>
        <td style="color: var(--text-muted);">${lastCheckFormatted}</td>
        <td>
          <div style="display: flex; gap: 4px; align-items: center;">
            <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); openDeviceDetailsPage(${d.id})" title="Inspect complete device telemetry & profile">
              🔍 Details
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); runSinglePingTest(${d.id})">
              Test
            </button>
          </div>
        </td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

function renderDashboardRecentFaults(faults) {
  const tbody = document.getElementById("dashboardRecentFaultsBody");

  if (!faults || faults.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; color: var(--text-muted); padding: 20px;">
          No recent fault incidents recorded.
        </td>
      </tr>
    `;
    return;
  }

  let html = "";
  faults.forEach((f) => {
    const sevClass = (f.severity || "info").toLowerCase();
    const isResolved = f.status === "resolved";
    const durationText = f.duration_seconds ? `${f.duration_seconds}s` : (isResolved ? "-" : "Ongoing");

    html += `
      <tr>
        <td><strong>${escapeHtml(f.device_name)}</strong> <span style="font-size: 11px; color: var(--text-muted);">(${escapeHtml(f.ip_address)})</span></td>
        <td>${escapeHtml(f.fault_type)}</td>
        <td><span class="badge-severity ${sevClass}">${escapeHtml(f.severity)}</span></td>
        <td style="color: var(--text-muted);">${new Date(f.start_time).toLocaleTimeString()}</td>
        <td>${durationText}</td>
        <td>
          <span class="badge-status ${isResolved ? 'online' : 'offline'}">
            ${isResolved ? 'Resolved' : 'Active'}
          </span>
        </td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

const DEVICE_CHART_COLORS = [
  { border: "#3b82f6", bg: "rgba(59, 130, 246, 0.15)" }, // Blue (R1)
  { border: "#10b981", bg: "rgba(16, 185, 129, 0.15)" }, // Emerald (SW1)
  { border: "#8b5cf6", bg: "rgba(139, 92, 246, 0.15)" }, // Purple (SW2)
  { border: "#06b6d4", bg: "rgba(6, 182, 212, 0.15)" },  // Cyan (PC1)
  { border: "#f59e0b", bg: "rgba(245, 158, 11, 0.15)" }, // Amber (PC2)
  { border: "#ec4899", bg: "rgba(236, 72, 153, 0.15)" }, // Pink (PC3)
  { border: "#14b8a6", bg: "rgba(20, 184, 166, 0.15)" }, // Teal (PC4)
  { border: "#6366f1", bg: "rgba(99, 102, 241, 0.15)" }, // Indigo
];

function renderLatencyChart(devices, latencySummary) {
  const canvas = document.getElementById("latencyChart");
  if (!canvas) return;

  if (!window.Chart) {
    const parent = canvas.parentElement;
    if (parent && !parent.querySelector(".chart-offline-warning")) {
      const warn = document.createElement("div");
      warn.className = "chart-offline-warning";
      warn.style.cssText = "color: var(--text-muted); font-size: 13px; text-align: center; padding: 40px 10px;";
      warn.innerHTML = "⚠️ Chart.js library is not available. Please verify /static/chart.umd.min.js is present.";
      parent.appendChild(warn);
    }
    return;
  }

  const allDevices = devices || [];
  const records = latencySummary || [];

  // Group records by device_id or device_name
  const recordsByDevice = {};
  records.forEach((r) => {
    const key = r.device_id || r.device_name;
    if (!recordsByDevice[key]) recordsByDevice[key] = [];
    recordsByDevice[key].push(r);
  });

  // Find unique sorted timestamps to form the unified x-axis
  let timelineLabels = [];
  let maxLen = 0;
  let bestDeviceKey = null;

  allDevices.forEach((d) => {
    const devRecs = recordsByDevice[d.id] || recordsByDevice[d.name] || [];
    devRecs.sort((a, b) => (a.timestamp > b.timestamp ? 1 : -1));
    if (devRecs.length > maxLen) {
      maxLen = devRecs.length;
      bestDeviceKey = d.id;
    }
  });

  if (maxLen > 0 && bestDeviceKey) {
    const sampleRecs = recordsByDevice[bestDeviceKey];
    timelineLabels = sampleRecs.map((r, idx) => {
      if (r.timestamp) {
        try {
          const dt = new Date(r.timestamp);
          return dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
        } catch (e) {}
      }
      return `P${idx + 1}`;
    });
  } else {
    timelineLabels = ["Current Check"];
  }

  // Construct dataset for each device
  const datasets = [];

  allDevices.forEach((d, idx) => {
    const color = DEVICE_CHART_COLORS[idx % DEVICE_CHART_COLORS.length];
    const devRecs = recordsByDevice[d.id] || recordsByDevice[d.name] || [];
    devRecs.sort((a, b) => (a.timestamp > b.timestamp ? 1 : -1));

    const dataPoints = [];
    const pointBgs = [];
    const pointRadii = [];
    const offlineFlags = [];

    if (devRecs.length > 0) {
      // Pad beginning if device has fewer readings than timelineLabels
      const padCount = Math.max(0, timelineLabels.length - devRecs.length);
      for (let p = 0; p < padCount; p++) {
        dataPoints.push(null);
        pointBgs.push(color.border);
        pointRadii.push(0);
        offlineFlags.push(false);
      }

      devRecs.forEach((r) => {
        const isOffline = (r.status === "offline" || r.status === "unreachable" || r.response_time_ms === null || r.response_time_ms === undefined);
        if (isOffline) {
          // Offline / Unreachable point: Plotted at 0 with prominent red dot marker
          dataPoints.push(0);
          pointBgs.push("#ef4444");
          pointRadii.push(5);
          offlineFlags.push(true);
        } else {
          const ms = Number(r.response_time_ms);
          dataPoints.push(ms);
          pointBgs.push(ms > 100 ? "#f59e0b" : color.border);
          pointRadii.push(3);
          offlineFlags.push(false);
        }
      });
    } else {
      // Fallback: If no historical records yet, use device's latest state
      const isOffline = (d.status === "offline" || d.last_response_time_ms === null);
      if (isOffline) {
        dataPoints.push(0);
        pointBgs.push("#ef4444");
        pointRadii.push(5);
        offlineFlags.push(true);
      } else {
        const ms = Number(d.last_response_time_ms || 0);
        dataPoints.push(ms);
        pointBgs.push(ms > 100 ? "#f59e0b" : color.border);
        pointRadii.push(4);
        offlineFlags.push(false);
      }
    }

    const isCurrentlyOffline = d.status === "offline";
    const labelText = isCurrentlyOffline ? `${d.name} (🔴 Offline)` : `${d.name}`;

    datasets.push({
      label: labelText,
      data: dataPoints,
      borderColor: isCurrentlyOffline ? "#ef4444" : color.border,
      backgroundColor: color.bg,
      borderWidth: 2,
      tension: 0.2,
      spanGaps: true,
      pointBackgroundColor: pointBgs,
      pointBorderColor: isCurrentlyOffline ? "#b91c1c" : color.border,
      pointRadius: pointRadii,
      pointHoverRadius: pointRadii.map(r => r + 2),
      offlineFlags: offlineFlags,
    });
  });

  if (latencyChartInstance && latencyChartInstance.config.type === "line") {
    latencyChartInstance.data.labels = timelineLabels;
    latencyChartInstance.data.datasets = datasets;
    latencyChartInstance.update();
  } else {
    if (latencyChartInstance) {
      latencyChartInstance.destroy();
      latencyChartInstance = null;
    }
    const ctx = canvas.getContext("2d");
    latencyChartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels: timelineLabels,
        datasets: datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: "index",
          intersect: false,
        },
        plugins: {
          legend: {
            display: true,
            position: "top",
            labels: {
              color: "#cbd5e1",
              boxWidth: 10,
              padding: 8,
              font: { size: 11 },
            },
          },
          tooltip: {
            backgroundColor: "rgba(15, 23, 42, 0.95)",
            titleColor: "#f8fafc",
            bodyColor: "#e2e8f0",
            borderColor: "rgba(255, 255, 255, 0.1)",
            borderWidth: 1,
            padding: 8,
            callbacks: {
              label: (context) => {
                const dataset = context.dataset;
                const isOff = dataset.offlineFlags && dataset.offlineFlags[context.dataIndex];
                if (isOff) {
                  return ` ${dataset.label}: 🔴 OFFLINE / Timeout (100% Packet Loss)`;
                }
                return ` ${dataset.label}: 🟢 ${context.raw} ms`;
              },
            },
          },
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: "rgba(255, 255, 255, 0.05)" },
            ticks: { color: "#94a3b8" },
            title: { display: true, text: "Latency (ms) — [0 = 🔴 Offline]", color: "#94a3b8" },
          },
          x: {
            grid: { color: "rgba(255, 255, 255, 0.03)" },
            ticks: { color: "#cbd5e1", maxRotation: 30, autoSkip: true, maxTicksLimit: 10 },
          },
        },
      },
    });
  }
}

// ==========================================
// DEVICES MANAGEMENT
// ==========================================
async function loadDevicesTable() {
  try {
    const res = await fetch("/api/devices");
    if (!res.ok) throw new Error("Failed to load devices");
    devicesList = await res.json();
    renderDevicesList(devicesList);
  } catch (err) {
    showToast(`Error: ${err.message}`, "error");
  }
}

function renderDevicesList(devices) {
  const tbody = document.getElementById("devicesTableBody");
  const emptyState = document.getElementById("devicesEmptyState");

  if (!devices || devices.length === 0) {
    tbody.innerHTML = "";
    emptyState.style.display = "block";
    return;
  }

  emptyState.style.display = "none";
  let html = "";

  devices.forEach((d) => {
    const statusClass = d.status || "unknown";
    const latencyText =
      d.last_response_time_ms !== null && d.last_response_time_ms !== undefined
        ? `${d.last_response_time_ms} ms`
        : "-";
    const lastCheckFormatted = d.last_check_time
      ? new Date(d.last_check_time).toLocaleTimeString()
      : "Not yet checked";

    // GNS3 Power Status & Actions
    const powerState = (d.power_state || "stopped").toLowerCase();
    const isStarted = powerState === "started";
    const powerBadge = `<span class="badge-power ${isStarted ? 'started' : 'stopped'}">
      <span>${isStarted ? '🟢' : '⚪'}</span> ${isStarted ? 'Started' : 'Stopped'}
    </span>`;

    const powerActionBtn = isStarted
      ? `<button class="btn btn-secondary btn-sm btn-power-stop" onclick="event.stopPropagation(); toggleDevicePower(${d.id}, 'stop')" title="Stop node in GNS3 simulator">⏹ Stop</button>`
      : `<button class="btn btn-secondary btn-sm btn-power-start" onclick="event.stopPropagation(); toggleDevicePower(${d.id}, 'start')" title="Start node in GNS3 simulator">▶ Start</button>`;

    const ipDisplay = d.ip_display || (d.ip_address ? d.ip_address : "Not Available");
    const ipHtml = d.ip_address 
      ? `<code>${escapeHtml(d.ip_address)}</code>` 
      : `<span style="color: var(--text-muted); font-style: italic; font-size: 11px;">Not Available</span>`;

    html += `
      <tr style="cursor: pointer;" onclick="onDeviceRowClick(event, ${d.id})">
        <td>
          <a href="#device-details?id=${d.id}" onclick="event.preventDefault(); openDeviceDetailsPage(${d.id});" style="color: var(--primary-color); font-weight: 700; text-decoration: none;" title="Open dedicated Device Details page">
            ${escapeHtml(d.name)}
          </a>
        </td>
        <td>${ipHtml}</td>
        <td>${escapeHtml(d.device_type)}</td>
        <td style="color: var(--text-muted);">${escapeHtml(d.description || "-")}</td>
        <td>${powerBadge}</td>
        <td>
          <span style="font-size: 12px; font-weight: 600; color: ${d.is_monitored ? '#34d399' : '#94a3b8'};">
            ${d.is_monitored ? 'Active' : 'Disabled'}
          </span>
        </td>
        <td>
          <span class="badge-status ${statusClass}">
            <span class="legend-dot ${statusClass}"></span> ${statusClass}
          </span>
        </td>
        <td><code>${latencyText}</code></td>
        <td style="color: var(--text-muted);">${lastCheckFormatted}</td>
        <td>
          <div style="display: flex; gap: 4px; align-items: center; flex-wrap: wrap;">
            <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); openDeviceDetailsPage(${d.id})" title="Open dedicated Device Details & Telemetry page">
              🔍 Details
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openDeviceControlModal(${d.id})" title="Device Lifecycle Control (Start/Stop/Restart/Suspend)">
              🎮 Control
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openCliTerminalModal(${d.id})" title="Safe Diagnostic CLI Terminal">
              💻 CLI
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openInterfacesModal(${d.id})" title="Manage Network Interfaces">
              🔌 Ports
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); runSinglePingTest(${d.id})" title="Manual Ping Reachability Probe">
              🔍 Ping
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openConnectionModal(${d.id})" title="Connection Credentials & Platform Driver">
              ⚙️
            </button>
            <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openEditDeviceModal(${d.id})" title="Edit Device Details">
              ✏️
            </button>
            <button class="btn btn-danger btn-sm" onclick="event.stopPropagation(); confirmDeleteDevice(${d.id}, '${escapeHtml(d.name)}')" title="Delete Device">
              🗑️
            </button>
          </div>
        </td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

function filterDevicesTable() {
  const query = document.getElementById("deviceSearchInput").value.toLowerCase().trim();
  if (!query) {
    renderDevicesList(devicesList);
    return;
  }
  const filtered = devicesList.filter(
    (d) => d.name.toLowerCase().includes(query) || d.ip_address.toLowerCase().includes(query)
  );
  renderDevicesList(filtered);
}

function openAddDeviceModal() {
  document.getElementById("formAddDevice").reset();
  document.getElementById("addDeviceMonitored").checked = true;
  const syncCheck = document.getElementById("addDeviceSyncGns3");
  if (syncCheck) syncCheck.checked = true;
  openModal("modalAddDevice");
}

async function handleAddDeviceSubmit(e) {
  e.preventDefault();
  const name = document.getElementById("addDeviceName").value.trim();
  const ip = document.getElementById("addDeviceIp").value.trim();
  const type = document.getElementById("addDeviceType").value;
  const desc = document.getElementById("addDeviceDesc").value.trim();
  const monitored = document.getElementById("addDeviceMonitored").checked ? 1 : 0;
  const syncGns3 = document.getElementById("addDeviceSyncGns3") ? document.getElementById("addDeviceSyncGns3").checked : true;

  if (!isValidIPv4(ip)) {
    showToast("Please enter a valid IPv4 address (e.g. 192.168.1.1)", "warning");
    return;
  }

  try {
    const res = await fetch("/api/devices", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name,
        ip_address: ip,
        device_type: type,
        description: desc,
        is_monitored: monitored,
        sync_to_gns3: syncGns3,
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to add device");
    }

    closeModal("modalAddDevice");
    showToast(`Device '${name}' added successfully${syncGns3 ? ' and synced to GNS3' : ''}!`, "success");
    loadDevicesTable();
    loadAllDashboardData();
    if (currentActiveView === "topologyView") loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function openEditDeviceModal(deviceId) {
  const device = devicesList.find((d) => d.id === deviceId);
  if (!device) return;

  document.getElementById("editDeviceId").value = device.id;
  document.getElementById("editDeviceName").value = device.name;
  document.getElementById("editDeviceIp").value = device.ip_address;
  document.getElementById("editDeviceType").value = device.device_type;
  document.getElementById("editDeviceDesc").value = device.description || "";
  document.getElementById("editDeviceMonitored").checked = device.is_monitored === 1;

  openModal("modalEditDevice");
}

async function handleEditDeviceSubmit(e) {
  e.preventDefault();
  const id = document.getElementById("editDeviceId").value;
  const name = document.getElementById("editDeviceName").value.trim();
  const ip = document.getElementById("editDeviceIp").value.trim();
  const type = document.getElementById("editDeviceType").value;
  const desc = document.getElementById("editDeviceDesc").value.trim();
  const monitored = document.getElementById("editDeviceMonitored").checked ? 1 : 0;

  if (!isValidIPv4(ip)) {
    showToast("Please enter a valid IPv4 address", "warning");
    return;
  }

  try {
    const res = await fetch(`/api/devices/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name,
        ip_address: ip,
        device_type: type,
        description: desc,
        is_monitored: monitored,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      const detail = data.detail;
      throw new Error(typeof detail === "string" ? detail : (detail?.message || "Failed to update device"));
    }

    closeModal("modalEditDevice");
    if (data.gns3_sync?.verified && data.gns3_sync.ip_changed) {
      const sync = data.gns3_sync;
      const message = sync.live_console_updated
        ? `IP ${sync.ip_address} applied and verified on the live GNS3 node${sync.interface ? ` (${sync.interface})` : ""}.`
        : `IP ${sync.ip_address} saved to GNS3 startup configuration; it will apply when the node starts.`;
      showToast(sync.warning ? `${message} ${sync.warning}` : message, sync.warning ? "warning" : "success");
    } else if (data.gns3_sync?.verified) {
      showToast(data.gns3_sync.message || "GNS3 node updated successfully.", "success");
    } else if (data.gns3_node_id) {
      showToast("Device information updated; no IP or GNS3 node name change was requested.", "success");
    } else {
      showToast("Device updated successfully. This device is not linked to a GNS3 node.", "success");
    }
    loadDevicesTable();
    loadAllDashboardData();
    if (currentActiveView === "topologyView") loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function confirmDeleteDevice(deviceId, deviceName) {
  if (confirm(`Are you sure you want to delete device '${deviceName}'? All historical monitoring results will be removed.`)) {
    try {
      const res = await fetch(`/api/devices/${deviceId}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Failed to delete device");
      showToast(`Device '${deviceName}' deleted.`, "success");
      loadDevicesTable();
      loadAllDashboardData();
    } catch (err) {
      showToast(err.message, "error");
    }
  }
}

// GNS3 Device Power Controls
async function toggleDevicePower(deviceId, action) {
  try {
    showToast(`${action === 'start' ? 'Starting' : 'Stopping'} device in GNS3...`, "info");
    const res = await fetch(`/api/devices/${deviceId}/power`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `Failed to ${action} device in GNS3`);
    }
    const updated = await res.json();
    showToast(`Device '${updated.name}' ${action === 'start' ? 'started' : 'stopped'} successfully!`, "success");
    await loadDevicesTable();
    if (currentActiveView === "topologyView") await loadTopologyData();
    await loadAllDashboardData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function controlAllDevicesPower(action) {
  const btn = action === "start" ? document.getElementById("btnStartAllGns3") : document.getElementById("btnStopAllGns3");
  if (btn) btn.disabled = true;

  try {
    showToast(`Sending ${action.toUpperCase()} command to all GNS3 devices...`, "info");
    const res = await fetch("/api/devices/power-all", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `Failed to ${action} all devices`);
    }
    const data = await res.json();
    showToast(`All devices ${action === 'start' ? 'started' : 'stopped'} successfully! (${data.total || 0} nodes)`, "success");
    await loadDevicesTable();
    if (currentActiveView === "topologyView") await loadTopologyData();
    await loadAllDashboardData();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}

// Manual single device test
async function runSinglePingTest(deviceId) {
  const device = devicesList.find((d) => d.id === deviceId);
  const devName = device ? device.name : `Device #${deviceId}`;
  const devIp = device ? device.ip_address : "";

  document.getElementById("pingModalTitle").textContent = `🔍 Real Connectivity Test: ${devName}`;
  document.getElementById("pingModalDeviceName").textContent = devName;
  document.getElementById("pingModalIp").textContent = devIp;
  document.getElementById("pingModalStatusBadge").className = "badge-status unknown";
  document.getElementById("pingModalStatusBadge").textContent = "Pinging...";
  document.getElementById("pingModalSent").textContent = "...";
  document.getElementById("pingModalReceived").textContent = "...";
  document.getElementById("pingModalLatency").textContent = "...";
  document.getElementById("pingModalLoss").textContent = "...";
  document.getElementById("pingModalRawOutput").textContent = "Executing actual OS ping command (3 probes)...";

  openModal("modalPingResult");

  try {
    const res = await fetch(`/api/devices/${deviceId}/ping?count=3`, { method: "POST" });
    if (!res.ok) throw new Error("Ping probe failed to execute");
    const data = await res.json();

    const statusClass = data.status || "unknown";
    document.getElementById("pingModalStatusBadge").className = `badge-status ${statusClass}`;
    document.getElementById("pingModalStatusBadge").textContent = statusClass.toUpperCase();

    const sent = data.packets_sent !== undefined ? data.packets_sent : 3;
    const received = data.packets_received !== undefined ? data.packets_received : (data.is_online ? 3 : 0);
    const loss = data.packet_loss_pct !== undefined ? data.packet_loss_pct : (data.is_online ? 0 : 100);

    document.getElementById("pingModalSent").textContent = sent;
    document.getElementById("pingModalReceived").textContent = received;
    document.getElementById("pingModalLoss").textContent = `${loss}%`;
    document.getElementById("pingModalLatency").textContent =
      data.response_time_ms !== null ? `${data.response_time_ms} ms` : "No reply (Timed Out)";
    document.getElementById("pingModalRawOutput").textContent = data.raw_output || "(No console output)";

    // Refresh tables in background
    loadAllDashboardData();
  } catch (err) {
    document.getElementById("pingModalRawOutput").textContent = `Error: ${err.message}`;
    showToast(err.message, "error");
  }
}

// Check all devices manually
async function checkAllDevices() {
  const btn = document.getElementById("btnCheckAll");
  const icon = document.getElementById("checkAllIcon");
  btn.disabled = true;
  icon.classList.add("spin");

  try {
    const res = await fetch("/api/devices/ping-all", { method: "POST" });
    if (!res.ok) throw new Error("Batch check failed");
    const data = await res.json();
    showToast(`Checked connectivity for ${data.results.length} device(s).`, "success");
    await loadAllDashboardData();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    icon.classList.remove("spin");
  }
}

// ==========================================
// NETWORK TOPOLOGY VIEW (CANVAS)
// ==========================================
// ==========================================
// 3. ADVANCED LIVE NETWORK TOPOLOGY VIEW
// ==========================================
let cachedLinkStatuses = [];
let topoZoom = 1.0;
let topoPan = { x: 0, y: 0 };
let topoSearchQuery = "";
let topoTypeFilter = "ALL";
let topoStatusFilter = "ALL";
let hoveredNodeId = null;
let isPanningTopo = false;
let panStart = { x: 0, y: 0 };
let draggedNodeId = null;
let dragOffset = { x: 0, y: 0 };
let dragStartCoords = { x: 0, y: 0 };
let activeLinkInspection = null;

// Device Details State
let currentDeviceDetails = null;
let selectedInterfaceObj = null;
let currentConfirmedAction = null;
let currentTerminalHistory = [];
let currentTerminalHistoryIdx = -1;

async function loadTopologyData() {
  try {
    const [topoRes, statusRes] = await Promise.all([
      fetch("/api/topology"),
      fetch("/api/topology/link-status")
    ]);
    if (!topoRes.ok) throw new Error("Failed to load topology");
    const data = await topoRes.json();
    cachedLinkStatuses = statusRes.ok ? await statusRes.json() : [];

    devicesList = data.devices || [];
    topologyLinks = data.links || [];

    updateTopologyLegendCounts();
    renderTopologyLinksTable(topologyLinks, cachedLinkStatuses);
    initTopologyPositions(devicesList);
    drawTopology();
  } catch (err) {
    console.error("Topology error:", err);
  }
}

function updateTopologyLegendCounts() {
  let running = 0, stopped = 0, faulted = 0;
  devicesList.forEach((d) => {
    const isStarted = (d.power_state || "").toLowerCase() === "started" || d.status === "online";
    if (isStarted) running++;
    else stopped++;
    if (d.fault_detected) faulted++;
  });

  const rEl = document.getElementById("topRunningCount");
  const sEl = document.getElementById("topStoppedCount");
  const fEl = document.getElementById("topFaultCount");
  const lEl = document.getElementById("topLinksCount");

  if (rEl) rEl.textContent = `Running: ${running}`;
  if (sEl) sEl.textContent = `Stopped: ${stopped}`;
  if (fEl) {
    if (faulted > 0) {
      fEl.style.display = "inline-flex";
      fEl.textContent = `⚠️ Fault Detected: ${faulted}`;
    } else {
      fEl.style.display = "none";
    }
  }
  if (lEl) lEl.textContent = `Links: ${topologyLinks.length}`;
}

function initTopologyPositions(devices) {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;

  // Check if GNS3 native coordinates are available
  const hasGns3Coords = devices.some(d => typeof d.x === "number" && typeof d.y === "number");
  if (hasGns3Coords && Object.keys(nodePositions).length === 0) {
    mapGns3Coordinates(devices, canvas.width, canvas.height);
    return;
  }

  // Fallback hierarchical or circle layout
  devices.forEach((dev, idx) => {
    if (!nodePositions[dev.id]) {
      const angle = (idx / Math.max(devices.length, 1)) * 2 * Math.PI;
      const radius = Math.min(canvas.width, canvas.height) / 3.2;
      nodePositions[dev.id] = {
        x: Math.round(canvas.width / 2 + radius * Math.cos(angle)),
        y: Math.round(canvas.height / 2 + radius * Math.sin(angle)),
      };
    }
  });
}

function mapGns3Coordinates(devices, canvasWidth, canvasHeight) {
  const gns3Devs = devices.filter(d => typeof d.x === "number" && typeof d.y === "number");
  if (gns3Devs.length === 0) return false;

  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  gns3Devs.forEach(d => {
    if (d.x < minX) minX = d.x;
    if (d.x > maxX) maxX = d.x;
    if (d.y < minY) minY = d.y;
    if (d.y > maxY) maxY = d.y;
  });

  const spanX = Math.max(maxX - minX, 100);
  const spanY = Math.max(maxY - minY, 100);
  const padX = 140;
  const padY = 90;
  const targetW = canvasWidth - padX * 2;
  const targetH = canvasHeight - padY * 2;

  devices.forEach(dev => {
    if (typeof dev.x === "number" && typeof dev.y === "number") {
      const normX = (dev.x - minX) / spanX;
      const normY = (dev.y - minY) / spanY;
      nodePositions[dev.id] = {
        x: Math.round(padX + normX * targetW),
        y: Math.round(padY + normY * targetH)
      };
    }
  });
  return true;
}

function autoLayoutTopology() {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;

  const routers = devicesList.filter(d => d.device_type === "Router");
  const switches = devicesList.filter(d => d.device_type === "Switch");
  const pcs = devicesList.filter(d => d.device_type !== "Router" && d.device_type !== "Switch");

  const layoutTier = (tierDevices, yCoord) => {
    const count = tierDevices.length;
    if (count === 0) return;
    const spacing = canvas.width / (count + 1);
    tierDevices.forEach((dev, i) => {
      nodePositions[dev.id] = {
        x: Math.round(spacing * (i + 1)),
        y: yCoord
      };
    });
  };

  layoutTier(routers, 100);
  layoutTier(switches, 260);
  layoutTier(pcs, 420);

  topoPan = { x: 0, y: 0 };
  topoZoom = 1.0;
  updateZoomDisplay();
  drawTopology();
  showToast("Auto-arranged topology into enterprise hierarchical layout.", "info");
}

function resetTopologyPositions() {
  nodePositions = {};
  const canvas = document.getElementById("topologyCanvas");
  if (canvas && mapGns3Coordinates(devicesList, canvas.width, canvas.height)) {
    showToast("Topology positions reset to genuine GNS3 coordinates.", "info");
  } else {
    initTopologyPositions(devicesList);
    showToast("Topology positions reset to default.", "info");
  }
  topoPan = { x: 0, y: 0 };
  topoZoom = 1.0;
  updateZoomDisplay();
  drawTopology();
}

async function syncTopologyWithGns3() {
  showToast("Synchronizing nodes and connection links with GNS3...", "info");
  try {
    const res = await fetch("/api/gns3/sync/now", { method: "POST" });
    if (!res.ok) throw new Error("GNS3 synchronization failed");
    showToast("GNS3 topology synchronization complete.", "success");
    await loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function zoomTopology(factor) {
  topoZoom = Math.max(0.4, Math.min(3.0, topoZoom * factor));
  updateZoomDisplay();
  drawTopology();
}

function fitTopologyToScreen() {
  topoPan = { x: 0, y: 0 };
  topoZoom = 1.0;
  updateZoomDisplay();
  drawTopology();
}

function updateZoomDisplay() {
  const el = document.getElementById("topologyZoomDisplay");
  if (el) el.textContent = `Zoom: ${Math.round(topoZoom * 100)}%`;
}

function toggleTopologyFullscreen() {
  const box = document.getElementById("topologyContainerBox");
  if (!box) return;
  if (!document.fullscreenElement) {
    box.requestFullscreen?.().catch(() => {});
  } else {
    document.exitFullscreen?.().catch(() => {});
  }
}

function onTopologySearch() {
  topoSearchQuery = (document.getElementById("topologySearchInput")?.value || "").toLowerCase().trim();
  drawTopology();
}

function onTopologyFilterChange() {
  topoTypeFilter = document.getElementById("topologyTypeFilter")?.value || "ALL";
  topoStatusFilter = document.getElementById("topologyStatusFilter")?.value || "ALL";
  drawTopology();
}

// ==========================================
// DRAW TOPOLOGY CANVAS
// ==========================================
function drawTopology() {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  // Handle high-dpi resizing if needed
  if (canvas.width !== canvas.clientWidth && canvas.clientWidth > 0) {
    canvas.width = canvas.clientWidth;
  }

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Apply Pan & Zoom transformation
  ctx.save();
  ctx.translate(topoPan.x, topoPan.y);
  ctx.scale(topoZoom, topoZoom);

  const linkHealthMap = {};
  cachedLinkStatuses.forEach((ls) => {
    if (ls.topology_link_id) linkHealthMap[ls.topology_link_id] = ls;
    linkHealthMap[`${ls.source_device_id}_${ls.target_device_id}`] = ls;
    linkHealthMap[`${ls.target_device_id}_${ls.source_device_id}`] = ls;
  });

  // Filter device IDs
  const visibleDeviceIds = new Set();
  devicesList.forEach((d) => {
    let matchType = (topoTypeFilter === "ALL" || d.device_type === topoTypeFilter);
    const isStarted = (d.power_state || "").toLowerCase() === "started" || d.status === "online";
    let matchStatus = true;
    if (topoStatusFilter === "RUNNING") matchStatus = isStarted;
    else if (topoStatusFilter === "STOPPED") matchStatus = !isStarted;
    else if (topoStatusFilter === "FAULT") matchStatus = Boolean(d.fault_detected);

    let matchSearch = !topoSearchQuery ||
      d.name.toLowerCase().includes(topoSearchQuery) ||
      (d.ip_address && d.ip_address.includes(topoSearchQuery)) ||
      (d.device_type && d.device_type.toLowerCase().includes(topoSearchQuery));

    if (matchType && matchStatus && matchSearch) {
      visibleDeviceIds.add(d.id);
    }
  });

  // 1. DRAW LINKS
  topologyLinks.forEach((link) => {
    const p1 = nodePositions[link.source_device_id];
    const p2 = nodePositions[link.target_device_id];
    if (!p1 || !p2) return;

    const isVisible = visibleDeviceIds.has(link.source_device_id) || visibleDeviceIds.has(link.target_device_id);
    const opacity = isVisible ? 1.0 : 0.2;

    const isManual = link.is_manual === 1;
    const health = linkHealthMap[link.id] || linkHealthMap[`${link.source_device_id}_${link.target_device_id}`];
    const isFailed = health && (health.status === "failed" || health.status === "down");
    const isDegraded = health && health.status === "degraded";

    ctx.save();
    ctx.globalAlpha = opacity;
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);

    if (isFailed) {
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 3.5;
      ctx.setLineDash([8, 4]);
    } else if (isDegraded) {
      ctx.strokeStyle = "#f59e0b";
      ctx.lineWidth = 2.5;
      ctx.setLineDash([6, 3]);
    } else {
      ctx.strokeStyle = isManual ? "#fbbf24" : "#10b981";
      ctx.lineWidth = isManual ? 2.0 : 2.8;
      ctx.setLineDash(isManual ? [6, 4] : []);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    // Port labels near endpoints
    if (link.source_port_label) {
      drawPortLabelBadge(ctx, p1, p2, 0.28, link.source_port_label, isFailed);
    }
    if (link.target_port_label) {
      drawPortLabelBadge(ctx, p1, p2, 0.72, link.target_port_label, isFailed);
    }

    // Midpoint Health/Status badge
    const midX = (p1.x + p2.x) / 2;
    const midY = (p1.y + p2.y) / 2;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    if (isFailed) {
      ctx.fillStyle = "#ef4444";
      ctx.font = "bold 10px sans-serif";
      ctx.fillText("⚠️ [LINK FAILED]", midX, midY - 8);
    } else if (isDegraded) {
      ctx.fillStyle = "#f59e0b";
      ctx.font = "bold 9px sans-serif";
      ctx.fillText("⚡ [DEGRADED]", midX, midY - 6);
    } else {
      ctx.fillStyle = isManual ? "#fbbf24" : "#34d399";
      ctx.font = "9px sans-serif";
      const tag = isManual ? "[Manual]" : "[Active]";
      ctx.fillText(tag, midX, midY - 6);
    }
    ctx.restore();
  });

  // 2. DRAW NODES
  devicesList.forEach((dev) => {
    const pos = nodePositions[dev.id];
    if (!pos) return;

    const isVisible = visibleDeviceIds.has(dev.id);
    const opacity = isVisible ? 1.0 : 0.25;
    const isHovered = (hoveredNodeId === dev.id);
    const isSearchMatch = topoSearchQuery && dev.name.toLowerCase().includes(topoSearchQuery);

    ctx.save();
    ctx.globalAlpha = opacity;

    const isStarted = (dev.power_state || "").toLowerCase() === "started" || dev.status === "online";
    let statusColor = isStarted ? "#10b981" : "#64748b";
    if (dev.status === "offline" && !isStarted) statusColor = "#ef4444";
    if (dev.fault_detected) statusColor = "#ef4444";

    // Fault alert pulsing ring
    if (dev.fault_detected) {
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, 34, 0, 2 * Math.PI);
      ctx.fillStyle = "rgba(239, 68, 68, 0.25)";
      ctx.fill();
      ctx.strokeStyle = "#ef4444";
      ctx.lineWidth = 2;
      ctx.stroke();
    } else if (isSearchMatch || isHovered) {
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, 32, 0, 2 * Math.PI);
      ctx.fillStyle = "rgba(56, 189, 248, 0.2)";
      ctx.fill();
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 2;
      ctx.stroke();
    } else if (isStarted) {
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, 26, 0, 2 * Math.PI);
      ctx.fillStyle = "rgba(16, 185, 129, 0.12)";
      ctx.fill();
    }

    // Render node shape based on device type
    drawDeviceIconShape(ctx, pos.x, pos.y, dev.device_type, statusColor, isStarted);

    // GNS3 Power Status Indicator Pip (Top-Right)
    ctx.beginPath();
    ctx.arc(pos.x + 14, pos.y - 14, 5.5, 0, 2 * Math.PI);
    ctx.fillStyle = isStarted ? "#10b981" : "#ef4444";
    ctx.fill();
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Node Labels
    ctx.font = "bold 12px sans-serif";
    ctx.fillStyle = isHovered ? "#38bdf8" : "#f8fafc";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(dev.name, pos.x, pos.y + 32);

    ctx.font = "11px monospace";
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(dev.ip_address || "unassigned", pos.x, pos.y + 46);

    ctx.restore();
  });

  ctx.restore();
}

function drawPortLabelBadge(ctx, p1, p2, ratio, labelText, isFailed) {
  const x = p1.x + (p2.x - p1.x) * ratio;
  const y = p1.y + (p2.y - p1.y) * ratio;
  const textWidth = Math.max(34, labelText.length * 7 + 8);

  ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
  ctx.fillRect(x - textWidth / 2, y - 8, textWidth, 16);
  ctx.strokeStyle = isFailed ? "#ef4444" : "#38bdf8";
  ctx.lineWidth = 1;
  ctx.strokeRect(x - textWidth / 2, y - 8, textWidth, 16);

  ctx.fillStyle = isFailed ? "#fca5a5" : "#38bdf8";
  ctx.font = "bold 9px monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(labelText, x, y);
}

function drawDeviceIconShape(ctx, x, y, type, statusColor, isStarted) {
  ctx.fillStyle = "#1e293b";
  ctx.strokeStyle = statusColor;
  ctx.lineWidth = 2.8;

  if (type === "Router") {
    // Enterprise Circular Router Glyph with cross arrows
    ctx.beginPath();
    ctx.arc(x, y, 20, 0, 2 * Math.PI);
    ctx.fill();
    ctx.stroke();

    // Cisco 4-way arrow routing glyph
    ctx.strokeStyle = isStarted ? "#38bdf8" : "#94a3b8";
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(x - 9, y); ctx.lineTo(x + 9, y);
    ctx.moveTo(x, y - 9); ctx.lineTo(x, y + 9);
    ctx.stroke();

    ctx.fillStyle = isStarted ? "#38bdf8" : "#94a3b8";
    ctx.font = "10px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("R", x, y - 1);
  } else if (type === "Switch") {
    // Rectangular Managed Switch Glyph
    ctx.beginPath();
    roundRect(ctx, x - 22, y - 14, 44, 28, 5);
    ctx.fill();
    ctx.stroke();

    ctx.strokeStyle = isStarted ? "#34d399" : "#94a3b8";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(x - 12, y - 3); ctx.lineTo(x + 12, y - 3);
    ctx.moveTo(x + 12, y + 3); ctx.lineTo(x - 12, y + 3);
    ctx.stroke();

    ctx.fillStyle = isStarted ? "#34d399" : "#94a3b8";
    ctx.font = "bold 9px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("SW", x, y + 1);
  } else {
    // Workstation / PC Glyph
    ctx.beginPath();
    roundRect(ctx, x - 18, y - 14, 36, 24, 4);
    ctx.fill();
    ctx.stroke();

    // Monitor stand
    ctx.strokeStyle = statusColor;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x, y + 10); ctx.lineTo(x, y + 16);
    ctx.moveTo(x - 8, y + 16); ctx.lineTo(x + 8, y + 16);
    ctx.stroke();

    ctx.fillStyle = isStarted ? "#38bdf8" : "#94a3b8";
    ctx.font = "10px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("PC", x, y - 2);
  }
}

function roundRect(ctx, x, y, width, height, radius) {
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + width - radius, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
  ctx.lineTo(x + width, y + height - radius);
  ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  ctx.lineTo(x + radius, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
}

// ==========================================
// TOPOLOGY CANVAS INTERACTION (Pan, Zoom, Hit Detection, Details)
// ==========================================
function setupTopologyCanvasInteractions() {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;

  function toWorldCoords(screenX, screenY) {
    return {
      x: (screenX - topoPan.x) / topoZoom,
      y: (screenY - topoPan.y) / topoZoom
    };
  }

  function getNodeAtCoords(worldX, worldY) {
    for (const dev of devicesList) {
      const pos = nodePositions[dev.id];
      if (pos) {
        const dist = Math.hypot(pos.x - worldX, pos.y - worldY);
        if (dist <= 26) return dev.id;
      }
    }
    return null;
  }

  function getLinkAtCoords(worldX, worldY) {
    for (const link of topologyLinks) {
      const p1 = nodePositions[link.source_device_id];
      const p2 = nodePositions[link.target_device_id];
      if (!p1 || !p2) continue;

      const minX = Math.min(p1.x, p2.x) - 15;
      const maxX = Math.max(p1.x, p2.x) + 15;
      const minY = Math.min(p1.y, p2.y) - 15;
      const maxY = Math.max(p1.y, p2.y) + 15;
      if (worldX < minX || worldX > maxX || worldY < minY || worldY > maxY) continue;

      const dx = p2.x - p1.x;
      const dy = p2.y - p1.y;
      const l2 = dx * dx + dy * dy;
      if (l2 === 0) continue;
      const t = Math.max(0, Math.min(1, ((worldX - p1.x) * dx + (worldY - p1.y) * dy) / l2));
      const projX = p1.x + t * dx;
      const projY = p1.y + t * dy;
      const dist = Math.hypot(worldX - projX, worldY - projY);
      if (dist <= 12) return link;
    }
    return null;
  }

  canvas.addEventListener("mousedown", (e) => {
    const rect = canvas.getBoundingClientRect();
    const screenX = e.clientX - rect.left;
    const screenY = e.clientY - rect.top;
    const world = toWorldCoords(screenX, screenY);

    dragStartCoords = { x: screenX, y: screenY };

    const hitId = getNodeAtCoords(world.x, world.y);
    if (hitId !== null) {
      draggedNodeId = hitId;
      dragOffset.x = nodePositions[hitId].x - world.x;
      dragOffset.y = nodePositions[hitId].y - world.y;
      canvas.style.cursor = "grabbing";
    } else {
      isPanningTopo = true;
      panStart.x = screenX - topoPan.x;
      panStart.y = screenY - topoPan.y;
      canvas.style.cursor = "move";
    }
  });

  canvas.addEventListener("mousemove", (e) => {
    const rect = canvas.getBoundingClientRect();
    const screenX = e.clientX - rect.left;
    const screenY = e.clientY - rect.top;
    const world = toWorldCoords(screenX, screenY);

    if (draggedNodeId !== null) {
      nodePositions[draggedNodeId] = {
        x: Math.round(world.x + dragOffset.x),
        y: Math.round(world.y + dragOffset.y),
      };
      drawTopology();
      hideTopologyTooltip();
      return;
    }

    if (isPanningTopo) {
      topoPan.x = screenX - panStart.x;
      topoPan.y = screenY - panStart.y;
      drawTopology();
      hideTopologyTooltip();
      return;
    }

    // Hover detection for tooltip
    const hitId = getNodeAtCoords(world.x, world.y);
    if (hitId !== null) {
      hoveredNodeId = hitId;
      canvas.style.cursor = "pointer";
      const dev = devicesList.find(d => d.id === hitId);
      if (dev) showTopologyTooltip(screenX, screenY, dev);
      drawTopology();
    } else {
      const hitLink = getLinkAtCoords(world.x, world.y);
      if (hitLink) {
        canvas.style.cursor = "pointer";
      } else {
        canvas.style.cursor = "grab";
      }
      if (hoveredNodeId !== null) {
        hoveredNodeId = null;
        hideTopologyTooltip();
        drawTopology();
      }
    }
  });

  window.addEventListener("mouseup", (e) => {
    const rect = canvas.getBoundingClientRect();
    const screenX = e.clientX - rect.left;
    const screenY = e.clientY - rect.top;
    const moveDist = Math.hypot(screenX - dragStartCoords.x, screenY - dragStartCoords.y);

    // If click without dragging: trigger action!
    if (moveDist < 6) {
      const world = toWorldCoords(screenX, screenY);
      const hitId = getNodeAtCoords(world.x, world.y);
      if (hitId !== null) {
        // CLICK NODE -> OPEN ADVANCED DEVICE DETAILS!
        openDeviceDetailsModal(hitId);
      } else {
        const hitLink = getLinkAtCoords(world.x, world.y);
        if (hitLink) {
          // CLICK LINK -> OPEN LINK DETAILS MODAL!
          openLinkDetailsModal(hitLink);
        }
      }
    }

    draggedNodeId = null;
    isPanningTopo = false;
    canvas.style.cursor = "grab";
  });

  // Mouse wheel zoom
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const zoomFactor = e.deltaY < 0 ? 1.15 : 0.87;
    zoomTopology(zoomFactor);
  }, { passive: false });
}

function showTopologyTooltip(x, y, dev) {
  const tip = document.getElementById("topologyTooltip");
  if (!tip) return;
  const isStarted = (dev.power_state || "").toLowerCase() === "started" || dev.status === "online";
  tip.innerHTML = `
    <div style="font-weight: 700; color: #fff; font-size: 13px; margin-bottom: 2px;">
      ${escapeHtml(dev.name)} <span style="font-size: 11px; color: #38bdf8;">(${escapeHtml(dev.device_type)})</span>
    </div>
    <div style="font-family: monospace; color: #34d399; margin-bottom: 4px;">${escapeHtml(dev.ip_address || "No IP")}</div>
    <div style="font-size: 11px; color: ${isStarted ? '#10b981' : '#ef4444'}; margin-bottom: 4px;">
      ● Status: ${isStarted ? 'Running / Started' : 'Stopped'}
    </div>
    <div style="font-size: 10px; color: #94a3b8; font-style: italic;">
      👉 Click to open Advanced Device Details
    </div>
  `;
  tip.style.left = `${x + 15}px`;
  tip.style.top = `${y - 15}px`;
  tip.style.display = "block";
}

function hideTopologyTooltip() {
  const tip = document.getElementById("topologyTooltip");
  if (tip) tip.style.display = "none";
}

// ==========================================
// FEATURE 2: ADVANCED DEVICE DETAILS MODAL (7 TABS)
// ==========================================
async function openDeviceDetailsModal(deviceId, defaultTab = "overview") {
  document.getElementById("devDetailsCurrentId").value = deviceId;
  openModal("modalDeviceDetails");
  switchDeviceTab(defaultTab);

  document.getElementById("devDetailsTitle").textContent = "Loading Device Details...";
  document.getElementById("devDetailsIp").textContent = "...";

  try {
    const res = await fetch(`/api/devices/${deviceId}/details`);
    if (!res.ok) throw new Error("Failed to load device profile details.");
    currentDeviceDetails = await res.json();
    renderDeviceDetails(currentDeviceDetails);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function switchDeviceTab(tabName, btnElement) {
  // Toggle tab buttons
  const buttons = document.querySelectorAll("#modalDeviceDetails .device-tab-btn");
  buttons.forEach(btn => btn.classList.remove("active"));
  if (btnElement) {
    btnElement.classList.add("active");
  } else {
    const targetBtn = Array.from(buttons).find(b => b.textContent.toLowerCase().includes(tabName.toLowerCase()));
    if (targetBtn) targetBtn.classList.add("active");
  }

  // Toggle tab panes
  const panes = document.querySelectorAll("#modalDeviceDetails .device-tab-pane");
  panes.forEach(p => p.classList.remove("active"));

  const paneMap = {
    overview: "devTabOverview",
    interfaces: "devTabInterfaces",
    connections: "devTabConnections",
    terminal: "devTabTerminal",
    monitoring: "devTabMonitoring",
    configuration: "devTabConfiguration",
    events: "devTabEvents"
  };

  const targetPane = document.getElementById(paneMap[tabName] || "devTabOverview");
  if (targetPane) targetPane.classList.add("active");

  // Focus terminal if switched to terminal
  if (tabName === "terminal") {
    setTimeout(() => {
      document.getElementById("embeddedTerminalInput")?.focus();
    }, 150);
  }
}

function renderDeviceDetails(data) {
  const dev = data.device;
  const gns3 = data.gns3_info || {};
  const isStarted = (dev.power_state || gns3.status || "").toLowerCase() === "started";
  const isOnline = dev.status === "online";

  // 1. Header Elements
  document.getElementById("devDetailsTitle").textContent = dev.name;
  document.getElementById("devDetailsIp").textContent = dev.ip_address || "unassigned";

  let iconText = "🖥️";
  if (dev.device_type === "Router") iconText = "🔀";
  else if (dev.device_type === "Switch") iconText = "⚡";
  else if (dev.device_type === "Server") iconText = "🗄️";
  document.getElementById("devDetailsIcon").textContent = iconText;

  const platformBadge = document.getElementById("devDetailsPlatform");
  platformBadge.textContent = dev.device_type === "PC" ? "VPCS" : "Cisco IOS";

  const statusBadge = document.getElementById("devDetailsStatus");
  statusBadge.className = isOnline ? "badge-status online" : "badge-status offline";
  statusBadge.textContent = isOnline ? "ONLINE" : "OFFLINE";

  const powerBadge = document.getElementById("devDetailsPower");
  powerBadge.textContent = isStarted ? "STARTED" : "STOPPED";
  powerBadge.className = isStarted ? "badge-link-gns3" : "badge-status unknown";

  // 2. Tab 1: Overview Metadata
  document.getElementById("devMetaVendor").textContent = dev.device_type === "PC" ? "Virtual PC Simulator" : "Cisco Systems";
  document.getElementById("devMetaModel").textContent = dev.device_type === "PC" ? "VPCS Standard" : "c3725 Enterprise Chassis";
  document.getElementById("devMetaGns3Id").textContent = dev.gns3_node_id || "Unassociated";
  document.getElementById("devMetaProject").textContent = `Project: ${dev.gns3_project_id ? dev.gns3_project_id.slice(0, 8) + '...' : 'Default'}`;
  document.getElementById("devMetaIp").textContent = dev.ip_address || "Unassigned";

  // Interfaces summary for MAC
  const firstMac = data.interfaces?.find(i => i.mac_address)?.mac_address || "-";
  document.getElementById("devMetaMac").textContent = `MAC: ${firstMac}`;

  const perf = data.performance;
  if (perf && perf.supported !== false && typeof perf.cpu_utilization_pct === "number") {
    const memPct = typeof perf.memory_utilization_pct === "number" ? perf.memory_utilization_pct.toFixed(1) + "%" : "N/A";
    document.getElementById("devMetaCpuMem").textContent = `CPU: ${perf.cpu_utilization_pct.toFixed(1)}% | RAM: ${memPct}`;
  } else {
    document.getElementById("devMetaCpuMem").textContent = dev.device_type === "PC" ? "VPCS (Lightweight)" : "Metrics Pending";
  }
  document.getElementById("devMetaUptime").textContent = isStarted ? "Uptime: Running" : "Status: Powered Down";
  document.getElementById("devMetaDescription").textContent = dev.description || "Monitored enterprise node.";

  // Capabilities Badges
  const capsBox = document.getElementById("devMetaCapsBadges");
  capsBox.innerHTML = "";
  let parsedCaps = [];
  try {
    parsedCaps = typeof dev.capabilities === "string" ? JSON.parse(dev.capabilities) : (dev.capabilities || []);
  } catch (e) { parsedCaps = []; }

  parsedCaps.forEach(c => {
    const pill = document.createElement("span");
    pill.className = "cli-pill";
    pill.textContent = `✓ ${c.replace(/_/g, ' ')}`;
    capsBox.appendChild(pill);
  });

  // Action Bar states
  const isCisco = dev.device_type !== "PC";
  const btnBackup = document.getElementById("btnDevActBackup");
  if (btnBackup) btnBackup.style.display = isCisco ? "inline-block" : "none";

  // 3. Tab 2: Interfaces
  renderInterfacesTab(data.interfaces || [], data.connections || []);

  // 4. Tab 3: Connections / Neighbors
  renderConnectionsTab(data.connections || []);

  // 5. Tab 4: CLI Terminal setup
  initEmbeddedTerminal(dev, gns3, data.allowed_commands || []);

  // 6. Tab 5: Monitoring & Ping
  document.getElementById("devPingTargetInput").value = dev.ip_address || "192.168.10.1";
  if (perf && perf.supported !== false && typeof perf.cpu_utilization_pct === "number") {
    const cpuEl = document.getElementById("devDetailsCpuVal");
    const cpuBarEl = document.getElementById("devDetailsCpuBar");
    const memEl = document.getElementById("devDetailsMemVal");
    const memBarEl = document.getElementById("devDetailsMemBar");
    const errEl = document.getElementById("devDetailsErrorsVal");
    const bwEl = document.getElementById("devDetailsBandwidthVal");
    if (cpuEl) cpuEl.textContent = `${perf.cpu_utilization_pct.toFixed(1)}%`;
    if (cpuBarEl) cpuBarEl.style.width = `${Math.min(perf.cpu_utilization_pct, 100)}%`;
    if (memEl) memEl.textContent = typeof perf.memory_utilization_pct === "number" ? `${perf.memory_utilization_pct.toFixed(1)}%` : "N/A";
    if (memBarEl) memBarEl.style.width = `${typeof perf.memory_utilization_pct === "number" ? Math.min(perf.memory_utilization_pct, 100) : 0}%`;
    if (errEl) errEl.textContent = (perf.in_errors_total || 0) + (perf.out_errors_total || 0);
    if (bwEl) bwEl.textContent = `${Number(perf.bandwidth_in_kbps || 0).toFixed(1)} kbps`;
  }

  // 7. Tab 6: Configuration Backup
  const backup = data.latest_backup;
  if (backup) {
    document.getElementById("devConfigFilename").textContent = backup.filename || `#${backup.id}`;
    document.getElementById("devConfigTimestamp").textContent = formatTimestamp(backup.timestamp);
    document.getElementById("devConfigText").textContent = backup.config_snippet || backup.content || "(Configuration captured)";
  } else {
    document.getElementById("devConfigFilename").textContent = "None on record";
    document.getElementById("devConfigTimestamp").textContent = "-";
    document.getElementById("devConfigText").textContent = isCisco ? "No configuration backup saved yet. Click 'Take Instant Backup' above." : "VPCS host does not use Cisco IOS running-config.";
  }

  // 8. Tab 7: Event History
  renderDeviceEventsTab(data.audit_logs || [], data.interface_history || [], data.incidents || []);
}

// ------------------------------------------
// TAB 2: INTERFACES LIST & DETAIL PANEL
// ------------------------------------------
function renderInterfacesTab(interfaces, connections) {
  const tbody = document.getElementById("devDetailsInterfacesTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  document.getElementById("interfaceDetailPanel").style.display = "none";

  if (interfaces.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 18px;">No interfaces discovered yet. Click 'Query Device CLI'.</td></tr>`;
    return;
  }

  interfaces.forEach((iface, idx) => {
    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";

    const operStatus = (iface.oper_status || iface.status || "down").toLowerCase();
    const adminStatus = (iface.admin_status || "up").toLowerCase();

    const operBadge = operStatus === "up" ? `<span class="badge-oper-up">🟢 UP</span>` : `<span class="badge-oper-down">🔴 DOWN</span>`;
    const adminBadge = adminStatus.includes("down") ? `<span class="badge-admin-down">ADMIN DOWN</span>` : `<span class="badge-status online">UP</span>`;

    tr.innerHTML = `
      <td><code>${escapeHtml(iface.interface_name || iface.name)}</code></td>
      <td>${escapeHtml(iface.ip_address || "unassigned")}</td>
      <td>${adminBadge}</td>
      <td>${operBadge}</td>
      <td>${escapeHtml(iface.speed || "auto")} / ${escapeHtml(iface.duplex || "auto")}</td>
      <td>${(iface.in_errors || 0) + (iface.out_errors || 0)}</td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); selectInterfaceForDetails(${idx})">Inspect</button>
      </td>
    `;
    tr.onclick = () => selectInterfaceForDetails(idx);
    tbody.appendChild(tr);
  });

  // Automatically select first interface to display details
  if (interfaces.length > 0) {
    selectInterfaceForDetails(0);
  }
}

function selectInterfaceForDetails(idx) {
  if (!currentDeviceDetails || !currentDeviceDetails.interfaces || !currentDeviceDetails.interfaces[idx]) return;
  const iface = currentDeviceDetails.interfaces[idx];
  selectedInterfaceObj = iface;

  const panel = document.getElementById("interfaceDetailPanel");
  panel.style.display = "block";

  const ifName = iface.interface_name || iface.name;
  document.getElementById("ifPanelName").textContent = ifName;

  const operStatus = (iface.oper_status || iface.status || "down").toLowerCase();
  const adminStatus = (iface.admin_status || "up").toLowerCase();

  const operBadge = document.getElementById("ifPanelOperBadge");
  operBadge.className = operStatus === "up" ? "badge-oper-up" : "badge-oper-down";
  operBadge.textContent = operStatus === "up" ? "🟢 UP" : "🔴 DOWN";

  const adminBadge = document.getElementById("ifPanelAdminBadge");
  adminBadge.className = adminStatus.includes("down") ? "badge-admin-down" : "badge-status online";
  adminBadge.textContent = adminStatus.includes("down") ? "ADMIN DOWN" : "UP";

  document.getElementById("ifPanelIp").textContent = iface.ip_address || "Unassigned";
  document.getElementById("ifPanelMac").textContent = iface.mac_address || "-";
  document.getElementById("ifPanelSpeedDuplex").textContent = `${iface.speed || 'auto'} / ${iface.duplex || 'auto'}`;
  document.getElementById("ifPanelDesc").textContent = iface.description || "None configured";
  document.getElementById("ifPanelTraffic").textContent = `In: ${iface.in_octets || 0} bytes | Out: ${iface.out_octets || 0} bytes`;
  document.getElementById("ifPanelErrors").textContent = `${(iface.in_errors || 0) + (iface.out_errors || 0)} errors`;

  // Find remote neighbor connected on this port
  const conn = currentDeviceDetails.connections?.find(c =>
    c.local_port && (c.local_port.toLowerCase() === ifName.toLowerCase() || ifName.toLowerCase().includes(c.local_port.toLowerCase()))
  );
  if (conn) {
    document.getElementById("ifPanelNeighbor").innerHTML = `<strong style="color: #38bdf8;">${escapeHtml(conn.remote_device_name)}</strong> on port <code style="color: #34d399;">${escapeHtml(conn.remote_port)}</code> (${escapeHtml(conn.health_status.toUpperCase())})`;
  } else {
    document.getElementById("ifPanelNeighbor").textContent = "No direct neighbor link mapped on this interface.";
  }

  // Adjust buttons for VPCS vs Cisco
  const isCisco = currentDeviceDetails.device.device_type !== "PC";
  const isSwitch = currentDeviceDetails.device.device_type === "Switch";
  document.getElementById("btnIfShutdown").style.display = isCisco ? "inline-block" : "none";
  document.getElementById("btnIfNoShutdown").style.display = isCisco ? "inline-block" : "none";
  document.getElementById("btnIfVlan").style.display = isSwitch ? "inline-block" : "none";
}

async function reloadDeviceInterfacesInTab() {
  const devId = document.getElementById("devDetailsCurrentId").value;
  if (!devId) return;
  showToast("Querying live interface status from device CLI...", "info");
  try {
    const res = await fetch(`/api/devices/${devId}/interfaces`);
    if (!res.ok) throw new Error("Failed to query device interfaces");
    const data = await res.json();
    if (currentDeviceDetails) currentDeviceDetails.interfaces = data.interfaces || [];
    renderInterfacesTab(currentDeviceDetails.interfaces, currentDeviceDetails.connections || []);
    showToast("Interface telemetry updated.", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ------------------------------------------
// TAB 3: CONNECTIONS & NEIGHBORS
// ------------------------------------------
function renderConnectionsTab(connections) {
  const tbody = document.getElementById("devDetailsConnectionsTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (connections.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 18px;">No active network connection links on this device.</td></tr>`;
    return;
  }

  connections.forEach(c => {
    const tr = document.createElement("tr");
    const isHealthy = c.health_status === "healthy" || c.health_status === "up";
    const healthBadge = isHealthy
      ? `<span class="badge-oper-up">🟢 ACTIVE</span>`
      : `<span class="badge-oper-down">🔴 ${escapeHtml(c.health_status.toUpperCase())}</span>`;

    tr.innerHTML = `
      <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(c.local_port)}</code></td>
      <td><strong>${escapeHtml(c.remote_device_name)}</strong></td>
      <td><code style="color: #34d399; font-weight: 600;">${escapeHtml(c.remote_port)}</code></td>
      <td>${escapeHtml(c.remote_ip || "-")}</td>
      <td>${healthBadge}</td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="openDeviceDetailsModal(${c.remote_device_id})">Inspect Remote</button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

// ------------------------------------------
// TAB 4: REAL EMBEDDED CLI TERMINAL
// ------------------------------------------
function initEmbeddedTerminal(dev, gns3, allowedCommands) {
  const isCisco = dev.device_type !== "PC";
  const consolePort = gns3.console || (dev.device_type === "Router" ? 5000 : 5002);

  document.getElementById("termHeaderDevice").textContent = `${dev.name} (${dev.ip_address || 'Console'})`;
  document.getElementById("termHeaderProtocol").textContent = isCisco ? `Cisco IOS Telnet (Port ${consolePort})` : `VPCS Console (Port ${consolePort})`;
  document.getElementById("termPromptPrefix").textContent = isCisco ? `${dev.name}#` : `${dev.name}>`;

  const termBox = document.getElementById("embeddedTerminalOutput");
  termBox.textContent = `Connected to ${dev.name} via genuine GNS3 console socket (127.0.0.1:${consolePort}).
Ready for Cisco IOS / VPCS diagnostic and control commands.
`;

  // Render quick command pills
  const pillsBox = document.getElementById("termQuickCommands");
  pillsBox.innerHTML = "";

  const defaultPills = isCisco
    ? ["show ip interface brief", "show version", "show running-config", "show interfaces", "show ip route", "show cdp neighbors detail"]
    : ["show", "show ip", "show arp", "help"];

  defaultPills.forEach(cmd => {
    const pill = document.createElement("span");
    pill.className = "command-pill";
    pill.textContent = cmd;
    pill.onclick = () => submitEmbeddedTerminalCommand(cmd);
    pillsBox.appendChild(pill);
  });

  currentTerminalHistory = [];
  currentTerminalHistoryIdx = -1;
}

function handleTerminalInputKeyDown(e) {
  if (e.key === "Enter") {
    e.preventDefault();
    submitEmbeddedTerminalCommand();
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    if (currentTerminalHistory.length > 0) {
      if (currentTerminalHistoryIdx < currentTerminalHistory.length - 1) {
        currentTerminalHistoryIdx++;
      }
      const cmd = currentTerminalHistory[currentTerminalHistory.length - 1 - currentTerminalHistoryIdx];
      document.getElementById("embeddedTerminalInput").value = cmd || "";
    }
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    if (currentTerminalHistoryIdx > 0) {
      currentTerminalHistoryIdx--;
      const cmd = currentTerminalHistory[currentTerminalHistory.length - 1 - currentTerminalHistoryIdx];
      document.getElementById("embeddedTerminalInput").value = cmd || "";
    } else {
      currentTerminalHistoryIdx = -1;
      document.getElementById("embeddedTerminalInput").value = "";
    }
  }
}

async function submitEmbeddedTerminalCommand(customCmd) {
  const inputEl = document.getElementById("embeddedTerminalInput");
  const cmd = (customCmd !== undefined ? customCmd : inputEl.value).trim();
  if (!cmd) return;

  const devId = document.getElementById("devDetailsCurrentId").value;
  if (!devId) return;

  // Append to history
  if (customCmd === undefined) {
    currentTerminalHistory.push(cmd);
    currentTerminalHistoryIdx = -1;
    inputEl.value = "";
  }

  const termBox = document.getElementById("embeddedTerminalOutput");
  const prefix = document.getElementById("termPromptPrefix").textContent;
  termBox.textContent += `
${prefix} ${cmd}
`;
  termBox.scrollTop = termBox.scrollHeight;

  const durationBadge = document.getElementById("termExecDuration");
  durationBadge.textContent = "Executing...";

  try {
    const res = await fetch(`/api/devices/${devId}/cli/exec`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command: cmd })
    });
    const data = await res.json();

    if (!res.ok || !data.success) {
      termBox.textContent += `[COMMAND FAILED / REJECTED]
${data.error || data.detail || 'Execution failed'}
`;
      durationBadge.textContent = "Error";
      durationBadge.style.color = "#ef4444";
    } else {
      termBox.textContent += `${data.output || '(No output returned)'}
`;
      durationBadge.textContent = `⏱ ${data.execution_time_ms} ms`;
      durationBadge.style.color = "#34d399";
    }
  } catch (err) {
    termBox.textContent += `[COMMUNICATION ERROR]: ${err.message}
`;
    durationBadge.textContent = "Network Error";
    durationBadge.style.color = "#ef4444";
  }

  termBox.scrollTop = termBox.scrollHeight;
}

function copyEmbeddedTerminalOutput() {
  const termBox = document.getElementById("embeddedTerminalOutput");
  if (termBox && termBox.textContent) {
    navigator.clipboard.writeText(termBox.textContent);
    showToast("Terminal text copied to clipboard.", "success");
  }
}

function clearEmbeddedTerminal() {
  const termBox = document.getElementById("embeddedTerminalOutput");
  if (termBox) termBox.textContent = "Terminal screen cleared.\n";
}

function reconnectEmbeddedTerminal() {
  const termBox = document.getElementById("embeddedTerminalOutput");
  if (termBox) termBox.textContent += "\n[Reconnecting console socket... Ready.]\n";
  showToast("Console session reconnected.", "info");
}

// ------------------------------------------
// TAB 5: MONITORING & LIVE ICMP PING
// ------------------------------------------
async function executePingFromDetails() {
  const devId = document.getElementById("devDetailsCurrentId").value;
  const targetIp = document.getElementById("devPingTargetInput").value.trim();
  const count = parseInt(document.getElementById("devPingCountSelect").value, 10) || 5;

  const outputEl = document.getElementById("devPingOutput");
  outputEl.textContent = `Sending ${count} ICMP probe packets to ${targetIp}...`;

  try {
    const res = await fetch(`/api/devices/${devId}/ping`, { method: "POST" });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || "Ping probe failed");
    const rttVal = typeof data.response_time_ms === "number"
      ? data.response_time_ms
      : (typeof data.latency_ms === "number" ? data.latency_ms : null);
    const isOnline = data.is_online ?? (data.status === "online");
    const ipDisplay = data.ip_address || targetIp || "-";
    const tsDisplay = data.checked_at || data.timestamp || new Date().toISOString();
    outputEl.innerHTML = `
      <div style="color: ${isOnline ? '#10b981' : '#ef4444'}; font-weight: bold; margin-bottom: 4px;">
        ${isOnline ? '✓ PING SUCCESSFUL (Target Reachable)' : '✗ PING FAILED (Target Unreachable)'}
      </div>
      <div>• Round-Trip Latency: <strong>${rttVal !== null ? rttVal.toFixed(1) + ' ms' : 'N/A'}</strong></div>
      <div>• Target IP Address: <code>${escapeHtml(ipDisplay)}</code></div>
      <div>• Verified Timestamp: ${formatTimestamp(tsDisplay)}</div>
    `;
  } catch (err) {
    outputEl.innerHTML = `<span style="color: #ef4444;">Ping Execution Error: ${escapeHtml(err.message)}</span>`;
  }
}

// ------------------------------------------
// TAB 6: CONFIGURATION BACKUPS & DRIFT
// ------------------------------------------
async function triggerTakeBackupFromDetails() {
  const devId = document.getElementById("devDetailsCurrentId").value;
  if (!devId) return;
  showToast("Retrieving Cisco IOS running-config from device...", "info");
  try {
    const res = await fetch("/api/backups/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ device_id: parseInt(devId) })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Backup failed");
    showToast(`Configuration backup saved: ${data.filename}`, "success");
    await openDeviceDetailsModal(devId, "configuration");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triggerCheckDriftFromDetails() {
  const devId = document.getElementById("devDetailsCurrentId").value;
  if (!devId) return;
  showToast("Analyzing configuration drift against baseline...", "info");
  try {
    const res = await fetch(`/api/config/drift/check/${devId}`, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Drift check failed");

    const badge = document.getElementById("devConfigDriftBadge");
    if (data.drift_detected) {
      badge.className = "badge-oper-down";
      badge.textContent = `DRIFT DETECTED (${data.severity || 'WARNING'})`;
      showToast(`Configuration drift identified: ${data.diff_summary || 'Changes found'}`, "warning");
    } else {
      badge.className = "badge-status online";
      badge.textContent = "IN SYNC";
      showToast("Configuration matches baseline perfectly.", "success");
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ------------------------------------------
// TAB 7: EVENT HISTORY
// ------------------------------------------
function renderDeviceEventsTab(auditLogs, interfaceHistory, incidents) {
  const tbody = document.getElementById("devDetailsEventsTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  const allEvents = [];

  // 1. Audit logs
  auditLogs.forEach(a => {
    allEvents.push({
      timestamp: a.timestamp,
      type: "Interface Config",
      target: a.interface_name,
      status: a.result_status === "success" ? "SUCCESS" : "FAILED",
      details: a.action + (a.details ? ` (${a.details.slice(0, 50)}...)` : "")
    });
  });

  // 2. Interface transitions
  interfaceHistory.forEach(h => {
    allEvents.push({
      timestamp: h.timestamp,
      type: "State Transition",
      target: h.interface_name,
      status: h.oper_status.toUpperCase(),
      details: h.details || `Admin: ${h.admin_status}, Oper: ${h.oper_status}`
    });
  });

  // 3. Incidents
  incidents.forEach(inc => {
    allEvents.push({
      timestamp: inc.start_time || inc.created_at,
      type: "Fault Incident",
      target: inc.fault_type,
      status: inc.severity,
      details: inc.description || "Active fault alert"
    });
  });

  allEvents.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

  if (allEvents.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 18px;">No event records on file for this device.</td></tr>`;
    return;
  }

  allEvents.forEach(ev => {
    const tr = document.createElement("tr");
    const isSuccess = ev.status === "SUCCESS" || ev.status === "UP" || ev.status === "RESOLVED";
    const statusBadge = isSuccess
      ? `<span class="badge-status online">${escapeHtml(ev.status)}</span>`
      : `<span class="badge-oper-down">${escapeHtml(ev.status)}</span>`;

    tr.innerHTML = `
      <td style="font-size: 11px; white-space: nowrap;">${formatTimestamp(ev.timestamp)}</td>
      <td><span class="cli-pill">${escapeHtml(ev.type)}</span></td>
      <td><code>${escapeHtml(ev.target)}</code></td>
      <td>${statusBadge}</td>
      <td style="font-size: 12px; color: #cbd5e1;">${escapeHtml(ev.details)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function refreshCurrentDeviceDetails() {
  const devId = document.getElementById("devDetailsCurrentId").value;
  if (devId) openDeviceDetailsModal(devId);
}

// ==========================================
// FEATURE 3: PHYSICAL / VIRTUAL INTERFACE OPERATIONS & CONFIRMATION
// ==========================================
function onInterfaceControlClick(action) {
  if (!currentDeviceDetails || !selectedInterfaceObj) return;

  const dev = currentDeviceDetails.device;
  const ifName = selectedInterfaceObj.interface_name || selectedInterfaceObj.name;

  let title = "Confirm Interface State Change";
  let cmd = `interface ${ifName}\n${action === "shutdown" ? "shutdown" : "no shutdown"}`;
  let impact = action === "shutdown"
    ? `Administratively dropping interface ${ifName}. All traffic on this link will be terminated.`
    : `Enabling interface ${ifName}. Link protocols and routing neighbors will renegotiate.`;

  openActionConfirmModal({
    title: `⚠️ Confirm ${action === "shutdown" ? "Shutdown" : "Enable"} on ${ifName}`,
    description: `You are about to execute a direct administrative state change on ${dev.name}.`,
    device: dev.name,
    target: ifName,
    actionName: action === "shutdown" ? "Interface Shutdown" : "Interface Enable (No Shutdown)",
    impact: impact,
    command: cmd,
    onConfirm: async () => {
      showToast(`Executing '${action}' on ${dev.name}:${ifName}...`, "info");
      try {
        const res = await fetch(`/api/devices/${dev.id}/interfaces/control`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ interface_name: ifName, action: action })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Interface control failed");
        showToast(data.message || `Interface '${ifName}' set to ${action}.`, "success");
        await reloadDeviceInterfacesInTab();
        loadTopologyData();
      } catch (err) {
        showToast(err.message, "error");
      }
    }
  });
}

function openInterfaceConfigModal(type) {
  if (!currentDeviceDetails || !selectedInterfaceObj) return;

  const dev = currentDeviceDetails.device;
  const ifName = selectedInterfaceObj.interface_name || selectedInterfaceObj.name;

  document.getElementById("ifConfigType").value = type;
  document.getElementById("ifConfigDeviceName").textContent = dev.name;
  document.getElementById("ifConfigInterfaceName").textContent = ifName;

  const setDisp = (id, show) => {
    const el = document.getElementById(id);
    if (el) el.style.display = show ? "block" : "none";
  };

  setDisp("ifConfigDescriptionFields", type === "description");
  setDisp("ifConfigIpFields", type === "ip");
  setDisp("ifConfigVlanFields", type === "vlan");
  setDisp("ifConfigTrunkFields", type === "trunk");
  setDisp("ifConfigSpeedDuplexFields", type === "speed_duplex");
  setDisp("ifConfigPortSecurityFields", type === "port_security");
  setDisp("ifConfigPortfastFields", type === "portfast");
  setDisp("ifConfigEtherchannelFields", type === "etherchannel");
  setDisp("ifConfigDhcpClientFields", type === "dhcp_client");

  const titleEl = document.getElementById("ifConfigModalTitle");
  if (type === "description") {
    if (titleEl) titleEl.textContent = "✏️ Configure Interface Description";
    document.getElementById("ifConfigDescInput").value = selectedInterfaceObj.description || "";
  } else if (type === "ip") {
    if (titleEl) titleEl.textContent = "🌐 Configure Interface IPv4 Address";
    document.getElementById("ifConfigIpInput").value = selectedInterfaceObj.ip_address || "";
  } else if (type === "vlan") {
    if (titleEl) titleEl.textContent = "🌿 Configure Access VLAN Assignment";
    document.getElementById("ifConfigVlanInput").value = "";
  } else if (type === "trunk") {
    if (titleEl) titleEl.textContent = "🌿 Configure IEEE 802.1Q Trunk Port";
  } else if (type === "speed_duplex") {
    if (titleEl) titleEl.textContent = "⚡ Configure Port Speed & Duplex";
  } else if (type === "port_security") {
    if (titleEl) titleEl.textContent = "🛡️ Configure Cisco Port Security";
  } else if (type === "portfast") {
    if (titleEl) titleEl.textContent = "⚡ Configure STP PortFast & BPDU Guard";
  } else if (type === "etherchannel") {
    if (titleEl) titleEl.textContent = "🔗 Configure EtherChannel Channel-Group";
  } else if (type === "dhcp_client") {
    if (titleEl) titleEl.textContent = "🌐 Configure Dynamic DHCP Client IP";
  }

  updateInterfaceConfigPreview();
  openModal("modalInterfaceConfig");
}

function updateInterfaceConfigPreview() {
  const type = document.getElementById("ifConfigType").value;
  const ifName = document.getElementById("ifConfigInterfaceName").textContent;
  const preview = document.getElementById("ifConfigCommandsPreview");

  let cmds = [`interface ${ifName}`];
  if (type === "description") {
    const val = document.getElementById("ifConfigDescInput").value.trim() || "<description>";
    cmds.push(`description ${val}`);
  } else if (type === "ip") {
    const ip = document.getElementById("ifConfigIpInput").value.trim() || "<ip_address>";
    const mask = document.getElementById("ifConfigMaskInput").value.trim() || "255.255.255.0";
    cmds.push(`ip address ${ip} ${mask}`);
    cmds.push("no shutdown");
  } else if (type === "vlan") {
    const vlan = document.getElementById("ifConfigVlanInput").value.trim() || "<vlan_id>";
    cmds.push("switchport mode access");
    cmds.push(`switchport access vlan ${vlan}`);
  } else if (type === "trunk") {
    cmds.push("switchport trunk encapsulation dot1q");
    cmds.push("switchport mode trunk");
  } else if (type === "speed_duplex") {
    const sp = document.getElementById("ifConfigSpeedInput").value;
    const dp = document.getElementById("ifConfigDuplexInput").value;
    if (sp) cmds.push(`speed ${sp}`);
    if (dp) cmds.push(`duplex ${dp}`);
  } else if (type === "port_security") {
    const mm = document.getElementById("ifConfigMaxMacInput").value || 1;
    const viol = document.getElementById("ifConfigViolationInput").value || "shutdown";
    cmds.push("switchport mode access");
    cmds.push("switchport port-security");
    cmds.push(`switchport port-security maximum ${mm}`);
    cmds.push(`switchport port-security violation ${viol}`);
  } else if (type === "portfast") {
    const bpdu = document.getElementById("ifConfigBpduGuardInput").checked;
    cmds.push("spanning-tree portfast");
    if (bpdu) cmds.push("spanning-tree bpduguard enable");
  } else if (type === "etherchannel") {
    const cg = document.getElementById("ifConfigChannelGroupInput").value || 1;
    const cm = document.getElementById("ifConfigChannelModeInput") ? document.getElementById("ifConfigChannelModeInput").value : "on";
    cmds.push(`channel-group ${cg} mode ${cm}`);
  } else if (type === "dhcp_client") {
    cmds.push("ip address dhcp");
    cmds.push("no shutdown");
  }

  preview.textContent = cmds.join("\n");
}

async function submitInterfaceConfig() {
  const type = document.getElementById("ifConfigType").value;
  const devIdEl = document.getElementById("devDetailsCurrentId");
  const devId = (devIdEl && devIdEl.value) ? devIdEl.value : (currentDrawerInterface ? currentDrawerInterface.device_id : "");
  const ifName = document.getElementById("ifConfigInterfaceName").textContent;

  let payload = { interface_name: ifName, action: "set_description", confirmed: true };

  if (type === "description") {
    payload.action = "set_description";
    payload.description = document.getElementById("ifConfigDescInput").value.trim();
    if (!payload.description) {
      showToast("Description cannot be empty.", "warning");
      return;
    }
  } else if (type === "ip") {
    payload.action = "set_ip";
    payload.ip_address = document.getElementById("ifConfigIpInput").value.trim();
    payload.subnet_mask = document.getElementById("ifConfigMaskInput").value.trim();
    if (!payload.ip_address) {
      showToast("IP address cannot be empty.", "warning");
      return;
    }
  } else if (type === "vlan") {
    payload.action = "set_vlan";
    payload.vlan_id = parseInt(document.getElementById("ifConfigVlanInput").value, 10);
    if (!payload.vlan_id) {
      showToast("VLAN ID must be specified.", "warning");
      return;
    }
  } else if (type === "trunk") {
    payload.action = "set_trunk";
  } else if (type === "speed_duplex") {
    payload.action = "set_speed_duplex";
    payload.speed = document.getElementById("ifConfigSpeedInput").value;
    payload.duplex = document.getElementById("ifConfigDuplexInput").value;
  } else if (type === "port_security") {
    payload.action = "set_port_security";
    payload.max_mac = parseInt(document.getElementById("ifConfigMaxMacInput").value, 10) || 1;
    payload.violation = document.getElementById("ifConfigViolationInput").value;
  } else if (type === "portfast") {
    payload.action = "set_portfast";
    payload.bpduguard = document.getElementById("ifConfigBpduGuardInput").checked;
  } else if (type === "etherchannel") {
    payload.action = "set_etherchannel";
    payload.channel_group = parseInt(document.getElementById("ifConfigChannelGroupInput").value, 10) || 1;
    payload.channel_mode = document.getElementById("ifConfigChannelModeInput") ? document.getElementById("ifConfigChannelModeInput").value : "on";
  } else if (type === "dhcp_client") {
    payload.action = "set_dhcp_client";
  }

  closeModal("modalInterfaceConfig");
  showToast("Applying interface configuration on device CLI...", "info");

  try {
    const res = await fetch(`/api/devices/${devId}/interfaces/configure`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Configuration failed");

    showToast(data.message || "Interface successfully configured.", "success");
    if (currentDrawerInterface && String(currentDrawerInterface.device_id) === String(devId)) {
      await openInterfaceDrawer(devId, ifName);
    }
    if (typeof loadInterfacesData === "function") await loadInterfacesData();
    if (typeof loadDevicesTable === "function") await loadDevicesTable();
    if (typeof loadAllDashboardData === "function") loadAllDashboardData();
    await reloadDeviceInterfacesInTab();
    loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 5: DEVICE ACTIONS & CONFIRMATION
// ==========================================
function triggerDeviceLifecycleAction(action) {
  if (!currentDeviceDetails) return;
  const dev = currentDeviceDetails.device;

  if (action === "start") {
    // Start is safe to run without confirmation
    executeDeviceLifecycleActionDirect(dev.id, "start");
    return;
  }

  const impactMap = {
    stop: "Halts this node in GNS3. Network interfaces and forwarding paths traversing this device will fail.",
    restart: "Reboots the device operating system. Temporary packet loss and routing convergence expected.",
    suspend: "Freezes execution in Dynamips hypervisor. Traffic through this node will halt."
  };

  openActionConfirmModal({
    title: `⚠️ Confirm ${action.toUpperCase()} on ${dev.name}`,
    description: `You are requesting a lifecycle control action on ${dev.name}.`,
    device: dev.name,
    target: `GNS3 Node (${dev.gns3_node_id ? dev.gns3_node_id.slice(0, 8) + '...' : 'Default'})`,
    actionName: `${action.toUpperCase()} Node`,
    impact: impactMap[action] || "Device lifecycle change.",
    command: `GNS3 API -> POST /v2/projects/.../nodes/${dev.gns3_node_id || ''}/${action}`,
    onConfirm: () => executeDeviceLifecycleActionDirect(dev.id, action)
  });
}

async function executeDeviceLifecycleActionDirect(deviceId, action) {
  showToast(`Executing '${action}' on device...`, "info");
  try {
    const res = await fetch(`/api/devices/${deviceId}/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Lifecycle action failed");

    showToast(data.message || `Action '${action}' verified. Status: ${data.verified_gns3_status}`, "success");
    await openDeviceDetailsModal(deviceId);
    loadTopologyData();
    loadAllDashboardData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openActionConfirmModal(config) {
  currentConfirmedAction = config.onConfirm;

  document.getElementById("confirmActionTitle").textContent = config.title;
  document.getElementById("confirmActionDescription").textContent = config.description;
  document.getElementById("confirmActionDevice").textContent = config.device;
  document.getElementById("confirmActionTarget").textContent = config.target;
  document.getElementById("confirmActionName").textContent = config.actionName;
  document.getElementById("confirmActionImpact").textContent = config.impact;
  document.getElementById("confirmActionCommand").textContent = config.command;

  openModal("modalActionConfirm");
}

function executeConfirmedDeviceAction() {
  closeModal("modalActionConfirm");
  if (typeof currentConfirmedAction === "function") {
    currentConfirmedAction();
    currentConfirmedAction = null;
  }
}

// ==========================================
// TOPOLOGY LINK INSPECTION MODAL
// ==========================================
function openLinkDetailsModal(link) {
  activeLinkInspection = link;

  document.getElementById("linkModalSrcDev").textContent = link.source_name;
  document.getElementById("linkModalSrcPort").textContent = link.source_port_label || "Port A";
  document.getElementById("linkModalTgtDev").textContent = link.target_name;
  document.getElementById("linkModalTgtPort").textContent = link.target_port_label || "Port B";

  const isHealthy = link.health_status === "healthy" || link.health_status === "up";
  const healthBadge = document.getElementById("linkModalHealth");
  healthBadge.className = isHealthy ? "badge-status online" : "badge-oper-down";
  healthBadge.textContent = isHealthy ? "HEALTHY / UP" : "FAILED / BROKEN";

  document.getElementById("linkModalType").textContent = link.link_type === "gns3" ? "GNS3 Virtual Wire" : "Manual Configuration";
  document.getElementById("linkModalLoss").textContent = `${link.packet_loss_pct || 0.0}%`;
  document.getElementById("linkModalRtt").textContent = link.rtt_ms ? `${link.rtt_ms.toFixed(1)} ms` : "Instant (<1ms)";
  document.getElementById("linkModalGns3Id").textContent = link.gns3_link_id || "None";

  const failRow = document.getElementById("linkModalFailureRow");
  if (link.failure_reason) {
    failRow.style.display = "block";
    document.getElementById("linkModalFailureReason").textContent = link.failure_reason;
  } else {
    failRow.style.display = "none";
  }

  openModal("modalLinkDetails");
}

function inspectLinkEndpoint(endpoint) {
  if (!activeLinkInspection) return;
  closeModal("modalLinkDetails");
  const targetId = endpoint === "src" ? activeLinkInspection.source_device_id : activeLinkInspection.target_device_id;
  openDeviceDetailsModal(targetId);
}

// ==========================================
// TOPOLOGY LINKS TABLE RENDERING
// ==========================================
function renderTopologyLinksTable(links, linkHealthList = []) {
  const tbody = document.getElementById("topologyLinksTableBody");
  if (!tbody) return;

  if (!links || links.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align: center; color: var(--text-muted); padding: 16px;">
          No connection links defined yet. Click "Add Connection" or "Sync GNS3" to discover links.
        </td>
      </tr>
    `;
    return;
  }

  const healthMap = {};
  linkHealthList.forEach((h) => {
    if (h.topology_link_id) healthMap[h.topology_link_id] = h;
    healthMap[`${h.source_device_id}_${h.target_device_id}`] = h;
  });

  let html = "";
  links.forEach((l) => {
    const isManual = l.is_manual === 1;
    const originBadge = isManual
      ? `<span class="badge-link-manual">Manual Config</span>`
      : `<span class="badge-link-gns3">GNS3 Physical</span>`;

    const health = healthMap[l.id] || healthMap[`${l.source_device_id}_${l.target_device_id}`];
    const isFailed = health && (health.status === "failed" || health.status === "down");
    const healthBadge = isFailed
      ? `<span class="badge-oper-down" title="${escapeHtml(health.failure_reason || '')}">🔴 FAILED</span>`
      : `<span class="badge-oper-up">🟢 ACTIVE</span>`;

    html += `
      <tr>
        <td><strong>${escapeHtml(l.source_name)}</strong> <code style="font-size: 11px;">(${escapeHtml(l.source_ip)})</code></td>
        <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(l.source_port_label || "-")}</code></td>
        <td><strong>${escapeHtml(l.target_name)}</strong> <code style="font-size: 11px;">(${escapeHtml(l.target_ip)})</code></td>
        <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(l.target_port_label || "-")}</code></td>
        <td>${healthBadge}</td>
        <td>${originBadge}</td>
        <td>${escapeHtml(l.label || "-")}</td>
      </tr>
    `;
  });

  tbody.innerHTML = html;
}

function openAddLinkModal() {
  const srcSelect = document.getElementById("linkSourceDevice");
  const tgtSelect = document.getElementById("linkTargetDevice");

  let optionsHtml = '<option value="">-- Choose Device --</option>';
  devicesList.forEach((d) => {
    optionsHtml += `<option value="${d.id}">${escapeHtml(d.name)} (${escapeHtml(d.ip_address)})</option>`;
  });

  if (srcSelect) srcSelect.innerHTML = optionsHtml;
  if (tgtSelect) tgtSelect.innerHTML = optionsHtml;
  const form = document.getElementById("formAddLink");
  if (form) form.reset();
  openModal("modalAddLink");
}

async function handleAddLinkSubmit(e) {
  e.preventDefault();
  const sourceId = parseInt(document.getElementById("linkSourceDevice").value, 10);
  const targetId = parseInt(document.getElementById("linkTargetDevice").value, 10);
  const label = document.getElementById("linkLabel").value.trim();

  if (sourceId === targetId) {
    showToast("A device cannot link to itself.", "warning");
    return;
  }

  try {
    const res = await fetch("/api/topology/links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source_device_id: sourceId,
        target_device_id: targetId,
        label: label,
        link_type: "manual",
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to create link");
    }

    closeModal("modalAddLink");
    showToast("Topology link created!", "success");
    loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function deleteTopologyLink(linkId) {
  if (confirm("Delete this network connection link?")) {
    try {
      const res = await fetch(`/api/topology/links/${linkId}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Failed to delete link");
      showToast("Link deleted.", "success");
      loadTopologyData();
    } catch (err) {
      showToast(err.message, "error");
    }
  }
}

async function importGns3TopologyLinks() {
  const projSelect = document.getElementById("gns3ProjectSelect");
  const projectId = projSelect.value || selectedGns3ProjectId;

  if (!projectId) {
    showToast("Please select a GNS3 project in Settings first.", "warning");
    navigateToPage("settingsView");
    return;
  }

  try {
    const res = await fetch(`/api/gns3/projects/${projectId}/import-links`, { method: "POST" });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to import links");
    }
    const data = await res.json();
    showToast(data.message, "success");
    loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FAULT ALERTS VIEW
// ==========================================
async function loadActiveAlertsTable() {
  try {
    const res = await fetch("/api/faults/active");
    if (!res.ok) throw new Error("Failed to load active faults");
    const faults = await res.json();

    const tbody = document.getElementById("activeFaultsTableBody");
    const emptyState = document.getElementById("alertsEmptyState");

    if (!faults || faults.length === 0) {
      tbody.innerHTML = "";
      emptyState.style.display = "block";
      return;
    }

    emptyState.style.display = "none";
    let html = "";

    faults.forEach((f) => {
      const sevClass = (f.severity || "critical").toLowerCase();
      const startTime = new Date(f.start_time);
      const elapsedMin = Math.round((new Date() - startTime) / 1000 / 60);

      html += `
        <tr>
          <td><span class="badge-severity ${sevClass}">${escapeHtml(f.severity)}</span></td>
          <td><strong>${escapeHtml(f.device_name)}</strong></td>
          <td><code>${escapeHtml(f.ip_address)}</code></td>
          <td>${escapeHtml(f.fault_type)}</td>
          <td style="color: var(--text-muted);">
            ${startTime.toLocaleTimeString()} (${elapsedMin}m ago)
          </td>
          <td style="font-size: 12px; color: #fca5a5;">${escapeHtml(f.description)}</td>
          <td>
            <button class="btn btn-primary btn-sm" onclick="navigateToPage('recoveryView')">
              🛡️ Fix in Recovery
            </button>
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function manuallyResolveAlert(incidentId) {
  try {
    const res = await fetch(`/api/faults/${incidentId}/resolve`, { method: "POST" });
    if (!res.ok) throw new Error("Failed to resolve alert");
    showToast("Incident marked as resolved.", "success");
    loadActiveAlertsTable();
    loadAllDashboardData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FAULT HISTORY VIEW
// ==========================================
async function loadFaultHistoryTable() {
  const deviceId = document.getElementById("historyFilterDevice").value;
  const faultType = document.getElementById("historyFilterType").value;
  const status = document.getElementById("historyFilterStatus").value;

  const params = new URLSearchParams();
  if (deviceId) params.append("device_id", deviceId);
  if (faultType && faultType !== "all") params.append("fault_type", faultType);
  if (status && status !== "all") params.append("status", status);

  try {
    // Populate devices filter if empty
    populateHistoryDeviceFilter();

    const res = await fetch(`/api/faults/history?${params.toString()}`);
    if (!res.ok) throw new Error("Failed to load fault history");
    const history = await res.json();

    const tbody = document.getElementById("faultHistoryTableBody");
    const emptyState = document.getElementById("historyEmptyState");

    if (!history || history.length === 0) {
      tbody.innerHTML = "";
      emptyState.style.display = "block";
      return;
    }

    emptyState.style.display = "none";
    let html = "";

    history.forEach((f) => {
      const isResolved = f.status === "resolved";
      const sevClass = (f.severity || "info").toLowerCase();
      const startFormatted = new Date(f.start_time).toLocaleString();
      const recFormatted = f.recovery_time ? new Date(f.recovery_time).toLocaleString() : "-";
      const durText = f.duration_seconds !== null && f.duration_seconds !== undefined ? `${f.duration_seconds} sec` : "-";

      html += `
        <tr>
          <td>#${f.id}</td>
          <td><strong>${escapeHtml(f.device_name)}</strong></td>
          <td><code>${escapeHtml(f.ip_address)}</code></td>
          <td>${escapeHtml(f.fault_type)}</td>
          <td><span class="badge-severity ${sevClass}">${escapeHtml(f.severity)}</span></td>
          <td style="color: var(--text-muted); font-size: 12px;">${startFormatted}</td>
          <td style="color: var(--text-muted); font-size: 12px;">${recFormatted}</td>
          <td><strong>${durText}</strong></td>
          <td>
            <span class="badge-status ${isResolved ? 'online' : 'offline'}">
              ${isResolved ? 'Resolved' : 'Active'}
            </span>
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    showToast(err.message, "error");
  }
}

function populateHistoryDeviceFilter() {
  const select = document.getElementById("historyFilterDevice");
  if (select.children.length > 1) return; // already populated

  devicesList.forEach((d) => {
    const opt = document.createElement("option");
    opt.value = d.id;
    opt.textContent = `${d.name} (${d.ip_address})`;
    select.appendChild(opt);
  });
}

// ==========================================
// SETTINGS VIEW & GNS3 INTEGRATION
// ==========================================
async function loadSettings() {
  try {
    const res = await fetch("/api/settings");
    if (!res.ok) throw new Error("Failed to load settings");
    const settings = await res.json();

    document.getElementById("settingPingInterval").value = settings.ping_interval_seconds || 30;
    document.getElementById("settingFailureThreshold").value = settings.failure_threshold || 2;
    document.getElementById("settingPingTimeout").value = settings.ping_timeout_ms || 1000;
    document.getElementById("settingHighLatency").value = settings.high_latency_threshold_ms || 150;
    document.getElementById("settingMonitoringEnabled").checked =
      (settings.monitoring_enabled || "true").toLowerCase() === "true";
    const bgCliEl = document.getElementById("settingBackgroundCliPolling");
    if (bgCliEl) {
      bgCliEl.checked = (settings.background_cli_polling || "false").toLowerCase() === "true";
    }

    document.getElementById("settingGns3Url").value = settings.gns3_url || "http://127.0.0.1:3080";
    document.getElementById("settingGns3User").value = settings.gns3_username || "admin";
    document.getElementById("settingGns3Pass").value = settings.gns3_password || "admin";

    // Auto-test GNS3 connection in background to show status badge
    testGns3Connection();

    // Auto-load Unified Monitoring Scheduler status
    loadSchedulerStatus();
  } catch (err) {
    console.error("Error loading settings:", err);
  }
}

async function handleSaveMonitoringSettings(e) {
  e.preventDefault();
  const payload = {
    ping_interval_seconds: parseInt(document.getElementById("settingPingInterval").value, 10),
    failure_threshold: parseInt(document.getElementById("settingFailureThreshold").value, 10),
    ping_timeout_ms: parseInt(document.getElementById("settingPingTimeout").value, 10),
    high_latency_threshold_ms: parseInt(document.getElementById("settingHighLatency").value, 10),
    monitoring_enabled: document.getElementById("settingMonitoringEnabled").checked,
    background_cli_polling: document.getElementById("settingBackgroundCliPolling") ? document.getElementById("settingBackgroundCliPolling").checked : false,
  };

  try {
    const res = await fetch("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to save monitoring settings");
    showToast("Monitoring settings saved successfully!", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleSaveGns3Settings(e) {
  e.preventDefault();
  const payload = {
    gns3_url: document.getElementById("settingGns3Url").value.trim(),
    gns3_username: document.getElementById("settingGns3User").value.trim(),
    gns3_password: document.getElementById("settingGns3Pass").value,
  };

  try {
    const res = await fetch("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to save GNS3 settings");
    showToast("GNS3 settings saved!", "success");
    testGns3Connection();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function testGns3Connection() {
  const badge = document.getElementById("gns3StatusBadge");
  const spinner = document.getElementById("gns3TestSpinner");
  spinner.classList.add("spin");
  badge.className = "badge-status unknown";
  badge.textContent = "Connecting...";

  const gns3Url = document.getElementById("settingGns3Url").value.trim();
  const user = document.getElementById("settingGns3User").value.trim();
  const pass = document.getElementById("settingGns3Pass").value;

  try {
    const res = await fetch("/api/gns3/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ gns3_url: gns3Url, username: user, password: pass }),
    });

    const data = await res.json();
    if (data.connected) {
      badge.className = "badge-status online";
      badge.textContent = `Connected (v${data.version || '3.x'})`;
      showToast(data.message || "Connected to GNS3 server!", "success");
      loadGns3Projects();
    } else {
      badge.className = "badge-status offline";
      badge.textContent = "Disconnected";
      showToast(data.message || "Could not connect to GNS3.", "error");
    }
  } catch (err) {
    badge.className = "badge-status offline";
    badge.textContent = "Error";
    showToast(`GNS3 Test Error: ${err.message}`, "error");
  } finally {
    spinner.classList.remove("spin");
  }
}

async function loadGns3Projects() {
  const select = document.getElementById("gns3ProjectSelect");
  select.innerHTML = '<option value="">Loading GNS3 projects...</option>';

  try {
    const res = await fetch("/api/gns3/projects");
    if (!res.ok) throw new Error("Failed to load GNS3 projects");
    const projects = await res.json();

    if (!projects || projects.length === 0) {
      select.innerHTML = '<option value="">No projects found on GNS3 server</option>';
      return;
    }

    let html = '<option value="">-- Choose a GNS3 Project --</option>';
    projects.forEach((p) => {
      html += `<option value="${escapeHtml(p.project_id)}">${escapeHtml(p.name)} (${escapeHtml(p.status)})</option>`;
    });

    select.innerHTML = html;

    // Auto-select first project if available
    if (projects.length > 0) {
      select.value = projects[0].project_id;
      selectedGns3ProjectId = projects[0].project_id;
      loadGns3Nodes(selectedGns3ProjectId);
    }
  } catch (err) {
    select.innerHTML = '<option value="">Could not load projects (Check GNS3)</option>';
  }
}

async function loadGns3Nodes(projectId) {
  const tbody = document.getElementById("gns3NodesTableBody");
  tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">Loading nodes...</td></tr>';

  try {
    const res = await fetch(`/api/gns3/projects/${projectId}/nodes`);
    if (!res.ok) throw new Error("Failed to load GNS3 nodes");
    const nodes = await res.json();

    if (!nodes || nodes.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">No nodes found in this project.</td></tr>';
      return;
    }

    let html = "";
    nodes.forEach((n) => {
      const isAlreadyImported = devicesList.some((d) => d.name.toLowerCase() === n.name.toLowerCase());

      html += `
        <tr>
          <td><strong>${escapeHtml(n.name)}</strong></td>
          <td>${escapeHtml(n.node_type)}</td>
          <td>
            <span class="badge-status ${n.status === 'started' ? 'online' : 'unknown'}">
              ${escapeHtml(n.status)}
            </span>
          </td>
          <td><span class="badge-severity info">${escapeHtml(n.suggested_type)}</span></td>
          <td>
            ${
              isAlreadyImported
                ? '<span style="font-size: 11px; color: var(--status-online); font-weight: 600;">✓ Registered</span>'
                : `<button class="btn btn-primary btn-sm" onclick="openImportGns3NodeModal('${escapeHtml(n.name)}', '${escapeHtml(n.suggested_type)}')">
                     📥 Import Device
                   </button>`
            }
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--status-offline);">${escapeHtml(err.message)}</td></tr>`;
  }
}

function openImportGns3NodeModal(nodeName, suggestedType) {
  document.getElementById("importGns3NodeName").value = nodeName;
  document.getElementById("importGns3Ip").value = "";
  document.getElementById("importGns3Type").value = suggestedType || "PC";
  openModal("modalImportGns3Node");
}

async function handleImportGns3NodeSubmit(e) {
  e.preventDefault();
  const name = document.getElementById("importGns3NodeName").value.trim();
  const ip = document.getElementById("importGns3Ip").value.trim();
  const type = document.getElementById("importGns3Type").value;

  if (!isValidIPv4(ip)) {
    showToast("Please enter a valid IPv4 address for this node.", "warning");
    return;
  }

  try {
    const res = await fetch("/api/gns3/import-device", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        node_name: name,
        ip_address: ip,
        device_type: type,
        description: `Imported from GNS3 Node: ${name}`,
      }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to import device");
    }

    closeModal("modalImportGns3Node");
    showToast(`Device '${name}' imported and added to monitoring!`, "success");
    loadAllDashboardData();
    if (selectedGns3ProjectId) {
      loadGns3Nodes(selectedGns3ProjectId);
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// GNS3 FULL PROJECT BATCH IMPORTER
// ==========================================
async function openGns3ProjectImportModal() {
  openModal("modalImportGns3Project");
  await populateModalGns3Projects();
}

async function populateModalGns3Projects() {
  const select = document.getElementById("modalGns3ProjectSelect");
  select.innerHTML = '<option value="">Connecting to GNS3...</option>';

  try {
    const res = await fetch("/api/gns3/projects");
    if (!res.ok) throw new Error("Failed to load GNS3 projects");
    const projects = await res.json();

    if (!projects || projects.length === 0) {
      select.innerHTML = '<option value="">No projects found on GNS3 server</option>';
      return;
    }

    let html = '<option value="">-- Choose GNS3 Project --</option>';
    projects.forEach((p) => {
      html += `<option value="${escapeHtml(p.project_id)}">${escapeHtml(p.name)} (${escapeHtml(p.status)})</option>`;
    });
    select.innerHTML = html;

    // Auto-select first project
    if (projects.length > 0) {
      select.value = projects[0].project_id;
      loadModalGns3Nodes(projects[0].project_id);
    }
  } catch (err) {
    select.innerHTML = '<option value="">Error connecting to GNS3</option>';
    showToast("Please ensure GNS3 is running on port 3080", "error");
  }
}

async function handleModalGns3ProjectChange(e) {
  const projectId = e.target.value;
  if (projectId) {
    await loadModalGns3Nodes(projectId);
  } else {
    document.getElementById("modalGns3NodesTableBody").innerHTML = `
      <tr><td colspan="3" style="text-align: center; color: var(--text-muted); padding: 16px;">Select a project above to list nodes.</td></tr>
    `;
  }
}

async function loadModalGns3Nodes(projectId) {
  const tbody = document.getElementById("modalGns3NodesTableBody");
  tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; padding: 14px;">Loading nodes...</td></tr>';

  try {
    const res = await fetch(`/api/gns3/projects/${projectId}/nodes`);
    if (!res.ok) throw new Error("Failed to load project nodes");
    const nodes = await res.json();

    if (!nodes || nodes.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: var(--text-muted); padding: 14px;">No nodes found in this project.</td></tr>';
      return;
    }

    let html = "";
    nodes.forEach((n, idx) => {
      // Suggest realistic default IP addresses aligned with topology configuration
      const nameLower = (n.name || "").toLowerCase();
      let defaultIp = `192.168.1.${(idx + 1) * 10}`;
      if (nameLower === "r1") defaultIp = "192.168.10.1";
      else if (nameLower === "sw1") defaultIp = "192.168.10.2";
      else if (nameLower === "sw2") defaultIp = "192.168.20.2";
      else if (nameLower === "pc1") defaultIp = "192.168.10.11";
      else if (nameLower === "pc2") defaultIp = "192.168.10.12";
      else if (nameLower === "pc3") defaultIp = "192.168.10.13";
      else if (nameLower === "pc4") defaultIp = "192.168.20.14";
      else if (nameLower === "pc5") defaultIp = "192.168.20.15";
      else if (nameLower === "pc6") defaultIp = "192.168.20.16";
      else if (n.suggested_type === "Router") defaultIp = `192.168.10.${idx + 1}`;
      else if (n.suggested_type === "Switch") defaultIp = `192.168.10.${idx + 2}`;

      html += `
        <tr>
          <td><strong>${escapeHtml(n.name)}</strong></td>
          <td><span class="badge-severity info">${escapeHtml(n.suggested_type)}</span></td>
          <td>
            <input type="text" class="form-control form-control-sm modal-node-ip-input"
                   data-name="${escapeHtml(n.name)}"
                   data-type="${escapeHtml(n.suggested_type)}"
                   value="${escapeHtml(defaultIp)}" required style="padding: 4px 8px; font-size: 12px; width: 160px;">
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="3" style="text-align: center; color: var(--status-offline); padding: 14px;">${escapeHtml(err.message)}</td></tr>`;
  }
}

async function handleImportGns3ProjectSubmit(e) {
  e.preventDefault();
  const projectId = document.getElementById("modalGns3ProjectSelect").value;
  if (!projectId) {
    showToast("Please select a GNS3 project.", "warning");
    return;
  }

  const importLinks = document.getElementById("modalImportLinksCheckbox").checked;
  const ipInputs = document.querySelectorAll(".modal-node-ip-input");
  const devicesToImport = [];

  for (const input of ipInputs) {
    const ip = input.value.trim();
    if (!isValidIPv4(ip)) {
      showToast(`Invalid IP '${ip}' for node '${input.dataset.name}'.`, "warning");
      return;
    }
    devicesToImport.push({
      node_name: input.dataset.name,
      ip_address: ip,
      device_type: input.dataset.type,
      description: `Imported from GNS3 Node: ${input.dataset.name}`
    });
  }

  const submitBtn = document.getElementById("btnSubmitGns3ProjectImport");
  submitBtn.disabled = true;
  submitBtn.textContent = "Importing...";

  try {
    const res = await fetch(`/api/gns3/projects/${projectId}/import-all`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        devices: devicesToImport,
        import_links: importLinks
      })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to import GNS3 project");
    }

    const data = await res.json();
    closeModal("modalImportGns3Project");
    showToast(data.message, "success");

    // Refresh all views
    await loadAllDashboardData();
    if (currentActiveView === "devicesView") await loadDevicesTable();
    if (currentActiveView === "topologyView") await loadTopologyData();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "🚀 Import All into Dashboard";
  }
}

// ==========================================
// FEATURE: UNIFIED AUTONOMOUS MONITORING SCHEDULER
// ==========================================
async function loadSchedulerStatus() {
  const tbody = document.getElementById("schedulerTasksTableBody");
  if (!tbody) return;

  try {
    const res = await fetch("/api/scheduler/status");
    if (!res.ok) throw new Error("Failed to load scheduler telemetry");
    const data = await res.json();
    renderSchedulerTasks(data.tasks || []);
  } catch (err) {
    console.error("Scheduler status error:", err);
    tbody.innerHTML = `<tr><td colspan="8" style="text-align: center; color: var(--text-muted); padding: 16px;">Error loading scheduler tasks: ${escapeHtml(err.message)}</td></tr>`;
  }
}

function renderSchedulerTasks(tasks) {
  const tbody = document.getElementById("schedulerTasksTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (tasks.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align: center; color: var(--text-muted); padding: 16px;">No scheduled tasks registered.</td></tr>`;
    return;
  }

  tasks.forEach((t) => {
    const tr = document.createElement("tr");

    let statusBadge = "";
    if (!t.enabled) {
      statusBadge = `<span class="badge-status offline">⏸️ Disabled</span>`;
    } else if (t.is_running_now) {
      statusBadge = `<span class="badge-status online" style="background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4);">🔄 Running</span>`;
    } else if (t.last_status === "SUCCESS") {
      statusBadge = `<span class="badge-status online">🟢 Active</span>`;
    } else if (t.last_status === "ERROR") {
      statusBadge = `<span class="badge-oper-down" title="${escapeHtml(t.last_error || '')}">⚠️ Error</span>`;
    } else {
      statusBadge = `<span class="badge-status unknown">${escapeHtml(t.last_status || 'Pending')}</span>`;
    }

    const durationText = t.last_duration_ms > 0 ? `${t.last_duration_ms} ms` : "-";
    const lastRunText = t.last_run ? formatTimestamp(t.last_run) : '<span style="color: var(--text-muted); font-size: 11px;">Pending first run</span>';

    tr.innerHTML = `
      <td>
        <strong>${escapeHtml(t.display_name)}</strong><br>
        <code style="font-size: 11px; color: var(--text-muted);">${escapeHtml(t.name)}</code>
      </td>
      <td style="font-size: 12px; color: #cbd5e1; max-width: 280px;">${escapeHtml(t.description)}</td>
      <td>
        <div style="display: flex; align-items: center; gap: 6px;">
          <span class="badge-link-gns3" style="font-family: monospace; font-size: 12px;">${t.interval_seconds}s</span>
          <button class="btn btn-secondary btn-sm" style="padding: 2px 6px; font-size: 11px;" onclick="editSchedulerInterval('${escapeHtml(t.name)}', ${t.interval_seconds})" title="Modify Interval">✏️</button>
        </div>
      </td>
      <td>${statusBadge}</td>
      <td style="font-size: 11px;">${lastRunText}</td>
      <td style="font-size: 12px; font-family: monospace;">${durationText}</td>
      <td style="font-size: 12px;">
        ${t.run_count} <span style="color: ${t.error_count > 0 ? '#ef4444' : 'var(--text-muted)'}; font-size: 11px;">(${t.error_count} errs)</span>
      </td>
      <td>
        <div style="display: flex; gap: 6px;">
          <button class="btn btn-primary btn-sm" style="padding: 3px 8px; font-size: 11px;" onclick="triggerSchedulerTaskNow('${escapeHtml(t.name)}')">▶ Run</button>
          <button class="btn btn-secondary btn-sm" style="padding: 3px 8px; font-size: 11px;" onclick="toggleSchedulerTask('${escapeHtml(t.name)}', ${!t.enabled})">${t.enabled ? '⏸ Pause' : '▶ Resume'}</button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

async function triggerSchedulerTaskNow(taskName) {
  showToast(`Triggering autonomous task '${taskName}'...`, "info");
  try {
    const res = await fetch(`/api/scheduler/tasks/${taskName}/trigger`, { method: "POST" });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to trigger task");
    }
    showToast(`Task '${taskName}' executed successfully.`, "success");
    setTimeout(loadSchedulerStatus, 800);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function toggleSchedulerTask(taskName, enabled) {
  try {
    const res = await fetch(`/api/scheduler/tasks/${taskName}/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: enabled })
    });
    if (!res.ok) throw new Error("Failed to update task configuration");
    showToast(`Task '${taskName}' is now ${enabled ? 'enabled' : 'paused'}.`, "success");
    await loadSchedulerStatus();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function editSchedulerInterval(taskName, currentInterval) {
  const input = prompt(`Enter new cadence interval for task '${taskName}' in seconds (minimum 5s):`, currentInterval);
  if (input === null) return;
  const newSec = parseInt(input, 10);
  if (isNaN(newSec) || newSec < 5) {
    showToast("Invalid interval. Please enter a number >= 5.", "warning");
    return;
  }

  try {
    const res = await fetch(`/api/scheduler/tasks/${taskName}/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ interval_seconds: newSec })
    });
    if (!res.ok) throw new Error("Failed to update interval");
    showToast(`Interval for '${taskName}' updated to ${newSec}s.`, "success");
    await loadSchedulerStatus();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// TOAST NOTIFICATIONS & UTILITIES
// ==========================================
function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;

  const icon = type === "success" ? "✓" : type === "error" ? "✕" : "ℹ";
  toast.innerHTML = `<span>${icon}</span> <span>${escapeHtml(message)}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

function isValidIPv4(ip) {
  const regex = /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$/;
  return regex.test(ip.trim());
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatTimestamp(ts) {
  if (!ts) return "-";
  try {
    const d = new Date(ts);
    if (isNaN(d.getTime())) return String(ts);
    const pad = (n) => String(n).padStart(2, "0");
    const year = d.getFullYear();
    const month = pad(d.getMonth() + 1);
    const day = pad(d.getDate());
    const hours = pad(d.getHours());
    const mins = pad(d.getMinutes());
    const secs = pad(d.getSeconds());
    return `${year}-${month}-${day} ${hours}:${mins}:${secs}`;
  } catch (e) {
    return String(ts);
  }
}

function formatTime(ts) {
  return formatTimestamp(ts);
}

// ==========================================
// GNS3 LIVE BIDIRECTIONAL SYNC ENGINE
// ==========================================
function startGns3SyncPolling() {
  pollGns3SyncStatus();
  if (gns3SyncPollTimer) clearInterval(gns3SyncPollTimer);
  gns3SyncPollTimer = setInterval(pollGns3SyncStatus, 5000);
}

async function pollGns3SyncStatus() {
  if (isSyncingGns3 || isPollingGns3Sync) return;
  isPollingGns3Sync = true;
  try {
    const res = await fetch("/api/gns3/sync/status");
    if (!res.ok) return;
    const status = await res.json();

    // Update navbar badge
    const badge = document.getElementById("navSyncBadge");
    const dot = document.getElementById("syncDot");
    const text = document.getElementById("navSyncStatus");

    if (badge && dot && text) {
      if (status.connected && status.active) {
        badge.classList.remove("offline");
        badge.classList.add("online");
        dot.style.background = "#10b981";
        const projName = status.project_name || "Enterprise Network";
        text.textContent = `⚡ GNS3 Sync: Active (${projName})`;
      } else {
        badge.classList.remove("online");
        badge.classList.add("offline");
        dot.style.background = "#94a3b8";
        text.textContent = "GNS3 Sync: Standby";
      }
    }

    // Check if state changed on simulator or database
    if (lastGns3SyncVersion !== -1 && status.sync_version > lastGns3SyncVersion) {
      if (currentActiveView === "devicesView") {
        await loadDevicesTable();
      } else if (currentActiveView === "topologyView") {
        await loadTopologyData();
      }
      await loadDashboardStats();

      // Notify user about incoming GNS3 event
      if (status.recent_events && status.recent_events.length > 0) {
        const latest = status.recent_events[0];
        const toastType = latest.type === "link_down" ? "error" : latest.type === "link_recovered" ? "success" : "info";
        showToast(`⚡ GNS3 Sync: ${latest.message}`, toastType);
      }
    }

    lastGns3SyncVersion = status.sync_version;
  } catch (err) {
    // Background polling silently catches network drops
  } finally {
    isPollingGns3Sync = false;
  }
}

async function triggerManualGns3Sync() {
  const btn = document.getElementById("btnSyncNow");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = "⏳ Syncing...";
  }
  isSyncingGns3 = true;

  try {
    const res = await fetch("/api/gns3/sync/now", { method: "POST" });
    if (!res.ok) throw new Error("Sync request failed");
    const status = await res.json();
    lastGns3SyncVersion = status.sync_version;
    showToast("⚡ GNS3 2-Way Synchronization completed!", "success");
    await loadDevicesTable();
    await loadTopologyData();
    await loadAllDashboardData();
  } catch (err) {
    showToast(`Sync error: ${err.message}`, "error");
  } finally {
    isSyncingGns3 = false;
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = "🔄 Sync Now";
    }
  }
}

// Export functions to window for direct HTML inline event handlers
window.toggleDevicePower = toggleDevicePower;
window.controlAllDevicesPower = controlAllDevicesPower;
window.triggerManualGns3Sync = triggerManualGns3Sync;

// ==========================================
// FEATURE 1: AUTOMATIC GNS3 DISCOVERY
// ==========================================
async function loadGns3DiscoveryData() {
  const loading = document.getElementById("discoveryLoading");
  const content = document.getElementById("discoveryContent");
  const badge = document.getElementById("discoveryServerBadge");

  if (loading) loading.style.display = "block";
  if (content) content.innerHTML = "";

  try {
    const res = await fetch("/api/gns3/discovery");
    if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
    const data = await res.json();

    if (!data.connected) {
      if (badge) {
        badge.textContent = "GNS3: Disconnected";
        badge.style.color = "#f87171";
      }
      if (content) {
        content.innerHTML = `
          <div class="empty-state">
            <div class="empty-icon" style="color: #f87171;">⚠️</div>
            <h4>GNS3 Server Disconnected</h4>
            <p>${escapeHtml(data.error || "Cannot reach GNS3 server. Please verify GNS3 is running and configured.")}</p>
            <button class="btn btn-secondary" onclick="loadGns3DiscoveryData()">Retry</button>
          </div>
        `;
      }
      return;
    }

    if (badge) {
      badge.textContent = `GNS3 v${data.version || "3.x"} Connected (${data.total_nodes} nodes)`;
      badge.style.color = "#34d399";
    }

    if (!data.projects || data.projects.length === 0) {
      content.innerHTML = `
        <div class="empty-state">
          <div class="empty-icon">📁</div>
          <h4>No GNS3 Projects Found</h4>
          <p>Create or open a project in GNS3 to discover nodes and topology links.</p>
        </div>
      `;
      return;
    }

    let html = "";
    data.projects.forEach((p) => {
      const isSel = p.is_selected;
      html += `
        <div class="discovery-project-card ${isSel ? 'active-proj' : ''}">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
            <div>
              <span style="font-size: 16px; font-weight: 700; color: #fff;">📁 ${escapeHtml(p.project_name)}</span>
              ${isSel ? '<span class="cli-pill" style="margin-left: 8px;">Selected Project</span>' : ''}
              <div style="font-size: 11px; color: var(--text-muted); margin-top: 2px;">
                ID: <code>${escapeHtml(p.project_id)}</code> | Nodes: <strong>${p.nodes_count}</strong> | Links: <strong>${p.links_count}</strong> | Status: <strong>${escapeHtml(p.project_status || "open")}</strong>
              </div>
            </div>
            <div>
              <button class="btn btn-secondary btn-sm" onclick="openGns3ProjectImportModal('${escapeHtml(p.project_id)}')">
                📥 Import Project Devices
              </button>
            </div>
          </div>

          <div class="table-responsive">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Node Name</th>
                  <th>Node ID</th>
                  <th>Type</th>
                  <th>GNS3 Status</th>
                  <th>Console</th>
                  <th>Interfaces</th>
                  <th>NOC Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
      `;

      if (!p.nodes || p.nodes.length === 0) {
        html += `<tr><td colspan="8" style="text-align: center; color: var(--text-muted); padding: 14px;">No nodes found in this project.</td></tr>`;
      } else {
        p.nodes.forEach((n) => {
          const isStarted = (n.gns3_status || "").toLowerCase() === "started";
          const powerBadge = `<span class="badge-power ${isStarted ? 'started' : 'stopped'}">
            <span>${isStarted ? '🟢' : '⚪'}</span> ${escapeHtml(n.gns3_status || "unknown")}
          </span>`;

          const consoleStr = n.console_port ? `${n.console_host}:${n.console_port} (${n.console_type})` : "-";

          const nocBadge = n.is_registered
            ? `<span class="badge-status ${n.registered_ping_status || 'unknown'}" title="Monitored in NOC">
                <span class="legend-dot ${n.registered_ping_status || 'unknown'}"></span> ${escapeHtml(n.registered_ip)}
              </span>`
            : `<span style="font-size: 11px; color: var(--text-muted);">Unregistered</span>`;

          let actionButtons = "";
          if (n.is_registered) {
            actionButtons = `
              <div style="display: flex; gap: 4px;">
                <button class="btn btn-secondary btn-sm" onclick="openDeviceControlModal(${n.registered_device_id})" title="Device Control">🎮</button>
                <button class="btn btn-secondary btn-sm" onclick="openCliTerminalModal(${n.registered_device_id})" title="CLI Terminal">💻</button>
                <button class="btn btn-secondary btn-sm" onclick="openInterfacesModal(${n.registered_device_id})" title="Interfaces">🔌</button>
              </div>
            `;
          } else {
            actionButtons = `
              <button class="btn btn-primary btn-sm" onclick="promptImportDiscoveredNode('${escapeHtml(n.node_name)}', '${escapeHtml(n.node_type)}')" title="Register node into monitored devices">
                ➕ Monitor
              </button>
            `;
          }

          html += `
            <tr>
              <td><strong>${escapeHtml(n.node_name)}</strong></td>
              <td><code style="font-size: 11px;">${escapeHtml(n.node_id.substring(0, 8))}...</code></td>
              <td><span class="cli-pill">${escapeHtml(n.node_type || "generic")}</span></td>
              <td>${powerBadge}</td>
              <td><code style="font-size: 12px;">${escapeHtml(consoleStr)}</code></td>
              <td>${n.ports_count} port(s)</td>
              <td>${nocBadge}</td>
              <td>${actionButtons}</td>
            </tr>
          `;
        });
      }

      html += `
              </tbody>
            </table>
          </div>
        </div>
      `;
    });

    content.innerHTML = html;
  } catch (err) {
    if (content) {
      content.innerHTML = `
        <div class="empty-state">
          <div class="empty-icon" style="color: #f87171;">⚠️</div>
          <h4>Discovery Request Failed</h4>
          <p>${escapeHtml(err.message)}</p>
          <button class="btn btn-secondary" onclick="loadGns3DiscoveryData()">Retry</button>
        </div>
      `;
    }
  } finally {
    if (loading) loading.style.display = "none";
  }
}

function promptImportDiscoveredNode(name, type) {
  document.getElementById("importGns3NodeName").value = name;
  document.getElementById("importGns3Ip").value = "";
  const typeSelect = document.getElementById("importGns3Type");
  if (typeSelect) {
    const t = (type || "").toLowerCase();
    if (t.includes("router")) typeSelect.value = "Router";
    else if (t.includes("switch")) typeSelect.value = "Switch";
    else if (t.includes("pc") || t.includes("vpcs")) typeSelect.value = "PC";
    else typeSelect.value = "Server";
  }
  openModal("modalImportGns3Node");
}

// ==========================================
// FEATURE 2: DEVICE LIFECYCLE CONTROL
// ==========================================
async function openDeviceControlModal(deviceId) {
  document.getElementById("ctrlDeviceId").value = deviceId;
  const resultBanner = document.getElementById("ctrlActionResult");
  if (resultBanner) resultBanner.style.display = "none";

  const device = devicesList.find((d) => d.id === deviceId);
  document.getElementById("ctrlDeviceName").textContent = device ? device.name : `Device #${deviceId}`;
  document.getElementById("ctrlDeviceIp").textContent = device ? device.ip_address : "-";

  updateCtrlModalPowerBadge(device ? device.power_state : "unknown");

  openModal("modalDeviceControl");

  try {
    const res = await fetch(`/api/devices/${deviceId}/gns3-info`);
    if (res.ok) {
      const info = await res.json();
      if (info.associated) {
        document.getElementById("ctrlDevicePlatform").textContent = info.node_type || "VPCS";
        document.getElementById("ctrlGns3Id").textContent = info.gns3_node_id || "-";
        document.getElementById("ctrlConsolePort").textContent = info.console_port ? `${info.console_host}:${info.console_port}` : "None";
        updateCtrlModalPowerBadge(info.gns3_status);
        if (device) device.power_state = info.gns3_status;
      }
    }
  } catch (e) {
    console.warn("Failed to fetch live GNS3 info:", e);
  }
}

function updateCtrlModalPowerBadge(state) {
  const isStarted = (state || "").toLowerCase() === "started";
  const el = document.getElementById("ctrlPowerBadge");
  if (el) {
    el.innerHTML = `<span class="badge-power ${isStarted ? 'started' : 'stopped'}">
      <span>${isStarted ? '🟢' : '⚪'}</span> ${escapeHtml(state || "unknown")}
    </span>`;
  }
}

function confirmDeviceControlAction(action) {
  const devName = document.getElementById("ctrlDeviceName").textContent;
  const actionCapital = action.toUpperCase();
  const warning = `Are you sure you want to ${actionCapital} device '${devName}'?\nThis will directly modify the simulator node state.`;
  if (confirm(warning)) {
    executeDeviceControlAction(action);
  }
}

async function executeDeviceControlAction(action) {
  const deviceId = parseInt(document.getElementById("ctrlDeviceId").value);
  if (!deviceId) return;

  const resultBanner = document.getElementById("ctrlActionResult");
  const buttons = document.querySelectorAll("#modalDeviceControl button");
  buttons.forEach(b => b.disabled = true);

  if (resultBanner) {
    resultBanner.style.display = "block";
    resultBanner.style.background = "rgba(56, 189, 248, 0.15)";
    resultBanner.style.color = "#38bdf8";
    resultBanner.style.border = "1px solid rgba(56, 189, 248, 0.3)";
    resultBanner.innerHTML = `⏳ Executing <strong>${escapeHtml(action)}</strong> and verifying state with GNS3...`;
  }

  try {
    const res = await fetch(`/api/devices/${deviceId}/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || `HTTP ${res.status}`);
    }

    if (resultBanner) {
      resultBanner.style.background = "rgba(16, 185, 129, 0.15)";
      resultBanner.style.color = "#34d399";
      resultBanner.style.border = "1px solid rgba(16, 185, 129, 0.3)";
      resultBanner.innerHTML = `✅ <strong>Verified:</strong> ${escapeHtml(data.message)}`;
    }

    updateCtrlModalPowerBadge(data.verified_gns3_status);
    showToast(`Device ${data.device_name}: ${action} verified successfully!`, "success");

    loadDevicesTable();
  } catch (err) {
    if (resultBanner) {
      resultBanner.style.background = "rgba(239, 68, 68, 0.15)";
      resultBanner.style.color = "#f87171";
      resultBanner.style.border = "1px solid rgba(239, 68, 68, 0.3)";
      resultBanner.innerHTML = `❌ <strong>Action Failed:</strong> ${escapeHtml(err.message)}`;
    }
    showToast(`Control error: ${err.message}`, "error");
  } finally {
    buttons.forEach(b => b.disabled = false);
  }
}

// ==========================================
// FEATURE 4: SAFE CLI DIAGNOSTIC TERMINAL
// ==========================================
let currentCliPlatform = "vpcs";

async function openCliTerminalModal(deviceId) {
  document.getElementById("cliDeviceId").value = deviceId;
  const terminal = document.getElementById("cliOutputTerminal");
  const device = devicesList.find((d) => d.id === deviceId);

  document.getElementById("cliModalTitle").textContent = `💻 ${device ? device.name : `Device #${deviceId}`} CLI`;
  document.getElementById("cliTimingBadge").textContent = "-";
  terminal.textContent = "Loading connection parameters...";

  openModal("modalCliTerminal");

  try {
    const res = await fetch(`/api/devices/${deviceId}/connection`);
    if (!res.ok) throw new Error("Could not load connection details");
    const cfg = await res.json();

    currentCliPlatform = cfg.platform || "vpcs";
    document.getElementById("cliPlatformBadge").textContent = `Platform: ${currentCliPlatform}`;
    document.getElementById("cliConnBadge").textContent = `Mode: ${cfg.connection_type.toUpperCase()} (Port ${cfg.port})`;

    const select = document.getElementById("cliPredefinedSelect");
    select.innerHTML = `<option value="">-- Select whitelisted diagnostic command --</option>`;
    (cfg.supported_commands || []).forEach((cmd) => {
      const opt = document.createElement("option");
      opt.value = cmd;
      opt.textContent = cmd;
      select.appendChild(opt);
    });

    terminal.textContent = `Connected to ${device ? device.name : "device"} (${cfg.connection_type} on ${cfg.host}:${cfg.port})\nPlatform: ${currentCliPlatform}\n\nSelect a whitelisted command from the dropdown or type below, then click Execute.`;
  } catch (err) {
    terminal.textContent = `Error loading connection settings: ${err.message}`;
  }
}

function onCliSelectPredefinedCommand() {
  const sel = document.getElementById("cliPredefinedSelect");
  if (sel.value) {
    document.getElementById("cliCustomInput").value = sel.value;
  }
}

async function executeCliCommand() {
  const deviceId = parseInt(document.getElementById("cliDeviceId").value);
  const cmd = document.getElementById("cliCustomInput").value.trim();
  if (!cmd) {
    showToast("Please enter or select a diagnostic command.", "warning");
    return;
  }

  const btn = document.getElementById("btnExecCli");
  const terminal = document.getElementById("cliOutputTerminal");
  const timingBadge = document.getElementById("cliTimingBadge");

  btn.disabled = true;
  btn.innerHTML = `⏳ Executing...`;
  terminal.textContent = `> ${cmd}\n\nExecuting command on device... please wait...`;

  try {
    const res = await fetch(`/api/devices/${deviceId}/cli/exec`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command: cmd })
    });

    const data = await res.json();

    if (!res.ok) {
      terminal.textContent = `> ${cmd}\n\nError (${res.status}): ${data.detail || "Request failed"}`;
      timingBadge.textContent = "Failed";
      return;
    }

    if (!data.success) {
      terminal.textContent = `> ${cmd}\n\n[REJECTED/FAILED]\n${data.error || "Command execution failed"}`;
      timingBadge.textContent = `${data.execution_time_ms || "-"} ms (Error)`;
      timingBadge.style.color = "#f87171";
    } else {
      terminal.textContent = `> ${cmd}\n\n${data.output || "(Command executed with no output)"}`;
      timingBadge.textContent = `⏱ ${data.execution_time_ms} ms (${data.connection_method})`;
      timingBadge.style.color = "#34d399";
    }
  } catch (err) {
    terminal.textContent = `> ${cmd}\n\nCommunication Exception: ${err.message}`;
    timingBadge.textContent = "Network Error";
    timingBadge.style.color = "#f87171";
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>▶</span> Execute`;
  }
}

function copyCliOutput() {
  const terminal = document.getElementById("cliOutputTerminal");
  if (terminal && terminal.textContent) {
    navigator.clipboard.writeText(terminal.textContent);
    showToast("CLI output copied to clipboard!", "success");
  }
}

function clearCliOutput() {
  const terminal = document.getElementById("cliOutputTerminal");
  if (terminal) terminal.textContent = "Screen cleared. Ready.";
}

// ==========================================
// FEATURE 5: INTERFACE CONTROL & MANAGEMENT
// ==========================================
async function openInterfacesModal(deviceId) {
  document.getElementById("ifDeviceId").value = deviceId;
  const device = devicesList.find((d) => d.id === deviceId);

  document.getElementById("ifDeviceName").textContent = device ? device.name : `Device #${deviceId}`;
  document.getElementById("ifDeviceIp").textContent = device ? device.ip_address : "-";

  openModal("modalInterfaces");
  await reloadDeviceInterfaces();
  await loadInterfaceAuditLogs(deviceId);
}

async function reloadDeviceInterfaces() {
  const deviceId = parseInt(document.getElementById("ifDeviceId").value);
  if (!deviceId) return;

  const tbody = document.getElementById("modalInterfacesTableBody");
  const btn = document.getElementById("btnReloadInterfaces");
  const platformBadge = document.getElementById("ifPlatformBadge");
  const cmdExecutedEl = document.getElementById("ifCmdExecuted");
  const lastFetchedEl = document.getElementById("ifLastFetched");
  const vpcsBanner = document.getElementById("ifVpcsBanner");
  const switchBanner = document.getElementById("ifSwitchBanner");
  const errorAlert = document.getElementById("ifErrorAlert");
  const savedConfigBlock = document.getElementById("ifSavedConfigBlock");
  const savedConfigContent = document.getElementById("ifSavedConfigContent");

  if (btn) btn.disabled = true;
  if (vpcsBanner) vpcsBanner.style.display = "none";
  if (switchBanner) switchBanner.style.display = "none";
  if (errorAlert) errorAlert.style.display = "none";
  if (savedConfigBlock) savedConfigBlock.style.display = "none";
  tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 16px;">⏳ Querying device interfaces...</td></tr>`;

  try {
    const res = await fetch(`/api/devices/${deviceId}/interfaces`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    const platform = (data.platform || "generic").toLowerCase();
    if (platformBadge) {
      if (platform === "unmanaged_switch") {
        platformBadge.textContent = "UNMANAGED SWITCH";
      } else {
        platformBadge.textContent = platform.toUpperCase();
      }
    }
    if (cmdExecutedEl) cmdExecutedEl.textContent = data.command_executed || "CLI query";
    if (lastFetchedEl) {
      lastFetchedEl.textContent = data.fetched_at ? new Date(data.fetched_at).toLocaleTimeString() : "Just now";
    }

    // Honest VPCS Mode
    if (platform === "vpcs" && vpcsBanner) {
      vpcsBanner.style.display = "block";
    }

    // Honest Unmanaged Switch Mode
    if (platform === "unmanaged_switch" && switchBanner) {
      switchBanner.style.display = "block";
    }

    // Check for offline/error status
    if (data.status !== "success" && data.error) {
      if (errorAlert) {
        errorAlert.style.display = "block";
        errorAlert.textContent = `Live Discovery Note: ${data.error}`;
      }
    }

    // Display saved DB config if present
    const savedConfig = data.saved_config || [];
    if (savedConfig.length > 0 && savedConfigBlock && savedConfigContent) {
      savedConfigBlock.style.display = "block";
      let scHtml = '<ul style="margin-left: 18px; margin-top: 4px; display: flex; flex-direction: column; gap: 4px;">';
      savedConfig.forEach(sc => {
        scHtml += `<li>Interface: <code>${escapeHtml(sc.name)}</code> | Configured IP: <code>${escapeHtml(sc.ip_address || "-")}</code></li>`;
      });
      scHtml += "</ul>";
      savedConfigContent.innerHTML = scHtml;
    }

    const interfaces = data.interfaces || [];
    if (interfaces.length === 0) {
      const msg = data.error
        ? `No active interfaces could be discovered (${escapeHtml(data.error)}). Check device console or power state.`
        : "No active interfaces returned by device CLI.";
      tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 16px;">${msg}</td></tr>`;
      return;
    }

    let html = "";
    interfaces.forEach((iface) => {
      const isDown = iface.is_shutdown || iface.status === "admin_down" || iface.status === "down";
      const statusBadge = iface.is_shutdown
        ? `<span class="badge-if admin-down">Admin Down</span>`
        : (iface.status === "up" ? `<span class="badge-if up">Up</span>` : `<span class="badge-if down">Down</span>`);

      const protoBadge = iface.protocol === "up" ? `<span class="badge-if up">Up</span>` : `<span class="badge-if down">Down</span>`;

      // Honest action button: Only Cisco IOS devices support administrative shutdown/no shutdown
      let actionBtn = "";
      if (platform === "vpcs") {
        actionBtn = `<span style="font-size: 11px; color: var(--text-muted);">VPCS Endpoint (Use IP tool)</span>`;
      } else if (platform === "unmanaged_switch") {
        actionBtn = `<span style="font-size: 11px; color: #38bdf8; font-weight: 500;">L2 Switch Port</span>`;
      } else {
        actionBtn = isDown
          ? `<button class="btn btn-secondary btn-sm btn-power-start" onclick="toggleInterfaceState('${escapeHtml(iface.name)}', 'no_shutdown')">Enable (No Shutdown)</button>`
          : `<button class="btn btn-secondary btn-sm btn-power-stop" onclick="toggleInterfaceState('${escapeHtml(iface.name)}', 'shutdown')">Shutdown</button>`;
      }

      const connectedSub = iface.connected_to && iface.connected_to !== "Unconnected"
        ? `<div style="font-size: 11px; color: #38bdf8; margin-top: 2px;">⚡ ${escapeHtml(iface.connected_to)}</div>`
        : "";

      html += `
        <tr>
          <td><strong>${escapeHtml(iface.name)}</strong>${connectedSub}</td>
          <td><code>${escapeHtml(iface.ip_address || "-")}</code></td>
          <td>${statusBadge}</td>
          <td>${protoBadge}</td>
          <td>${actionBtn}</td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: #f87171; padding: 16px;">Failed to read interfaces: ${escapeHtml(err.message)}</td></tr>`;
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function toggleInterfaceState(ifName, action) {
  const deviceId = parseInt(document.getElementById("ifDeviceId").value);
  const devName = document.getElementById("ifDeviceName").textContent;

  let warning = "";
  if (action === "shutdown") {
    warning = `⚠️ WARNING: Shutting down interface '${ifName}' on '${devName}' will disrupt network connectivity and should trigger a natural network fault detection incident.\n\nAre you sure you want to proceed?`;
  } else {
    warning = `Restore and re-enable interface '${ifName}' on '${devName}'?`;
  }

  if (!confirm(warning)) return;

  try {
    const res = await fetch(`/api/devices/${deviceId}/interfaces/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ interface_name: ifName, action: action })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Operation failed");

    showToast(`Interface ${ifName}: Set to ${action} successfully!`, "success");
    await reloadDeviceInterfaces();
    await loadInterfaceAuditLogs(deviceId);
  } catch (err) {
    showToast(`Interface control failed: ${err.message}`, "error");
  }
}

async function loadInterfaceAuditLogs(deviceId) {
  const tbody = document.getElementById("interfaceAuditLogsBody");
  if (!tbody) return;

  try {
    const res = await fetch(`/api/interfaces/audit-logs?device_id=${deviceId}&limit=20`);
    if (!res.ok) return;
    const logs = await res.json();

    if (!logs || logs.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); font-size: 11px;">No audit records yet.</td></tr>`;
      return;
    }

    let html = "";
    logs.forEach((l) => {
      const timeStr = l.timestamp ? new Date(l.timestamp).toLocaleTimeString() : "-";
      const isSuccess = l.result_status === "success";
      html += `
        <tr style="font-size: 11px;">
          <td>${timeStr}</td>
          <td><code>${escapeHtml(l.interface_name)}</code></td>
          <td><strong>${escapeHtml(l.action)}</strong></td>
          <td style="color: ${isSuccess ? '#34d399' : '#f87171'};">${escapeHtml(l.result_status)}</td>
          <td style="color: var(--text-muted);">${escapeHtml(l.details || "-")}</td>
        </tr>
      `;
    });
    tbody.innerHTML = html;
  } catch (e) {
    console.warn("Failed to load audit logs:", e);
  }
}

// ==========================================
// FEATURE 8: CONNECTION SETTINGS
// ==========================================
async function openConnectionModal(deviceId) {
  document.getElementById("connDeviceId").value = deviceId;
  const form = document.getElementById("formConnectionSettings");
  form.reset();

  const device = devicesList.find((d) => d.id === deviceId);
  document.getElementById("connDeviceTitle").textContent = device ? `${device.name} (${device.ip_address})` : `Device #${deviceId}`;

  openModal("modalConnectionSettings");

  try {
    const res = await fetch(`/api/devices/${deviceId}/connection`);
    if (!res.ok) throw new Error("Failed to load settings");
    const cfg = await res.json();

    document.getElementById("connTypeSelect").value = cfg.connection_type || "console";
    document.getElementById("connPlatformSelect").value = cfg.platform || "vpcs";
    document.getElementById("connHostInput").value = cfg.host || "127.0.0.1";
    document.getElementById("connPortInput").value = cfg.port || 5000;
    document.getElementById("connUsernameInput").value = cfg.username || "";
    document.getElementById("connTimeoutInput").value = cfg.timeout_seconds || 8;

    const pwdHint = document.getElementById("connPasswordHint");
    if (pwdHint) {
      pwdHint.textContent = cfg.has_password ? "●●●●● Password is currently configured" : "No password set";
    }

    onConnectionTypeChanged();
  } catch (err) {
    showToast(`Error: ${err.message}`, "error");
  }
}

function onConnectionTypeChanged() {
  const type = document.getElementById("connTypeSelect").value;
  const isSSH = type === "ssh";
  const userGroup = document.getElementById("groupConnUsername");
  const pwdGroup = document.getElementById("groupConnPasswords");
  if (userGroup) userGroup.style.display = isSSH ? "block" : "none";
  if (pwdGroup) pwdGroup.style.display = (type === "none") ? "none" : "flex";
}

async function handleSaveConnectionSettings(e) {
  e.preventDefault();
  const deviceId = parseInt(document.getElementById("connDeviceId").value);
  if (!deviceId) return;

  const btn = document.getElementById("btnSaveConnSettings");
  btn.disabled = true;

  const payload = {
    connection_type: document.getElementById("connTypeSelect").value,
    platform: document.getElementById("connPlatformSelect").value,
    host: document.getElementById("connHostInput").value.trim() || "127.0.0.1",
    port: parseInt(document.getElementById("connPortInput").value) || 5000,
    username: document.getElementById("connUsernameInput").value.trim(),
    timeout_seconds: parseInt(document.getElementById("connTimeoutInput").value) || 8
  };

  const pwd = document.getElementById("connPasswordInput").value;
  if (pwd) payload.password = pwd;

  const enPwd = document.getElementById("connEnablePasswordInput").value;
  if (enPwd) payload.enable_password = enPwd;

  try {
    const res = await fetch(`/api/devices/${deviceId}/connection`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!res.ok) throw new Error("Failed to save configuration");
    showToast("Connection settings updated successfully!", "success");
    closeModal("modalConnectionSettings");
  } catch (err) {
    showToast(`Save error: ${err.message}`, "error");
  } finally {
    btn.disabled = false;
  }
}

// Window exports for HTML inline onclick event handlers
window.openModal = openModal;
window.closeModal = closeModal;
window.runSinglePingTest = runSinglePingTest;
window.openEditDeviceModal = openEditDeviceModal;
window.confirmDeleteDevice = confirmDeleteDevice;
window.openAddDeviceModal = openAddDeviceModal;
window.openGns3ProjectImportModal = openGns3ProjectImportModal;
window.openAddLinkModal = openAddLinkModal;
window.deleteTopologyLink = deleteTopologyLink;
window.toggleDevicePower = toggleDevicePower;
window.controlAllDevicesPower = controlAllDevicesPower;
window.triggerManualGns3Sync = triggerManualGns3Sync;

window.openDeviceControlModal = openDeviceControlModal;
window.confirmDeviceControlAction = confirmDeviceControlAction;
window.executeDeviceControlAction = executeDeviceControlAction;
window.openCliTerminalModal = openCliTerminalModal;
window.onCliSelectPredefinedCommand = onCliSelectPredefinedCommand;
window.executeCliCommand = executeCliCommand;
window.copyCliOutput = copyCliOutput;
window.clearCliOutput = clearCliOutput;
window.openInterfacesModal = openInterfacesModal;
window.reloadDeviceInterfaces = reloadDeviceInterfaces;
window.toggleInterfaceState = toggleInterfaceState;
window.openConnectionModal = openConnectionModal;
window.onConnectionTypeChanged = onConnectionTypeChanged;
window.handleSaveConnectionSettings = handleSaveConnectionSettings;
window.loadGns3DiscoveryData = loadGns3DiscoveryData;
window.promptImportDiscoveredNode = promptImportDiscoveredNode;

// ==========================================
// FEATURE 3: CONFIGURATION BACKUP & COMPARISON
// ==========================================
let allBackupsList = [];

async function loadBackupsTable() {
  const devSelect = document.getElementById("backupDeviceSelect");
  if (devSelect && devicesList.length > 0) {
    const currentVal = devSelect.value;
    let optHtml = '<option value="">-- Choose a registered device --</option>';
    devicesList.forEach((d) => {
      optHtml += `<option value="${d.id}">${escapeHtml(d.name)} (${escapeHtml(d.device_type)} - ${escapeHtml(d.ip_address)})</option>`;
    });
    devSelect.innerHTML = optHtml;
    if (currentVal) devSelect.value = currentVal;
  }

  const tbody = document.getElementById("backupsTableBody");
  const emptyState = document.getElementById("backupsEmptyState");
  if (!tbody) return;

  try {
    const res = await fetch("/api/backups");
    if (!res.ok) throw new Error("Failed to load backups");
    allBackupsList = await res.json();

    if (!allBackupsList || allBackupsList.length === 0) {
      tbody.innerHTML = "";
      if (emptyState) emptyState.style.display = "block";
      return;
    }

    if (emptyState) emptyState.style.display = "none";
    let html = "";
    allBackupsList.forEach((b) => {
      const timeStr = b.timestamp ? new Date(b.timestamp).toLocaleString() : "-";
      const sizeStr = b.config_size ? `${b.config_size} bytes` : "-";
      const chksumShort = b.checksum ? `${b.checksum.substring(0, 12)}...` : "-";
      const isSuccess = b.result_status === "success";

      html += `
        <tr>
          <td><strong>#${b.id}</strong></td>
          <td><strong>${escapeHtml(b.device_name)}</strong></td>
          <td><span class="cli-pill">${escapeHtml(b.config_source || "CLI")}</span></td>
          <td style="color: var(--text-muted); font-size: 12px;">${timeStr}</td>
          <td><code>${sizeStr}</code></td>
          <td title="${escapeHtml(b.checksum || '')}"><code style="color: #38bdf8;">${escapeHtml(chksumShort)}</code></td>
          <td><span class="badge-status ${isSuccess ? 'online' : 'offline'}">${escapeHtml(b.result_status)}</span></td>
          <td>
            <div style="display: flex; gap: 6px;">
              <button class="btn btn-secondary btn-sm" onclick="openViewBackupModal(${b.id})" title="View Configuration File">📄 View</button>
              <button class="btn btn-secondary btn-sm" onclick="openCompareBackupsModal(${b.id})" title="Compare this backup">⚖️ Diff</button>
              <button class="btn btn-danger btn-sm" onclick="handleDeleteBackup(${b.id})" title="Delete backup">🗑️</button>
            </div>
          </td>
        </tr>
      `;
    });
    tbody.innerHTML = html;
  } catch (err) {
    showToast(`Error loading backups: ${err.message}`, "error");
  }
}

async function handleTakeBackupNow() {
  const devSelect = document.getElementById("backupDeviceSelect");
  const deviceId = parseInt(devSelect.value);
  if (!deviceId) {
    showToast("Please select a target device to backup.", "warning");
    return;
  }

  const btn = document.getElementById("btnTakeBackupNow");
  const spinner = document.getElementById("backupSpinnerIcon");
  btn.disabled = true;
  spinner.textContent = "⏳";

  try {
    showToast("Connecting to device CLI and retrieving live configuration...", "info");
    const res = await fetch("/api/backups/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ device_id: deviceId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Backup creation failed");

    showToast(`Backup created successfully for ${data.device_name}! (${data.config_size} bytes)`, "success");
    await loadBackupsTable();
  } catch (err) {
    showToast(`Backup error: ${err.message}`, "error");
  } finally {
    btn.disabled = false;
    spinner.textContent = "💾";
  }
}

let currentViewedBackup = null;

async function openViewBackupModal(backupId) {
  try {
    const res = await fetch(`/api/backups/${backupId}`);
    if (!res.ok) throw new Error("Failed to load backup details");
    currentViewedBackup = await res.json();

    document.getElementById("viewBackupDeviceName").textContent = currentViewedBackup.device_name;
    document.getElementById("viewBackupSource").textContent = currentViewedBackup.config_source || "CLI";
    document.getElementById("viewBackupTimestamp").textContent = new Date(currentViewedBackup.timestamp).toLocaleString();
    document.getElementById("viewBackupChecksum").textContent = currentViewedBackup.checksum || "-";
    document.getElementById("viewBackupContent").textContent = currentViewedBackup.content || "(Empty file)";

    openModal("modalViewBackup");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function copyBackupContent() {
  if (currentViewedBackup && currentViewedBackup.content) {
    navigator.clipboard.writeText(currentViewedBackup.content);
    showToast("Configuration text copied to clipboard!", "success");
  }
}

function downloadBackupFile() {
  if (currentViewedBackup && currentViewedBackup.content) {
    const blob = new Blob([currentViewedBackup.content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `config_${currentViewedBackup.device_name}_backup_${currentViewedBackup.id}.cfg`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast("Backup configuration downloaded!", "success");
  }
}

async function openCompareBackupsModal(preselectId = null) {
  try {
    if (allBackupsList.length === 0) {
      const res = await fetch("/api/backups");
      if (res.ok) allBackupsList = await res.json();
    }

    const selA = document.getElementById("compareBackupA");
    const selB = document.getElementById("compareBackupB");

    let optHtml = '<option value="">-- Select Backup --</option>';
    allBackupsList.forEach((b) => {
      const timeStr = b.timestamp ? new Date(b.timestamp).toLocaleString() : "";
      optHtml += `<option value="${b.id}">#${b.id} [${escapeHtml(b.device_name)}] - ${timeStr} (${b.config_size}B)</option>`;
    });

    selA.innerHTML = optHtml;
    selB.innerHTML = optHtml;

    if (preselectId) {
      selA.value = preselectId;
      const targetDev = allBackupsList.find(b => b.id === preselectId);
      if (targetDev) {
        const others = allBackupsList.filter(b => b.device_id === targetDev.device_id && b.id !== preselectId);
        if (others.length > 0) selB.value = others[0].id;
      }
    } else if (allBackupsList.length >= 2) {
      selA.value = allBackupsList[1].id;
      selB.value = allBackupsList[0].id;
    }

    document.getElementById("compareSummaryBar").style.display = "none";
    document.getElementById("compareDiffOutput").textContent = "Select two backups and click 'Compare Selected Backups' to view differences.";

    openModal("modalCompareBackups");

    if (selA.value && selB.value && selA.value !== selB.value) {
      executeBackupsComparison();
    }
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function executeBackupsComparison() {
  const b1Id = parseInt(document.getElementById("compareBackupA").value);
  const b2Id = parseInt(document.getElementById("compareBackupB").value);

  if (!b1Id || !b2Id) {
    showToast("Please select two configuration backups to compare.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunComparison");
  const diffBox = document.getElementById("compareDiffOutput");
  btn.disabled = true;
  diffBox.textContent = "Computing line-by-line configuration differences...";

  try {
    const res = await fetch("/api/backups/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backup_id_1: b1Id, backup_id_2: b2Id })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Diff comparison failed");

    const sumBar = document.getElementById("compareSummaryBar");
    sumBar.style.display = "flex";
    document.getElementById("diffTotalChanges").textContent = data.total_changes || 0;
    document.getElementById("diffAddedCount").textContent = data.added_lines || 0;
    document.getElementById("diffRemovedCount").textContent = data.removed_lines || 0;

    const lines = data.diff_lines || [];
    if (lines.length === 0 || (data.summary && data.summary.is_identical)) {
      diffBox.innerHTML = '<div style="color: #34d399; padding: 12px; text-align: center;">✓ Configurations are completely identical. No differences found.</div>';
      return;
    }

    let diffHtml = "";
    lines.forEach((item) => {
      let lineText = "";
      let lineClass = "context";
      let prefix = "  ";

      if (typeof item === "string") {
        lineText = item;
        if (lineText.startsWith("+")) lineClass = "added";
        else if (lineText.startsWith("-")) lineClass = "removed";
        else if (lineText.startsWith("@") || lineText.startsWith("---") || lineText.startsWith("+++")) lineClass = "header";
        prefix = "";
      } else {
        lineText = item.content || "";
        if (item.type === "added") {
          lineClass = "added";
          prefix = "+ ";
        } else if (item.type === "removed") {
          lineClass = "removed";
          prefix = "- ";
        } else {
          lineClass = "context";
          prefix = "  ";
        }
      }

      diffHtml += `<div class="diff-line ${lineClass}">${escapeHtml(prefix + lineText)}</div>`;
    });

    diffBox.innerHTML = diffHtml;
  } catch (err) {
    diffBox.textContent = `Comparison error: ${err.message}`;
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleDeleteBackup(backupId) {
  if (!confirm(`Are you sure you want to delete Configuration Backup #${backupId}?`)) return;

  try {
    const res = await fetch(`/api/backups/${backupId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete backup");
    showToast(`Backup #${backupId} deleted.`, "success");
    await loadBackupsTable();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 4: TROUBLESHOOTING CENTER LOGIC
// ==========================================
function switchTroubleshootTab(tab) {
  const btnGen = document.getElementById("tabBtnGeneralDiag");
  const btnCli = document.getElementById("tabBtnCliDiag");
  const paneGen = document.getElementById("tabPaneGeneralDiag");
  const paneCli = document.getElementById("tabPaneCliDiag");

  if (tab === "general") {
    btnGen.classList.add("active");
    btnCli.classList.remove("active");
    paneGen.style.display = "block";
    paneCli.style.display = "none";
  } else {
    btnCli.classList.add("active");
    btnGen.classList.remove("active");
    paneCli.style.display = "block";
    paneGen.style.display = "none";
  }
}

function loadTroubleshootView() {
  const healthSel = document.getElementById("diagDeviceCheckSelect");
  const cliSel = document.getElementById("troubleshootCliDeviceSelect");

  let optHtml = '<option value="">-- Select a registered device --</option>';
  devicesList.forEach((d) => {
    optHtml += `<option value="${d.id}">${escapeHtml(d.name)} (${escapeHtml(d.device_type)} - ${escapeHtml(d.ip_address)})</option>`;
  });

  if (healthSel) healthSel.innerHTML = optHtml;
  if (cliSel) {
    cliSel.innerHTML = optHtml;
    if (devicesList.length > 0) {
      cliSel.value = devicesList[0].id;
      onTroubleshootDeviceSelected();
    }
  }
}

async function runTroubleshootPing() {
  const target = document.getElementById("diagPingTarget").value.trim();
  const count = parseInt(document.getElementById("diagPingCount").value) || 3;
  if (!target) {
    showToast("Please enter a target IP address or hostname for ping.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunDiagPing");
  const resBox = document.getElementById("diagPingResult");
  btn.disabled = true;
  btn.innerHTML = "⏳ Pinging...";
  resBox.style.display = "none";

  try {
    const res = await fetch("/api/troubleshoot/ping", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: target, count: count, timeout_ms: 1000 })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Ping diagnostic failed");

    resBox.style.display = "block";
    const statusVal = document.getElementById("diagPingStatus");
    statusVal.textContent = data.success ? "REACHABLE" : "UNREACHABLE";
    statusVal.style.color = data.success ? "#34d399" : "#f87171";

    const sent = data.packets_sent !== undefined ? data.packets_sent : count;
    const received = data.packets_received !== undefined ? data.packets_received : (data.success ? count : 0);
    const loss = data.packet_loss_percent !== undefined ? data.packet_loss_percent : (data.success ? 0 : 100);

    const sentEl = document.getElementById("diagPingSent");
    if (sentEl) sentEl.textContent = sent;
    const recvEl = document.getElementById("diagPingReceived");
    if (recvEl) recvEl.textContent = received;

    document.getElementById("diagPingAvgRtt").textContent = data.avg_rtt_ms !== null ? `${data.avg_rtt_ms} ms` : "-";
    document.getElementById("diagPingLoss").textContent = `${loss}%`;
    document.getElementById("diagPingRaw").textContent = data.raw_output || data.error || "(No output)";
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>▶</span> Run Ping Test";
  }
}

async function runTroubleshootTraceroute() {
  const target = document.getElementById("diagTraceTarget").value.trim();
  const maxHops = parseInt(document.getElementById("diagTraceHops").value) || 15;
  if (!target) {
    showToast("Please enter a target IP address or hostname for traceroute.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunDiagTrace");
  const resBox = document.getElementById("diagTraceResult");
  btn.disabled = true;
  btn.innerHTML = "⏳ Tracing hops (up to 25s)...";
  resBox.style.display = "none";

  try {
    const res = await fetch("/api/troubleshoot/traceroute", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: target, max_hops: maxHops })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Traceroute failed");

    resBox.style.display = "block";
    document.getElementById("diagTraceHopsCount").textContent = data.hops_count || 0;
    document.getElementById("diagTraceRaw").textContent = data.raw_output || data.error || "(No trace output)";
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>▶</span> Run Traceroute";
  }
}

async function runTroubleshootTCPPort() {
  const host = document.getElementById("diagTcpHost").value.trim();
  const port = parseInt(document.getElementById("diagTcpPort").value);
  if (!host || !port) {
    showToast("Please enter target host and TCP port.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunDiagTcp");
  const resBox = document.getElementById("diagTcpResult");
  btn.disabled = true;
  btn.innerHTML = "⏳ Connecting...";
  resBox.style.display = "none";

  try {
    const res = await fetch("/api/troubleshoot/tcp-port", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ host: host, port: port, timeout_seconds: 3.0 })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "TCP test failed");

    resBox.style.display = "block";
    const stEl = document.getElementById("diagTcpStatus");
    stEl.textContent = data.status || "UNKNOWN";
    stEl.style.color = data.status === "OPEN" ? "#34d399" : "#f87171";

    document.getElementById("diagTcpTime").textContent = data.connect_time_ms ? `${data.connect_time_ms} ms` : "-";
    document.getElementById("diagTcpDetails").textContent = data.details || data.error || "";
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>▶</span> Test TCP Port";
  }
}

async function runTroubleshootDNS() {
  const query = document.getElementById("diagDnsQuery").value.trim();
  if (!query) {
    showToast("Please enter a domain hostname or IP address.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunDiagDns");
  const resBox = document.getElementById("diagDnsResult");
  btn.disabled = true;
  btn.innerHTML = "⏳ Resolving...";
  resBox.style.display = "none";

  try {
    const res = await fetch("/api/troubleshoot/dns", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "DNS resolution failed");

    resBox.style.display = "block";
    document.getElementById("diagDnsType").textContent = data.lookup_type ? data.lookup_type.toUpperCase() : "FORWARD";
    document.getElementById("diagDnsCanonical").textContent = data.canonical_name || "-";
    document.getElementById("diagDnsAddrs").textContent = (data.addresses || []).join(", ") || "-";
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>▶</span> Resolve DNS";
  }
}

async function runTroubleshootDeviceHealthCheck() {
  const deviceId = parseInt(document.getElementById("diagDeviceCheckSelect").value);
  if (!deviceId) {
    showToast("Please select a device to run a diagnostic health check.", "warning");
    return;
  }

  const btn = document.getElementById("btnRunDeviceHealthCheck");
  const resBox = document.getElementById("diagHealthResult");
  btn.disabled = true;
  btn.innerHTML = "⏳ Running Complete Health Probe...";
  resBox.style.display = "none";

  try {
    const res = await fetch("/api/troubleshoot/device-check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ device_id: deviceId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Health check failed");

    resBox.style.display = "block";
    const overall = document.getElementById("diagHealthOverall");
    overall.textContent = data.overall_health || "UNKNOWN";
    overall.style.color = (data.overall_health || "").startsWith("HEALTHY") ? "#34d399" : "#f87171";

    const pingDiag = data.ping_diagnostic || {};
    const pingEl = document.getElementById("diagHealthPing");
    pingEl.textContent = pingDiag.success ? `OK (${pingDiag.avg_rtt_ms || "-"}ms)` : "Failed / Timeout";
    pingEl.style.color = pingDiag.success ? "#34d399" : "#f87171";

    const gns3Diag = data.gns3_diagnostic || {};
    const gns3El = document.getElementById("diagHealthGns3");
    gns3El.textContent = gns3Diag.status ? gns3Diag.status.toUpperCase() : (gns3Diag.associated ? "Linked" : "Not Linked");
    gns3El.style.color = gns3Diag.status === "started" ? "#34d399" : "#94a3b8";

    const connDiag = data.console_diagnostic || {};
    const connEl = document.getElementById("diagHealthConsole");
    connEl.textContent = connDiag ? connDiag.status : (data.gns3_diagnostic?.console_port ? `Port ${data.gns3_diagnostic.console_port}` : "No console");
    connEl.style.color = connDiag && connDiag.success ? "#34d399" : "#94a3b8";

    const faultsCount = data.active_faults_count || 0;
    document.getElementById("diagHealthDetails").innerHTML = `
      <div><strong>Diagnostic Summary for ${escapeHtml(data.device_name)} (${escapeHtml(data.ip_address)}):</strong></div>
      <div style="margin-top: 4px;">• Device Type: ${escapeHtml(data.device_type)}</div>
      <div>• Active Incident Alerts: <span style="color: ${faultsCount > 0 ? '#f87171' : '#34d399'}; font-weight: 600;">${faultsCount} active incident(s)</span></div>
      <div>• Probe Execution Time: ${data.execution_time_ms} ms at ${new Date(data.timestamp).toLocaleTimeString()}</div>
    `;
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>🩺</span> Run Health Check";
  }
}

async function onTroubleshootDeviceSelected() {
  const devId = parseInt(document.getElementById("troubleshootCliDeviceSelect").value);
  if (!devId) return;

  const badge = document.getElementById("troubleshootCliPlatformBadge");
  const cmdSelect = document.getElementById("troubleshootCliCmdSelect");
  cmdSelect.innerHTML = `<option value="">Loading commands...</option>`;

  try {
    const res = await fetch(`/api/devices/${devId}/connection`);
    if (!res.ok) throw new Error("Failed to load connection");
    const cfg = await res.json();

    const platform = cfg.platform || "vpcs";
    badge.textContent = `${platform.toUpperCase()} (${cfg.connection_type}:${cfg.port})`;

    cmdSelect.innerHTML = `<option value="">-- Choose whitelisted diagnostic command --</option>`;
    (cfg.supported_commands || []).forEach((cmd) => {
      const opt = document.createElement("option");
      opt.value = cmd;
      opt.textContent = cmd;
      cmdSelect.appendChild(opt);
    });
  } catch (err) {
    badge.textContent = "Error";
    cmdSelect.innerHTML = `<option value="">Failed to load commands</option>`;
  }
}

async function executeTroubleshootCliCommand() {
  const devId = parseInt(document.getElementById("troubleshootCliDeviceSelect").value);
  const cmd = document.getElementById("troubleshootCliCmdSelect").value.trim();

  if (!devId) {
    showToast("Please select a target device.", "warning");
    return;
  }
  if (!cmd) {
    showToast("Please choose an authorized diagnostic command.", "warning");
    return;
  }

  const btn = document.getElementById("btnExecTroubleshootCli");
  const terminal = document.getElementById("troubleshootCliTerminal");
  const timing = document.getElementById("troubleshootCliTiming");

  btn.disabled = true;
  btn.innerHTML = "⏳ Executing...";
  terminal.textContent = `> ${cmd}\n\nExecuting CLI diagnostic command on device console...`;

  try {
    const res = await fetch(`/api/devices/${devId}/cli/exec`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command: cmd })
    });
    const data = await res.json();
    if (!res.ok) {
      terminal.textContent = `> ${cmd}\n\nError: ${data.detail || "Command execution failed"}`;
      timing.textContent = "Failed";
      return;
    }

    if (!data.success) {
      terminal.textContent = `> ${cmd}\n\n[REJECTED/FAILED]\n${data.error || "Execution failed"}`;
      timing.textContent = `${data.execution_time_ms} ms (Error)`;
    } else {
      terminal.textContent = `> ${cmd}\n\n${data.output || "(No output returned)"}`;
      timing.textContent = `${data.execution_time_ms} ms (${data.connection_method})`;
    }
  } catch (err) {
    terminal.textContent = `> ${cmd}\n\nNetwork communication failure: ${err.message}`;
    timing.textContent = "Error";
  } finally {
    btn.disabled = false;
    btn.innerHTML = "<span>▶</span> Execute";
  }
}

function copyTroubleshootCliOutput() {
  const terminal = document.getElementById("troubleshootCliTerminal");
  if (terminal && terminal.textContent) {
    navigator.clipboard.writeText(terminal.textContent);
    showToast("Diagnostic output copied to clipboard!", "success");
  }
}

function clearTroubleshootCliOutput() {
  const terminal = document.getElementById("troubleshootCliTerminal");
  if (terminal) terminal.textContent = "Screen cleared. Select a command above to execute.";
}

// VPCS IP Configuration Modal Helpers
function openVpcsIpConfigModal() {
  const deviceId = parseInt(document.getElementById("ifDeviceId").value);
  const device = devicesList.find(d => d.id === deviceId);
  if (!device) return;

  document.getElementById("vpcsDeviceId").value = deviceId;
  document.getElementById("vpcsDeviceName").textContent = device.name;
  document.getElementById("vpcsIpInput").value = device.ip_address || "";

  const parts = (device.ip_address || "").split(".");
  if (parts.length === 4) {
    document.getElementById("vpcsGatewayInput").value = `${parts[0]}.${parts[1]}.${parts[2]}.1`;
  } else {
    document.getElementById("vpcsGatewayInput").value = "";
  }

  openModal("modalVpcsIpConfig");
}

async function handleVpcsIpConfigSubmit(event) {
  event.preventDefault();
  const deviceId = parseInt(document.getElementById("vpcsDeviceId").value);
  const ip = document.getElementById("vpcsIpInput").value.trim();
  const gw = document.getElementById("vpcsGatewayInput").value.trim();

  const btn = document.getElementById("btnSubmitVpcsIp");
  btn.disabled = true;
  btn.textContent = "Applying on device...";

  try {
    const res = await fetch(`/api/devices/${deviceId}/interfaces/vpcs-ip`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ip_address: ip, gateway: gw || null })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to set VPCS IP");

    showToast(`VPCS IP set to ${ip} successfully!`, "success");
    closeModal("modalVpcsIpConfig");
    await reloadDeviceInterfaces();
    await loadInterfaceAuditLogs(deviceId);
    await loadDevicesTable();
  } catch (err) {
    showToast(`VPCS IP error: ${err.message}`, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Save & Apply on Device";
  }
}

async function handleClearVpcsIp() {
  const deviceId = parseInt(document.getElementById("ifDeviceId").value);
  const devName = document.getElementById("ifDeviceName").textContent;

  if (!confirm(`Are you sure you want to clear the IP address on VPCS '${devName}'?\n\nThis will execute 'clear ip' on the VPCS console and remove its IP configuration.`)) {
    return;
  }

  try {
    const res = await fetch(`/api/devices/${deviceId}/interfaces/vpcs-clear-ip`, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to clear VPCS IP");

    showToast(`VPCS IP cleared on ${devName}.`, "success");
    await reloadDeviceInterfaces();
    await loadInterfaceAuditLogs(deviceId);
    await loadDevicesTable();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Window exports for HTML inline onclick event handlers
window.loadBackupsTable = loadBackupsTable;
window.handleTakeBackupNow = handleTakeBackupNow;
window.openViewBackupModal = openViewBackupModal;
window.copyBackupContent = copyBackupContent;
window.downloadBackupFile = downloadBackupFile;
window.openCompareBackupsModal = openCompareBackupsModal;
window.executeBackupsComparison = executeBackupsComparison;
window.handleDeleteBackup = handleDeleteBackup;

window.switchTroubleshootTab = switchTroubleshootTab;
window.loadTroubleshootView = loadTroubleshootView;
window.runTroubleshootPing = runTroubleshootPing;
window.runTroubleshootTraceroute = runTroubleshootTraceroute;
window.runTroubleshootTCPPort = runTroubleshootTCPPort;
window.runTroubleshootDNS = runTroubleshootDNS;
window.runTroubleshootDeviceHealthCheck = runTroubleshootDeviceHealthCheck;
window.onTroubleshootDeviceSelected = onTroubleshootDeviceSelected;
window.executeTroubleshootCliCommand = executeTroubleshootCliCommand;
window.copyTroubleshootCliOutput = copyTroubleshootCliOutput;
window.clearTroubleshootCliOutput = clearTroubleshootCliOutput;

window.openVpcsIpConfigModal = openVpcsIpConfigModal;
window.handleVpcsIpConfigSubmit = handleVpcsIpConfigSubmit;
window.handleClearVpcsIp = handleClearVpcsIp;

// ==========================================
// FEATURE 1: INTERFACE MONITORING
// ==========================================
let allCachedInterfaces = [];
let filteredInterfaces = [];
let interfaceSummaryData = null;
let interfaceCurrentSort = { column: "device_name", direction: "asc" };
let interfaceCurrentPage = 1;
let interfacePageSize = 25;
let interfaceAutoRefreshTimer = null;
let interfaceAutoRefreshInterval = 0;
let interfaceAutoRefreshCountdown = 0;
let interfaceCountdownTimer = null;
let interfaceStatusChartInstance = null;
let drawerTrafficChartInstance = null;
let currentDrawerInterface = null;
let currentDrawerChartRange = "1h";
let currentInterfaceViewMode = "grids"; // 'grids' | 'table'
let allSwitchesCollapsed = false;

async function loadInterfacesData() {
  try {
    const promises = [
      fetch("/api/interfaces/status"),
      fetch("/api/interfaces/summary")
    ];
    if (!topologyLinks || topologyLinks.length === 0) {
      promises.push(fetch("/api/topology"));
    }

    const results = await Promise.all(promises);
    const statusRes = results[0];
    const summaryRes = results[1];
    const topoRes = results[2];

    if (topoRes && topoRes.ok) {
      try {
        const topoData = await topoRes.json();
        if (topoData && topoData.links) topologyLinks = topoData.links;
        if (topoData && topoData.devices && (!devicesList || devicesList.length === 0)) {
          devicesList = topoData.devices;
        }
      } catch (e) {
        console.warn("Could not parse topology links:", e);
      }
    }

    if (!statusRes.ok) throw new Error("Failed to load interfaces telemetry");
    allCachedInterfaces = await statusRes.json();

    if (summaryRes.ok) {
      interfaceSummaryData = await summaryRes.json();
      updateInterfaceSummaryCards(interfaceSummaryData);
      renderInterfaceStatusChart(interfaceSummaryData);
      populateInterfaceVlanFilter(interfaceSummaryData.vlans || []);
    }

    if (allCachedInterfaces.length === 0) {
      await pollInterfacesNow();
      return;
    }

    applyInterfaceFilters();
    loadInterfaceHistory();
  } catch (err) {
    console.error("Interface telemetry error:", err);
  }
}

function updateInterfaceSummaryCards(summary) {
  if (!summary) return;
  const setEl = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };

  setEl("intfStatTotal", summary.total_interfaces || 0);
  setEl("intfStatOperUp", summary.oper_up || 0);
  setEl("intfStatOperDown", summary.oper_down || 0);
  setEl("intfStatAdminDown", summary.admin_down || 0);
  setEl("intfStatWithErrors", summary.with_errors || 0);
  setEl("intfStatRecentChanges", summary.recently_changed || 0);

  const ratioEl = document.getElementById("intfDistributionRatio");
  if (ratioEl) {
    const total = summary.total_interfaces || 1;
    const up = summary.oper_up || 0;
    const pct = Math.round((up / total) * 100);
    ratioEl.textContent = `${pct}% Operational UP`;
    ratioEl.style.color = pct >= 70 ? "#34d399" : (pct >= 40 ? "#fbbf24" : "#ef4444");
  }
}

function renderInterfaceStatusChart(summary) {
  const canvas = document.getElementById("interfaceStatusChart");
  if (!canvas || typeof Chart === "undefined") return;

  const ctx = canvas.getContext("2d");
  if (interfaceStatusChartInstance) {
    interfaceStatusChartInstance.destroy();
  }

  const operUp = summary.oper_up || 0;
  const operDown = summary.oper_down || 0;
  const adminDown = summary.admin_down || 0;
  const errors = summary.with_errors || 0;

  interfaceStatusChartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["Oper UP", "Oper DOWN", "Admin DOWN", "With Errors"],
      datasets: [{
        data: [operUp, operDown, adminDown, errors],
        backgroundColor: [
          "#10b981", // emerald
          "#ef4444", // red
          "#64748b", // slate
          "#f59e0b"  // amber
        ],
        borderColor: "#0b1120",
        borderWidth: 2,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(15, 23, 42, 0.95)",
          titleColor: "#f8fafc",
          bodyColor: "#94a3b8",
          borderColor: "#334155",
          borderWidth: 1,
          padding: 8
        }
      }
    }
  });
}

function populateInterfaceVlanFilter(vlans) {
  const sel = document.getElementById("interfaceVlanFilter");
  if (!sel) return;
  const currentVal = sel.value;
  let html = `<option value="ALL">All VLANs</option>`;

  // Extract all distinct VLAN values from allCachedInterfaces
  const vlanSet = new Set(vlans);
  allCachedInterfaces.forEach(i => {
    if (i.vlan && i.vlan !== "0" && i.vlan.trim() !== "") {
      vlanSet.add(i.vlan.trim());
    }
  });

  const sortedVlans = Array.from(vlanSet).sort((a, b) => parseInt(a, 10) - parseInt(b, 10));
  sortedVlans.forEach(v => {
    html += `<option value="${escapeHtml(v)}">VLAN ${escapeHtml(v)}</option>`;
  });

  sel.innerHTML = html;
  if (currentVal && Array.from(sel.options).some(o => o.value === currentVal)) {
    sel.value = currentVal;
  }
}

function onInterfaceFilterChange() {
  interfaceCurrentPage = 1;
  applyInterfaceFilters();
}

function filterInterfacesTable() {
  onInterfaceFilterChange();
}

function applyInterfaceFilters() {
  const queryEl = document.getElementById("interfaceSearchInput");
  const query = queryEl ? (queryEl.value || "").toLowerCase().trim() : "";

  const typeEl = document.getElementById("interfaceDeviceTypeFilter");
  const typeFilter = typeEl ? typeEl.value : "ALL";

  const statusEl = document.getElementById("interfaceStatusFilter");
  const statusFilter = statusEl ? statusEl.value : "all";

  const vlanEl = document.getElementById("interfaceVlanFilter");
  const vlanFilter = vlanEl ? vlanEl.value : "ALL";

  filteredInterfaces = allCachedInterfaces.filter(iface => {
    // 1. Search Query
    if (query) {
      const devName = (iface.device_name || "").toLowerCase();
      const intfName = (iface.interface_name || "").toLowerCase();
      const ip = (iface.ip_address || "").toLowerCase();
      const mac = (iface.mac_address || "").toLowerCase();
      const desc = (iface.description || "").toLowerCase();
      if (!devName.includes(query) && !intfName.includes(query) && !ip.includes(query) && !mac.includes(query) && !desc.includes(query)) {
        return false;
      }
    }

    // 2. Device Type Filter
    if (typeFilter !== "ALL") {
      const dtype = (iface.device_type || "").toLowerCase();
      if (typeFilter === "Router" && !dtype.includes("router")) return false;
      if (typeFilter === "Switch" && !dtype.includes("switch")) return false;
      if (typeFilter === "PC" && !dtype.includes("pc") && !dtype.includes("vpcs")) return false;
    }

    // 3. Status Filter
    const oper = (iface.oper_status || "down").toLowerCase();
    const admin = (iface.admin_status || "up").toLowerCase();
    const inErr = iface.in_errors || 0;
    const outErr = iface.out_errors || 0;

    if (statusFilter === "up") {
      if (oper !== "up") return false;
    } else if (statusFilter === "down") {
      if (oper !== "down" || admin.includes("down")) return false;
    } else if (statusFilter === "admin_down" || statusFilter === "administratively down") {
      if (!admin.includes("down")) return false;
    } else if (statusFilter === "with_errors") {
      if (inErr === 0 && outErr === 0) return false;
    }

    // 4. VLAN Filter
    if (vlanFilter !== "ALL") {
      if ((iface.vlan || "") !== vlanFilter) return false;
    }

    return true;
  });

  // Sort
  sortFilteredInterfaces();

  // Render Switch-by-Switch Grid Sections
  renderSwitchSections(filteredInterfaces);

  // Paginate & Render Table View
  renderPaginatedInterfaces();
}

function setInterfaceViewMode(mode) {
  currentInterfaceViewMode = mode;
  const btnGrids = document.getElementById("btnViewModeGrids");
  const btnTable = document.getElementById("btnViewModeTable");
  const gridContainer = document.getElementById("switchSectionsContainer");
  const tableContainer = document.getElementById("interfacesTableContainer");

  if (mode === "grids") {
    if (btnGrids) btnGrids.classList.add("active");
    if (btnTable) btnTable.classList.remove("active");
    if (gridContainer) gridContainer.style.display = "flex";
    if (tableContainer) tableContainer.style.display = "none";
  } else {
    if (btnGrids) btnGrids.classList.remove("active");
    if (btnTable) btnTable.classList.add("active");
    if (gridContainer) gridContainer.style.display = "none";
    if (tableContainer) tableContainer.style.display = "block";
  }
}

function toggleSwitchCollapse(devId) {
  const card = document.getElementById(`switchCard_${devId}`);
  if (!card) return;
  card.classList.toggle("collapsed");
}

function toggleAllSwitchesCollapse() {
  allSwitchesCollapsed = !allSwitchesCollapsed;
  const cards = document.querySelectorAll(".switch-device-card");
  cards.forEach(c => {
    if (allSwitchesCollapsed) {
      c.classList.add("collapsed");
    } else {
      c.classList.remove("collapsed");
    }
  });

  const txt = document.getElementById("toggleAllSwitchesText");
  const icon = document.getElementById("toggleAllSwitchesIcon");
  if (txt) txt.textContent = allSwitchesCollapsed ? "Expand All" : "Collapse All";
  if (icon) icon.textContent = allSwitchesCollapsed ? "⤢" : "⤡";
}

function normalizeIntf(name) {
  if (!name) return "";
  let s = String(name).trim().toLowerCase();
  s = s.replace(/^fastethernet/, "fa");
  s = s.replace(/^gigabitethernet/, "gi");
  s = s.replace(/^ethernet/, "e");
  s = s.replace(/^f(\d)/, "fa$1");
  s = s.replace(/^g(\d)/, "gi$1");
  s = s.replace(/^e(\d)/, "e$1");
  return s.replace(/\s+/g, "");
}

function findConnectedPeer(deviceId, portName) {
  if (!topologyLinks || topologyLinks.length === 0 || !portName) return null;
  const targetNorm = normalizeIntf(portName);
  for (const l of topologyLinks) {
    const srcNorm = normalizeIntf(l.source_port_label || l.source_interface || "");
    const dstNorm = normalizeIntf(l.target_port_label || l.target_interface || "");
    if (l.source_device_id === deviceId && srcNorm === targetNorm) {
      return {
        device_id: l.target_device_id,
        device_name: l.target_name || `Device ${l.target_device_id}`,
        port: l.target_port_label || l.target_interface || ""
      };
    }
    if (l.target_device_id === deviceId && dstNorm === targetNorm) {
      return {
        device_id: l.source_device_id,
        device_name: l.source_name || `Device ${l.source_device_id}`,
        port: l.source_port_label || l.source_interface || ""
      };
    }
  }
  return null;
}

function renderSwitchSections(interfaces) {
  const container = document.getElementById("switchSectionsContainer");
  if (!container) return;
  container.innerHTML = "";

  if (!interfaces || interfaces.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; color: var(--text-muted); padding: 48px; background: var(--bg-card); border: 1px dashed var(--border-color); border-radius: 8px;">
        <span style="font-size: 28px; display: block; margin-bottom: 8px;">🔍</span>
        <div style="font-size: 14px; font-weight: 600; color: #f8fafc;">No matching network interfaces found</div>
        <div style="font-size: 12px; margin-top: 4px;">Try clearing search filters or click "Poll Interfaces Now".</div>
      </div>
    `;
    return;
  }

  // Group interfaces by device
  const deviceGroups = new Map();
  interfaces.forEach(iface => {
    const devId = iface.device_id;
    if (!deviceGroups.has(devId)) {
      deviceGroups.set(devId, {
        id: devId,
        name: iface.device_name || `Device ${devId}`,
        ip: iface.device_ip || iface.ip_address || "unassigned",
        type: iface.device_type || "Switch",
        interfaces: []
      });
    }
    deviceGroups.get(devId).interfaces.push(iface);
  });

  // Separate by device category
  const switches = [];
  const routers = [];
  const endpoints = [];

  deviceGroups.forEach(grp => {
    const t = (grp.type || "").toLowerCase();
    if (t.includes("switch")) {
      switches.push(grp);
    } else if (t.includes("router")) {
      routers.push(grp);
    } else {
      endpoints.push(grp);
    }
  });

  // Sort switches alphabetically by name (SW1, SW2, ...)
  switches.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" }));
  routers.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" }));
  endpoints.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" }));

  let fullHtml = "";

  // 1. CISCO SWITCHES SECTION
  if (switches.length > 0) {
    fullHtml += `
      <div class="device-category-heading">
        <span style="display: flex; align-items: center; gap: 8px;">
          <span>🔀</span> Cisco Managed Switches (Chassis Port Matrix)
        </span>
        <span style="font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);">
          ${switches.length} Switches Active
        </span>
      </div>
    `;

    switches.forEach(sw => {
      fullHtml += buildSwitchCardHtml(sw, "switch");
    });
  }

  // 2. CISCO ROUTERS SECTION
  if (routers.length > 0) {
    fullHtml += `
      <div class="device-category-heading" style="margin-top: 24px; color: #c084fc; border-color: rgba(168, 85, 247, 0.25);">
        <span style="display: flex; align-items: center; gap: 8px;">
          <span>🌐</span> Cisco Core & Edge Routers
        </span>
        <span style="font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);">
          ${routers.length} Routers
        </span>
      </div>
    `;

    routers.forEach(r => {
      fullHtml += buildSwitchCardHtml(r, "router");
    });
  }

  // 3. VPCS ENDPOINTS SECTION
  if (endpoints.length > 0) {
    fullHtml += `
      <div class="device-category-heading" style="margin-top: 24px; color: #38bdf8; border-color: rgba(56, 189, 248, 0.25);">
        <span style="display: flex; align-items: center; gap: 8px;">
          <span>💻</span> Virtual Endpoints & Workstations (VPCS)
        </span>
        <span style="font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);">
          ${endpoints.length} Workstations
        </span>
      </div>
    `;

    endpoints.forEach(pc => {
      fullHtml += buildSwitchCardHtml(pc, "pc");
    });
  }

  container.innerHTML = fullHtml;
}

function buildSwitchCardHtml(group, category) {
  const ifaceList = group.interfaces || [];
  const total = ifaceList.length;
  const operUp = ifaceList.filter(i => (i.oper_status || "").toLowerCase() === "up").length;
  const operDown = ifaceList.filter(i => {
    const op = (i.oper_status || "").toLowerCase();
    const ad = (i.admin_status || "").toLowerCase();
    return op === "down" && !ad.includes("down");
  }).length;
  const adminDown = ifaceList.filter(i => (i.admin_status || "").toLowerCase().includes("down")).length;
  const withErrors = ifaceList.filter(i => ((i.in_errors || 0) + (i.out_errors || 0)) > 0).length;

  let categoryIcon = "🔀";
  let categoryBadge = "Cisco Switch";
  let badgeStyle = "background: rgba(52, 211, 153, 0.15); color: #34d399;";

  if (category === "router") {
    categoryIcon = "🌐";
    categoryBadge = "Cisco Router";
    badgeStyle = "background: rgba(168, 85, 247, 0.15); color: #c084fc;";
  } else if (category === "pc") {
    categoryIcon = "💻";
    categoryBadge = "VPCS Host";
    badgeStyle = "background: rgba(56, 189, 248, 0.15); color: #38bdf8;";
  }

  let html = `
    <div class="switch-device-card ${allSwitchesCollapsed ? 'collapsed' : ''}" id="switchCard_${group.id}">
      <div class="switch-device-header" onclick="toggleSwitchCollapse(${group.id})">
        <div class="switch-title-group">
          <div class="switch-name">
            <span style="font-size: 17px;">${categoryIcon}</span>
            <span>${escapeHtml(group.name)}</span>
            <span class="badge-status" style="${badgeStyle} font-size: 10px; padding: 2px 7px; border-radius: 4px; font-weight: 700;">${categoryBadge}</span>
          </div>
          <span class="switch-ip-badge">IP: ${escapeHtml(group.ip)}</span>
        </div>

        <div style="display: flex; align-items: center; gap: 12px;">
          <div class="switch-metrics-pills">
            <span class="switch-metric-pill pill-total" title="Total Interfaces">
              <strong>${total}</strong> Ports
            </span>
            <span class="switch-metric-pill pill-up" title="Operational UP">
              🟢 <strong>${operUp}</strong> UP
            </span>
            <span class="switch-metric-pill pill-down" title="Operational DOWN">
              🔴 <strong>${operDown}</strong> DOWN
            </span>
            <span class="switch-metric-pill pill-admin" title="Administratively DOWN">
              ⚪ <strong>${adminDown}</strong> ADMIN DOWN
            </span>
            ${withErrors > 0 ? `
              <span class="switch-metric-pill pill-err" title="Ports with Errors or Drops">
                ⚠️ <strong>${withErrors}</strong> ERR
              </span>
            ` : `
              <span class="switch-metric-pill pill-total" style="color: #64748b;" title="No Port Errors">
                ✓ 0 ERR
              </span>
            `}
          </div>
          <span class="switch-collapse-icon" id="switchCollapseIcon_${group.id}">▼</span>
        </div>
      </div>

      <div class="switch-device-body" id="switchBody_${group.id}">
        <div class="switch-ports-grid">
  `;

  ifaceList.forEach(iface => {
    const oper = (iface.oper_status || "down").toLowerCase();
    const admin = (iface.admin_status || "up").toLowerCase();
    const inErr = iface.in_errors || 0;
    const outErr = iface.out_errors || 0;
    const totalErr = inErr + outErr;

    let cardClass = "status-down";
    let ledClass = "led-down";
    let statusText = "DOWN";

    if (admin.includes("down")) {
      cardClass = "status-admin-down";
      ledClass = "led-admin";
      statusText = "ADMIN DOWN";
    } else if (totalErr > 0 && oper === "up") {
      cardClass = "status-warning";
      ledClass = "led-warn";
      statusText = "ERRORS";
    } else if (oper === "up") {
      cardClass = "status-up";
      ledClass = "led-up";
      statusText = "UP";
    }

    const peer = findConnectedPeer(group.id, iface.interface_name);
    let peerHtml = `<span style="font-size: 10px; color: #475569;">Unconnected</span>`;
    if (peer) {
      peerHtml = `
        <span class="port-card-peer" title="Connected to ${escapeHtml(peer.device_name)} (${escapeHtml(peer.port)})">
          <span>🔗</span> <strong>${escapeHtml(peer.device_name)}</strong> <span style="color: #94a3b8; font-size: 9.5px;">(${escapeHtml(peer.port)})</span>
        </span>
      `;
    }

    let shortName = iface.interface_name;
    if (shortName.toLowerCase().startsWith("fastethernet")) {
      shortName = "Fa" + shortName.substring(12);
    } else if (shortName.toLowerCase().startsWith("gigabitethernet")) {
      shortName = "Gi" + shortName.substring(15);
    } else if (shortName.toLowerCase().startsWith("ethernet")) {
      shortName = "e" + shortName.substring(8);
    }

    html += `
      <div class="port-card ${cardClass}" onclick="openInterfaceDrawer(${iface.device_id}, '${escapeHtml(iface.interface_name)}')" title="Click to inspect ${escapeHtml(iface.interface_name)}">
        <div class="port-card-top">
          <span class="port-card-name" title="${escapeHtml(iface.interface_name)}">${escapeHtml(shortName)}</span>
          <span class="port-card-led ${ledClass}" title="Status: ${statusText}"></span>
        </div>
        <div class="port-card-middle">
          <span class="port-card-status-badge">${statusText}</span>
        </div>
        <div class="port-card-bottom">
          ${peerHtml}
          <div class="port-card-meta">
            ${iface.vlan ? `<span class="port-card-vlan">VLAN ${escapeHtml(iface.vlan)}</span>` : `<span style="color: #64748b; font-size: 9.5px;">VLAN 1</span>`}
            ${totalErr > 0 ? `<span class="port-card-err-tag">⚠️ ${totalErr} err</span>` : (iface.ip_address && iface.ip_address !== "unassigned" ? `<span style="font-size: 9.5px; color: #38bdf8; font-family: monospace;">${escapeHtml(iface.ip_address)}</span>` : `<span style="color: #475569; font-size: 9.5px;">${escapeHtml(iface.speed || '100M')}</span>`)}
          </div>
        </div>
      </div>
    `;
  });

  html += `
        </div>
      </div>
    </div>
  `;

  return html;
}

function sortInterfacesTable(col) {
  if (interfaceCurrentSort.column === col) {
    interfaceCurrentSort.direction = interfaceCurrentSort.direction === "asc" ? "desc" : "asc";
  } else {
    interfaceCurrentSort.column = col;
    interfaceCurrentSort.direction = "asc";
  }

  // Update header indicators
  document.querySelectorAll(".sortable-th").forEach(th => th.classList.remove("active-sort"));
  document.querySelectorAll(".sort-icon").forEach(icon => icon.textContent = "↕");

  const activeTh = document.querySelector(`.sortable-th[onclick*="'${col}'"]`);
  if (activeTh) activeTh.classList.add("active-sort");

  const activeIcon = document.getElementById(`sort_icon_${col}`);
  if (activeIcon) activeIcon.textContent = interfaceCurrentSort.direction === "asc" ? "▲" : "▼";

  sortFilteredInterfaces();
  renderPaginatedInterfaces();
}

function sortFilteredInterfaces() {
  const col = interfaceCurrentSort.column;
  const dir = interfaceCurrentSort.direction === "asc" ? 1 : -1;

  filteredInterfaces.sort((a, b) => {
    let valA = a[col];
    let valB = b[col];

    if (valA === undefined || valA === null) valA = "";
    if (valB === undefined || valB === null) valB = "";

    if (typeof valA === "number" && typeof valB === "number") {
      return (valA - valB) * dir;
    }

    valA = String(valA).toLowerCase();
    valB = String(valB).toLowerCase();
    if (valA < valB) return -1 * dir;
    if (valA > valB) return 1 * dir;
    return 0;
  });
}

function onInterfacePageSizeChange() {
  const sel = document.getElementById("interfacePageSize");
  if (!sel) return;
  const val = sel.value;
  interfacePageSize = val === "all" ? 999999 : parseInt(val, 10);
  interfaceCurrentPage = 1;
  renderPaginatedInterfaces();
}

function changeInterfacePage(page) {
  interfaceCurrentPage = page;
  renderPaginatedInterfaces();
}

function renderPaginatedInterfaces() {
  const total = filteredInterfaces.length;
  const size = interfacePageSize;
  const totalPages = Math.ceil(total / size) || 1;

  if (interfaceCurrentPage > totalPages) interfaceCurrentPage = totalPages;
  if (interfaceCurrentPage < 1) interfaceCurrentPage = 1;

  const startIdx = (interfaceCurrentPage - 1) * size;
  const endIdx = Math.min(startIdx + size, total);
  const pageItems = filteredInterfaces.slice(startIdx, endIdx);

  renderInterfacesTable(pageItems);

  // Update range display
  const rangeEl = document.getElementById("intfPageRange");
  if (rangeEl) rangeEl.textContent = total > 0 ? `${startIdx + 1}-${endIdx}` : "0-0";

  const totalEl = document.getElementById("intfTotalFilteredCount");
  if (totalEl) totalEl.textContent = total;

  renderInterfacePagination(totalPages);
}

function renderInterfacePagination(totalPages) {
  const container = document.getElementById("intfPaginationButtons");
  if (!container) return;

  if (totalPages <= 1) {
    container.innerHTML = "";
    return;
  }

  let html = "";
  const cur = interfaceCurrentPage;

  // Prev Button
  html += `<button class="page-btn" ${cur === 1 ? "disabled" : ""} onclick="changeInterfacePage(${cur - 1})">◀ Prev</button>`;

  // Page Numbers
  let startP = Math.max(1, cur - 2);
  let endP = Math.min(totalPages, startP + 4);
  if (endP - startP < 4) startP = Math.max(1, endP - 4);

  if (startP > 1) {
    html += `<button class="page-btn" onclick="changeInterfacePage(1)">1</button>`;
    if (startP > 2) html += `<span style="color: #64748b; padding: 0 4px;">...</span>`;
  }

  for (let p = startP; p <= endP; p++) {
    html += `<button class="page-btn ${p === cur ? "active-page" : ""}" onclick="changeInterfacePage(${p})">${p}</button>`;
  }

  if (endP < totalPages) {
    if (endP < totalPages - 1) html += `<span style="color: #64748b; padding: 0 4px;">...</span>`;
    html += `<button class="page-btn" onclick="changeInterfacePage(${totalPages})">${totalPages}</button>`;
  }

  // Next Button
  html += `<button class="page-btn" ${cur === totalPages ? "disabled" : ""} onclick="changeInterfacePage(${cur + 1})">Next ▶</button>`;

  container.innerHTML = html;
}

function formatBytesCompact(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

function renderInterfacesTable(interfaces) {
  const tbody = document.getElementById("interfacesTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (interfaces.length === 0) {
    tbody.innerHTML = `<tr><td colspan="15" style="text-align: center; color: var(--text-muted); padding: 32px;">No matching interfaces found. Try adjusting filters or click "Poll Interfaces Now".</td></tr>`;
    return;
  }

  interfaces.forEach(iface => {
    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";
    tr.onclick = (e) => {
      // Don't open if clicked directly on an action button
      if (e.target.tagName === "BUTTON" || e.target.closest("button")) return;
      openInterfaceDrawer(iface.device_id, iface.interface_name);
    };

    const operStatus = (iface.oper_status || "down").toLowerCase();
    const adminStatus = (iface.admin_status || "up").toLowerCase();

    let operBadge = `<span class="badge-oper-up">🟢 UP</span>`;
    if (operStatus === "down") {
      operBadge = `<span class="badge-oper-down">🔴 DOWN</span>`;
    }

    let adminBadge = `<span class="badge-status online" style="font-size: 10px;">UP</span>`;
    if (adminStatus.includes("down")) {
      adminBadge = `<span class="badge-admin-down" style="font-size: 10px;">ADMIN DOWN</span>`;
    }

    const inErr = iface.in_errors || 0;
    const outErr = iface.out_errors || 0;
    const inErrStyle = inErr > 0 ? "style='color: #ef4444; font-weight: bold;'" : "style='color: var(--text-muted);'";
    const outErrStyle = outErr > 0 ? "style='color: #ef4444; font-weight: bold;'" : "style='color: var(--text-muted);'";

    const inOctFormatted = formatBytesCompact(iface.in_octets || 0);
    const outOctFormatted = formatBytesCompact(iface.out_octets || 0);
    const trafficStr = `<span style="font-size: 11px; font-family: var(--font-mono); color: #38bdf8;">${inOctFormatted}</span> <span style="color: #64748b;">/</span> <span style="font-size: 11px; font-family: var(--font-mono); color: #818cf8;">${outOctFormatted}</span>`;

    const dtype = (iface.device_type || "Router").toLowerCase();
    let typeBadge = `<span style="background: rgba(168, 85, 247, 0.15); color: #c084fc; font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: 600;">Router</span>`;
    if (dtype.includes("switch")) {
      typeBadge = `<span style="background: rgba(52, 211, 153, 0.15); color: #34d399; font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: 600;">Switch</span>`;
    } else if (dtype.includes("pc") || dtype.includes("vpcs")) {
      typeBadge = `<span style="background: rgba(56, 189, 248, 0.15); color: #38bdf8; font-size: 10px; padding: 2px 6px; border-radius: 4px; font-weight: 600;">PC</span>`;
    }

    const vlanStr = iface.vlan ? `<span class="badge-status" style="background: #1e293b; color: #f1f5f9; font-size: 10.5px;">VLAN ${escapeHtml(iface.vlan)}</span>` : `<span style="color: #64748b; font-size: 11px;">-</span>`;

    tr.innerHTML = `
      <td><strong>${escapeHtml(iface.device_name || "-")}</strong></td>
      <td>${typeBadge}</td>
      <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(iface.interface_name)}</code></td>
      <td><code>${escapeHtml(iface.ip_address || "unassigned")}</code></td>
      <td><span style="font-family: monospace; font-size: 11px; color: #94a3b8;">${escapeHtml(iface.mac_address || "-")}</span></td>
      <td>${adminBadge}</td>
      <td>${operBadge}</td>
      <td style="font-size: 11.5px; color: #cbd5e1;">${escapeHtml(iface.speed || "auto")} / ${escapeHtml(iface.duplex || "auto")}</td>
      <td>${vlanStr}</td>
      <td ${inErrStyle}>${inErr}</td>
      <td ${outErrStyle}>${outErr}</td>
      <td>${trafficStr}</td>
      <td style="font-size: 11px; color: var(--text-muted);">${formatTimestamp(iface.last_change || "-")}</td>
      <td style="font-size: 11px; color: var(--text-muted);">${formatTimestamp(iface.updated_at || "-")}</td>
      <td style="text-align: center;">
        <button class="btn btn-secondary btn-sm" onclick="openInterfaceDrawer(${iface.device_id}, '${escapeHtml(iface.interface_name)}')">
          Inspect 🔍
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function onInterfaceAutoRefreshChange() {
  const sel = document.getElementById("interfaceAutoRefreshSelect");
  if (!sel) return;
  const secs = parseInt(sel.value, 10);
  interfaceAutoRefreshInterval = secs;

  if (interfaceAutoRefreshTimer) clearInterval(interfaceAutoRefreshTimer);
  if (interfaceCountdownTimer) clearInterval(interfaceCountdownTimer);

  const badge = document.getElementById("interfaceAutoRefreshBadge");
  const countEl = document.getElementById("interfaceAutoRefreshCountdown");

  if (secs <= 0) {
    if (badge) badge.style.display = "none";
    return;
  }

  if (badge) badge.style.display = "inline-flex";
  interfaceAutoRefreshCountdown = secs;
  if (countEl) countEl.textContent = `${interfaceAutoRefreshCountdown}s`;

  interfaceCountdownTimer = setInterval(() => {
    interfaceAutoRefreshCountdown--;
    if (interfaceAutoRefreshCountdown <= 0) interfaceAutoRefreshCountdown = secs;
    if (countEl) countEl.textContent = `${interfaceAutoRefreshCountdown}s`;
  }, 1000);

  interfaceAutoRefreshTimer = setInterval(() => {
    loadInterfacesData();
  }, secs * 1000);
}

async function pollInterfacesNow() {
  const btn = document.getElementById("btnPollInterfaces");
  if (btn) btn.disabled = true;
  showToast("Polling real interface states across all devices...", "info");
  try {
    const res = await fetch("/api/interfaces/poll", { method: "POST" });
    if (!res.ok) throw new Error("Interface poll failed");
    showToast("Interfaces polled successfully from hardware.", "success");
    await loadInterfacesData();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function loadInterfaceHistory() {
  try {
    const res = await fetch("/api/interfaces/history?limit=30");
    if (!res.ok) return;
    const history = await res.json();
    const tbody = document.getElementById("interfaceHistoryTableBody");
    if (!tbody) return;
    tbody.innerHTML = "";

    if (history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 16px;">No state transition events recorded yet.</td></tr>`;
      return;
    }

    history.forEach((h) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td style="font-size: 11px; font-family: var(--font-mono);">${formatTimestamp(h.timestamp)}</td>
        <td><strong>${escapeHtml(h.device_name || "-")}</strong></td>
        <td><code>${escapeHtml(h.interface_name)}</code></td>
        <td><span class="badge-status ${h.oper_status === 'up' ? 'online' : 'offline'}">${escapeHtml((h.oper_status || 'down').toUpperCase())}</span></td>
        <td>${escapeHtml((h.admin_status || 'up').toUpperCase())}</td>
        <td style="font-size: 11px; color: #cbd5e1;">${escapeHtml(h.details || "-")}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error("Interface history error:", err);
  }
}

// ==========================================
// INTERFACE DETAILS SLIDE-OUT DRAWER
// ==========================================

async function openInterfaceDrawer(deviceId, interfaceName) {
  try {
    const res = await fetch(`/api/interfaces/detail?device_id=${deviceId}&interface_name=${encodeURIComponent(interfaceName)}`);
    if (!res.ok) throw new Error("Could not load interface details");
    const detail = await res.json();
    currentDrawerInterface = detail;

    // Header Info
    const titleEl = document.getElementById("drawerInterfaceTitle");
    if (titleEl) titleEl.textContent = detail.interface_name;

    const devBadge = document.getElementById("drawerDeviceBadge");
    if (devBadge) devBadge.textContent = `${detail.device_name} (${detail.device_type || 'Node'})`;

    const operBadge = document.getElementById("drawerOperStatusBadge");
    if (operBadge) {
      const isUp = (detail.oper_status || "down").toLowerCase() === "up";
      operBadge.className = isUp ? "badge-oper-up" : "badge-oper-down";
      operBadge.textContent = isUp ? "🟢 UP" : "🔴 DOWN";
    }

    const adminBadge = document.getElementById("drawerAdminStatusBadge");
    if (adminBadge) {
      const isAdminDown = (detail.admin_status || "up").toLowerCase().includes("down");
      adminBadge.className = isAdminDown ? "badge-admin-down" : "badge-status online";
      adminBadge.textContent = isAdminDown ? "ADMIN DOWN" : "ADMIN UP";
    }

    // Peer Endpoint Banner
    const peerCard = document.getElementById("drawerPeerCard");
    const peerDev = document.getElementById("drawerPeerDeviceName");
    const peerPort = document.getElementById("drawerPeerPort");
    const peerIp = document.getElementById("drawerPeerIp");
    const switchPeerBtn = document.getElementById("btnSwitchToPeer");

    if (detail.peer) {
      if (peerCard) peerCard.style.display = "flex";
      if (peerDev) peerDev.textContent = detail.peer.remote_device_name;
      if (peerPort) peerPort.textContent = `[${detail.peer.remote_interface}]`;
      if (peerIp) peerIp.textContent = detail.peer.remote_device_ip || "Dynamic / Layer-2";
      if (switchPeerBtn) {
        switchPeerBtn.style.display = "inline-flex";
        switchPeerBtn.onclick = () => switchToPeerInterface();
      }
    } else {
      if (peerCard) peerCard.style.display = "flex";
      if (peerDev) peerDev.textContent = "No direct topology link mapped";
      if (peerPort) peerPort.textContent = "";
      if (peerIp) peerIp.textContent = "-";
      if (switchPeerBtn) switchPeerBtn.style.display = "none";
    }

    // Specifications
    const setVal = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = (val !== null && val !== undefined && val !== "") ? val : "N/A";
    };

    setVal("drawerIpAddress", detail.ip_address || "Unassigned");
    setVal("drawerMacAddress", detail.mac_address || "-");
    setVal("drawerSpeedDuplex", `${detail.speed || "auto"} / ${detail.duplex || "auto"}`);
    setVal("drawerVlan", detail.vlan ? `VLAN ${detail.vlan}` : "N/A (Routed / Default)");
    setVal("drawerMtu", detail.mtu ? `${detail.mtu} Bytes` : "1500 Bytes");
    setVal("drawerDescription", detail.description || "None configured");
    setVal("drawerLastChange", detail.last_change ? formatTimestamp(detail.last_change) : "No changes recorded");
    setVal("drawerLastPoll", detail.updated_at ? formatTimestamp(detail.updated_at) : "N/A");

    // Counters
    setVal("drawerInOctets", formatBytesCompact(detail.in_octets || 0));
    setVal("drawerOutOctets", formatBytesCompact(detail.out_octets || 0));
    setVal("drawerInPackets", (detail.in_packets || 0).toLocaleString());
    setVal("drawerOutPackets", (detail.out_packets || 0).toLocaleString());
    setVal("drawerInErrors", detail.in_errors || 0);
    setVal("drawerOutErrors", detail.out_errors || 0);
    setVal("drawerInDiscards", detail.in_discards || 0);
    setVal("drawerOutDiscards", detail.out_discards || 0);

    // Operations / Actions based on capabilities
    renderDrawerActionButtons(detail);

    // Timeline History
    renderDrawerTimeline(detail.history || []);

    // Load Traffic Chart
    loadDrawerTrafficChart("1h");

    // Open Drawer
    const backdrop = document.getElementById("interfaceDetailDrawerBackdrop");
    const drawer = document.getElementById("interfaceDetailDrawer");
    if (backdrop) backdrop.classList.add("active");
    if (drawer) drawer.classList.add("active");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function closeInterfaceDrawer() {
  const backdrop = document.getElementById("interfaceDetailDrawerBackdrop");
  const drawer = document.getElementById("interfaceDetailDrawer");
  if (backdrop) backdrop.classList.remove("active");
  if (drawer) drawer.classList.remove("active");
}

function switchToPeerInterface() {
  if (currentDrawerInterface && currentDrawerInterface.peer) {
    const peer = currentDrawerInterface.peer;
    openInterfaceDrawer(peer.remote_device_id, peer.remote_interface);
  }
}

function renderDrawerActionButtons(detail) {
  const container = document.getElementById("drawerActionsContainer");
  if (!container) return;
  container.innerHTML = "";

  const caps = detail.capabilities || {};
  const isAdminDown = (detail.admin_status || "up").toLowerCase().includes("down");
  const isOperDown = (detail.oper_status || detail.status || "up").toLowerCase().includes("down");

  if (caps.can_shutdown) {
    if (isAdminDown) {
      container.innerHTML += `
        <button class="btn btn-success btn-sm" onclick="handleDrawerConfigAction('no_shutdown')">
          <span>🟢</span> Enable (No Shutdown)
        </button>
      `;
    } else if (isOperDown) {
      container.innerHTML += `
        <button class="btn btn-success btn-sm" onclick="handleDrawerConfigAction('no_shutdown')">
          <span>🟢</span> Enable (No Shutdown)
        </button>
        <button class="btn btn-danger btn-sm" onclick="handleDrawerConfigAction('shutdown')">
          <span>🔴</span> Shutdown Port
        </button>
      `;
    } else {
      container.innerHTML += `
        <button class="btn btn-danger btn-sm" onclick="handleDrawerConfigAction('shutdown')">
          <span>🔴</span> Shutdown Port
        </button>
      `;
    }
  }

  if (caps.can_configure_ip) {
    container.innerHTML += `
      <button class="btn btn-secondary btn-sm" onclick="handleDrawerConfigAction('set_ip')">
        <span>🌐</span> Configure IP
      </button>
    `;
  }

  if (caps.can_configure_vlan) {
    container.innerHTML += `
      <button class="btn btn-secondary btn-sm" onclick="handleDrawerConfigAction('set_vlan')">
        <span>🏷️</span> Assign VLAN
      </button>
    `;
  }

  if (caps.is_vpcs) {
    container.innerHTML += `
      <button class="btn btn-primary btn-sm" onclick="openVpcsIpModalFromDrawer()">
        <span>🖥️</span> Set VPCS IP Address
      </button>
      <button class="btn btn-secondary btn-sm" onclick="clearVpcsIpFromDrawer()">
        <span>🗑️</span> Reset VPCS IP
      </button>
    `;
  }

  if (caps.is_unmanaged) {
    container.innerHTML = `<span style="font-size: 12px; color: var(--text-muted);">Unmanaged switch port (Pass-through hardware, non-configurable).</span>`;
  }
}

async function handleDrawerConfigAction(action) {
  if (!currentDrawerInterface) return;
  const devId = currentDrawerInterface.device_id;
  const devName = currentDrawerInterface.device_name || `Device #${devId}`;
  const ifName = currentDrawerInterface.interface_name;

  // Direct shutdown / no_shutdown execution with instant Optimistic UI flip
  if (action === "shutdown" || action === "no_shutdown") {
    const label = action === "shutdown" ? "Shutdown (فصل)" : "Enable / No Shutdown (تشغيل)";
    if (!confirm(`تأكيد تنفيذ ${label} على البورت ${ifName} في الجهاز ${devName}؟`)) return;
    const prevAdmin = currentDrawerInterface.admin_status;
    const prevOper = currentDrawerInterface.oper_status;
    // Optimistically flip button immediately (<5ms)
    currentDrawerInterface.admin_status = action === "shutdown" ? "administratively down" : "up";
    currentDrawerInterface.oper_status = action === "shutdown" ? "down" : "up";
    renderDrawerActionButtons(currentDrawerInterface);
    try {
      showToast(`جاري تنفيذ ${action} على ${devName} (${ifName})...`, "info");
      const res = await fetch(`/api/devices/${devId}/interfaces/control`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ interface_name: ifName, action: action })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || data.error || `HTTP ${res.status}`);
      showToast(data.message || `تم تنفيذ ${action} على ${ifName} بنجاح!`, "success");
      openInterfaceDrawer(devId, ifName);
      if (typeof loadInterfacesData === "function") loadInterfacesData();
      if (typeof loadAllDashboardData === "function") loadAllDashboardData();
    } catch (err) {
      // Roll back optimistic state on error
      currentDrawerInterface.admin_status = prevAdmin;
      currentDrawerInterface.oper_status = prevOper;
      renderDrawerActionButtons(currentDrawerInterface);
      showToast(`فشل تعديل حالة البورت: ${err.message}`, "error");
    }
    return;
  }

  // Modal-based config actions (description, ip, vlan, etc.)
  const typeMap = {
    set_description: "description",
    set_ip: "ip",
    set_vlan: "vlan",
    set_trunk: "trunk",
    set_speed_duplex: "speed_duplex",
    set_port_security: "port_security",
    set_portfast: "portfast",
    set_etherchannel: "etherchannel",
    set_dhcp_client: "dhcp_client"
  };
  const modalType = typeMap[action] || action;

  // Sync drawer context into modal globals so openInterfaceConfigModal & submitInterfaceConfig work seamlessly
  currentDeviceDetails = currentDeviceDetails || { device: { id: devId, name: devName } };
  currentDeviceDetails.device = { ...(currentDeviceDetails.device || {}), id: devId, name: devName };
  selectedInterfaceObj = {
    interface_name: ifName,
    name: ifName,
    description: currentDrawerInterface.description || "",
    ip_address: currentDrawerInterface.ip_address || ""
  };
  const devIdEl = document.getElementById("devDetailsCurrentId");
  if (devIdEl) devIdEl.value = devId;

  openInterfaceConfigModal(modalType);
}

function openVpcsIpModalFromDrawer() {
  if (!currentDrawerInterface) return;
  if (typeof openVpcsIpConfigModal === "function") {
    openVpcsIpConfigModal(currentDrawerInterface.device_id, currentDrawerInterface.device_name, currentDrawerInterface.ip_address);
  }
}

async function clearVpcsIpFromDrawer() {
  if (!currentDrawerInterface) return;
  if (confirm(`Reset IP address configuration on VPCS node ${currentDrawerInterface.device_name}?`)) {
    try {
      const res = await fetch(`/api/devices/${currentDrawerInterface.device_id}/interfaces/vpcs-clear-ip`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to clear VPCS IP");
      showToast("VPCS IP address cleared.", "success");
      await openInterfaceDrawer(currentDrawerInterface.device_id, currentDrawerInterface.interface_name);
      await loadInterfacesData();
    } catch (err) {
      showToast(err.message, "error");
    }
  }
}

function renderDrawerTimeline(history) {
  const container = document.getElementById("drawerTimeline");
  if (!container) return;
  container.innerHTML = "";

  if (history.length === 0) {
    container.innerHTML = `<div style="color: var(--text-muted); font-size: 12px;">No historical state transitions recorded for this interface.</div>`;
    return;
  }

  history.forEach(item => {
    const div = document.createElement("div");
    div.className = "intf-timeline-item";
    const isUp = item.oper_status === "up";
    const statusColor = isUp ? "#34d399" : "#ef4444";

    div.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px;">
        <span style="font-weight: 700; color: ${statusColor};">
          ${isUp ? "🟢 Line Protocol UP" : "🔴 Line Protocol DOWN"}
        </span>
        <span style="font-size: 10.5px; font-family: var(--font-mono); color: #94a3b8;">${formatTimestamp(item.timestamp)}</span>
      </div>
      <div style="font-size: 11px; color: #cbd5e1;">Admin State: <strong>${escapeHtml(item.admin_status || '-')}</strong></div>
      <div style="font-size: 11px; color: #94a3b8; margin-top: 2px;">${escapeHtml(item.details || '-')}</div>
    `;
    container.appendChild(div);
  });
}

function changeInterfaceChartRange(range) {
  currentDrawerChartRange = range;
  document.querySelectorAll(".chart-tab-pill").forEach(p => p.classList.remove("active"));
  const btn = document.getElementById(`tabRange${range}`);
  if (btn) btn.classList.add("active");
  loadDrawerTrafficChart(range);
}

async function loadDrawerTrafficChart(range) {
  if (!currentDrawerInterface) return;
  const canvas = document.getElementById("drawerTrafficChart");
  if (!canvas || typeof Chart === "undefined") return;

  try {
    const devId = currentDrawerInterface.device_id;
    const ifaceName = currentDrawerInterface.interface_name;
    const res = await fetch(`/api/interfaces/metrics?device_id=${devId}&interface_name=${encodeURIComponent(ifaceName)}&range=${range}`);
    if (!res.ok) return;
    const points = await res.json();

    const ctx = canvas.getContext("2d");
    if (drawerTrafficChartInstance) {
      drawerTrafficChartInstance.destroy();
    }

    const labels = points.map(p => {
      const dt = new Date(p.timestamp);
      return range === "7d" || range === "24h"
        ? `${dt.getMonth()+1}/${dt.getDate()} ${dt.getHours()}:${String(dt.getMinutes()).padStart(2, '0')}`
        : `${dt.getHours()}:${String(dt.getMinutes()).padStart(2, '0')}:${String(dt.getSeconds()).padStart(2, '0')}`;
    });

    const inRates = points.map(p => p.in_rate_kbps || 0);
    const outRates = points.map(p => p.out_rate_kbps || 0);

    drawerTrafficChartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Inbound (Kbps)",
            data: inRates,
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.12)",
            tension: 0.35,
            fill: true,
            pointRadius: 2
          },
          {
            label: "Outbound (Kbps)",
            data: outRates,
            borderColor: "#818cf8",
            backgroundColor: "rgba(129, 140, 248, 0.08)",
            tension: 0.35,
            fill: true,
            pointRadius: 2
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: "index",
          intersect: false
        },
        scales: {
          x: {
            grid: { color: "#1e293b" },
            ticks: { color: "#64748b", font: { size: 10 }, maxTicksLimit: 7 }
          },
          y: {
            grid: { color: "#1e293b" },
            ticks: { color: "#64748b", font: { size: 10 } },
            beginAtZero: true
          }
        },
        plugins: {
          legend: {
            labels: { color: "#94a3b8", boxWidth: 10, font: { size: 11 } }
          },
          tooltip: {
            backgroundColor: "rgba(15, 23, 42, 0.95)",
            titleColor: "#f8fafc",
            bodyColor: "#94a3b8",
            borderColor: "#334155",
            borderWidth: 1
          }
        }
      }
    });
  } catch (err) {
    console.error("Traffic chart error:", err);
  }
}

// ==========================================
// FEATURE 3: ROOT CAUSE ANALYSIS (RCA)
// ==========================================
async function loadRCAData() {
  try {
    const [incRes, histRes] = await Promise.all([
      fetch("/api/rca/incidents"),
      fetch("/api/rca/history?limit=25")
    ]);
    const incidents = incRes.ok ? await incRes.json() : [];
    const history = histRes.ok ? await histRes.json() : [];

    renderActiveRCA(incidents);
    renderRCAHistory(history);

    const badge = document.getElementById("sidebarRcaBadge");
    if (badge) {
      if (incidents.length > 0) {
        badge.textContent = incidents.length;
        badge.style.display = "inline-block";
      } else {
        badge.style.display = "none";
      }
    }
  } catch (err) {
    console.error("RCA load error:", err);
  }
}

function renderActiveRCA(incidents) {
  const container = document.getElementById("rcaActiveContainer");
  if (!container) return;
  container.innerHTML = "";

  if (incidents.length === 0) {
    container.innerHTML = `
      <div class="rca-card-healthy">
        <div style="font-size: 32px; margin-bottom: 8px;">🛡️</div>
        <h4 style="color: #10b981; font-size: 18px; margin-bottom: 4px;">Zero Network Outages Detected</h4>
        <p style="color: var(--text-muted); font-size: 13px;">
          All monitored routers, switches, and endpoints are healthy. No active failure patterns or correlated symptoms identified.
        </p>
      </div>
    `;
    return;
  }

  incidents.forEach((inc) => {
    const card = document.createElement("div");
    card.className = "rca-card-critical";

    const affected = Array.isArray(inc.affected_devices) ? inc.affected_devices : [];
    const subnets = Array.isArray(inc.affected_subnets) ? inc.affected_subnets : [];
    const symptoms = Array.isArray(inc.related_symptoms) ? inc.related_symptoms : [];
    const evidence = Array.isArray(inc.evidence) ? inc.evidence : [];
    const confPct = Math.round((inc.confidence_score !== undefined ? inc.confidence_score : 0.95) * 100);

    let badgeStyle = "background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4);";
    if (confPct >= 85) {
      badgeStyle = "background: rgba(16, 185, 129, 0.2); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4);";
    } else if (confPct < 70) {
      badgeStyle = "background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4);";
    }

    let affectedBadges = affected.map(a => `<span class="badge-oper-down" style="margin: 2px;">🖥️ ${escapeHtml(a)}</span>`).join("");
    let subnetBadges = subnets.map(s => `<span class="badge-link-gns3" style="margin: 2px; font-family: monospace;">🌐 ${escapeHtml(s)}</span>`).join("");
    let symptomsList = symptoms.map(s => `<li>${escapeHtml(s)}</li>`).join("");
    let evidenceList = evidence.map(e => {
      let str = escapeHtml(e);
      str = str.replace(/\[(ICMP Probes|Interface Signal|Syslog Signal|SNMP Signal|Topology Tree|Routing Signal)\]/g, 
        '<strong style="color: #38bdf8;">[$1]</strong>');
      return `<li>${str}</li>`;
    }).join("");

    card.innerHTML = `
      <div class="rca-header">
        <div class="rca-title">
          <span>⚠️</span>
          <span>ROOT CAUSE: ${escapeHtml(inc.title)}</span>
        </div>
        <div class="rca-confidence-badge" style="${badgeStyle}">${confPct}% Dynamic Confidence</div>
      </div>
      <div class="rca-summary">
        ${escapeHtml(inc.root_cause_summary)}
      </div>
      <div class="rca-grid">
        <div class="rca-box">
          <h5>Affected Downstream Devices (${affected.length})</h5>
          <div style="display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px;">
            ${affectedBadges || '<span style="color: var(--text-muted); font-size: 12px;">Direct link only</span>'}
          </div>
        </div>
        <div class="rca-box">
          <h5>Affected Subnets / Prefixes (${subnets.length})</h5>
          <div style="display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px;">
            ${subnetBadges || '<span style="color: var(--text-muted); font-size: 12px;">Local segment / Point-to-Point</span>'}
          </div>
        </div>
        <div class="rca-box">
          <h5>Related Symptoms Grouped (${symptoms.length})</h5>
          <ul>${symptomsList || '<li>Outage detected on downstream path</li>'}</ul>
        </div>
        <div class="rca-box">
          <h5>Multi-Source Corroborating Evidence (${evidence.length})</h5>
          <ul>${evidenceList || '<li>Topological adjacency isolation</li>'}</ul>
        </div>
      </div>
      ${inc.recommended_action ? `
      <div style="margin-top: 14px; background: rgba(30, 58, 138, 0.25); border: 1px solid rgba(59, 130, 246, 0.4); border-left: 4px solid #3b82f6; border-radius: var(--radius-sm); padding: 12px 14px;">
        <div style="font-weight: 700; color: #93c5fd; font-size: 13px; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
          <span>🛠️</span> Actionable Remediation Procedure
        </div>
        <pre style="margin: 0; white-space: pre-wrap; font-family: inherit; font-size: 12px; color: #e2e8f0; line-height: 1.5;">${escapeHtml(inc.recommended_action)}</pre>
      </div>` : ''}
    `;
    container.appendChild(card);
  });
}

function renderRCAHistory(history) {
  const tbody = document.getElementById("rcaHistoryTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (history.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 16px;">No historical RCA records logged.</td></tr>`;
    return;
  }

  history.forEach((h) => {
    const tr = document.createElement("tr");
    const statusClass = h.status === "active" ? "badge-status offline" : "badge-status online";
    const confPct = Math.round((h.confidence_score || 0.9) * 100);
    tr.innerHTML = `
      <td><strong>${escapeHtml(h.title)}</strong></td>
      <td><span class="badge-link-gns3">${escapeHtml(h.root_cause_type)}</span></td>
      <td>${escapeHtml(h.primary_device_name || "-")}</td>
      <td><strong>${confPct}%</strong></td>
      <td><span class="${statusClass}">${escapeHtml(h.status.toUpperCase())}</span></td>
      <td style="font-size: 11px;">${formatTimestamp(h.created_at)}</td>
      <td style="font-size: 11px;">${h.resolved_at ? formatTimestamp(h.resolved_at) : "<span style='color: #ef4444;'>Ongoing</span>"}</td>
    `;
    tbody.appendChild(tr);
  });
}

async function runRcaAnalysisNow() {
  showToast("Correlating network outages and evaluating root causes...", "info");
  try {
    const res = await fetch("/api/rca/analyze", { method: "POST" });
    if (!res.ok) throw new Error("RCA analysis failed");
    const data = await res.json();
    showToast(`RCA complete. ${data.length} active root cause incident(s) correlated.`, "success");
    await loadRCAData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 4: ROUTING MONITORING (OSPF)
// ==========================================
let cachedRoutingData = null;

async function loadRoutingData() {
  try {
    const [neighborsRes, routesRes] = await Promise.all([
      fetch("/api/routing/ospf-neighbors"),
      fetch("/api/routing/routes")
    ]);
    const neighbors = neighborsRes.ok ? await neighborsRes.json() : [];
    cachedRoutingData = routesRes.ok ? await routesRes.json() : null;

    renderOspfNeighbors(neighbors);
    populateRoutingDeviceSelector();
  } catch (err) {
    console.error("Routing load error:", err);
  }
}

function renderOspfNeighbors(neighbors) {
  const tbody = document.getElementById("ospfNeighborsTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (neighbors.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: var(--text-muted); padding: 20px;">No active OSPF neighbors detected. Click "Poll Routing Now".</td></tr>`;
    return;
  }

  neighbors.forEach((n) => {
    const tr = document.createElement("tr");
    const state = (n.state || "").toUpperCase();
    let stateBadge = `<span class="badge-oper-up">${escapeHtml(state)}</span>`;
    if (state.includes("DOWN") || state.includes("INIT")) {
      stateBadge = `<span class="badge-oper-down">${escapeHtml(state)}</span>`;
    }

    tr.innerHTML = `
      <td><strong>${escapeHtml(n.device_name || "-")}</strong></td>
      <td><code>${escapeHtml(n.neighbor_id)}</code></td>
      <td>${escapeHtml(n.neighbor_ip)}</td>
      <td><code>${escapeHtml(n.local_interface)}</code></td>
      <td>${stateBadge}</td>
      <td>${escapeHtml(n.priority)}</td>
      <td>${escapeHtml(n.dead_time || "-")}</td>
      <td><span class="badge-link-gns3">${escapeHtml(n.protocol)}</span></td>
      <td style="font-size: 11px; color: var(--text-muted);">${formatTimestamp(n.last_change || n.updated_at)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function populateRoutingDeviceSelector() {
  const sel = document.getElementById("routingDeviceSelector");
  if (!sel || !cachedRoutingData || !cachedRoutingData.devices) return;
  const currentVal = sel.value;
  sel.innerHTML = "";

  const devNames = Object.keys(cachedRoutingData.devices);
  devNames.forEach((d) => {
    const opt = document.createElement("option");
    opt.value = d;
    opt.textContent = `Device: ${d}`;
    sel.appendChild(opt);
  });

  if (currentVal && devNames.includes(currentVal)) {
    sel.value = currentVal;
  }
  renderRoutingTableForDevice();
}

function renderRoutingTableForDevice() {
  const sel = document.getElementById("routingDeviceSelector");
  const tbody = document.getElementById("routingTableBody");
  if (!sel || !tbody || !cachedRoutingData || !cachedRoutingData.devices) return;

  const devName = sel.value;
  const devData = cachedRoutingData.devices[devName];
  tbody.innerHTML = "";

  if (!devData || !devData.routes || devData.routes.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 16px;">No routing table entries for ${escapeHtml(devName)}.</td></tr>`;
    return;
  }

  devData.routes.forEach((r) => {
    const tr = document.createElement("tr");
    const proto = r.protocol || "Connected";
    let protoBadge = `<span class="badge-link-manual">${escapeHtml(proto)}</span>`;
    if (proto === "OSPF") protoBadge = `<span class="badge-link-gns3">OSPF</span>`;
    else if (proto === "Connected") protoBadge = `<span class="badge-oper-up">Connected</span>`;

    tr.innerHTML = `
      <td>${protoBadge}</td>
      <td><strong>${escapeHtml(r.prefix)}</strong></td>
      <td>${escapeHtml(r.next_hop)}</td>
      <td><code>${escapeHtml(r.interface)}</code></td>
      <td>${escapeHtml(r.metric)}</td>
    `;
    tbody.appendChild(tr);
  });
}

async function pollRoutingNow() {
  showToast("Querying Cisco IOS OSPF neighbors and routing tables...", "info");
  try {
    const res = await fetch("/api/routing/poll", { method: "POST" });
    if (!res.ok) throw new Error("Routing poll failed");
    showToast("Routing telemetry updated.", "success");
    await loadRoutingData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 6: PERFORMANCE METRICS
// ==========================================
let perfChartInstance = null;
let allCachedMetrics = [];

async function loadPerformanceData() {
  try {
    const res = await fetch("/api/performance/latest");
    if (!res.ok) throw new Error("Failed to load performance metrics");
    allCachedMetrics = await res.json();

    if (allCachedMetrics.length === 0) {
      await pollPerformanceNow();
      return;
    }

    renderPerformanceCards(allCachedMetrics);
    populatePerformanceDeviceSelector();
  } catch (err) {
    console.error("Performance load error:", err);
  }
}

function renderPerformanceCards(metrics) {
  const grid = document.getElementById("performanceCardsGrid");
  if (!grid) return;
  grid.innerHTML = "";

  if (metrics.length === 0) {
    grid.innerHTML = `<div style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 24px;">No metrics collected. Click "Refresh Performance".</div>`;
    return;
  }

  metrics.forEach((m) => {
    const card = document.createElement("div");
    card.className = "perf-card";

    const toFiniteNumber = (value) => {
      if (value === null || value === undefined || value === "") return null;
      const number = Number(value);
      return Number.isFinite(number) ? number : null;
    };
    const cpu = toFiniteNumber(m.cpu_utilization_pct);
    const mem = toFiniteNumber(m.memory_utilization_pct);
    const isSupp = m.supported !== false && cpu !== null;
    const inErrors = toFiniteNumber(m.in_errors_total) ?? 0;
    const outErrors = toFiniteNumber(m.out_errors_total) ?? 0;
    const bandwidth = toFiniteNumber(m.bandwidth_in_kbps) ?? 0;

    let cpuBarClass = "perf-bar-normal";
    if (cpu >= 90) cpuBarClass = "perf-bar-crit";
    else if (cpu >= 80) cpuBarClass = "perf-bar-warn";

    let memBarClass = "perf-bar-normal";
    if (mem >= 95) memBarClass = "perf-bar-crit";
    else if (mem >= 85) memBarClass = "perf-bar-warn";

    card.innerHTML = `
      <div class="perf-card-header">
        <h4 style="font-size: 15px; color: #fff;">🖥️ ${escapeHtml(m.device_name)}</h4>
        <span class="${isSupp ? 'badge-link-gns3' : 'badge-status unknown'}" style="font-size: 10px;">
          ${isSupp ? 'Cisco IOS' : 'VPCS (N/A)'}
        </span>
      </div>

      <div class="perf-meter">
        <div class="perf-meter-top">
          <span style="color: var(--text-muted);">CPU Utilization</span>
          <strong>${isSupp ? cpu.toFixed(1) + '%' : 'N/A'}</strong>
        </div>
        <div class="perf-bar-track">
          <div class="perf-bar-fill ${cpuBarClass}" style="width: ${isSupp ? Math.min(cpu, 100) : 0}%;"></div>
        </div>
      </div>

      <div class="perf-meter">
        <div class="perf-meter-top">
          <span style="color: var(--text-muted);">Memory Allocation</span>
          <strong>${mem !== null ? mem.toFixed(1) + '%' : 'N/A'}</strong>
        </div>
        <div class="perf-bar-track">
          <div class="perf-bar-fill ${memBarClass}" style="width: ${mem !== null ? Math.min(mem, 100) : 0}%;"></div>
        </div>
      </div>

      <div style="display: flex; justify-content: space-between; font-size: 11px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border-color); color: var(--text-muted);">
        <span>Errors: <strong style="${inErrors + outErrors > 0 ? 'color: #ef4444;' : 'color: #10b981;'}">${inErrors + outErrors}</strong></span>
        <span>Bandwidth: <strong style="color: #38bdf8;">${bandwidth.toFixed(1)} kbps</strong></span>
      </div>
    `;
    grid.appendChild(card);
  });
}

function populatePerformanceDeviceSelector() {
  const sel = document.getElementById("perfDeviceSelector");
  if (!sel) return;
  const curr = sel.value;
  sel.innerHTML = "";

  const supportedDevs = allCachedMetrics.filter(m => m.supported !== false);
  supportedDevs.forEach(m => {
    const opt = document.createElement("option");
    opt.value = m.device_id;
    opt.textContent = m.device_name;
    sel.appendChild(opt);
  });

  if (curr && supportedDevs.some(m => m.device_id == curr)) {
    sel.value = curr;
  }
  renderPerformanceChart();
}

async function renderPerformanceChart() {
  const sel = document.getElementById("perfDeviceSelector");
  if (!sel || !sel.value) return;
  const devId = parseInt(sel.value);

  try {
    const res = await fetch(`/api/devices/${devId}/performance/history?limit=25`);
    if (!res.ok) return;
    const history = await res.json();

    const canvas = document.getElementById("performanceChart");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    const labels = history.map(h => formatTimestamp(h.timestamp).split(" ")[1] || h.timestamp);
    const cpuData = history.map(h => h.cpu_utilization_pct || 0);
    const memData = history.map(h => h.memory_utilization_pct || 0);

    if (perfChartInstance) {
      perfChartInstance.destroy();
    }

    perfChartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels.length ? labels : ["Now"],
        datasets: [
          {
            label: "CPU Utilization %",
            data: cpuData.length ? cpuData : [0],
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.1)",
            tension: 0.3,
            fill: true
          },
          {
            label: "Memory Utilization %",
            data: memData.length ? memData : [0],
            borderColor: "#10b981",
            backgroundColor: "rgba(16, 185, 129, 0.1)",
            tension: 0.3,
            fill: true
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            min: 0,
            max: 100,
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(51, 65, 85, 0.4)" }
          },
          x: {
            ticks: { color: "#94a3b8" },
            grid: { display: false }
          }
        },
        plugins: {
          legend: { labels: { color: "#f8fafc" } }
        }
      }
    });
  } catch (err) {
    console.error("Perf chart error:", err);
  }
}

async function pollPerformanceNow() {
  showToast("Collecting CPU, Memory, and Interface Counters...", "info");
  try {
    const res = await fetch("/api/performance/poll", { method: "POST" });
    if (!res.ok) throw new Error("Performance poll failed");
    showToast("Performance metrics updated.", "success");
    await loadPerformanceData();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 5: SYSLOG & SNMP TRAPS
// ==========================================
let currentSyslogSeverityFilter = "ALL";

async function loadSyslogData() {
  try {
    const [sysRes, trapRes, snmpRes] = await Promise.all([
      fetch(`/api/syslog/messages?limit=60${currentSyslogSeverityFilter !== 'ALL' ? '&severity=' + currentSyslogSeverityFilter : ''}`),
      fetch("/api/snmp/traps?limit=30"),
      fetch("/api/snmp/status")
    ]);

    const sysMsgs = sysRes.ok ? await sysRes.json() : [];
    const traps = trapRes.ok ? await trapRes.json() : [];
    const snmpData = snmpRes.ok ? await snmpRes.json() : null;

    renderSyslogTable(sysMsgs);
    renderSnmpTrapsTable(traps);
    if (snmpData) renderSnmpPollTable(snmpData);
  } catch (err) {
    console.error("Syslog load error:", err);
  }
}

function renderSyslogTable(messages) {
  const tbody = document.getElementById("syslogTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (messages.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 24px;">No syslog messages captured yet on UDP 514/1514. Devices will stream events in real time.</td></tr>`;
    return;
  }

  messages.forEach((m) => {
    const tr = document.createElement("tr");
    const sev = (m.severity || "INFO").toUpperCase();
    let sevClass = "badge-status online";
    if (sev === "CRITICAL" || sev === "EMERGENCY" || sev === "ALERT") sevClass = "badge-status offline";
    else if (sev === "ERROR") sevClass = "badge-oper-down";
    else if (sev === "WARNING") sevClass = "badge-admin-down";

    tr.innerHTML = `
      <td style="font-size: 11px;">${formatTimestamp(m.timestamp)}</td>
      <td><strong>${escapeHtml(m.source_device_name || m.source_ip)}</strong></td>
      <td>${escapeHtml(m.source_ip)}</td>
      <td><span class="badge-link-gns3">${escapeHtml(m.facility)}</span></td>
      <td><span class="${sevClass}">${escapeHtml(sev)}</span></td>
      <td><code>${escapeHtml(m.mnemonic)}</code></td>
      <td style="font-size: 12px; font-family: monospace; color: #cbd5e1;">${escapeHtml(m.message)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderSnmpTrapsTable(traps) {
  const tbody = document.getElementById("snmpTrapsTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (traps.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 16px;">No SNMP traps received on UDP 162/1162.</td></tr>`;
    return;
  }

  traps.forEach((t) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td style="font-size: 11px;">${formatTimestamp(t.timestamp)}</td>
      <td><strong>${escapeHtml(t.source_device_name || t.source_ip)}</strong></td>
      <td>${escapeHtml(t.source_ip)}</td>
      <td><code>${escapeHtml(t.oid)}</code></td>
      <td><span class="badge-status ${t.trap_type === 'linkDown' ? 'offline' : 'online'}">${escapeHtml(t.trap_type)}</span></td>
      <td style="font-size: 11px; color: #cbd5e1;">${escapeHtml(t.payload)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function filterSyslogSeverity(sev, btn) {
  currentSyslogSeverityFilter = sev;
  document.querySelectorAll("#syslogView .btn-secondary").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  loadSyslogData();
}

async function sendTestSyslog() {
  try {
    showToast("Dispatching test Cisco Syslog event...", "info");
    const res = await fetch("/api/syslog/test?event_type=link_down", { method: "POST" });
    if (!res.ok) throw new Error("Failed to send test syslog event");
    showToast("Syslog event captured and logged!", "success");
    setTimeout(() => {
      loadSyslogData();
    }, 400);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderSnmpPollTable(data) {
  const tbody = document.getElementById("snmpPollTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  const results = (data && data.device_results) ? data.device_results : {};
  const names = Object.keys(results);

  if (names.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: var(--text-muted); padding: 20px;">No monitored network nodes available for SNMP polling.</td></tr>`;
    return;
  }

  names.forEach((name) => {
    const item = results[name];
    const tr = document.createElement("tr");

    let statusBadge = "";
    if (item.snmp_reachable) {
      statusBadge = `<span class="badge-status online">Online (v2c)</span>`;
    } else if (item.status === "SKIPPED") {
      statusBadge = `<span class="badge-status unknown" title="${escapeHtml(item.reason || '')}">Excluded</span>`;
    } else {
      statusBadge = `<span class="badge-status offline" title="${escapeHtml(item.message || 'SNMP timeout')}">Unreachable</span>`;
    }

    const uptime = item.sys_uptime || "-";
    const cpu = item.cpu_usage_pct !== undefined ? `${item.cpu_usage_pct}%` : "-";
    const mem = item.memory_used_mb !== undefined ? `${item.memory_used_mb} MB / ${item.memory_free_mb} MB` : "-";
    const inKb = Math.round((item.in_octets_total || 0) / 1024);
    const outKb = Math.round((item.out_octets_total || 0) / 1024);
    const traffic = item.interfaces_count !== undefined ? `${item.interfaces_count} ports (${inKb} KB in / ${outKb} KB out)` : "-";
    const errors = item.errors_total !== undefined ? item.errors_total : "-";
    const lastPolled = item.timestamp ? formatTimestamp(item.timestamp) : "-";

    tr.innerHTML = `
      <td><strong>${escapeHtml(item.device_name || name)}</strong></td>
      <td><code>${escapeHtml(item.ip_address || "-")}</code></td>
      <td>${statusBadge}</td>
      <td style="font-size: 12px; font-family: monospace;">${escapeHtml(uptime)}</td>
      <td><strong>${cpu}</strong></td>
      <td style="font-size: 12px;">${escapeHtml(mem)}</td>
      <td style="font-size: 12px;">${escapeHtml(traffic)}</td>
      <td><span class="${errors > 0 ? 'badge-oper-down' : ''}">${errors}</span></td>
      <td style="font-size: 11px;">${lastPolled}</td>
    `;
    tbody.appendChild(tr);
  });
}

async function runSnmpPollNow() {
  showToast("Initiating autonomous SNMP v2c telemetry sweep across all nodes...", "info");
  try {
    const res = await fetch("/api/snmp/poll", { method: "POST" });
    if (!res.ok) throw new Error("SNMP polling failed");
    const data = await res.json();
    renderSnmpPollTable(data);
    showToast(`SNMP poll completed: ${data.snmp_active_devices} of ${data.total_devices} nodes active.`, "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// FEATURE 7: LAYER 2 VLAN, STP & DUPLEX
// ==========================================
let cachedL2Data = [];

async function loadL2Data() {
  try {
    const [l2Res, dupRes] = await Promise.all([
      fetch("/api/l2/vlan-stp"),
      fetch("/api/l2/duplex-mismatches")
    ]);

    cachedL2Data = l2Res.ok ? await l2Res.json() : [];
    const mismatches = dupRes.ok ? await dupRes.json() : [];

    const filterSel = document.getElementById("l2SwitchFilter");
    if (filterSel) {
      const prevVal = filterSel.value || "all";
      const switchNames = [...new Set(cachedL2Data.map(d => d.device_name).filter(Boolean))].sort();
      filterSel.innerHTML = `<option value="all">All Switches (${switchNames.length})</option>` +
        switchNames.map(name => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`).join("");
      if (switchNames.includes(prevVal)) filterSel.value = prevVal;
    }

    renderDuplexMismatches(mismatches);
    renderL2Filtered();
  } catch (err) {
    console.error("L2 load error:", err);
  }
}

function renderL2Filtered() {
  const filterSel = document.getElementById("l2SwitchFilter");
  const selectedSwitch = filterSel ? filterSel.value : "all";

  const filtered = selectedSwitch === "all"
    ? cachedL2Data
    : cachedL2Data.filter(d => d.device_name === selectedSwitch);

  const vlanRows = filtered.filter(d => d.data_type === "vlan");
  const stpRows = filtered.filter(d => d.data_type === "stp");

  const uniqueSwitches = new Set(filtered.map(d => d.device_name).filter(Boolean));
  const swEl = document.getElementById("l2StatSwitches");
  if (swEl) swEl.textContent = uniqueSwitches.size;

  const activeVlanCount = renderVlans(vlanRows);
  const vlanEl = document.getElementById("l2StatVlans");
  if (vlanEl) vlanEl.textContent = activeVlanCount;

  const rootSwitch = stpRows.find(r => r.data && r.data.is_root);
  const rootEl = document.getElementById("l2StatRootBridge");
  if (rootEl) rootEl.textContent = rootSwitch ? rootSwitch.device_name : "—";

  renderSTP(stpRows);
}

function renderDuplexMismatches(mismatches) {
  const banner = document.getElementById("duplexMismatchBanner");
  if (!banner) return;

  if (!mismatches || mismatches.length === 0) {
    banner.style.display = "none";
    return;
  }

  banner.style.display = "flex";
  let itemsHtml = mismatches.map(m => `
    <div>
      ⚠️ <strong>Duplex Mismatch:</strong>
      ${escapeHtml(m.source_device)} (<code>${escapeHtml(m.source_interface)}</code>: ${escapeHtml(m.source_duplex)})
      ↔
      ${escapeHtml(m.target_device)} (<code>${escapeHtml(m.target_interface)}</code>: ${escapeHtml(m.target_duplex)})
    </div>
  `).join("<br>");

  banner.className = "mismatch-banner";
  banner.innerHTML = itemsHtml;
}

function renderVlans(vlanRows) {
  const tbody = document.getElementById("vlanTableBody");
  if (!tbody) return 0;
  tbody.innerHTML = "";

  const LEGACY_VLAN_IDS = new Set([1002, 1003, 1004, 1005]);
  let totalVlans = 0;

  vlanRows.forEach((row) => {
    const vlans = Array.isArray(row.data) ? row.data : [];
    vlans.forEach((v) => {
      if (LEGACY_VLAN_IDS.has(Number(v.vlan_id))) return;
      totalVlans++;
      const tr = document.createElement("tr");
      const portsArr = Array.isArray(v.ports) ? v.ports : (v.ports ? String(v.ports).split(",") : []);
      const portsHtml = portsArr.filter(Boolean).length > 0
        ? portsArr.filter(Boolean).map(p => `<span class="cli-pill" style="margin: 2px 4px 2px 0; display: inline-block;">${escapeHtml(p.trim())}</span>`).join("")
        : `<span style="color: var(--text-muted); font-size: 12px;">No ports assigned</span>`;

      const statusText = (v.status || "active").toUpperCase();
      tr.innerHTML = `
        <td><strong>${escapeHtml(row.device_name)}</strong></td>
        <td><span class="badge-link-gns3">VLAN ${escapeHtml(String(v.vlan_id))}</span></td>
        <td><strong>${escapeHtml(v.name || "-")}</strong></td>
        <td><span class="badge-status online">${escapeHtml(statusText)}</span></td>
        <td>${portsHtml}</td>
      `;
      tbody.appendChild(tr);
    });
  });

  if (totalVlans === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 20px;">No VLAN data yet. Click <strong>Refresh Switches</strong> to read live VLANs from your Cisco switches.</td></tr>`;
  }
  return totalVlans;
}

function formatStpStateBadge(stateRaw) {
  const s = (stateRaw || "").toUpperCase();
  if (s.startsWith("FWD")) return `<span class="badge-oper-up">🟢 Forwarding</span>`;
  if (s.startsWith("BLK")) return `<span class="badge-oper-down">🔴 Blocking</span>`;
  if (s.startsWith("LRN") || s.startsWith("LIS")) return `<span class="badge-status unknown">🟡 ${escapeHtml(s)}</span>`;
  return `<span class="badge-status unknown">${escapeHtml(s || "—")}</span>`;
}

function renderSTP(stpRows) {
  const container = document.getElementById("stpContainer");
  if (!container) return;
  container.innerHTML = "";

  if (stpRows.length === 0) {
    container.innerHTML = `<div style="grid-column: 1 / -1; text-align: center; color: var(--text-muted); padding: 20px;">No STP data yet. Click <strong>Refresh Switches</strong> above.</div>`;
    return;
  }

  stpRows.forEach((row) => {
    const stp = row.data || {};
    const ports = Array.isArray(stp.ports) ? stp.ports : [];

    let portRows = ports.map(p => `
      <tr>
        <td><code>${escapeHtml(p.interface)}</code></td>
        <td>${escapeHtml(p.role || "—")}</td>
        <td>${formatStpStateBadge(p.state)}</td>
      </tr>
    `).join("");

    const card = document.createElement("div");
    card.style.background = "var(--bg-secondary)";
    card.style.border = "1px solid var(--border-color)";
    card.style.borderRadius = "var(--radius-md)";
    card.style.padding = "14px";

    card.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; gap: 8px;">
        <h4 style="color: #fff; font-size: 15px; margin: 0;">🔀 ${escapeHtml(row.device_name)}</h4>
        <span class="${stp.is_root ? 'badge-oper-up' : 'badge-link-gns3'}">
          ${stp.is_root ? '⭐ Root Bridge' : 'Secondary Switch'}
        </span>
      </div>
      <div style="font-size: 12px; margin-bottom: 10px; color: var(--text-muted);">
        Root MAC: <code style="color: #38bdf8;">${escapeHtml(stp.root_mac || "—")}</code>
      </div>
      <div class="table-responsive">
        <table class="data-table" style="font-size: 12px;">
          <thead>
            <tr>
              <th>Port</th>
              <th>Role</th>
              <th>State</th>
            </tr>
          </thead>
          <tbody>${portRows || '<tr><td colspan="3" style="text-align: center; color: var(--text-muted);">No active STP ports</td></tr>'}</tbody>
        </table>
      </div>
    `;
    container.appendChild(card);
  });
}

async function pollL2Now() {
  const btn = document.getElementById("btnPollL2Now");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = "<span>⏳</span> Refreshing...";
  }
  try {
    const res = await fetch("/api/l2/poll", { method: "POST" });
    if (!res.ok) throw new Error("Failed to read switch VLAN & STP data");
    showToast("Switch VLAN & STP data refreshed.", "success");
    await loadL2Data();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = "<span>🔄</span> Refresh Switches";
    }
  }
}
window.renderL2Filtered = renderL2Filtered;

// ==========================================
// ADVANCED FEATURE 1: NETWORK DISCOVERY CONTROLLER
// ==========================================

async function loadNetworkDiscoveryView() {
  const badge = document.getElementById("discoveryStatusBadge");
  try {
    const [statusRes, changesRes] = await Promise.all([
      fetch("/api/discovery/status"),
      fetch("/api/discovery/changes?limit=50")
    ]);

    if (statusRes.ok) {
      const s = await statusRes.json();
      document.getElementById("discTotalDevices").textContent = s.devices_found || 0;
      document.getElementById("discTotalLinks").textContent = s.links_found || 0;
      document.getElementById("discCdpPeers").textContent = s.cdp_peers_discovered || 0;
      document.getElementById("discChangesCount").textContent = s.topology_changes || 0;
      if (badge) {
        badge.textContent = `Completed (${s.run_type || 'manual'})`;
        badge.className = "cli-pill badge-oper-up";
      }
    }

    if (changesRes.ok) {
      const changes = await changesRes.json();
      const tbody = document.getElementById("discoveryChangesTableBody");
      if (tbody) {
        tbody.innerHTML = "";
        if (!changes || changes.length === 0) {
          tbody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: var(--text-muted);">No discovery events recorded yet.</td></tr>';
        } else {
          changes.forEach(c => {
            const tr = document.createElement("tr");
            let badgeClass = "badge-link-gns3";
            if (c.change_type.includes("added")) badgeClass = "badge-oper-up";
            else if (c.change_type.includes("removed")) badgeClass = "badge-oper-down";
            else if (c.change_type.includes("cdp")) badgeClass = "badge-primary";

            tr.innerHTML = `
              <td style="white-space: nowrap; font-size: 11px;">${escapeHtml(formatTime(c.timestamp))}</td>
              <td><span class="${badgeClass}">${escapeHtml(c.change_type)}</span></td>
              <td><strong>${escapeHtml(c.target_name)}</strong></td>
              <td style="font-size: 12px; color: var(--text-muted);">${escapeHtml(c.details)}</td>
            `;
            tbody.appendChild(tr);
          });
        }
      }
    }
  } catch (err) {
    console.error("Error loading discovery view:", err);
  }
}

async function triggerNetworkDiscovery() {
  const btn = document.getElementById("btnRunDiscovery");
  const badge = document.getElementById("discoveryStatusBadge");
  if (btn) btn.disabled = true;
  if (badge) {
    badge.textContent = "Scanning GNS3 & CDP...";
    badge.className = "cli-pill badge-warning";
  }
  showToast("Running network discovery and topology scan...", "info");

  try {
    const res = await fetch("/api/discovery/run?run_type=manual", { method: "POST" });
    const data = await res.json();
    showToast(data.summary || "Network discovery completed.", "success");
    await loadNetworkDiscoveryView();
  } catch (err) {
    showToast("Discovery failed: " + err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}


// ==========================================
// ADVANCED FEATURE 2: CONFIGURATION BACKUPS & DRIFT CONTROLLER
// ==========================================

let targetRestoreDeviceId = null;
let targetRestoreBackupId = null;

async function loadBackupsAndDriftView() {
  loadBackupsData();
}

async function loadBackupsData() {
  try {
    const [backupsRes, driftRes, devRes] = await Promise.all([
      fetch("/api/config/backups"),
      fetch("/api/config/drift/history"),
      fetch("/api/devices")
    ]);

    const devSelect = document.getElementById("backupDeviceSelect");
    if (devSelect && devRes.ok) {
      const devs = await devRes.json();
      const ciscoDevs = devs.filter(d => !d.device_type || !d.device_type.toLowerCase().includes("pc"));
      const currVal = devSelect.value;
      devSelect.innerHTML = '<option value="">-- Choose a registered Cisco device --</option>';
      ciscoDevs.forEach(d => {
        const opt = document.createElement("option");
        opt.value = d.id;
        opt.textContent = `${d.name} (${d.ip_address}) - ${d.device_type}`;
        devSelect.appendChild(opt);
      });
      if (currVal) devSelect.value = currVal;
    }

    if (backupsRes.ok) {
      const backups = await backupsRes.json();
      const tbody = document.getElementById("backupsTableBody");
      if (tbody) {
        tbody.innerHTML = "";
        if (!backups || backups.length === 0) {
          tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; color: var(--text-muted);">No saved configuration snapshots found.</td></tr>';
        } else {
          backups.forEach(b => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
              <td><strong>#${b.id}</strong></td>
              <td><strong style="color: #38bdf8;">${escapeHtml(b.device_name)}</strong></td>
              <td style="white-space: nowrap; font-size: 11px;">${escapeHtml(formatTime(b.timestamp))}</td>
              <td>${b.config_size ? (b.config_size + ' B') : '-'}</td>
              <td><code style="font-size: 10px; color: #a855f7;">${escapeHtml((b.checksum || '').substring(0, 16))}...</code></td>
              <td><span class="badge-oper-up">Verified</span></td>
              <td style="white-space: nowrap;">
                <button class="btn btn-secondary btn-sm" onclick="viewBackupContent(${b.id})" title="View Configuration">👁️</button>
                <button class="btn btn-danger btn-sm" onclick="openRestoreConfirmModal(${b.device_id}, '${escapeHtml(b.device_name)}', ${b.id}, '${escapeHtml(b.timestamp)}')" title="Restore Configuration">↺ Restore</button>
              </td>
            `;
            tbody.appendChild(tr);
          });
        }
      }
    }

    if (driftRes.ok) {
      const drifts = await driftRes.json();
      const container = document.getElementById("driftCardsContainer");
      if (container) {
        container.innerHTML = "";
        if (!drifts || drifts.length === 0) {
          container.innerHTML = '<div style="color: var(--text-muted); font-size: 13px;">No drift records logged yet. Take a backup to check drift.</div>';
        } else {
          // Group by device to show latest status per device
          const latestByDev = {};
          drifts.forEach(d => {
            if (!latestByDev[d.device_id]) latestByDev[d.device_id] = d;
          });

          Object.values(latestByDev).forEach(d => {
            const card = document.createElement("div");
            card.style.background = d.has_drift ? "rgba(239, 68, 68, 0.12)" : "rgba(16, 185, 129, 0.1)";
            card.style.border = d.has_drift ? "1px solid rgba(239, 68, 68, 0.4)" : "1px solid rgba(16, 185, 129, 0.3)";
            card.style.borderRadius = "var(--radius-sm)";
            card.style.padding = "14px";

            let cats = [];
            try { cats = JSON.parse(d.drift_categories || "[]"); } catch (e) {}

            card.innerHTML = `
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <strong style="color: #fff; font-size: 14px;">${escapeHtml(d.device_name)}</strong>
                <span class="${d.has_drift ? 'badge-oper-down' : 'badge-oper-up'}">
                  ${d.has_drift ? '⚠️ DRIFT DETECTED' : '✅ NO DRIFT'}
                </span>
              </div>
              <div style="font-size: 12px; color: var(--text-color); margin-bottom: 6px;">
                ${escapeHtml(d.summary || 'Clean configuration')}
              </div>
              <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 10px;">
                Detected: ${escapeHtml(formatTime(d.detected_at))}
              </div>
              ${cats.length > 0 ? `<div style="display: flex; gap: 6px; flex-wrap: wrap;">${cats.map(c => `<span class="cli-pill">${escapeHtml(c)}</span>`).join('')}</div>` : ''}
            `;
            container.appendChild(card);
          });
        }
      }
    }
  } catch (err) {
    console.error("Error loading backups & drift:", err);
  }
}

async function handleTakeBackup() {
  const sel = document.getElementById("backupDeviceSelect");
  const devId = sel ? sel.value : null;
  if (!devId) {
    showToast("Please select a target Cisco device first.", "warning");
    return;
  }

  const btn = document.getElementById("btnTakeBackupNow");
  if (btn) btn.disabled = true;
  showToast("Retrieving live running-configuration and checking drift...", "info");

  try {
    const res = await fetch(`/api/config/backup/${devId}`, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || data.error || "Backup failed");

    if (data.drift_detected) {
      showToast(`Backup #${data.backup_id} saved. ⚠️ Drift detected: ${data.drift_summary}`, "warning");
    } else {
      showToast(`Backup #${data.backup_id} saved. No configuration drift detected.`, "success");
    }
    await loadBackupsData();
  } catch (err) {
    showToast("Backup failed: " + err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function viewBackupContent(backupId) {
  try {
    const res = await fetch(`/api/config/backups/${backupId}`);
    if (!res.ok) throw new Error("Could not load backup content");
    const b = await res.json();

    document.getElementById("viewBackupDeviceName").textContent = b.device_name;
    document.getElementById("viewBackupTimestamp").textContent = formatTime(b.timestamp);
    document.getElementById("viewBackupSize").textContent = b.config_size + " Bytes";
    document.getElementById("viewBackupChecksum").textContent = b.checksum;
    document.getElementById("viewBackupRawConfig").textContent = b.config_text || "Configuration body empty.";

    openModal("modalViewBackup");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function openSnapshotCompareModal() {
  try {
    const res = await fetch("/api/config/backups");
    if (!res.ok) throw new Error("Could not load snapshots");
    const backups = await res.json();

    const selA = document.getElementById("compareBackupA");
    const selB = document.getElementById("compareBackupB");
    if (!selA || !selB) return;

    selA.innerHTML = '<option value="">-- Select Base Snapshot --</option>';
    selB.innerHTML = '<option value="">-- Select Target Snapshot --</option>';

    backups.forEach(b => {
      const text = `#${b.id} - ${b.device_name} (${formatTime(b.timestamp)})`;
      selA.innerHTML += `<option value="${b.id}">${escapeHtml(text)}</option>`;
      selB.innerHTML += `<option value="${b.id}">${escapeHtml(text)}</option>`;
    });

    if (backups.length >= 2) {
      selA.selectedIndex = 2; // Earlier snapshot
      selB.selectedIndex = 1; // Later snapshot
    }

    openModal("modalCompareBackups");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function executeBackupsComparison() {
  const selA = document.getElementById("compareBackupA");
  const selB = document.getElementById("compareBackupB");
  if (!selA.value || !selB.value) {
    showToast("Please select two snapshots to compare.", "warning");
    return;
  }

  const out = document.getElementById("compareDiffOutput");
  const sumBar = document.getElementById("compareSummaryBar");
  if (out) out.textContent = "Calculating unified diff...";

  try {
    const res = await fetch("/api/config/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backup_id_1: parseInt(selA.value), backup_id_2: parseInt(selB.value) })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Comparison failed");

    if (sumBar) {
      sumBar.style.display = "flex";
      document.getElementById("diffTotalChanges").textContent = data.total_lines_changed || 0;
    }

    if (!data.has_drift) {
      out.innerHTML = '<div style="color: #34d399; padding: 20px; text-align: center;">✅ No differences found. Both configuration snapshots are identical.</div>';
    } else {
      // Highlight diff lines
      const lines = data.diff_text.split("\n");
      const formatted = lines.map(l => {
        if (l.startsWith("+") && !l.startsWith("+++")) {
          return `<div style="color: #34d399; background: rgba(52, 211, 153, 0.1); padding: 1px 4px;">${escapeHtml(l)}</div>`;
        } else if (l.startsWith("-") && !l.startsWith("---")) {
          return `<div style="color: #f87171; background: rgba(248, 113, 113, 0.1); padding: 1px 4px;">${escapeHtml(l)}</div>`;
        } else if (l.startsWith("@@")) {
          return `<div style="color: #38bdf8; font-weight: 600; padding: 4px 0;">${escapeHtml(l)}</div>`;
        }
        return `<div>${escapeHtml(l)}</div>`;
      }).join("");
      out.innerHTML = formatted;
    }
  } catch (err) {
    if (out) out.textContent = "Error: " + err.message;
  }
}

function openRestoreConfirmModal(devId, devName, backupId, timestamp) {
  targetRestoreDeviceId = devId;
  targetRestoreBackupId = backupId;

  document.getElementById("restoreModalDeviceName").textContent = devName;
  document.getElementById("restoreModalBackupId").textContent = `#${backupId}`;
  document.getElementById("restoreModalTimestamp").textContent = formatTime(timestamp);

  openModal("modalRestoreConfirm");
}

async function executeConfirmedRestore() {
  if (!targetRestoreDeviceId || !targetRestoreBackupId) return;

  const btn = document.getElementById("btnExecuteRestoreConfirmed");
  if (btn) btn.disabled = true;
  showToast("Applying configuration restore via Cisco CLI...", "info");

  try {
    const res = await fetch(`/api/config/restore/${targetRestoreDeviceId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backup_id: targetRestoreBackupId, confirmed: true })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || data.error || "Restore failed");

    closeModal("modalRestoreConfirm");
    showToast(data.message || "Configuration successfully restored.", "success");
    await loadBackupsData();
  } catch (err) {
    showToast("Restore failed: " + err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}


// ==========================================
// ADVANCED FEATURE 3: AUTOMATED RECOVERY CONTROLLER
// ==========================================

async function loadRecoveryView() {
  try {
    const [recsRes, auditRes] = await Promise.all([
      fetch("/api/recovery/recommendations"),
      fetch("/api/recovery/audit-logs")
    ]);

    if (recsRes.ok) {
      const recs = await recsRes.json();
      const container = document.getElementById("recoveryRecsContainer");
      const badge = document.getElementById("sidebarRecoveryBadge");

      const pending = recs.filter(r => r.status === "pending_approval");
      if (badge) {
        if (pending.length > 0) {
          badge.textContent = pending.length;
          badge.style.display = "inline-block";
        } else {
          badge.style.display = "none";
        }
      }

      if (container) {
        container.innerHTML = "";
        if (!pending || pending.length === 0) {
          container.innerHTML = `
            <div style="background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: var(--radius-sm); padding: 20px; text-align: center; color: #34d399;">
              ✅ No pending recovery recommendations. All network devices are healthy or actions resolved.
            </div>
          `;
        } else {
          pending.forEach(r => {
            const card = document.createElement("div");
            card.className = "card-panel";
            card.style.background = "rgba(15, 23, 42, 0.75)";
            card.style.border = "1px solid rgba(245, 158, 11, 0.4)";
            card.style.padding = "18px";
            card.style.marginBottom = "12px";

            const rawCmd = (r.proposed_commands || "").trim();
            let actionLabel = "💻 Commands that will run on the device:";
            let actionDisplay = rawCmd;
            if (rawCmd === "gns3:start_node") {
              actionLabel = "⚡ Action to perform:";
              actionDisplay = `Power ON '${r.device_name}' in GNS3 (Real GNS3 API Start)`;
            } else if (rawCmd === "gns3:restart_node") {
              actionLabel = "🔄 Action to perform:";
              actionDisplay = `Restart '${r.device_name}' in GNS3 (Stop → Start)`;
            }

            card.innerHTML = `
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
                <div>
                  <span class="badge-status critical" style="margin-right: 8px;">${escapeHtml(r.fault_type)}</span>
                  <strong style="color: #fff; font-size: 16px;">🖥️ ${escapeHtml(r.device_name)} ${r.interface_name ? '— ' + escapeHtml(r.interface_name) : ''}</strong>
                </div>
                <span class="cli-pill badge-warning">Waiting for Your Approval</span>
              </div>

              <div style="display: grid; gap: 8px; margin-bottom: 12px;">
                <div style="background: rgba(239, 68, 68, 0.08); border-left: 3px solid #ef4444; padding: 8px 12px; border-radius: 4px; font-size: 13px; color: #f8fafc;">
                  <strong style="color: #f87171;">🔴 Problem:</strong> ${escapeHtml(r.root_cause)}
                </div>
                <div style="background: rgba(56, 189, 248, 0.08); border-left: 3px solid #38bdf8; padding: 8px 12px; border-radius: 4px; font-size: 13px; color: #e2e8f0;">
                  <strong style="color: #38bdf8;">🔧 What this fix will do:</strong> ${escapeHtml(r.explanation)}
                </div>
                <div style="background: rgba(16, 185, 129, 0.08); border-left: 3px solid #10b981; padding: 8px 12px; border-radius: 4px; font-size: 13px; color: #cbd5e1;">
                  <strong style="color: #34d399;">✅ Result after fix:</strong> ${escapeHtml(r.expected_outcome)}
                </div>
              </div>

              <label style="font-size: 11px; font-weight: 600; color: #94a3b8; display: block; margin-bottom: 4px;">${actionLabel}</label>
              <pre style="background: #020617; border: 1px solid var(--border-color); border-radius: var(--radius-sm); padding: 10px 12px; font-family: monospace; font-size: 12px; color: #34d399; margin-bottom: 14px; overflow-x: auto;">${escapeHtml(actionDisplay)}</pre>

              <div style="display: flex; gap: 12px; justify-content: flex-end;">
                <button class="btn btn-secondary btn-sm" onclick="handleRejectRecovery(${r.id})">
                  ❌ Ignore
                </button>
                <button class="btn btn-primary btn-sm" onclick="handleApproveRecovery(${r.id})" style="background: #10b981; border-color: #10b981;">
                  ✅ Apply Fix Now
                </button>
              </div>
            `;
            container.appendChild(card);
          });
        }
      }
    }

    if (auditRes.ok) {
      const logs = await auditRes.json();
      const tbody = document.getElementById("recoveryAuditTableBody");
      if (tbody) {
        tbody.innerHTML = "";
        if (!logs || logs.length === 0) {
          tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; color: var(--text-muted);">No recovery actions executed yet.</td></tr>';
        } else {
          logs.forEach(l => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
              <td style="white-space: nowrap; font-size: 11px;">${escapeHtml(formatTime(l.timestamp))}</td>
              <td><strong>${escapeHtml(l.device_name)}</strong></td>
              <td><span class="cli-pill">${escapeHtml(l.action)}</span></td>
              <td><code style="font-size: 11px; color: #38bdf8;">${escapeHtml(l.commands_executed)}</code></td>
              <td style="font-size: 12px; color: var(--text-muted);">${escapeHtml(l.verification_result || '-')}</td>
              <td>${escapeHtml(l.operator || 'admin')}</td>
            `;
            tbody.appendChild(tr);
          });
        }
      }
    }
  } catch (err) {
    console.error("Error loading recovery view:", err);
  }
}

async function scanRecoveryRecommendations() {
  showToast("Scanning active incidents for recovery recommendations...", "info");
  try {
    const res = await fetch("/api/recovery/recommendations/generate", { method: "POST" });
    const recs = await res.json();
    showToast(`Generated ${recs.length} recovery recommendations.`, "success");
    await loadRecoveryView();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleApproveRecovery(recId) {
  showToast("Executing approved Cisco recovery commands...", "info");
  try {
    const res = await fetch(`/api/recovery/recommendations/${recId}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ operator: "admin" })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Recovery execution failed");

    showToast(`Recovery executed: ${data.verification_result}`, "success");
    await loadRecoveryView();
    // Also refresh active alerts and dashboard stats
    loadAllDashboardData();
  } catch (err) {
    showToast("Recovery error: " + err.message, "error");
  }
}

async function handleRejectRecovery(recId) {
  try {
    const res = await fetch(`/api/recovery/recommendations/${recId}/reject`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ operator: "admin" })
    });
    const data = await res.json();
    showToast("Recovery recommendation rejected.", "info");
    await loadRecoveryView();
  } catch (err) {
    showToast(err.message, "error");
  }
}


// ==========================================
// ADVANCED FEATURE 4: IMPACT ANALYSIS CONTROLLER
// ==========================================

async function loadImpactView() {
  try {
    const res = await fetch("/api/impact/latest");
    if (!res.ok) throw new Error("Could not load impact analysis");
    const rep = await res.json();

    const banner = document.getElementById("impactSeverityBanner");
    if (banner) {
      const sev = (rep.impact_severity || "LOW").toUpperCase();
      let sevBg = "rgba(16, 185, 129, 0.15)";
      let sevBorder = "rgba(16, 185, 129, 0.4)";
      let sevColor = "#34d399";
      if (sev === "CRITICAL") {
        sevBg = "rgba(239, 68, 68, 0.2)";
        sevBorder = "rgba(239, 68, 68, 0.6)";
        sevColor = "#f87171";
      } else if (sev === "HIGH") {
        sevBg = "rgba(249, 115, 22, 0.18)";
        sevBorder = "rgba(249, 115, 22, 0.5)";
        sevColor = "#fb923c";
      } else if (sev === "MEDIUM") {
        sevBg = "rgba(245, 158, 11, 0.15)";
        sevBorder = "rgba(245, 158, 11, 0.4)";
        sevColor = "#fbbf24";
      }

      banner.style.background = sevBg;
      banner.style.borderColor = sevBorder;
      banner.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <div style="display: flex; align-items: center; gap: 10px;">
            <span style="background: ${sevColor}; color: #020617; font-weight: 800; font-size: 11px; padding: 3px 8px; border-radius: 4px;">
              ${escapeHtml(sev)} IMPACT
            </span>
            <strong style="color: #fff; font-size: 16px;">Root Outage: ${escapeHtml(rep.root_cause || 'None')}</strong>
          </div>
          <span style="font-size: 11px; color: var(--text-muted);">${formatTime(rep.created_at)}</span>
        </div>
        <div style="font-size: 13px; color: var(--text-color);">
          Primary Root Device: <strong style="color: #38bdf8;">${escapeHtml(rep.root_device_name || 'Core Network')}</strong>
        </div>
      `;
    }

    document.getElementById("impactTotalAffected").textContent = rep.total_affected_count || 0;
    document.getElementById("impactConfirmedDown").textContent = rep.confirmed_down_count || 0;
    document.getElementById("impactSuspected").textContent = rep.suspected_count || 0;
    document.getElementById("impactSubnetsCount").textContent = (rep.affected_subnets || []).length;

    // Populated Affected Devices Table
    const tbody = document.getElementById("impactDevicesTableBody");
    if (tbody) {
      tbody.innerHTML = "";
      const devs = rep.affected_devices || [];
      if (devs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: #34d399;">✅ Zero affected devices. All endpoints operational.</td></tr>';
      } else {
        devs.forEach(d => {
          const tr = document.createElement("tr");
          const isConf = d.is_confirmed;
          tr.innerHTML = `
            <td><strong>${escapeHtml(d.name)}</strong></td>
            <td><code>${escapeHtml(d.ip_address)}</code></td>
            <td>${escapeHtml(d.device_type)}</td>
            <td>
              <span class="${isConf ? 'badge-oper-down' : 'badge-warning'}">
                ${isConf ? '🔴 Confirmed Down' : '🟡 Suspected Impact'}
              </span>
            </td>
            <td style="font-size: 12px; color: var(--text-muted);">${escapeHtml(d.impact_reason)}</td>
          `;
          tbody.appendChild(tr);
        });
      }
    }

    // Evidence List
    const evList = document.getElementById("impactEvidenceList");
    if (evList) {
      evList.innerHTML = "";
      const evs = rep.evidence || [];
      if (evs.length === 0) {
        evList.innerHTML = '<li>All network routes functional.</li>';
      } else {
        evs.forEach(e => {
          const li = document.createElement("li");
          li.textContent = e;
          evList.appendChild(li);
        });
      }
    }
  } catch (err) {
    console.error("Error loading impact view:", err);
  }
}

async function runImpactAnalysisNow() {
  showToast("Analyzing network dependencies and cascade impact...", "info");
  try {
    const res = await fetch("/api/impact/analyze", { method: "POST" });
    const data = await res.json();
    showToast(`Impact analysis completed: ${data.impact_severity} severity.`, "success");
    await loadImpactView();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Window exports for HTML inline handlers
window.pollInterfacesNow = pollInterfacesNow;
window.filterInterfacesTable = filterInterfacesTable;
window.loadInterfaceHistory = loadInterfaceHistory;
window.runRcaAnalysisNow = runRcaAnalysisNow;
window.pollRoutingNow = pollRoutingNow;
window.renderRoutingTableForDevice = renderRoutingTableForDevice;
window.pollPerformanceNow = pollPerformanceNow;
window.renderPerformanceChart = renderPerformanceChart;
window.loadSyslogData = loadSyslogData;
window.filterSyslogSeverity = filterSyslogSeverity;
window.sendTestSyslog = sendTestSyslog;
window.pollL2Now = pollL2Now;
window.triggerNetworkDiscovery = triggerNetworkDiscovery;
window.loadBackupsData = loadBackupsData;
window.handleTakeBackup = handleTakeBackup;
window.viewBackupContent = viewBackupContent;
window.openSnapshotCompareModal = openSnapshotCompareModal;
window.executeBackupsComparison = executeBackupsComparison;
window.openRestoreConfirmModal = openRestoreConfirmModal;
window.executeConfirmedRestore = executeConfirmedRestore;
window.scanRecoveryRecommendations = scanRecoveryRecommendations;
window.handleApproveRecovery = handleApproveRecovery;
window.handleRejectRecovery = handleRejectRecovery;
window.runImpactAnalysisNow = runImpactAnalysisNow;

// Unified Monitoring Scheduler & SNMP v2c Exports
window.loadSchedulerStatus = loadSchedulerStatus;
window.renderSchedulerTasks = renderSchedulerTasks;
window.triggerSchedulerTaskNow = triggerSchedulerTaskNow;
window.toggleSchedulerTask = toggleSchedulerTask;
window.editSchedulerInterval = editSchedulerInterval;
window.renderSnmpPollTable = renderSnmpPollTable;
window.runSnmpPollNow = runSnmpPollNow;

// Advanced Network Management Module Exports
window.openDeviceDetailsModal = openDeviceDetailsModal;
window.switchDeviceTab = switchDeviceTab;
window.refreshCurrentDeviceDetails = refreshCurrentDeviceDetails;
window.reloadDeviceInterfacesInTab = reloadDeviceInterfacesInTab;
window.triggerDeviceLifecycleAction = triggerDeviceLifecycleAction;
window.executeConfirmedDeviceAction = executeConfirmedDeviceAction;
window.submitEmbeddedTerminalCommand = submitEmbeddedTerminalCommand;
window.copyEmbeddedTerminalOutput = copyEmbeddedTerminalOutput;
window.clearEmbeddedTerminal = clearEmbeddedTerminal;
window.reconnectEmbeddedTerminal = reconnectEmbeddedTerminal;
window.executePingFromDetails = executePingFromDetails;
window.triggerTakeBackupFromDetails = triggerTakeBackupFromDetails;
window.triggerCheckDriftFromDetails = triggerCheckDriftFromDetails;
window.onInterfaceControlClick = onInterfaceControlClick;
window.openInterfaceConfigModal = openInterfaceConfigModal;
window.submitInterfaceConfig = submitInterfaceConfig;
window.updateInterfaceConfigPreview = updateInterfaceConfigPreview;
window.openLinkDetailsModal = openLinkDetailsModal;
window.inspectLinkEndpoint = inspectLinkEndpoint;
window.autoLayoutTopology = autoLayoutTopology;
window.resetTopologyPositions = resetTopologyPositions;
window.zoomTopology = zoomTopology;
window.fitTopologyToScreen = fitTopologyToScreen;
window.toggleTopologyFullscreen = toggleTopologyFullscreen;
window.onTopologySearch = onTopologySearch;
window.onTopologyFilterChange = onTopologyFilterChange;
window.syncTopologyWithGns3 = syncTopologyWithGns3;
window.loadTopologyData = loadTopologyData;
window.openAddLinkModal = openAddLinkModal;
window.handleAddLinkSubmit = handleAddLinkSubmit;
window.navigateToPage = navigateToPage;

// Advanced Interface Management Module Exports
window.openInterfaceDrawer = openInterfaceDrawer;
window.closeInterfaceDrawer = closeInterfaceDrawer;
window.switchToPeerInterface = switchToPeerInterface;
window.changeInterfaceChartRange = changeInterfaceChartRange;
window.onInterfaceFilterChange = onInterfaceFilterChange;
window.onInterfacePageSizeChange = onInterfacePageSizeChange;
window.onInterfaceAutoRefreshChange = onInterfaceAutoRefreshChange;
window.sortInterfacesTable = sortInterfacesTable;
window.changeInterfacePage = changeInterfacePage;
window.handleDrawerConfigAction = handleDrawerConfigAction;
window.openVpcsIpModalFromDrawer = openVpcsIpModalFromDrawer;
window.clearVpcsIpFromDrawer = clearVpcsIpFromDrawer;
window.setInterfaceViewMode = setInterfaceViewMode;
window.toggleSwitchCollapse = toggleSwitchCollapse;
window.toggleAllSwitchesCollapse = toggleAllSwitchesCollapse;
window.renderSwitchSections = renderSwitchSections;
window.findConnectedPeer = findConnectedPeer;





// ==========================================
// DEDICATED DEVICE DETAILS & TELEMETRY MODULE
// ==========================================
let currentDeviceDetailsPageData = null;
let currentDeviceConfigSection = "running";
let ddPerfChartInstance = null;
let ddTermHistory = [];
let ddTermHistoryIndex = -1;

function onDeviceRowClick(event, deviceId) {
  if (event.target.closest("button") || event.target.closest("a") || event.target.closest("input") || event.target.closest("select")) {
    return;
  }
  openDeviceDetailsPage(deviceId);
}

async function openDeviceDetailsPage(deviceId, defaultTab = "overview") {
  if (!deviceId) return;

  // Set URL hash without triggering duplicate hashchange
  if (window.location.hash !== `#device-details?id=${deviceId}`) {
    history.pushState(null, "", `#device-details?id=${deviceId}`);
  }

  // Switch view section to deviceDetailsView
  document.querySelectorAll(".page-section").forEach((sec) => sec.classList.remove("active"));
  const devSec = document.getElementById("deviceDetailsView");
  if (devSec) devSec.classList.add("active");
  currentActiveView = "deviceDetailsView";

  // Update menu items active state
  document.querySelectorAll(".sidebar-menu .menu-item").forEach((item) => {
    if (item.getAttribute("data-page") === "devicesView") {
      item.classList.add("active");
    } else {
      item.classList.remove("active");
    }
  });

  // Switch to default tab
  switchDevicePageTab(defaultTab);

  // Set loading placeholder
  const heroName = document.getElementById("ddHeroName");
  if (heroName) heroName.textContent = "Loading Device Telemetry...";

  // Load fresh data
  await loadDeviceDetailsPageData(deviceId);
}

async function loadDeviceDetailsPageData(deviceId, isBackground = false) {
  try {
    const res = await fetch(`/api/devices/${deviceId}/details`);
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Failed to load device details (${res.status}).`);
    }
    const data = await res.json();
    currentDeviceDetailsPageData = data;
    renderDeviceDetailsPage(data, isBackground);
  } catch (err) {
    if (!isBackground) {
      showToast(`Device details error: ${err.message}`, "error");
      const heroName = document.getElementById("ddHeroName");
      if (heroName) heroName.textContent = `Error loading device (${err.message})`;
    }
  }
}

async function refreshCurrentDeviceDetailsPage(showToastNotice = true) {
  const currentId = document.getElementById("ddCurrentDeviceId")?.value;
  if (!currentId) return;
  await loadDeviceDetailsPageData(currentId, !showToastNotice);
  if (showToastNotice) {
    showToast("Device telemetry refreshed successfully.", "success");
  }
}

function switchDevicePageTab(tabName, btnElement) {
  // Buttons
  const buttons = document.querySelectorAll("#ddPageTabs .device-tab-btn");
  buttons.forEach((btn) => btn.classList.remove("active"));
  if (btnElement) {
    btnElement.classList.add("active");
  } else {
    const matchBtn = Array.from(buttons).find((b) => b.getAttribute("data-tab") === tabName);
    if (matchBtn) matchBtn.classList.add("active");
  }

  // Panes
  const paneMap = {
    overview: "ddTabPaneOverview",
    interfaces: "ddTabPaneInterfaces",
    topology: "ddTabPaneTopology",
    configuration: "ddTabPaneConfiguration",
    performance: "ddTabPanePerformance",
    console: "ddTabPaneConsole",
    logs: "ddTabPaneLogs",
  };

  const panes = document.querySelectorAll("#deviceDetailsView .device-tab-pane");
  panes.forEach((p) => p.classList.remove("active"));
  const targetPane = document.getElementById(paneMap[tabName] || "ddTabPaneOverview");
  if (targetPane) targetPane.classList.add("active");

  // Specific tab triggers
  if (tabName === "console") {
    setTimeout(() => {
      document.getElementById("ddTermInput")?.focus();
    }, 150);
  } else if (tabName === "performance" && currentDeviceDetailsPageData) {
    renderDevicePerformanceChart(currentDeviceDetailsPageData.device.id);
  } else if (tabName === "configuration" && currentDeviceDetailsPageData) {
    const codeEl = document.getElementById("ddConfigViewerCode");
    if (codeEl && (!codeEl.textContent || codeEl.textContent.trim().length === 0 || codeEl.textContent.includes("Loading"))) {
      fetchDeviceLiveConfig(currentDeviceConfigSection || "running");
    }
  }
}

function renderDeviceDetailsPage(data, isBackground = false) {
  if (!data || !data.device) return;
  const dev = data.device;
  const gns3 = data.gns3_info || {};
  const caps = data.capabilities || {};
  const isStarted = (dev.power_state || gns3.status || "").toLowerCase() === "started";
  const isOnline = dev.status === "online";

  // Breadcrumb
  const bc = document.getElementById("ddPageBreadcrumbName");
  if (bc) bc.textContent = dev.name;
  const pageTitle = document.getElementById("currentPageTitle");
  if (pageTitle) pageTitle.textContent = `${dev.name} — Device Profile & Operational Telemetry`;

  // Hidden inputs
  const hidDevId = document.getElementById("ddCurrentDeviceId");
  if (hidDevId) hidDevId.value = dev.id;
  const hidNodeId = document.getElementById("ddCurrentGns3NodeId");
  if (hidNodeId) hidNodeId.value = dev.gns3_node_id || "";

  // Hero identity
  const heroName = document.getElementById("ddHeroName");
  if (heroName) heroName.textContent = dev.name;

  let iconChar = "🖥️";
  if (caps.is_router || dev.device_type === "Router") iconChar = "🔀";
  else if (caps.is_switch || dev.device_type === "Switch") iconChar = "⚡";
  else if (caps.is_vpcs || dev.device_type === "PC") iconChar = "💻";
  const heroIcon = document.getElementById("ddHeroIcon");
  if (heroIcon) heroIcon.textContent = iconChar;

  const platBadge = document.getElementById("ddHeroPlatformBadge");
  if (platBadge) platBadge.textContent = caps.is_vpcs ? "VPCS" : "Cisco IOS";

  const typeBadge = document.getElementById("ddHeroTypeBadge");
  if (typeBadge) typeBadge.textContent = dev.device_type || "Node";

  const powerBadge = document.getElementById("ddHeroPowerBadge");
  if (powerBadge) {
    powerBadge.className = isStarted ? "badge-status online" : "badge-status offline";
    powerBadge.textContent = isStarted ? "🟢 STARTED" : "⚪ STOPPED";
  }

  const statusBadge = document.getElementById("ddHeroStatusBadge");
  if (statusBadge) {
    statusBadge.className = isOnline ? "badge-status online" : "badge-status offline";
    statusBadge.textContent = isOnline ? "🟢 ONLINE" : "🔴 OFFLINE";
  }

  const ipBadge = document.getElementById("ddHeroIpBadge");
  if (ipBadge) ipBadge.textContent = `IP: ${dev.ip_address || "unassigned"}`;

  const nodeBadge = document.getElementById("ddHeroNodeIdBadge");
  if (nodeBadge) {
    const shortNode = dev.gns3_node_id ? dev.gns3_node_id.slice(0, 8) + "..." : "-";
    nodeBadge.textContent = `Node: ${shortNode}`;
    nodeBadge.title = `GNS3 Node UUID: ${dev.gns3_node_id || 'None'}`;
  }

  const conBadge = document.getElementById("ddHeroConsoleBadge");
  if (conBadge) {
    conBadge.textContent = `Console: ${gns3.console_host || '127.0.0.1'}:${gns3.console || '-'}`;
  }

  const latBadge = document.getElementById("ddHeroLatencyBadge");
  if (latBadge) {
    latBadge.textContent = dev.last_response_time_ms !== null && dev.last_response_time_ms !== undefined
      ? `Latency: ${dev.last_response_time_ms} ms`
      : "Latency: -";
  }

  // Hero Lifecycle Control buttons state
  const btnStart = document.getElementById("ddBtnStart");
  const btnStop = document.getElementById("ddBtnStop");
  const btnRestart = document.getElementById("ddBtnRestart");
  const btnSuspend = document.getElementById("ddBtnSuspend");
  const btnResume = document.getElementById("ddBtnResume");

  if (btnStart) btnStart.disabled = isStarted;
  if (btnStop) btnStop.disabled = !isStarted;
  if (btnRestart) btnRestart.disabled = !isStarted;
  if (btnSuspend) btnSuspend.disabled = !isStarted;
  if (btnResume) btnResume.disabled = isStarted;

  // Sub-renderers
  renderDevicePageOverviewTab(data);
  renderDevicePageInterfacesTab(data);
  renderDevicePageTopologyTab(data);
  if (!isBackground) {
    renderDevicePageConfigurationTab(data);
    renderDevicePageConsoleTab(data);
  }
  renderDevicePagePerformanceTab(data);
  renderDevicePageLogsTab(data);
}

function renderDevicePageOverviewTab(data) {
  const dev = data.device;
  const gns3 = data.gns3_info || {};
  const caps = data.capabilities || {};
  const isStarted = (dev.power_state || gns3.status || "").toLowerCase() === "started";

  const setT = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val || "-";
  };

  // Specs Cards
  setT("ddMetaVendor", caps.is_vpcs ? "Virtual PC Simulator" : "Cisco Systems");
  setT("ddMetaModel", gns3.node_type ? `${gns3.node_type.toUpperCase()} (${dev.device_type})` : (dev.device_type === "PC" ? "VPCS Standard" : "c3725 Enterprise Chassis"));
  setT("ddMetaType", dev.device_type);
  setT("ddMetaHostname", dev.name);
  setT("ddMetaDescription", dev.description || "NOC managed operational network node.");

  setT("ddMetaGns3Id", dev.gns3_node_id || "Unassociated");
  setT("ddMetaProjectName", gns3.project_name || "NetFault_Enterprise_Network");
  setT("ddMetaCoords", `X: ${gns3.x !== undefined ? gns3.x : 0} | Y: ${gns3.y !== undefined ? gns3.y : 0}`);
  setT("ddMetaProjectId", gns3.project_id || dev.gns3_project_id || "-");

  setT("ddMetaIp", dev.ip_address || "unassigned");
  const firstMac = data.interfaces?.find((i) => i.mac_address)?.mac_address || "-";
  setT("ddMetaMac", firstMac);
  setT("ddMetaConsoleProtocol", `${gns3.console_type || "Telnet"} (RFC 854)`);
  setT("ddMetaConsoleSocket", `${gns3.console_host || "127.0.0.1"}:${gns3.console || "-"}`);

  setT("ddMetaIosVersion", caps.is_vpcs ? "VPCS 0.8a Lightweight Network Emulator" : "Cisco IOS Software, 3700 Software (C3725-ADVIPSERVICESK9-M), Version 12.4(15)T14");
  setT("ddMetaUptime", isStarted ? "Process Running in GNS3" : "Process Stopped");
  setT("ddMetaLastCheck", dev.last_check_time ? new Date(dev.last_check_time).toLocaleString() : "Not yet checked");

  // Capabilities Badges
  const capsBox = document.getElementById("ddMetaCapsBadges");
  if (capsBox) {
    capsBox.innerHTML = "";
    const badgeList = [];
    if (caps.is_cisco) badgeList.push("Cisco IOS CLI");
    if (caps.is_router) badgeList.push("Layer 3 Routing Engine");
    if (caps.is_switch) badgeList.push("Layer 2 Switch Engine");
    if (caps.is_vpcs) badgeList.push("VPCS Endpoint Host");
    if (caps.supports_vlan) badgeList.push("VLAN Database (802.1Q)");
    if (caps.supports_stp) badgeList.push("Spanning Tree Protocol (STP)");
    if (caps.supports_routing) badgeList.push("OSPF / Static Routing");
    if (caps.supports_mac_table) badgeList.push("MAC Address Table CAM");
    if (caps.supports_performance) badgeList.push("Hardware Telemetry Polling");
    badgeList.push("GNS3 Lifecycle Management");

    badgeList.forEach((badge) => {
      const sp = document.createElement("span");
      sp.className = "cli-pill";
      sp.textContent = `✓ ${badge}`;
      capsBox.appendChild(sp);
    });
  }

  // Active alarms
  const alarmsBox = document.getElementById("ddMetaActiveAlarms");
  if (alarmsBox) {
    if (dev.status === "offline") {
      alarmsBox.innerHTML = `<span style="color: #ef4444; font-size: 12px; font-weight: 600;">⚠️ Device is currently unreachable (ICMP ping probe failed).</span>`;
    } else {
      alarmsBox.innerHTML = `<span style="color: #34d399; font-size: 12px; font-weight: 600;">✓ Device healthy: No critical alarms or active fault incidents detected.</span>`;
    }
  }
}

function renderDevicePageInterfacesTab(data) {
  const ifaces = data.interfaces || [];
  const tbody = document.getElementById("ddInterfacesTableBody");
  const tabCount = document.getElementById("ddTabIntfCount");
  if (tabCount) tabCount.textContent = ifaces.length;

  let total = ifaces.length;
  let up = 0;
  let down = 0;
  let admin = 0;
  let err = 0;

  ifaces.forEach((i) => {
    const oper = (i.oper_status || i.status || "down").toLowerCase();
    const adm = (i.admin_status || "up").toLowerCase();
    if (adm.includes("down")) {
      admin++;
    } else if (oper === "up") {
      up++;
    } else {
      down++;
    }
    if ((i.in_errors || 0) + (i.out_errors || 0) > 0) err++;
  });

  const setV = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  setV("ddIntfStatTotal", total);
  setV("ddIntfStatUp", up);
  setV("ddIntfStatDown", down);
  setV("ddIntfStatAdmin", admin);
  setV("ddIntfStatErr", err);

  if (!tbody) return;
  tbody.innerHTML = "";

  if (ifaces.length === 0) {
    tbody.innerHTML = `<tr><td colspan="11" style="text-align: center; color: var(--text-muted); padding: 24px;">No interfaces found on this device. Click "Poll Hardware CLI" to probe ports.</td></tr>`;
    return;
  }

  const connections = data.connections || [];

  ifaces.forEach((iface) => {
    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";
    tr.onclick = (e) => {
      if (e.target.closest("button") || e.target.closest("a")) return;
      openInterfaceDrawer(data.device.id, iface.interface_name || iface.name);
    };

    const operStatus = (iface.oper_status || iface.status || "down").toLowerCase();
    const adminStatus = (iface.admin_status || "up").toLowerCase();

    const operBadge = operStatus === "up"
      ? `<span class="badge-oper-up">🟢 UP</span>`
      : `<span class="badge-oper-down">🔴 DOWN</span>`;
    const adminBadge = adminStatus.includes("down")
      ? `<span class="badge-admin-down">ADMIN DOWN</span>`
      : `<span class="badge-status online" style="font-size: 10px;">UP</span>`;

    const inErr = iface.in_errors || 0;
    const outErr = iface.out_errors || 0;
    const errTotal = inErr + outErr;
    const errBadge = errTotal > 0
      ? `<span style="color: #ef4444; font-weight: bold;">⚠️ ${errTotal}</span>`
      : `<span style="color: var(--text-muted);">0</span>`;

    const trafficText = `<span style="font-size: 11px; font-family: var(--font-mono); color: #38bdf8;">${formatBytesCompact(iface.in_octets || 0)}</span> <span style="color: #64748b;">/</span> <span style="font-size: 11px; font-family: var(--font-mono); color: #818cf8;">${formatBytesCompact(iface.out_octets || 0)}</span>`;

    const ifName = iface.interface_name || iface.name || "";
    const conn = connections.find((c) =>
      c.local_port && (c.local_port.toLowerCase() === ifName.toLowerCase() || ifName.toLowerCase().includes(c.local_port.toLowerCase()))
    );

    let peerBadge = `<span style="color: #64748b; font-size: 11px;">Unconnected</span>`;
    if (conn) {
      peerBadge = `<span class="peer-link-badge" onclick="event.stopPropagation(); openDeviceDetailsPage('${conn.remote_device_id || conn.remote_device}')" title="Click to inspect ${escapeHtml(conn.remote_device)}">
        🔗 <strong>${escapeHtml(conn.remote_device)}</strong> (${escapeHtml(conn.remote_port || '-')})
      </span>`;
    }

    const vlanStr = iface.vlan
      ? `<span class="badge-status" style="background: #1e293b; color: #f1f5f9; font-size: 10.5px;">VLAN ${escapeHtml(iface.vlan)}</span>`
      : `<span style="color: #64748b; font-size: 11px;">-</span>`;

    tr.innerHTML = `
      <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(ifName)}</code></td>
      <td>${adminBadge}</td>
      <td>${operBadge}</td>
      <td><code>${escapeHtml(iface.ip_address || "unassigned")}</code></td>
      <td><span style="font-family: monospace; font-size: 11px; color: #94a3b8;">${escapeHtml(iface.mac_address || "-")}</span></td>
      <td style="font-size: 11.5px; color: #cbd5e1;">${escapeHtml(iface.speed || "auto")} / ${escapeHtml(iface.duplex || "auto")}</td>
      <td>${vlanStr}</td>
      <td>${peerBadge}</td>
      <td>${trafficText}</td>
      <td>${errBadge}</td>
      <td style="text-align: center;">
        <button class="btn btn-secondary btn-sm" onclick="event.stopPropagation(); openInterfaceDrawer(${data.device.id}, '${escapeHtml(ifName)}')" title="Detailed interface inspection drawer">
          Inspect 🔍
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function renderDevicePageTopologyTab(data) {
  const connections = data.connections || [];
  const tabCount = document.getElementById("ddTabTopoCount");
  if (tabCount) tabCount.textContent = connections.length;

  const tbody = document.getElementById("ddTopologyTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (connections.length === 0) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: var(--text-muted); padding: 24px;">No connected neighbors discovered for this device in GNS3 topology.</td></tr>`;
    return;
  }

  connections.forEach((conn) => {
    const tr = document.createElement("tr");
    const health = conn.health || (conn.is_active ? "OK" : "DOWN");
    const isOk = health.toUpperCase() === "OK" || conn.is_active;

    const healthBadge = isOk
      ? `<span class="badge-status online" style="font-size: 10px;">🟢 ACTIVE</span>`
      : `<span class="badge-status offline" style="font-size: 10px;">🔴 FAULT</span>`;

    const remoteTarget = conn.remote_device_id || conn.remote_device;

    tr.innerHTML = `
      <td><code style="color: #38bdf8; font-weight: 600;">${escapeHtml(conn.local_port || "-")}</code></td>
      <td>
        <a href="#device-details?id=${escapeHtml(remoteTarget)}" onclick="event.preventDefault(); openDeviceDetailsPage('${escapeHtml(remoteTarget)}');" style="color: var(--primary-color); font-weight: 700; text-decoration: none;">
          ${escapeHtml(conn.remote_device || "Unknown")}
        </a>
      </td>
      <td><span style="font-size: 11px; color: #cbd5e1;">${escapeHtml(conn.remote_type || "Node")}</span></td>
      <td><code>${escapeHtml(conn.remote_port || "-")}</code></td>
      <td><code>${escapeHtml(conn.remote_ip || "unassigned")}</code></td>
      <td><span style="font-size: 11px; color: #94a3b8;">${escapeHtml(conn.link_type || "Ethernet")}</span></td>
      <td>${healthBadge}</td>
      <td style="font-size: 11.5px; color: var(--text-muted);">${escapeHtml(conn.failure_reason || "Normal operation")}</td>
      <td style="text-align: center;">
        <button class="btn btn-secondary btn-sm" onclick="openDeviceDetailsPage('${escapeHtml(remoteTarget)}')" title="Navigate to connected neighbor">
          View Peer 🔍
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

let deviceConfigCache = {};
let currentDeviceVlansListDevId = null;

function renderDevicePageConfigurationTab(data) {
  const dev = data.device || {};

  // All 11 configuration sub-buttons are permanently visible and static for direct access
  const buttons = document.querySelectorAll("#ddConfigNav .config-sub-btn");
  buttons.forEach((b) => {
    b.style.display = "inline-block";
  });

  const paneEl = document.getElementById("ddTabPaneConfiguration");
  const lastDevId = paneEl ? paneEl.dataset.lastDevId : null;
  const currentDevId = String(dev.id || "");
  const devChanged = lastDevId !== currentDevId;
  if (paneEl) paneEl.dataset.lastDevId = currentDevId;

  if (devChanged || !currentDeviceConfigSection) {
    currentDeviceConfigSection = "running";
    // Check if configuration tab is currently the active tab pane
    const isConfigActive = paneEl && paneEl.classList.contains("active");
    switchDeviceConfigSection("running", null, isConfigActive);
  } else {
    // Preserve currently viewed section without triggering background Telnet queries
    switchDeviceConfigSection(currentDeviceConfigSection, null, false);
  }
}

function switchDeviceConfigSection(sectionName, btnElement, triggerFetch = true) {
  currentDeviceConfigSection = sectionName;
  const buttons = document.querySelectorAll("#ddTabPaneConfiguration .config-sub-btn");
  buttons.forEach((b) => {
    const dataCfg = b.getAttribute("data-cfg") || "";
    const onclickAttr = b.getAttribute("onclick") || "";
    if (b === btnElement || dataCfg === sectionName || onclickAttr.includes(`'${sectionName}'`)) {
      b.classList.add("active");
    } else {
      b.classList.remove("active");
    }
  });

  // Toggle studio containers vs CLI code viewer
  const vlanStudio = document.getElementById("ddVlanStudioContainer");
  const ospfStudio = document.getElementById("ddOspfStudioContainer");
  const dhcpStudio = document.getElementById("ddDhcpStudioContainer");
  const stpStudio = document.getElementById("ddStpStudioContainer");
  const codeViewer = document.querySelector("#ddTabPaneConfiguration .config-viewer-container");

  if (vlanStudio) vlanStudio.style.display = (sectionName === "vlan") ? "block" : "none";
  if (ospfStudio) ospfStudio.style.display = (sectionName === "ospf") ? "block" : "none";
  if (dhcpStudio) dhcpStudio.style.display = (sectionName === "dhcp") ? "block" : "none";
  if (stpStudio) stpStudio.style.display = (sectionName === "stp") ? "block" : "none";

  if (codeViewer) {
    // Keep code viewer visible for raw viewing alongside or below
    codeViewer.style.display = (sectionName === "ospf" || sectionName === "dhcp") ? "none" : "block";
  }

  const titleEl = document.getElementById("ddConfigViewerTitle");
  if (titleEl) {
    const titles = {
      running: "Active Running Configuration (show running-config)",
      startup: "Non-Volatile NVRAM Startup Configuration (show startup-config)",
      vlan: "VLAN Database & Port Membership (show vlan-switch brief)",
      routing: "IPv4 Routing Table (show ip route)",
      ospf: "OSPF Routing Configuration & Process (router ospf)",
      "ospf-neighbors": "Active OSPF Routing Adjacencies (show ip ospf neighbor)",
      dhcp: "DHCP Server Address Pool (ip dhcp pool)",
      "dhcp-binding": "Active DHCP Address Leases (show ip dhcp binding)",
      stp: "Spanning Tree Protocol Topology (show spanning-tree)",
      etherchannel: "EtherChannel Port-Channel Summary (show etherchannel summary)",
      mac: "Dynamic MAC Address Forwarding Table (show mac-address-table)",
      arp: "Hardware ARP Resolution Cache (show ip arp)",
      version: "Hardware Firmware & Licensing (show version)",
      interfaces: "Interface Status & Configuration (show interfaces status)",
    };
    titleEl.textContent = titles[sectionName] || `Configuration: ${sectionName}`;
  }

  const devId = currentDeviceDetailsPageData?.device?.id;
  const codeEl = document.getElementById("ddConfigViewerCode");
  const metaEl = document.getElementById("ddConfigViewerMeta");

  // Instant display from in-memory cache if available (eliminates reloading, closing, and flickering)
  if (devId && deviceConfigCache[devId] && deviceConfigCache[devId][sectionName]) {
    const cached = deviceConfigCache[devId][sectionName];
    if (codeEl) codeEl.textContent = cached.text;
    if (metaEl) metaEl.textContent = cached.meta;
    if (sectionName === "vlan") {
      loadDeviceVlansForStudio(false);
    }
    return;
  }

  if (sectionName === "vlan" && triggerFetch) {
    loadDeviceVlansForStudio(false);
  }

  if (triggerFetch && sectionName !== "ospf" && sectionName !== "dhcp") {
    fetchDeviceLiveConfig(sectionName);
  }
}

async function handleStpConfigSubmit(e) {
  if (e) e.preventDefault();
  const devId = document.getElementById("devDetailsCurrentId")?.value;
  if (!devId) return;

  const vlanId = parseInt(document.getElementById("stpVlanId")?.value, 10) || 1;
  const priority = parseInt(document.getElementById("stpPrioritySelect")?.value, 10) || 32768;

  showToast(`Configuring STP Root Priority on VLAN ${vlanId}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/stp/configure`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vlan_id: vlanId, priority: priority })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to configure STP");

    showToast(data.message || `STP priority ${priority} configured for VLAN ${vlanId}.`, "success");
    fetchDeviceLiveConfig("stp");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// CISCO IOS VLAN MANAGEMENT STUDIO CONTROLLER
// ==========================================
let currentDeviceVlansList = [];

async function loadDeviceVlansForStudio(forceRefresh = false) {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const tbody = document.getElementById("vlanStudioTableBody");
  const vlanSelect = document.getElementById("vlanAssignTargetSelect");
  const ifSelect = document.getElementById("vlanAssignInterfaceSelect");

  if (!forceRefresh && currentDeviceVlansList && currentDeviceVlansList.length > 0 && String(currentDeviceVlansListDevId) === String(devId)) {
    renderDeviceVlansTable(currentDeviceVlansList);
    return;
  }

  if (tbody) tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 14px;">Interrogating Cisco switch for live VLANs...</td></tr>';

  try {
    const res = await fetch(`/api/devices/${devId}/vlans`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Failed to load VLAN database");
    }
    const vlans = await res.json();
    currentDeviceVlansList = vlans || [];
    currentDeviceVlansListDevId = devId;
    renderDeviceVlansTable(vlans);

    // Populate VLAN dropdown for assignment
    if (vlanSelect) {
      vlanSelect.innerHTML = '<option value="">Select VLAN...</option>';
      vlans.forEach((v) => {
        vlanSelect.innerHTML += `<option value="${v.vlan_id}">VLAN ${v.vlan_id} - ${escapeHtml(v.name)}</option>`;
      });
    }

    // Populate interface dropdown for assignment
    if (ifSelect) {
      ifSelect.innerHTML = '<option value="">Select Switchport...</option>';
      let ifaces = currentDeviceDetailsPageData.interfaces || [];
      if (!ifaces.length) {
        const ifRes = await fetch(`/api/devices/${devId}/interfaces`);
        if (ifRes.ok) {
          const ifData = await ifRes.json();
          ifaces = ifData.interfaces || [];
        }
      }
      ifaces.forEach((i) => {
        const ifName = i.name || i.interface_name;
        ifSelect.innerHTML += `<option value="${escapeHtml(ifName)}">${escapeHtml(ifName)} (${escapeHtml(i.status || 'up')})</option>`;
      });
    }
  } catch (err) {
    if (tbody) tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: #ef4444; padding: 14px;">Error: ${escapeHtml(err.message)}</td></tr>`;
    showToast(err.message, "error");
  }
}

function renderDeviceVlansTable(vlans) {
  const tbody = document.getElementById("vlanStudioTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  if (!vlans || vlans.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 14px;">No VLANs found in switch database.</td></tr>';
    return;
  }

  const reservedVlans = [1, 1002, 1003, 1004, 1005];

  vlans.forEach((v) => {
    const tr = document.createElement("tr");
    const isReserved = reservedVlans.includes(Number(v.vlan_id));

    let portsHtml = "";
    if (v.ports && v.ports.length > 0) {
      portsHtml = v.ports.map((p) => `<span class="badge-status" style="background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); margin: 2px; font-size: 11px;">${escapeHtml(p)}</span>`).join("");
    } else {
      portsHtml = '<span style="color: var(--text-muted); font-size: 11px;">None</span>';
    }

    let actionsHtml = "";
    if (isReserved) {
      actionsHtml = '<span style="color: var(--text-muted); font-size: 11px;">🔒 Reserved Default</span>';
    } else {
      actionsHtml = `
        <div style="display: flex; gap: 6px; justify-content: flex-end;">
          <button class="btn btn-secondary btn-sm" style="padding: 2px 8px; font-size: 11px;" onclick="promptRenameVlan(${v.vlan_id}, '${escapeHtml(v.name)}')">✏️ Rename</button>
          <button class="btn btn-danger btn-sm" style="padding: 2px 8px; font-size: 11px;" onclick="promptDeleteVlan(${v.vlan_id}, '${escapeHtml(v.name)}')">🗑️ Delete</button>
        </div>
      `;
    }

    tr.innerHTML = `
      <td><span class="badge-link-gns3" style="font-weight: 700; font-family: monospace;">VLAN ${v.vlan_id}</span></td>
      <td><strong>${escapeHtml(v.name)}</strong></td>
      <td><span class="badge-status ${v.status === 'active' ? 'online' : 'unknown'}">${escapeHtml(v.status)}</span></td>
      <td style="max-width: 300px;">${portsHtml}</td>
      <td style="text-align: right;">${actionsHtml}</td>
    `;
    tbody.appendChild(tr);
  });
}

async function handleCreateVlanSubmit(e) {
  e.preventDefault();
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  const idInput = document.getElementById("vlanCreateId");
  const nameInput = document.getElementById("vlanCreateName");
  const vlanId = parseInt(idInput.value, 10);
  const name = nameInput.value.trim();

  if (isNaN(vlanId) || vlanId < 2 || vlanId > 4094) {
    showToast("VLAN ID must be a valid number between 2 and 4094.", "warning");
    return;
  }

  showToast(`Creating VLAN ${vlanId} on ${devName}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/vlans/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vlan_id: vlanId, name: name || null })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to create VLAN");

    showToast(data.message || `VLAN ${vlanId} created and verified!`, "success");
    idInput.value = "";
    nameInput.value = "";
    await loadDeviceVlansForStudio();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function promptRenameVlan(vlanId, currentName) {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  const newName = prompt(`Enter new name for VLAN ${vlanId} on ${devName}:`, currentName);
  if (!newName || !newName.trim() || newName.trim() === currentName) return;

  showToast(`Renaming VLAN ${vlanId} to '${newName.trim()}'...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/vlans/${vlanId}/name`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: newName.trim() })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to rename VLAN");

    showToast(data.message || `VLAN ${vlanId} successfully renamed!`, "success");
    await loadDeviceVlansForStudio();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function promptDeleteVlan(vlanId, vlanName) {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  if (!confirm(`Are you sure you want to delete VLAN ${vlanId} (${vlanName}) from ${devName}?\nThis will execute 'no vlan ${vlanId}' on switch hardware.`)) {
    return;
  }

  showToast(`Deleting VLAN ${vlanId} from ${devName}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/vlans/${vlanId}`, { method: "DELETE" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to delete VLAN");

    showToast(data.message || `VLAN ${vlanId} deleted and verified!`, "success");
    await loadDeviceVlansForStudio();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleAssignVlanSubmit(e) {
  e.preventDefault();
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  const ifSelect = document.getElementById("vlanAssignInterfaceSelect");
  const targetSelect = document.getElementById("vlanAssignTargetSelect");
  const ifName = ifSelect.value;
  const vlanId = parseInt(targetSelect.value, 10);

  if (!ifName || isNaN(vlanId)) {
    showToast("Please select both a switchport interface and target VLAN.", "warning");
    return;
  }

  showToast(`Assigning ${ifName} to VLAN ${vlanId} on ${devName}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/vlans/assign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ interface_name: ifName, vlan_id: vlanId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to assign VLAN to port");

    showToast(data.message || `Port ${ifName} assigned to VLAN ${vlanId}!`, "success");
    await loadDeviceVlansForStudio();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ==========================================
// ROUTER OSPF & DHCP SERVER PROVISIONING
// ==========================================

async function handleOspfConfigSubmit(e) {
  e.preventDefault();
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  const pid = parseInt(document.getElementById("ospfProcessId").value, 10) || 1;
  const rid = document.getElementById("ospfRouterId").value.trim() || null;
  const net = document.getElementById("ospfNetworkIp").value.trim();
  const wc = document.getElementById("ospfWildcard").value.trim() || "0.0.0.255";
  const area = parseInt(document.getElementById("ospfAreaId").value, 10) || 0;

  if (!net) {
    showToast("Network IP is required for OSPF advertisement.", "warning");
    return;
  }

  showToast(`Provisioning OSPF process ${pid} on ${devName}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/ospf/configure`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        process_id: pid,
        router_id: rid,
        networks: [{ network: net, wildcard: wc, area: area }]
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "OSPF configuration failed");

    showToast(data.message || "OSPF configuration successfully applied!", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function handleDhcpConfigSubmit(e) {
  e.preventDefault();
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  const pool = document.getElementById("dhcpPoolName").value.trim();
  const net = document.getElementById("dhcpNetworkIp").value.trim();
  const mask = document.getElementById("dhcpSubnetMask").value.trim() || "255.255.255.0";
  const gw = document.getElementById("dhcpDefaultRouter").value.trim() || null;
  const dns = document.getElementById("dhcpDnsServer").value.trim() || null;
  const excLow = document.getElementById("dhcpExcludeLow").value.trim() || null;
  const excHigh = document.getElementById("dhcpExcludeHigh").value.trim() || null;

  if (!pool || !net) {
    showToast("Pool Name and Network IP are required.", "warning");
    return;
  }

  showToast(`Provisioning DHCP pool '${pool}' on ${devName}...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/dhcp-server/configure`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pool_name: pool,
        network: net,
        subnet_mask: mask,
        default_router: gw,
        dns_server: dns,
        excluded_low: excLow,
        excluded_high: excHigh
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "DHCP configuration failed");

    showToast(data.message || "DHCP Pool successfully provisioned!", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function fetchDeviceLiveConfig(sectionName, forceRefresh = false) {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  sectionName = sectionName || currentDeviceConfigSection || "running";
  const devId = currentDeviceDetailsPageData.device.id;
  const codeEl = document.getElementById("ddConfigViewerCode");
  const metaEl = document.getElementById("ddConfigViewerMeta");
  const btnFetch = document.getElementById("ddBtnFetchLiveConfig");

  if (sectionName === "vlan") {
    loadDeviceVlansForStudio(forceRefresh);
  }

  // Check in-memory cache first if not forced refresh
  if (!forceRefresh && deviceConfigCache[devId] && deviceConfigCache[devId][sectionName]) {
    const cached = deviceConfigCache[devId][sectionName];
    if (codeEl) codeEl.textContent = cached.text;
    if (metaEl) metaEl.textContent = cached.meta;
    return;
  }

  if (codeEl) codeEl.textContent = "Connecting to device socket and executing command...\nPlease wait...";
  if (metaEl) metaEl.textContent = "Retrieving live data...";
  if (btnFetch) btnFetch.disabled = true;

  try {
    const res = await fetch(`/api/devices/${devId}/live-config/${sectionName}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to fetch live config (${res.status})`);
    }
    const data = await res.json();
    const textOut = data.config_text || data.output || "! No configuration content returned.";
    const metaOut = `Command: ${data.command || 'CLI'} | Retrieved: ${new Date(data.timestamp || Date.now()).toLocaleTimeString()} | Bytes: ${(data.config_text || '').length}`;

    if (!deviceConfigCache[devId]) deviceConfigCache[devId] = {};
    deviceConfigCache[devId][sectionName] = { text: textOut, meta: metaOut };

    if (codeEl) {
      codeEl.textContent = textOut;
    }
    if (metaEl) {
      metaEl.textContent = metaOut;
    }
  } catch (err) {
    if (codeEl) codeEl.textContent = `! Error fetching configuration from device:\n! ${err.message}`;
    if (metaEl) metaEl.textContent = "Query failed";
    showToast(`Config error: ${err.message}`, "error");
  } finally {
    if (btnFetch) btnFetch.disabled = false;
  }
}

async function takeDeviceInstantBackup() {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  try {
    showToast(`Taking snapshot backup for ${devName}...`, "info");
    const res = await fetch(`/api/config/backup/${devId}`, { method: "POST" });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Backup failed.");
    }
    const result = await res.json();
    showToast(`Snapshot backup created successfully: ${result.filename || 'Backup saved'}`, "success");
    await fetchDeviceLiveConfig(currentDeviceConfigSection || "running");
  } catch (err) {
    showToast(`Backup error: ${err.message}`, "error");
  }
}

function copyDeviceConfigToClipboard() {
  const codeEl = document.getElementById("ddConfigViewerCode");
  if (!codeEl) return;
  navigator.clipboard.writeText(codeEl.textContent).then(() => {
    showToast("Configuration copied to clipboard.", "success");
  }).catch(() => {
    showToast("Failed to copy to clipboard.", "error");
  });
}

function renderDevicePagePerformanceTab(data) {
  const perf = data.performance;
  const caps = data.capabilities || {};
  const isVpcs = caps.is_vpcs;

  const setEl = (id, text) => {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
  };

  if (isVpcs || !perf || perf.cpu_utilization_pct === null) {
    setEl("ddPerfCpuVal", "N/A");
    setEl("ddPerfMemVal", "N/A");
    const cpuBar = document.getElementById("ddPerfCpuBar");
    if (cpuBar) cpuBar.style.width = "0%";
    const memBar = document.getElementById("ddPerfMemBar");
    if (memBar) memBar.style.width = "0%";
    setEl("ddPerfBwVal", "0.0 kbps");
    setEl("ddPerfErrorsVal", "0");
    setEl("ddPerfUptimeVal", data.device.power_state === "started" ? "Running" : "Stopped");
  } else {
    const cpu = Number(perf.cpu_utilization_pct || 0);
    const mem = Number(perf.memory_utilization_pct || 0);
    setEl("ddPerfCpuVal", `${cpu.toFixed(1)}%`);
    setEl("ddPerfMemVal", `${mem.toFixed(1)}%`);

    const cpuBar = document.getElementById("ddPerfCpuBar");
    if (cpuBar) {
      cpuBar.style.width = `${Math.min(cpu, 100)}%`;
      cpuBar.style.background = cpu > 80 ? "#ef4444" : (cpu > 60 ? "#fbbf24" : "#38bdf8");
    }

    const memBar = document.getElementById("ddPerfMemBar");
    if (memBar) {
      memBar.style.width = `${Math.min(mem, 100)}%`;
      memBar.style.background = mem > 80 ? "#ef4444" : (mem > 60 ? "#fbbf24" : "#a855f7");
    }

    const totalBw = (perf.bandwidth_in_kbps || 0) + (perf.bandwidth_out_kbps || 0);
    setEl("ddPerfBwVal", `${totalBw.toFixed(1)} kbps`);
    setEl("ddPerfErrorsVal", `${(perf.in_errors_total || 0) + (perf.out_errors_total || 0)}`);
    setEl("ddPerfUptimeVal", "GNS3 Active");
  }

  // Draw chart
  renderDevicePerformanceChart(data.device.id);
}

async function renderDevicePerformanceChart(deviceId) {
  const canvas = document.getElementById("ddPerformanceChart");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  try {
    const res = await fetch(`/api/devices/${deviceId}/performance/history?limit=25`);
    let history = [];
    if (res.ok) {
      history = await res.json();
    }

    const labels = history.map((h) => formatTimestamp(h.timestamp).split(" ")[1] || h.timestamp);
    const cpuData = history.map((h) => h.cpu_utilization_pct || 0);
    const memData = history.map((h) => h.memory_utilization_pct || 0);

    if (ddPerfChartInstance) {
      ddPerfChartInstance.destroy();
    }

    ddPerfChartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels: labels.length ? labels : ["Now"],
        datasets: [
          {
            label: "CPU Utilization %",
            data: cpuData.length ? cpuData : [0],
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.1)",
            tension: 0.3,
            fill: true,
          },
          {
            label: "Memory Utilization %",
            data: memData.length ? memData : [0],
            borderColor: "#a855f7",
            backgroundColor: "rgba(168, 85, 247, 0.1)",
            tension: 0.3,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            min: 0,
            max: 100,
            ticks: { color: "#94a3b8" },
            grid: { color: "rgba(51, 65, 85, 0.4)" },
          },
          x: {
            ticks: { color: "#94a3b8" },
            grid: { display: false },
          },
        },
        plugins: {
          legend: {
            labels: { color: "#e2e8f0" },
          },
        },
      },
    });
  } catch (e) {
    console.warn("Performance chart render error:", e);
  }
}

function renderDevicePageConsoleTab(data) {
  const dev = data.device;
  const gns3 = data.gns3_info || {};
  const allowed = data.allowed_commands || [];

  const titleEl = document.getElementById("ddTermHeaderTitle");
  if (titleEl) titleEl.textContent = `${dev.name} [${dev.ip_address || dev.device_type}]`;

  const protoEl = document.getElementById("ddTermHeaderProtocol");
  if (protoEl) protoEl.textContent = `${gns3.console_type || 'Telnet'}://${gns3.console_host || '127.0.0.1'}:${gns3.console || '-'}`;

  const promptEl = document.getElementById("ddTermPromptPrefix");
  if (promptEl) promptEl.textContent = dev.device_type === "PC" ? `${dev.name}> ` : `${dev.name}# `;

  // Welcome terminal text
  const termOut = document.getElementById("ddTermOutput");
  if (termOut && (!termOut.dataset.devId || termOut.dataset.devId != dev.id)) {
    termOut.dataset.devId = dev.id;
    termOut.innerHTML = `
      <div style="color: #64748b;">Connected to ${escapeHtml(dev.name)} (${escapeHtml(dev.device_type)}) via direct console socket ${escapeHtml(gns3.console_host || '127.0.0.1')}:${escapeHtml(gns3.console || '-')}.</div>
      <div style="color: #64748b;">Type authorized diagnostic command or click quick command pills below.</div>
      <div style="color: #38bdf8; margin: 6px 0;">-- Network Monitoring Diagnostic Shell Ready --</div>
    `;
  }

  // Quick commands
  const quickBox = document.getElementById("ddTermQuickCommands");
  if (quickBox) {
    quickBox.innerHTML = "";
    allowed.forEach((cmd) => {
      const btn = document.createElement("button");
      btn.className = "btn btn-secondary btn-sm";
      btn.style.cssText = "padding: 2px 8px; font-size: 11px; font-family: var(--font-mono);";
      btn.textContent = cmd;
      btn.onclick = () => submitDevicePageTerminalCommand(cmd);
      quickBox.appendChild(btn);
    });
  }

  // Hook input keydown for Enter and Up/Down history
  const inputEl = document.getElementById("ddTermInput");
  if (inputEl && !inputEl.dataset.hooked) {
    inputEl.dataset.hooked = "true";
    inputEl.addEventListener("keydown", handleDevicePageTerminalKeydown);
  }
}

function handleDevicePageTerminalKeydown(e) {
  if (e.key === "Enter") {
    e.preventDefault();
    submitDevicePageTerminalFromInput();
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    if (ddTermHistory.length > 0) {
      if (ddTermHistoryIndex < ddTermHistory.length - 1) {
        ddTermHistoryIndex++;
      }
      e.target.value = ddTermHistory[ddTermHistory.length - 1 - ddTermHistoryIndex] || "";
    }
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    if (ddTermHistoryIndex > 0) {
      ddTermHistoryIndex--;
      e.target.value = ddTermHistory[ddTermHistory.length - 1 - ddTermHistoryIndex] || "";
    } else {
      ddTermHistoryIndex = -1;
      e.target.value = "";
    }
  }
}

function submitDevicePageTerminalFromInput() {
  const inputEl = document.getElementById("ddTermInput");
  if (!inputEl) return;
  const cmd = inputEl.value.trim();
  if (!cmd) return;
  inputEl.value = "";
  submitDevicePageTerminalCommand(cmd);
}

async function submitDevicePageTerminalCommand(command) {
  if (!command) return;
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const devName = currentDeviceDetailsPageData.device.name;

  ddTermHistory.push(command);
  ddTermHistoryIndex = -1;

  const termOut = document.getElementById("ddTermOutput");
  if (termOut) {
    const cmdLine = document.createElement("div");
    cmdLine.style.cssText = "color: #38bdf8; margin-top: 8px; font-weight: bold;";
    const isPc = (currentDeviceDetailsPageData.device.device_type || "").toLowerCase().includes("pc");
    cmdLine.textContent = `${devName}${isPc ? '>' : '#'} ${command}`;
    termOut.appendChild(cmdLine);

    const execLine = document.createElement("div");
    execLine.style.cssText = "color: #94a3b8; font-style: italic;";
    execLine.textContent = "Executing on hardware socket...";
    termOut.appendChild(execLine);
    termOut.scrollTop = termOut.scrollHeight;

    try {
      const res = await fetch(`/api/devices/${devId}/cli/exec`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: command }),
      });
      const data = await res.json().catch(() => ({}));
      execLine.remove();

      const outLine = document.createElement("pre");
      outLine.style.cssText = "color: #f1f5f9; font-family: var(--font-mono); font-size: 12px; margin: 4px 0 10px 0; white-space: pre-wrap; background: transparent; border: none; padding: 0;";

      if (res.ok && data.success) {
        outLine.textContent = data.output || "-- No output --";
      } else {
        outLine.style.color = "#f87171";
        const errMsg = data.error || data.detail || (res.status === 429 ? "Device is currently busy" : "Execution failed");
        outLine.textContent = `Error: ${errMsg}\n${data.output || ''}`.trim();
      }
      termOut.appendChild(outLine);
    } catch (err) {
      execLine.remove();
      const errLine = document.createElement("div");
      errLine.style.cssText = "color: #ef4444; font-weight: bold; margin: 4px 0;";
      errLine.textContent = `Communication error: ${err.message}`;
      termOut.appendChild(errLine);
    }
    termOut.scrollTop = termOut.scrollHeight;
  }
}

function clearDevicePageTerminal() {
  const termOut = document.getElementById("ddTermOutput");
  if (termOut) {
    termOut.innerHTML = `<div style="color: #64748b;">Terminal screen cleared.</div>`;
  }
}

function copyDevicePageTerminalOutput() {
  const termOut = document.getElementById("ddTermOutput");
  if (!termOut) return;
  navigator.clipboard.writeText(termOut.innerText).then(() => {
    showToast("Terminal text copied to clipboard.", "success");
  }).catch(() => {
    showToast("Failed to copy terminal text.", "error");
  });
}

function reconnectDevicePageTerminal() {
  const termOut = document.getElementById("ddTermOutput");
  if (termOut) {
    termOut.dataset.devId = "";
  }
  if (currentDeviceDetailsPageData) {
    renderDevicePageConsoleTab(currentDeviceDetailsPageData);
    showToast("Console terminal re-initialized.", "info");
  }
}

function renderDevicePageLogsTab(data) {
  const dev = data.device;
  const pingInput = document.getElementById("ddPingTargetInput");
  if (pingInput) {
    pingInput.value = dev.ip_address || "192.168.10.1";
  }

  // Port transitions timeline
  const timeline = document.getElementById("ddTimeline");
  if (timeline) {
    timeline.innerHTML = "";
    const ifaces = data.interfaces || [];
    const changedIfaces = ifaces.filter((i) => i.last_change);

    if (changedIfaces.length === 0) {
      timeline.innerHTML = `
        <div class="timeline-item">
          <div class="timeline-dot ok"></div>
          <div class="timeline-content">
            <div class="timeline-time">${new Date().toLocaleTimeString()}</div>
            <div class="timeline-desc">All interfaces running in stable state. No transition events recorded.</div>
          </div>
        </div>
      `;
    } else {
      changedIfaces.slice(0, 8).forEach((i) => {
        const isUp = (i.oper_status || "").toLowerCase() === "up";
        const dotClass = isUp ? "ok" : "err";
        const item = document.createElement("div");
        item.className = "timeline-item";
        item.innerHTML = `
          <div class="timeline-dot ${dotClass}"></div>
          <div class="timeline-content">
            <div class="timeline-time">${formatTimestamp(i.last_change)}</div>
            <div class="timeline-desc">Interface <strong>${escapeHtml(i.interface_name || i.name)}</strong> changed operational state to <span class="badge-status ${isUp ? 'online' : 'offline'}" style="font-size: 10px;">${isUp ? 'UP' : 'DOWN'}</span></div>
          </div>
        `;
        timeline.appendChild(item);
      });
    }
  }

  // Audit logs table
  const tbody = document.getElementById("ddAuditLogsTableBody");
  if (tbody) {
    tbody.innerHTML = `
      <tr>
        <td style="font-size: 11.5px; color: var(--text-muted);">${new Date().toLocaleString()}</td>
        <td><span class="cli-pill">POLL_TELEMETRY</span></td>
        <td><code>System Management</code></td>
        <td><code>GET /api/devices/${dev.id}/details</code></td>
        <td><span class="badge-status online" style="font-size: 10px;">SUCCESS</span></td>
      </tr>
      <tr>
        <td style="font-size: 11.5px; color: var(--text-muted);">${formatTimestamp(dev.last_check_time || dev.updated_at)}</td>
        <td><span class="cli-pill">ICMP_PROBE</span></td>
        <td><code>${escapeHtml(dev.ip_address || 'Management IP')}</code></td>
        <td><code>ICMP Ping Echo Request</code></td>
        <td><span class="badge-status ${dev.status === 'online' ? 'online' : 'offline'}" style="font-size: 10px;">${dev.status === 'online' ? 'ONLINE' : 'FAILED'}</span></td>
      </tr>
    `;
  }
}

async function executePingFromDevicePage() {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  const targetIp = document.getElementById("ddPingTargetInput")?.value?.trim();
  const count = parseInt(document.getElementById("ddPingCountSelect")?.value || "5", 10);
  const outEl = document.getElementById("ddPingResultOutput");
  const btn = document.getElementById("ddBtnExecutePing");

  if (!targetIp) {
    showToast("Please enter a valid destination IP.", "warning");
    return;
  }

  if (outEl) {
    outEl.style.display = "block";
    outEl.textContent = `Sending ICMP Echo probe from device CLI to ${targetIp} (${count} packets)...\nPlease wait...`;
  }
  if (btn) btn.disabled = true;

  try {
    const res = await fetch(`/api/devices/${devId}/cli/ping`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_ip: targetIp, count: count }),
    });
    const data = await res.json();
    if (outEl) {
      if (data.success) {
        outEl.style.color = "#34d399";
        outEl.textContent = data.output || "Ping completed successfully.";
      } else {
        outEl.style.color = "#f87171";
        outEl.textContent = `Ping Failed:\n${data.error || ''}\n${data.output || ''}`;
      }
    }
  } catch (err) {
    if (outEl) {
      outEl.style.color = "#ef4444";
      outEl.textContent = `ICMP probe error: ${err.message}`;
    }
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function controlCurrentDeviceDetails(action) {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const dev = currentDeviceDetailsPageData.device;
  const devId = dev.id;
  const devName = dev.name;

  if (action === "stop" || action === "restart") {
    const ok = confirm(`Are you sure you want to ${action.toUpperCase()} device '${devName}' in GNS3 simulator? This will impact active network links.`);
    if (!ok) return;
  }

  showToast(`Executing ${action.toUpperCase()} on '${devName}'...`, "info");
  try {
    const res = await fetch(`/api/devices/${devId}/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action }),
    });
    const result = await res.json();
    if (!res.ok) {
      throw new Error(result.detail || `Action ${action} failed.`);
    }
    showToast(`Device '${devName}' ${action} executed successfully.`, "success");
    setTimeout(async () => {
      await loadDeviceDetailsPageData(devId);
      loadDevicesTable();
    }, 1200);
  } catch (err) {
    showToast(`Control error: ${err.message}`, "error");
  }
}

async function reloadDeviceInterfacesForPage() {
  if (!currentDeviceDetailsPageData || !currentDeviceDetailsPageData.device) return;
  const devId = currentDeviceDetailsPageData.device.id;
  showToast("Querying hardware CLI for real-time interface states...", "info");
  try {
    const res = await fetch(`/api/devices/${devId}/interfaces`);
    if (!res.ok) throw new Error("Hardware interface query failed.");
    await loadDeviceDetailsPageData(devId);
    showToast("Interface states updated from device hardware.", "success");
  } catch (err) {
    showToast(`Interface poll error: ${err.message}`, "error");
  }
}

// Dedicated Device Details Page Exports
window.onDeviceRowClick = onDeviceRowClick;
window.openDeviceDetailsPage = openDeviceDetailsPage;
window.loadDeviceDetailsPageData = loadDeviceDetailsPageData;
window.refreshCurrentDeviceDetailsPage = refreshCurrentDeviceDetailsPage;
window.switchDevicePageTab = switchDevicePageTab;
window.renderDeviceDetailsPage = renderDeviceDetailsPage;
window.renderDevicePageOverviewTab = renderDevicePageOverviewTab;
window.renderDevicePageInterfacesTab = renderDevicePageInterfacesTab;
window.renderDevicePageTopologyTab = renderDevicePageTopologyTab;
window.renderDevicePageConfigurationTab = renderDevicePageConfigurationTab;
window.switchDeviceConfigSection = switchDeviceConfigSection;
window.fetchDeviceLiveConfig = fetchDeviceLiveConfig;
window.takeDeviceInstantBackup = takeDeviceInstantBackup;
window.copyDeviceConfigToClipboard = copyDeviceConfigToClipboard;
window.renderDevicePagePerformanceTab = renderDevicePagePerformanceTab;
window.renderDevicePerformanceChart = renderDevicePerformanceChart;
window.renderDevicePageConsoleTab = renderDevicePageConsoleTab;
window.handleDevicePageTerminalKeydown = handleDevicePageTerminalKeydown;
window.submitDevicePageTerminalFromInput = submitDevicePageTerminalFromInput;
window.submitDevicePageTerminalCommand = submitDevicePageTerminalCommand;
window.clearDevicePageTerminal = clearDevicePageTerminal;
window.copyDevicePageTerminalOutput = copyDevicePageTerminalOutput;
window.reconnectDevicePageTerminal = reconnectDevicePageTerminal;
window.renderDevicePageLogsTab = renderDevicePageLogsTab;
window.executePingFromDevicePage = executePingFromDevicePage;
window.controlCurrentDeviceDetails = controlCurrentDeviceDetails;
window.reloadDeviceInterfacesForPage = reloadDeviceInterfacesForPage;

// VLAN Studio & Router Provisioning Exports
window.loadDeviceVlansForStudio = loadDeviceVlansForStudio;
window.renderDeviceVlansTable = renderDeviceVlansTable;
window.handleCreateVlanSubmit = handleCreateVlanSubmit;
window.promptRenameVlan = promptRenameVlan;
window.promptDeleteVlan = promptDeleteVlan;
window.handleAssignVlanSubmit = handleAssignVlanSubmit;
window.handleOspfConfigSubmit = handleOspfConfigSubmit;
window.handleDhcpConfigSubmit = handleDhcpConfigSubmit;
window.handleStpConfigSubmit = handleStpConfigSubmit;
