/**
 * Network Fault Detection System - Frontend Application Logic
 * Vanilla JavaScript (No frameworks, lightweight, clean, fast)
 */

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

  // Start live bidirectional GNS3 sync polling (every 2.5 seconds)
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
    const hash = window.location.hash.replace("#", "");
    const map = {
      dashboard: "dashboardView",
      devices: "devicesView",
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
    const initialHash = window.location.hash.replace("#", "");
    const map = {
      dashboard: "dashboardView",
      devices: "devicesView",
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
  // Global buttons
  document.getElementById("btnCheckAll").addEventListener("click", checkAllDevices);
  document.getElementById("btnOpenAddModal").addEventListener("click", openAddDeviceModal);
  document.getElementById("btnNavImportGns3").addEventListener("click", openGns3ProjectImportModal);
  document.getElementById("btnDevicesImportGns3").addEventListener("click", openGns3ProjectImportModal);
  document.getElementById("btnModalRefreshProjects").addEventListener("click", populateModalGns3Projects);
  document.getElementById("modalGns3ProjectSelect").addEventListener("change", handleModalGns3ProjectChange);
  document.getElementById("formImportGns3Project").addEventListener("submit", handleImportGns3ProjectSubmit);

  // Forms
  document.getElementById("formAddDevice").addEventListener("submit", handleAddDeviceSubmit);
  document.getElementById("formEditDevice").addEventListener("submit", handleEditDeviceSubmit);
  document.getElementById("formAddLink").addEventListener("submit", handleAddLinkSubmit);
  document.getElementById("formImportGns3Node").addEventListener("submit", handleImportGns3NodeSubmit);
  document.getElementById("monitoringSettingsForm").addEventListener("submit", handleSaveMonitoringSettings);
  document.getElementById("gns3SettingsForm").addEventListener("submit", handleSaveGns3Settings);

  // Search filter in devices view
  document.getElementById("deviceSearchInput").addEventListener("input", filterDevicesTable);

  // History filters
  document.getElementById("btnApplyHistoryFilter").addEventListener("click", loadFaultHistoryTable);
  document.getElementById("btnResetHistoryFilter").addEventListener("click", () => {
    document.getElementById("historyFilterDevice").value = "";
    document.getElementById("historyFilterType").value = "all";
    document.getElementById("historyFilterStatus").value = "all";
    loadFaultHistoryTable();
  });

  // GNS3 Buttons
  document.getElementById("btnTestGns3Connection").addEventListener("click", testGns3Connection);
  document.getElementById("btnRefreshGns3Projects").addEventListener("click", loadGns3Projects);
  document.getElementById("gns3ProjectSelect").addEventListener("change", (e) => {
    selectedGns3ProjectId = e.target.value;
    if (selectedGns3ProjectId) {
      loadGns3Nodes(selectedGns3ProjectId);
    } else {
      document.getElementById("gns3NodesTableBody").innerHTML = `
        <tr><td colspan="5" style="text-align: center; color: var(--text-muted);">Select a project above to inspect nodes.</td></tr>
      `;
    }
  });

  // Topology buttons
  document.getElementById("btnOpenAddLinkModal").addEventListener("click", openAddLinkModal);
  document.getElementById("btnResetTopology").addEventListener("click", resetTopologyPositions);
  document.getElementById("btnImportGns3Links").addEventListener("click", importGns3TopologyLinks);

  // GNS3 Live Sync & Power buttons
  const btnSyncNow = document.getElementById("btnSyncNow");
  if (btnSyncNow) btnSyncNow.addEventListener("click", triggerManualGns3Sync);

  const btnStartAll = document.getElementById("btnStartAllGns3");
  if (btnStartAll) btnStartAll.addEventListener("click", () => controlAllDevicesPower("start"));

  const btnStopAll = document.getElementById("btnStopAllGns3");
  if (btnStopAll) btnStopAll.addEventListener("click", () => controlAllDevicesPower("stop"));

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

    // 6. Latency Chart
    renderLatencyChart(data.devices || []);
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

    html += `
      <tr>
        <td><strong>${escapeHtml(d.name)}</strong></td>
        <td><code>${escapeHtml(d.ip_address)}</code></td>
        <td>${escapeHtml(d.device_type)}</td>
        <td>
          <span class="badge-status ${statusClass}">
            <span class="legend-dot ${statusClass}"></span> ${statusClass}
          </span>
        </td>
        <td><code>${latencyText}</code></td>
        <td style="color: var(--text-muted);">${lastCheckFormatted}</td>
        <td>
          <button class="btn btn-secondary btn-sm" onclick="runSinglePingTest(${d.id})">
            🔍 Test Now
          </button>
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

function renderLatencyChart(devices) {
  const canvas = document.getElementById("latencyChart");
  if (!canvas) return;

  // Filter devices with valid ping response time
  const pingedDevices = devices.filter((d) => d.status === "online" && d.last_response_time_ms !== null);

  const labels = pingedDevices.map((d) => d.name);
  const dataValues = pingedDevices.map((d) => d.last_response_time_ms);
  const backgroundColors = dataValues.map((v) => (v > 100 ? "rgba(245, 158, 11, 0.7)" : "rgba(16, 185, 129, 0.7)"));

  if (!window.Chart) {
    // Chart.js not loaded or offline fallback
    return;
  }

  if (latencyChartInstance) {
    latencyChartInstance.data.labels = labels;
    latencyChartInstance.data.datasets[0].data = dataValues;
    latencyChartInstance.data.datasets[0].backgroundColor = backgroundColors;
    latencyChartInstance.update();
  } else {
    const ctx = canvas.getContext("2d");
    latencyChartInstance = new Chart(ctx, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Latency (ms)",
            data: dataValues,
            backgroundColor: backgroundColors,
            borderColor: "rgba(255, 255, 255, 0.2)",
            borderWidth: 1,
            borderRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (context) => ` ${context.raw} ms round-trip`,
            },
          },
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: "rgba(255, 255, 255, 0.05)" },
            ticks: { color: "#94a3b8" },
            title: { display: true, text: "Milliseconds (ms)", color: "#94a3b8" },
          },
          x: {
            grid: { display: false },
            ticks: { color: "#cbd5e1" },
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
      ? `<button class="btn btn-secondary btn-sm btn-power-stop" onclick="toggleDevicePower(${d.id}, 'stop')" title="Stop node in GNS3 simulator">⏹ Stop</button>`
      : `<button class="btn btn-secondary btn-sm btn-power-start" onclick="toggleDevicePower(${d.id}, 'start')" title="Start node in GNS3 simulator">▶ Start</button>`;

    html += `
      <tr>
        <td><strong>${escapeHtml(d.name)}</strong></td>
        <td><code>${escapeHtml(d.ip_address)}</code></td>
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
            <button class="btn btn-secondary btn-sm" onclick="openDeviceControlModal(${d.id})" title="Device Lifecycle Control (Start/Stop/Restart/Suspend)">
              🎮 Control
            </button>
            <button class="btn btn-secondary btn-sm" onclick="openCliTerminalModal(${d.id})" title="Safe Diagnostic CLI Terminal">
              💻 CLI
            </button>
            <button class="btn btn-secondary btn-sm" onclick="openInterfacesModal(${d.id})" title="Manage Network Interfaces">
              🔌 Ports
            </button>
            <button class="btn btn-secondary btn-sm" onclick="runSinglePingTest(${d.id})" title="Manual Ping Reachability Probe">
              🔍 Ping
            </button>
            <button class="btn btn-secondary btn-sm" onclick="openConnectionModal(${d.id})" title="Connection Credentials & Platform Driver">
              ⚙️
            </button>
            <button class="btn btn-secondary btn-sm" onclick="openEditDeviceModal(${d.id})" title="Edit Device Details">
              ✏️
            </button>
            <button class="btn btn-danger btn-sm" onclick="confirmDeleteDevice(${d.id}, '${escapeHtml(d.name)}')" title="Delete Device">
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

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to update device");
    }

    closeModal("modalEditDevice");
    showToast("Device updated successfully!", "success");
    loadDevicesTable();
    loadAllDashboardData();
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

    document.getElementById("pingModalLatency").textContent =
      data.response_time_ms !== null ? `${data.response_time_ms} ms` : "No reply (Timed Out)";
    document.getElementById("pingModalLoss").textContent = `${data.packet_loss_pct}% loss`;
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
let cachedLinkStatuses = [];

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

    renderTopologyLinksTable(topologyLinks, cachedLinkStatuses);
    initTopologyPositions(devicesList);
    drawTopology();
  } catch (err) {
    console.error("Topology error:", err);
  }
}

