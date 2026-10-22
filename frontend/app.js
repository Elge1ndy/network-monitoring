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
      topology: "topologyView",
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
      topology: "topologyView",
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
    topologyView: "Network Topology Map",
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
      topologyView: "topology",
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
  } else if (currentActiveView === "topologyView") {
    loadTopologyData();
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
          <div style="display: flex; gap: 6px; align-items: center;">
            ${powerActionBtn}
            <button class="btn btn-secondary btn-sm" onclick="runSinglePingTest(${d.id})" title="Manual Ping Probe">
              🔍 Test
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
async function loadTopologyData() {
  try {
    const res = await fetch("/api/topology");
    if (!res.ok) throw new Error("Failed to load topology");
    const data = await res.json();
    devicesList = data.devices || [];
    topologyLinks = data.links || [];

    renderTopologyLinksTable(topologyLinks);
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

  // Draw Links
  topologyLinks.forEach((link) => {
    const p1 = nodePositions[link.source_device_id];
    const p2 = nodePositions[link.target_device_id];
    if (p1 && p2) {
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      ctx.strokeStyle = link.link_type === "gns3" ? "#0284c7" : "#475569";
      ctx.lineWidth = 2;
      ctx.setLineDash(link.link_type === "gns3" ? [5, 3] : []);
      ctx.stroke();
      ctx.setLineDash([]);

      // Draw label if available
      if (link.label) {
        const midX = (p1.x + p2.x) / 2;
        const midY = (p1.y + p2.y) / 2;
        ctx.fillStyle = "#94a3b8";
        ctx.font = "10px sans-serif";
        ctx.fillText(link.label, midX + 4, midY - 4);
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

function renderTopologyLinksTable(links) {
  const tbody = document.getElementById("topologyLinksTableBody");
  if (!links || links.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; color: var(--text-muted); padding: 16px;">
          No connection links defined yet. Click "Add Connection" to define links between monitored devices.
        </td>
      </tr>
    `;
    return;
  }

  let html = "";
  links.forEach((l) => {
    html += `
      <tr>
        <td><strong>${escapeHtml(l.source_name)}</strong> <code>(${escapeHtml(l.source_ip)})</code></td>
        <td><strong>${escapeHtml(l.target_name)}</strong> <code>(${escapeHtml(l.target_ip)})</code></td>
        <td><span class="badge-status ${l.link_type === 'gns3' ? 'online' : 'unknown'}">${escapeHtml(l.link_type)}</span></td>
        <td>${escapeHtml(l.label || "-")}</td>
        <td style="color: var(--text-muted);">${new Date(l.created_at).toLocaleDateString()}</td>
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