function initTopologyPositions(devices) {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;

  const width = canvas.width;
  const height = canvas.height;
  const centerX = width / 2;
  const centerY = height / 2;
  const radius = Math.min(width, height) / 3;

  devices.forEach((dev, idx) => {
    if (!nodePositions[dev.id]) {
      // Place in circular layout initially
      const angle = (idx / devices.length) * 2 * Math.PI;
      nodePositions[dev.id] = {
        x: Math.round(centerX + radius * Math.cos(angle)),
        y: Math.round(centerY + radius * Math.sin(angle)),
      };
    }
  });
}

function resetTopologyPositions() {
  nodePositions = {};
  initTopologyPositions(devicesList);
  drawTopology();
  showToast("Topology positions reset to circle.", "info");
}

function drawTopology() {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const linkHealthMap = {};
  cachedLinkStatuses.forEach((ls) => {
    if (ls.topology_link_id) linkHealthMap[ls.topology_link_id] = ls;
    linkHealthMap[`${ls.source_device_id}_${ls.target_device_id}`] = ls;
    linkHealthMap[`${ls.target_device_id}_${ls.source_device_id}`] = ls;
  });

  // Draw Links with real GNS3 vs Manual visual distinction and Port Labels
  topologyLinks.forEach((link) => {
    const p1 = nodePositions[link.source_device_id];
    const p2 = nodePositions[link.target_device_id];
    if (p1 && p2) {
      const isManual = link.is_manual === 1;
      const health = linkHealthMap[link.id] || linkHealthMap[`${link.source_device_id}_${link.target_device_id}`];
      const isFailed = health && health.status === "failed";

      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);

      if (isFailed) {
        ctx.strokeStyle = "#ef4444";
        ctx.lineWidth = 3.5;
        ctx.setLineDash([8, 4]);
      } else {
        ctx.strokeStyle = isManual ? "#f59e0b" : "#10b981";
        ctx.lineWidth = isManual ? 2 : 2.5;
        ctx.setLineDash(isManual ? [6, 4] : []);
      }

      ctx.stroke();
      ctx.setLineDash([]);

      // Draw port labels at link endpoints
      if (link.source_port_label) {
        const sX = p1.x + (p2.x - p1.x) * 0.28;
        const sY = p1.y + (p2.y - p1.y) * 0.28;
        ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
        ctx.fillRect(sX - 16, sY - 9, 32, 16);
        ctx.strokeStyle = isFailed ? "#ef4444" : (isManual ? "#f59e0b" : "#10b981");
        ctx.strokeRect(sX - 16, sY - 9, 32, 16);
        ctx.fillStyle = isFailed ? "#ef4444" : (isManual ? "#fbbf24" : "#38bdf8");
        ctx.font = "bold 9px monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(link.source_port_label, sX, sY);
      }

      if (link.target_port_label) {
        const tX = p1.x + (p2.x - p1.x) * 0.72;
        const tY = p1.y + (p2.y - p1.y) * 0.72;
        ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
        ctx.fillRect(tX - 16, tY - 9, 32, 16);
        ctx.strokeStyle = isFailed ? "#ef4444" : (isManual ? "#f59e0b" : "#10b981");
        ctx.strokeRect(tX - 16, tY - 9, 32, 16);
        ctx.fillStyle = isFailed ? "#ef4444" : (isManual ? "#fbbf24" : "#38bdf8");
        ctx.font = "bold 9px monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(link.target_port_label, tX, tY);
      }

      // Draw midpoint badge (Origin / Label / Health)
      const midX = (p1.x + p2.x) / 2;
      const midY = (p1.y + p2.y) / 2;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      if (isFailed) {
        ctx.fillStyle = "#ef4444";
        ctx.font = "bold 10px sans-serif";
        ctx.fillText("⚠️ [LINK FAILED]", midX, midY - 8);
      } else {
        ctx.fillStyle = isManual ? "#fbbf24" : "#10b981";
        ctx.font = "9px sans-serif";
        const originTag = isManual ? "[Manual]" : "[Active Link]";
        const fullLabel = link.label ? `${link.label} ${originTag}` : originTag;
        ctx.fillText(fullLabel, midX, midY - 6);
      }
    }
  });

  // Draw Nodes
  devicesList.forEach((dev) => {
    const pos = nodePositions[dev.id];
    if (!pos) return;

    const status = dev.status || "unknown";
    let nodeColor = "#64748b"; // unknown
    let borderColor = "#475569";

    if (status === "online") {
      nodeColor = "#10b981";
      borderColor = "#059669";
    } else if (status === "offline") {
      nodeColor = "#ef4444";
      borderColor = "#dc2626";
    }

    // Outer glow for online
    if (status === "online") {
      ctx.beginPath();
      ctx.arc(pos.x, pos.y, 24, 0, 2 * Math.PI);
      ctx.fillStyle = "rgba(16, 185, 129, 0.15)";
      ctx.fill();
    }

    // Node body
    ctx.beginPath();
    ctx.arc(pos.x, pos.y, 18, 0, 2 * Math.PI);
    ctx.fillStyle = "#1e293b";
    ctx.fill();
    ctx.strokeStyle = nodeColor;
    ctx.lineWidth = 3;
    ctx.stroke();

    // Small GNS3 Power Status Indicator (top-right of node circle)
    const isStarted = (dev.power_state || "").toLowerCase() === "started";
    ctx.beginPath();
    ctx.arc(pos.x + 12, pos.y - 12, 5, 0, 2 * Math.PI);
    ctx.fillStyle = isStarted ? "#10b981" : "#64748b";
    ctx.fill();
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Node device icon/symbol
    ctx.fillStyle = "#ffffff";
    ctx.font = "12px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    let iconText = "🖥️";
    if (dev.device_type === "Router") iconText = "🔀";
    else if (dev.device_type === "Switch") iconText = "⚡";
    else if (dev.device_type === "Server") iconText = "🗄️";

    ctx.fillText(iconText, pos.x, pos.y);

    // Node Labels
    ctx.font = "bold 12px sans-serif";
    ctx.fillStyle = "#f8fafc";
    ctx.fillText(dev.name, pos.x, pos.y + 32);

    ctx.font = "11px monospace";
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(dev.ip_address, pos.x, pos.y + 46);
  });
}

// Drag and drop interaction on Topology Canvas
let draggedNodeId = null;
let dragOffset = { x: 0, y: 0 };

function setupTopologyCanvasInteractions() {
  const canvas = document.getElementById("topologyCanvas");
  if (!canvas) return;

  function getNodeAtCoords(x, y) {
    for (const dev of devicesList) {
      const pos = nodePositions[dev.id];
      if (pos) {
        const dist = Math.hypot(pos.x - x, pos.y - y);
        if (dist <= 24) return dev.id;
      }
    }
    return null;
  }

  canvas.addEventListener("mousedown", (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const hitId = getNodeAtCoords(x, y);
    if (hitId !== null) {
      draggedNodeId = hitId;
      dragOffset.x = nodePositions[hitId].x - x;
      dragOffset.y = nodePositions[hitId].y - y;
    }
  });

  canvas.addEventListener("mousemove", (e) => {
    if (draggedNodeId !== null) {
      const rect = canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;

      nodePositions[draggedNodeId] = {
        x: Math.max(30, Math.min(canvas.width - 30, x + dragOffset.x)),
        y: Math.max(30, Math.min(canvas.height - 40, y + dragOffset.y)),
      };
      drawTopology();
    }
  });

  window.addEventListener("mouseup", () => {
    draggedNodeId = null;
  });
}

function renderTopologyLinksTable(links, linkHealthList = []) {
  const tbody = document.getElementById("topologyLinksTableBody");
  if (!links || links.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="9" style="text-align: center; color: var(--text-muted); padding: 16px;">
          No connection links defined yet. Click "Add Connection" or "Import from GNS3" to define links between monitored devices.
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
    const isFailed = health && health.status === "failed";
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
        <td style="color: var(--text-muted); font-size: 11px;">${new Date(l.created_at).toLocaleDateString()}</td>
        <td>
          <button class="btn btn-danger btn-sm" onclick="deleteTopologyLink(${l.id})">🗑️ Delete</button>
        </td>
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

  srcSelect.innerHTML = optionsHtml;
  tgtSelect.innerHTML = optionsHtml;
  document.getElementById("formAddLink").reset();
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
            <button class="btn btn-secondary btn-sm" onclick="manuallyResolveAlert(${f.id})">
              ✅ Resolve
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

    document.getElementById("settingGns3Url").value = settings.gns3_url || "http://127.0.0.1:3080";
    document.getElementById("settingGns3User").value = settings.gns3_username || "admin";
    document.getElementById("settingGns3Pass").value = settings.gns3_password || "admin";

    // Auto-test GNS3 connection in background to show status badge
    testGns3Connection();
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
      html += `<option value="${p.project_id}">${escapeHtml(p.name)} (${p.status})</option>`;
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
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--status-offline);">${err.message}</td></tr>`;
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
      html += `<option value="${p.project_id}">${escapeHtml(p.name)} (${p.status})</option>`;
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
                   value="${defaultIp}" required style="padding: 4px 8px; font-size: 12px; width: 160px;">
          </td>
        </tr>
      `;
    });

    tbody.innerHTML = html;
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="3" style="text-align: center; color: var(--status-offline); padding: 14px;">${err.message}</td></tr>`;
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

// ==========================================
// GNS3 LIVE BIDIRECTIONAL SYNC ENGINE
// ==========================================
function startGns3SyncPolling() {
  pollGns3SyncStatus();
  if (gns3SyncPollTimer) clearInterval(gns3SyncPollTimer);
  gns3SyncPollTimer = setInterval(pollGns3SyncStatus, 2500);
}

async function pollGns3SyncStatus() {
  if (isSyncingGns3) return;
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
        showToast(`⚡ GNS3 Sync: ${latest.message}`, "info");
      }
    }

    lastGns3SyncVersion = status.sync_version;
  } catch (err) {
    // Background polling silently catches network drops
  }
}

async function triggerManualGns3Sync() {
  const btn = document.getElementById("btnSyncNow");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = "⏳ Syncing...";
  }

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
    resultBanner.innerHTML = `⏳ Executing <strong>${action}</strong> and verifying state with GNS3...`;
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

  const tbody = document.getElementById("interfacesTableBody");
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

    document.getElementById("diagPingAvgRtt").textContent = data.avg_rtt_ms !== null ? `${data.avg_rtt_ms} ms` : "-";
    document.getElementById("diagPingLoss").textContent = `${data.packet_loss_percent}%`;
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

async function loadInterfacesData() {
  try {
    const res = await fetch("/api/interfaces/status");
    if (!res.ok) throw new Error("Failed to load interfaces telemetry");
    allCachedInterfaces = await res.json();
    renderInterfacesTable(allCachedInterfaces);
    loadInterfaceHistory();
  } catch (err) {
    console.error("Interface telemetry error:", err);
  }
}

function renderInterfacesTable(interfaces) {
  const tbody = document.getElementById("interfacesTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";
  const countEl = document.getElementById("interfacesTotalCount");
  if (countEl) countEl.textContent = interfaces.length;

  if (interfaces.length === 0) {
    tbody.innerHTML = `<tr><td colspan="10" style="text-align: center; color: var(--text-muted); padding: 24px;">No interface telemetry recorded yet. Click "Poll Interfaces Now".</td></tr>`;
    return;
  }

  interfaces.forEach((iface) => {
    const tr = document.createElement("tr");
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
    const errClass = (inErr > 0 || outErr > 0) ? "style='color: #ef4444; font-weight: bold;'" : "";

    tr.innerHTML = `
      <td><strong>${escapeHtml(iface.device_name || "-")}</strong></td>
      <td><code>${escapeHtml(iface.interface_name)}</code></td>
      <td>${escapeHtml(iface.ip_address || "unassigned")}</td>
      <td><span style="font-family: monospace; font-size: 11px; color: #94a3b8;">${escapeHtml(iface.mac_address || "-")}</span></td>
      <td>${adminBadge}</td>
      <td>${operBadge}</td>
      <td>${escapeHtml(iface.speed || "auto")} / ${escapeHtml(iface.duplex || "auto")}</td>
      <td ${errClass}>${inErr}</td>
      <td ${errClass}>${outErr}</td>
      <td style="font-size: 11px; color: var(--text-muted);">${formatTimestamp(iface.last_change || iface.updated_at)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function filterInterfacesTable() {
  const query = (document.getElementById("interfaceSearchInput").value || "").toLowerCase().trim();
  const statusFilter = document.getElementById("interfaceStatusFilter").value;

  const filtered = allCachedInterfaces.filter((i) => {
    const matchQuery = !query ||
      (i.device_name && i.device_name.toLowerCase().includes(query)) ||
      (i.interface_name && i.interface_name.toLowerCase().includes(query)) ||
      (i.ip_address && i.ip_address.includes(query));

    const oper = (i.oper_status || "down").toLowerCase();
    const admin = (i.admin_status || "up").toLowerCase();

    let matchStatus = true;
    if (statusFilter === "up") matchStatus = (oper === "up");
    else if (statusFilter === "down") matchStatus = (oper === "down" && !admin.includes("down"));
    else if (statusFilter === "administratively down") matchStatus = admin.includes("down");

    return matchQuery && matchStatus;
  });

  renderInterfacesTable(filtered);
}

async function pollInterfacesNow() {
  const btn = document.getElementById("btnPollInterfaces");
  if (btn) btn.disabled = true;
  showToast("Polling interface states across devices...", "info");
  try {
    const res = await fetch("/api/interfaces/poll", { method: "POST" });
    if (!res.ok) throw new Error("Interface poll failed");
    showToast("Interfaces polled successfully.", "success");
    await loadInterfacesData();
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function loadInterfaceHistory() {
  try {
    const res = await fetch("/api/devices/13/interfaces/history?limit=30");
    if (!res.ok) return;
    const history = await res.json();
    const tbody = document.getElementById("interfaceHistoryTableBody");
    if (!tbody) return;
    tbody.innerHTML = "";

    if (history.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 16px;">No state transition events recorded.</td></tr>`;
      return;
    }

    history.forEach((h) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td style="font-size: 11px;">${formatTimestamp(h.timestamp)}</td>
        <td><strong>${escapeHtml(h.device_name || "-")}</strong></td>
        <td><code>${escapeHtml(h.interface_name)}</code></td>
        <td><span class="badge-status ${h.oper_status === 'up' ? 'online' : 'offline'}">${h.oper_status.toUpperCase()}</span></td>
        <td>${escapeHtml(h.admin_status.toUpperCase())}</td>
        <td style="font-size: 11px; color: #cbd5e1;">${escapeHtml(h.details || "-")}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error("Interface history error:", err);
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
    const symptoms = Array.isArray(inc.related_symptoms) ? inc.related_symptoms : [];
    const evidence = Array.isArray(inc.evidence) ? inc.evidence : [];
    const confPct = Math.round((inc.confidence_score || 0.95) * 100);

    let affectedBadges = affected.map(a => `<span class="badge-oper-down" style="margin: 2px;">🖥️ ${escapeHtml(a)}</span>`).join("");
    let symptomsList = symptoms.map(s => `<li>${escapeHtml(s)}</li>`).join("");
    let evidenceList = evidence.map(e => `<li>${escapeHtml(e)}</li>`).join("");

    card.innerHTML = `
      <div class="rca-header">
        <div class="rca-title">
          <span>⚠️</span>
          <span>ROOT CAUSE: ${escapeHtml(inc.title)}</span>
        </div>
        <div class="rca-confidence-badge">${confPct}% Confidence</div>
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
          <h5>Related Symptoms Grouped (${symptoms.length})</h5>
          <ul>${symptomsList || '<li>Outage detected on downstream path</li>'}</ul>
        </div>
        <div class="rca-box">
          <h5>Corroborating Evidence (${evidence.length})</h5>
          <ul>${evidenceList}</ul>
        </div>
      </div>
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
    let stateBadge = `<span class="badge-oper-up">${state}</span>`;
    if (state.includes("DOWN") || state.includes("INIT")) {
      stateBadge = `<span class="badge-oper-down">${state}</span>`;
    }

    tr.innerHTML = `
      <td><strong>${escapeHtml(n.device_name || "-")}</strong></td>
      <td><code>${escapeHtml(n.neighbor_id)}</code></td>
      <td>${escapeHtml(n.neighbor_ip)}</td>
      <td><code>${escapeHtml(n.local_interface)}</code></td>
      <td>${stateBadge}</td>
      <td>${n.priority}</td>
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
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 16px;">No routing table entries for ${devName}.</td></tr>`;
    return;
  }

  devData.routes.forEach((r) => {
    const tr = document.createElement("tr");
    const proto = r.protocol || "Connected";
    let protoBadge = `<span class="badge-link-manual">${proto}</span>`;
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

    const isSupp = m.supported !== false && m.cpu_utilization_pct !== null;
    const cpu = isSupp ? m.cpu_utilization_pct : null;
    const mem = isSupp ? m.memory_utilization_pct : null;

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
          <strong>${isSupp ? mem.toFixed(1) + '%' : 'N/A'}</strong>
        </div>
        <div class="perf-bar-track">
          <div class="perf-bar-fill ${memBarClass}" style="width: ${isSupp ? Math.min(mem, 100) : 0}%;"></div>
        </div>
      </div>

      <div style="display: flex; justify-content: space-between; font-size: 11px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border-color); color: var(--text-muted);">
        <span>Errors: <strong style="${(m.in_errors_total || 0) > 0 ? 'color: #ef4444;' : 'color: #10b981;'}">${(m.in_errors_total || 0) + (m.out_errors_total || 0)}</strong></span>
        <span>Bandwidth: <strong style="color: #38bdf8;">${(m.bandwidth_in_kbps || 0).toFixed(1)} kbps</strong></span>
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
    const [sysRes, trapRes] = await Promise.all([
      fetch(`/api/syslog/messages?limit=60${currentSyslogSeverityFilter !== 'ALL' ? '&severity=' + currentSyslogSeverityFilter : ''}`),
      fetch("/api/snmp/traps?limit=30")
    ]);

    const sysMsgs = sysRes.ok ? await sysRes.json() : [];
    const traps = trapRes.ok ? await trapRes.json() : [];

    renderSyslogTable(sysMsgs);
    renderSnmpTrapsTable(traps);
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
      <td><span class="${sevClass}">${sev}</span></td>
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

// ==========================================
// FEATURE 7: LAYER 2 VLAN, STP & DUPLEX
// ==========================================
async function loadL2Data() {
  try {
    const [l2Res, dupRes] = await Promise.all([
      fetch("/api/l2/vlan-stp"),
      fetch("/api/l2/duplex-mismatches")
    ]);

    const l2Data = l2Res.ok ? await l2Res.json() : [];
    const mismatches = dupRes.ok ? await dupRes.json() : [];

    renderDuplexMismatches(mismatches);
    renderVlans(l2Data.filter(d => d.data_type === "vlan"));
    renderSTP(l2Data.filter(d => d.data_type === "stp"));
  } catch (err) {
    console.error("L2 load error:", err);
  }
}

function renderDuplexMismatches(mismatches) {
  const banner = document.getElementById("duplexMismatchBanner");
  if (!banner) return;

  if (mismatches.length === 0) {
    banner.style.display = "none";
    return;
  }

  banner.style.display = "flex";
  let itemsHtml = mismatches.map(m => `
    <div>
      ⚠️ <strong>Duplex Mismatch:</strong>
      ${escapeHtml(m.source_device)} (<code>${escapeHtml(m.source_interface)}</code>: ${m.source_duplex})
      is linked to
      ${escapeHtml(m.target_device)} (<code>${escapeHtml(m.target_interface)}</code>: ${m.target_duplex}).
      <em>(May induce packet drops and latency spikes)</em>
    </div>
  `).join("<br>");

  banner.className = "mismatch-banner";
  banner.innerHTML = itemsHtml;
}

function renderVlans(vlanRows) {
  const tbody = document.getElementById("vlanTableBody");
  if (!tbody) return;
  tbody.innerHTML = "";

  let totalVlans = 0;
  vlanRows.forEach((row) => {
    const vlans = Array.isArray(row.data) ? row.data : [];
    vlans.forEach((v) => {
      totalVlans++;
      const tr = document.createElement("tr");
      const portsStr = Array.isArray(v.ports) ? v.ports.join(", ") : (v.ports || "None");
      tr.innerHTML = `
        <td><strong>${escapeHtml(row.device_name)}</strong></td>
        <td><code>${v.vlan_id}</code></td>
        <td><strong>${escapeHtml(v.name)}</strong></td>
        <td><span class="badge-status online">${escapeHtml(v.status.toUpperCase())}</span></td>
        <td style="font-size: 11px; color: #cbd5e1;">${escapeHtml(portsStr || "None assigned")}</td>
      `;
      tbody.appendChild(tr);
    });
  });

  if (totalVlans === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 16px;">No VLANs mapped. Click "Poll Layer 2 Now".</td></tr>`;
  }
}

function renderSTP(stpRows) {
  const container = document.getElementById("stpContainer");
  if (!container) return;
  container.innerHTML = "";

  if (stpRows.length === 0) {
    container.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 20px;">No Spanning-Tree topology records. Click "Poll Layer 2 Now".</div>`;
    return;
  }

  stpRows.forEach((row) => {
    const stp = row.data || {};
    const ports = Array.isArray(stp.ports) ? stp.ports : [];

    let portRows = ports.map(p => `
      <tr>
        <td><code>${escapeHtml(p.interface)}</code></td>
        <td>${escapeHtml(p.role || "-")}</td>
        <td><span class="badge-oper-${p.state === 'FWD' ? 'up' : 'down'}">${escapeHtml(p.state)}</span></td>
        <td>${p.cost}</td>
        <td>${p.priority}</td>
        <td><code>${escapeHtml(p.port_id)}</code></td>
      </tr>
    `).join("");

    const card = document.createElement("div");
    card.style.background = "var(--bg-secondary)";
    card.style.border = "1px solid var(--border-color)";
    card.style.borderRadius = "var(--radius-md)";
    card.style.padding = "16px";
    card.style.marginBottom = "16px";

    card.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
        <h4 style="color: #fff; font-size: 15px;">🌳 Switch: ${escapeHtml(row.device_name)}</h4>
        <span class="${stp.is_root ? 'badge-oper-up' : 'badge-link-gns3'}">
          ${stp.is_root ? '⭐ ROOT BRIDGE' : 'Non-Root Bridge'}
        </span>
      </div>
      <div style="display: flex; gap: 16px; font-size: 12px; margin-bottom: 12px; color: var(--text-muted);">
        <span>Root Priority: <strong style="color: #fff;">${stp.root_priority || 32768}</strong></span>
        <span>Root MAC: <strong style="color: #38bdf8;">${escapeHtml(stp.root_mac || "-")}</strong></span>
      </div>
      <div class="table-responsive">
        <table class="data-table" style="font-size: 11px;">
          <thead>
            <tr>
              <th>Interface</th>
              <th>Role</th>
              <th>State</th>
              <th>Cost</th>
              <th>Priority</th>
              <th>Port ID</th>
            </tr>
          </thead>
          <tbody>${portRows || '<tr><td colspan="6">No ports mapped</td></tr>'}</tbody>
        </table>
      </div>
    `;
    container.appendChild(card);
  });
}

async function pollL2Now() {
  showToast("Polling Cisco EtherSwitch VLANs, STP states, and checking Duplex...", "info");
  try {
    const res = await fetch("/api/l2/poll", { method: "POST" });
    if (!res.ok) throw new Error("L2 poll failed");
    showToast("Layer 2 telemetry updated.", "success");
    await loadL2Data();
  } catch (err) {
    showToast(err.message, "error");
  }
}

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

            card.innerHTML = `
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <div>
                  <span class="badge-status critical" style="margin-right: 8px;">${escapeHtml(r.fault_type)}</span>
                  <strong style="color: #fff; font-size: 15px;">Device: ${escapeHtml(r.device_name)} ${r.interface_name ? '(' + escapeHtml(r.interface_name) + ')' : ''}</strong>
                </div>
                <span class="cli-pill badge-warning">Requires Operator Approval</span>
              </div>
              <div style="font-size: 13px; color: var(--text-color); margin-bottom: 6px;">
                <strong>Root Cause:</strong> ${escapeHtml(r.root_cause)}
              </div>
              <div style="font-size: 12px; color: var(--text-muted); margin-bottom: 12px;">
                <strong>Explanation:</strong> ${escapeHtml(r.explanation)}
              </div>

              <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: #38bdf8; display: block; margin-bottom: 4px;">Proposed Cisco IOS Commands:</label>
              <pre style="background: #020617; border: 1px solid var(--border-color); border-radius: var(--radius-sm); padding: 12px; font-family: monospace; font-size: 12px; color: #34d399; margin-bottom: 12px; overflow-x: auto;">${escapeHtml(r.proposed_commands)}</pre>

              <div style="font-size: 12px; color: #94a3b8; margin-bottom: 16px;">
                🎯 <strong>Expected Outcome:</strong> ${escapeHtml(r.expected_outcome)}
              </div>

              <div style="display: flex; gap: 12px; justify-content: flex-end;">
                <button class="btn btn-secondary btn-sm" onclick="handleRejectRecovery(${r.id})">
                  ❌ Reject Action
                </button>
                <button class="btn btn-primary btn-sm" onclick="handleApproveRecovery(${r.id})" style="background: #10b981; border-color: #10b981;">
                  ✅ Approve & Execute Recovery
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
              ${sev} IMPACT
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


