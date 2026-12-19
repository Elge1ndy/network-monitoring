import os

DIAGRAMS_DIR = os.path.abspath("docs/diagrams")
os.makedirs(DIAGRAMS_DIR, exist_ok=True)

# -------------------------------------------------------------
# 1. Multi-Tier System Architecture (Realistic Modern Enterprise)
# -------------------------------------------------------------
svg_01_arch = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 780" width="100%" height="100%">
  <defs>
    <linearGradient id="gradTop" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0284c7"/>
      <stop offset="100%" stop-color="#0369a1"/>
    </linearGradient>
    <linearGradient id="gradMid" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <linearGradient id="gradBot" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#334155"/>
      <stop offset="100%" stop-color="#1e293b"/>
    </linearGradient>
    <filter id="shadow" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#000" flood-opacity="0.12"/>
    </filter>
    <marker id="arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#10b981"/>
    </marker>
  </defs>

  <!-- Canvas Background -->
  <rect width="1050" height="780" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Main Header -->
  <rect x="25" y="20" width="1000" height="50" rx="6" fill="#0f172a"/>
  <text x="525" y="52" fill="#ffffff" font-size="20" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle" letter-spacing="0.5">
    Figure 4.1: NetFault NOC Multi-Tier System Architecture &amp; Component Interconnects
  </text>

  <!-- ================= TIER 1: PRESENTATION ================= -->
  <rect x="35" y="85" width="980" height="175" rx="8" fill="#ffffff" stroke="#0284c7" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="35" y="85" width="980" height="34" rx="6" fill="url(#gradTop)"/>
  <text x="55" y="108" fill="#ffffff" font-size="14" font-weight="bold" font-family="Segoe UI, Arial">
    1. PRESENTATION TIER — Single-Page Web Client (Browser Dashboard UI)
  </text>
  <text x="980" y="108" fill="#e0f2fe" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="end">
    Vanilla HTML5 / Modern CSS / ES6 JavaScript (Zero Framework Overhead)
  </text>

  <!-- Module 1.1 -->
  <rect x="55" y="132" width="220" height="110" rx="6" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1.5"/>
  <rect x="55" y="132" width="220" height="26" rx="4" fill="#0284c7"/>
  <text x="165" y="150" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Topology Graph Canvas</text>
  <text x="65" y="174" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• HTML5 Dynamic Force Canvas</text>
  <text x="65" y="192" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Live Link Health (Green/Red)</text>
  <text x="65" y="210" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Real-time Node Drag &amp; Coords</text>
  <text x="65" y="228" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">Sub-second Visual Rerendering</text>

  <!-- Module 1.2 -->
  <rect x="295" y="132" width="220" height="110" rx="6" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1.5"/>
  <rect x="295" y="132" width="220" height="26" rx="4" fill="#0284c7"/>
  <text x="405" y="150" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">NOC Telemetry Dashboard</text>
  <text x="305" y="174" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Real-time Host Ping Latency</text>
  <text x="305" y="192" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Interface Oper/Admin Metrics</text>
  <text x="305" y="210" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Filterable Active Faults Feed</text>
  <text x="305" y="228" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">Auto-refresh every 8000 ms</text>

  <!-- Module 1.3 -->
  <rect x="535" y="132" width="220" height="110" rx="6" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1.5"/>
  <rect x="535" y="132" width="220" height="26" rx="4" fill="#0284c7"/>
  <text x="645" y="150" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Cisco Provisioning Studios</text>
  <text x="545" y="174" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• VLAN Studio (802.1Q create/map)</text>
  <text x="545" y="192" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• STP Root Priority Controller</text>
  <text x="545" y="210" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• OSPF Area &amp; DHCP Scopes</text>
  <text x="545" y="228" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">Live CLI Hardware Verification</text>

  <!-- Module 1.4 -->
  <rect x="775" y="132" width="220" height="110" rx="6" fill="#f0fdf4" stroke="#bbf7d0" stroke-width="1.5"/>
  <rect x="775" y="132" width="220" height="26" rx="4" fill="#10b981"/>
  <text x="885" y="150" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">In-Memory Cache &amp; Shell</text>
  <text x="785" y="174" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• deviceConfigCache Object</text>
  <text x="785" y="192" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Instant Zero-Reload Tab Switch</text>
  <text x="785" y="210" fill="#334155" font-size="10.5" font-family="Segoe UI, Arial">• Web Serial Diagnostic Terminal</text>
  <text x="785" y="228" fill="#15803d" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">Zero-Jitter Persistent UI</text>

  <!-- Link Tier 1 -> Tier 2 -->
  <line x1="280" y1="260" x2="280" y2="300" stroke="#0284c7" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#arrow)"/>
  <text x="290" y="285" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">HTTP REST /api/*</text>

  <line x1="780" y1="260" x2="780" y2="300" stroke="#10b981" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#arrowGreen)"/>
  <text x="790" y="285" fill="#15803d" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">JSON Status &amp; Telemetry</text>

  <!-- ================= TIER 2: APPLICATION LOGIC ================= -->
  <rect x="35" y="300" width="980" height="230" rx="8" fill="#ffffff" stroke="#1e293b" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="35" y="300" width="980" height="34" rx="6" fill="url(#gradMid)"/>
  <text x="55" y="323" fill="#ffffff" font-size="14" font-weight="bold" font-family="Segoe UI, Arial">
    2. APPLICATION &amp; LOGIC TIER — FastAPI Asynchronous Engine Core (Python 3.11 / Port 8000)
  </text>
  <text x="980" y="323" fill="#94a3b8" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="end">
    High-Concurrency Non-Blocking ASGI Microservices
  </text>

  <!-- Engine 2.1 -->
  <rect x="55" y="348" width="215" height="165" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="55" y="348" width="215" height="26" rx="4" fill="#334155"/>
  <text x="162" y="366" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">API Gateways &amp; Routers</text>
  <text x="65" y="392" fill="#0f172a" font-size="10" font-family="Consolas, monospace">/api/devices (Profiles)</text>
  <text x="65" y="412" fill="#0f172a" font-size="10" font-family="Consolas, monospace">/api/topology (Links)</text>
  <text x="65" y="432" fill="#0f172a" font-size="10" font-family="Consolas, monospace">/api/cli/exec (Protected)</text>
  <text x="65" y="452" fill="#0f172a" font-size="10" font-family="Consolas, monospace">/api/gns3/sync (Engine)</text>
  <text x="65" y="472" fill="#0f172a" font-size="10" font-family="Consolas, monospace">/api/config/backup</text>
  <text x="65" y="496" fill="#0284c7" font-size="9.5" font-weight="bold" font-family="Segoe UI, Arial">FastAPI JSON Serialization</text>

  <!-- Engine 2.2 -->
  <rect x="290" y="348" width="225" height="165" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="290" y="348" width="225" height="26" rx="4" fill="#334155"/>
  <text x="402" y="366" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Unified Telemetry Scheduler</text>
  <text x="300" y="392" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Device Ping Sweep (15s cycle)</text>
  <text x="300" y="412" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Interface State Poller (30s cycle)</text>
  <text x="300" y="432" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Link Monitoring Engine (15s)</text>
  <text x="300" y="452" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• SNMP Trap UDP 162 Listener</text>
  <text x="300" y="472" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• CPU / RAM Performance Logs</text>
  <text x="300" y="496" fill="#0284c7" font-size="9.5" font-weight="bold" font-family="Segoe UI, Arial">Multi-threaded Background Pool</text>

  <!-- Engine 2.3 -->
  <rect x="535" y="348" width="225" height="165" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="535" y="348" width="225" height="26" rx="4" fill="#1e293b"/>
  <text x="647" y="366" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Hardware CLI Mutex Lock</text>
  <text x="545" y="392" fill="#b91c1c" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">_device_locks[dev_id] = Lock()</text>
  <text x="545" y="412" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Non-blocking socket acquisition</text>
  <text x="545" y="432" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Zero 429 Error Graceful Fallback</text>
  <text x="545" y="452" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Cisco IOS 4s / VPCS 2.5s Timeout</text>
  <text x="545" y="472" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Safe Command Sanitizer Filter</text>
  <text x="545" y="496" fill="#15803d" font-size="9.5" font-weight="bold" font-family="Segoe UI, Arial">Guaranteed Zero Race Conditions</text>

  <!-- Engine 2.4 -->
  <rect x="780" y="348" width="215" height="165" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="780" y="348" width="215" height="26" rx="4" fill="#1e293b"/>
  <text x="887" y="366" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Graph RCA Engine</text>
  <text x="790" y="392" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Network DAG Representation</text>
  <text x="790" y="412" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Upstream Tree Path Traversal</text>
  <text x="790" y="432" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Cascading Alarm Suppression</text>
  <text x="790" y="452" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Root Cause vs Symptom Flag</text>
  <text x="790" y="472" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Auto-Healing Trigger Hook</text>
  <text x="790" y="496" fill="#0284c7" font-size="9.5" font-weight="bold" font-family="Segoe UI, Arial">Sub-2s Correlation Speed</text>

  <!-- Link Tier 2 -> Tier 3 -->
  <line x1="260" y1="530" x2="260" y2="570" stroke="#0284c7" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#arrow)"/>
  <text x="270" y="555" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">SQLAlchemy ORM / SQLite</text>

  <line x1="720" y1="530" x2="720" y2="570" stroke="#10b981" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#arrowGreen)"/>
  <text x="730" y="555" fill="#15803d" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">Raw Telnet RFC 854 / GNS3 REST 3080</text>

  <!-- ================= TIER 3: DATA & SIMULATION ================= -->
  <rect x="35" y="570" width="980" height="180" rx="8" fill="#ffffff" stroke="#334155" stroke-width="2.5" filter="url(#shadow)"/>
  <rect x="35" y="570" width="980" height="34" rx="6" fill="url(#gradBot)"/>
  <text x="55" y="593" fill="#ffffff" font-size="14" font-weight="bold" font-family="Segoe UI, Arial">
    3. DATA PERSISTENCE &amp; HARDWARE SIMULATION TIER (Database &amp; Cisco Infrastructure)
  </text>
  <text x="980" y="593" fill="#cbd5e1" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="end">
    SQLite3 Engine + Dynamips Virtualized Enterprise Nodes
  </text>

  <!-- DB 3.1 -->
  <rect x="55" y="618" width="280" height="115" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="55" y="618" width="280" height="24" rx="4" fill="#475569"/>
  <text x="195" y="635" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">SQLite3 Relational DB (WAL Mode)</text>
  <text x="65" y="658" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• devices &amp; interfaces (States, IP, MAC)</text>
  <text x="65" y="675" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• topology_links &amp; link_health</text>
  <text x="65" y="692" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• fault_incidents (RCA logs, timestamps)</text>
  <text x="65" y="709" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• config_backups &amp; interface_audit_logs</text>

  <!-- Node 3.2 -->
  <rect x="365" y="618" width="300" height="115" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="365" y="618" width="300" height="24" rx="4" fill="#475569"/>
  <text x="515" y="635" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">GNS3 Virtual Network Topology</text>
  <text x="375" y="658" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• GNS3 Server Controller (HTTP 3080)</text>
  <text x="375" y="675" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Dynamips Hypervisor Engine</text>
  <text x="375" y="692" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• NetFault_Enterprise_Network.gns3p</text>
  <text x="375" y="709" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Ethernet Wires, Serial Links, NAT Cloud</text>

  <!-- Hardware 3.3 -->
  <rect x="695" y="618" width="300" height="115" rx="6" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <rect x="695" y="618" width="300" height="24" rx="4" fill="#475569"/>
  <text x="845" y="635" fill="#ffffff" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Live Cisco &amp; VPCS Hardware Nodes</text>
  <text x="705" y="658" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• SW1: Cisco C3725 NM-16ESW Switch (5002)</text>
  <text x="705" y="675" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• R1: Cisco C7200 Enterprise Router (5000)</text>
  <text x="705" y="692" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• PC1 / PC2: Virtual PC Simulator (5004)</text>
  <text x="705" y="709" fill="#334155" font-size="10" font-family="Segoe UI, Arial">• Live RFC 854 Raw Sockets on Localhost</text>
</svg>'''

# -------------------------------------------------------------
# 2. UML Use Case Diagram (Realistic Vector)
# -------------------------------------------------------------
svg_02_use_case = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 850" width="100%" height="100%">
  <defs>
    <linearGradient id="actorGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0284c7"/>
      <stop offset="100%" stop-color="#0369a1"/>
    </linearGradient>
    <filter id="ucShadow" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000" flood-opacity="0.1"/>
    </filter>
  </defs>

  <rect width="1000" height="850" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title Banner -->
  <rect x="25" y="15" width="950" height="45" rx="6" fill="#0f172a"/>
  <text x="500" y="44" fill="#ffffff" font-size="18" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 4.2: NetFault NOC UML Use Case Diagram
  </text>

  <!-- System Boundary Box -->
  <rect x="220" y="80" width="560" height="745" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="2" filter="url(#ucShadow)"/>
  <rect x="220" y="80" width="560" height="32" rx="8" fill="#e0f2fe"/>
  <text x="500" y="102" fill="#0369a1" font-size="14" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    NetFault NOC System Boundary
  </text>

  <!-- ACTOR 1: Network Operator (Left) -->
  <g transform="translate(45, 170)">
    <circle cx="50" cy="30" r="18" fill="url(#actorGrad)" stroke="#0f172a" stroke-width="1.5"/>
    <line x1="50" y1="48" x2="50" y2="95" stroke="#0f172a" stroke-width="3"/>
    <line x1="20" y1="65" x2="80" y2="65" stroke="#0f172a" stroke-width="3"/>
    <line x1="50" y1="95" x2="25" y2="140" stroke="#0f172a" stroke-width="3"/>
    <line x1="50" y1="95" x2="75" y2="140" stroke="#0f172a" stroke-width="3"/>
    <text x="50" y="165" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">NOC Operator</text>
    <text x="50" y="180" fill="#64748b" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">(Telemetry &amp; Diagnostics)</text>
  </g>

  <!-- ACTOR 2: Network Administrator (Left Bottom) -->
  <g transform="translate(45, 480)">
    <circle cx="50" cy="30" r="18" fill="url(#actorGrad)" stroke="#0f172a" stroke-width="1.5"/>
    <line x1="50" y1="48" x2="50" y2="95" stroke="#0f172a" stroke-width="3"/>
    <line x1="20" y1="65" x2="80" y2="65" stroke="#0f172a" stroke-width="3"/>
    <line x1="50" y1="95" x2="25" y2="140" stroke="#0f172a" stroke-width="3"/>
    <line x1="50" y1="95" x2="75" y2="140" stroke="#0f172a" stroke-width="3"/>
    <text x="50" y="165" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Network Admin</text>
    <text x="50" y="180" fill="#64748b" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">(Full Provisioning &amp; Control)</text>
  </g>

  <!-- ACTOR 3: External GNS3 Server (Right) -->
  <g transform="translate(850, 320)">
    <rect x="0" y="0" width="105" height="120" rx="8" fill="#f1f5f9" stroke="#334155" stroke-width="2"/>
    <rect x="0" y="0" width="105" height="26" rx="6" fill="#334155"/>
    <text x="52" y="18" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">&lt;&lt;Service&gt;&gt;</text>
    <text x="52" y="55" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">GNS3 REST</text>
    <text x="52" y="75" fill="#0284c7" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Server</text>
    <text x="52" y="98" fill="#64748b" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">Port 3080</text>
  </g>

  <!-- ACTOR 4: Background Scheduler (Right Bottom) -->
  <g transform="translate(850, 560)">
    <rect x="0" y="0" width="105" height="110" rx="8" fill="#f0fdf4" stroke="#16a34a" stroke-width="2"/>
    <rect x="0" y="0" width="105" height="26" rx="6" fill="#16a34a"/>
    <text x="52" y="18" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">&lt;&lt;System&gt;&gt;</text>
    <text x="52" y="55" fill="#0f172a" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Background</text>
    <text x="52" y="73" fill="#15803d" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Scheduler</text>
    <text x="52" y="94" fill="#64748b" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">FastAPI Tasks</text>
  </g>

  <!-- USE CASES (Ovals) -->
  <!-- UC-01 -->
  <ellipse cx="370" cy="140" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="145" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-01: Monitor Live Topology Map</text>

  <!-- UC-02 -->
  <ellipse cx="370" cy="205" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="210" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-02: View Latency Health Charts</text>

  <!-- UC-03 -->
  <ellipse cx="370" cy="270" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="275" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-03: Inspect Active Fault Alerts</text>

  <!-- UC-04 -->
  <ellipse cx="370" cy="335" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="340" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-04: Execute Diagnostic Ping Test</text>

  <!-- UC-05 -->
  <ellipse cx="370" cy="405" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="410" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-05: Execute Diagnostic CLI</text>

  <!-- UC-06 Included -->
  <ellipse cx="640" cy="405" rx="110" ry="24" fill="#fef2f2" stroke="#ef4444" stroke-width="2"/>
  <text x="640" y="410" fill="#991b1b" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-06: Acquire Socket Mutex Lock</text>

  <!-- UC-07 -->
  <ellipse cx="370" cy="480" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="485" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-07: Provision VLANs &amp; Ports</text>

  <!-- UC-08 -->
  <ellipse cx="370" cy="550" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="555" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-08: Adjust STP Bridge Priority</text>

  <!-- UC-09 -->
  <ellipse cx="370" cy="620" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="625" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-09: Provision OSPF &amp; DHCP</text>

  <!-- UC-10 -->
  <ellipse cx="370" cy="690" rx="120" ry="24" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="370" y="695" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-10: Take Instant Config Backup</text>

  <!-- UC-11 (GNS3 Sync) -->
  <ellipse cx="640" cy="550" rx="110" ry="24" fill="#f0fdf4" stroke="#16a34a" stroke-width="2"/>
  <text x="640" y="555" fill="#166534" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-11: Sync GNS3 Topology</text>

  <!-- UC-12 (RCA) -->
  <ellipse cx="640" cy="660" rx="110" ry="24" fill="#fffbeb" stroke="#f59e0b" stroke-width="2"/>
  <text x="640" y="665" fill="#b45309" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">UC-12: Correlate Root Cause (RCA)</text>

  <!-- CONNECTIONS (Actor 1 -> Use Cases) -->
  <line x1="125" y1="210" x2="250" y2="140" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="220" x2="250" y2="205" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="230" x2="250" y2="270" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="240" x2="250" y2="335" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="250" x2="250" y2="405" stroke="#0f172a" stroke-width="1.8"/>

  <!-- CONNECTIONS (Actor 2 -> Admin Use Cases) -->
  <line x1="125" y1="520" x2="250" y2="480" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="535" x2="250" y2="550" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="550" x2="250" y2="620" stroke="#0f172a" stroke-width="1.8"/>
  <line x1="125" y1="565" x2="250" y2="690" stroke="#0f172a" stroke-width="1.8"/>

  <!-- INCLUDE RELATION (UC-05 -> UC-06) -->
  <line x1="490" y1="405" x2="530" y2="405" stroke="#ef4444" stroke-width="2" stroke-dasharray="5,4"/>
  <text x="510" y="398" fill="#b91c1c" font-size="9" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">&lt;&lt;include&gt;&gt;</text>

  <!-- CONNECTIONS (External GNS3 Server) -->
  <line x1="750" y1="550" x2="850" y2="400" stroke="#0369a1" stroke-width="1.8" stroke-dasharray="4,4"/>
  <text x="805" y="470" fill="#0369a1" font-size="9" font-weight="bold" font-family="Segoe UI, Arial">REST API</text>

  <!-- CONNECTIONS (Scheduler -> UC-11, UC-12) -->
  <line x1="850" y1="610" x2="750" y2="560" stroke="#16a34a" stroke-width="1.8"/>
  <line x1="850" y1="630" x2="750" y2="660" stroke="#16a34a" stroke-width="1.8"/>
</svg>'''

# -------------------------------------------------------------
# 3. UML Activity Diagram (Fault Detection & RCA Flow)
# -------------------------------------------------------------
svg_03_activity = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 950 950" width="100%" height="100%">
  <defs>
    <filter id="actShadow" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000" flood-opacity="0.1"/>
    </filter>
  </defs>

  <rect width="950" height="950" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="900" height="42" rx="6" fill="#0f172a"/>
  <text x="475" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 4.3: Fault Detection, RCA Correlation &amp; Recovery Activity Diagram
  </text>

  <!-- START NODE -->
  <circle cx="475" cy="85" r="14" fill="#0f172a"/>
  <text x="475" y="118" fill="#475569" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Start Monitoring Cycle</text>

  <line x1="475" y1="99" x2="475" y2="135" stroke="#0f172a" stroke-width="2"/>

  <!-- STEP 1 -->
  <rect x="330" y="135" width="290" height="45" rx="8" fill="#ffffff" stroke="#0284c7" stroke-width="2" filter="url(#actShadow)"/>
  <text x="475" y="162" fill="#0f172a" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Query Active Monitored Devices from DB</text>

  <line x1="475" y1="180" x2="475" y2="215" stroke="#0f172a" stroke-width="2"/>

  <!-- STEP 2: LOOP -->
  <rect x="320" y="215" width="310" height="45" rx="8" fill="#ffffff" stroke="#0284c7" stroke-width="2" filter="url(#actShadow)"/>
  <text x="475" y="242" fill="#0f172a" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Execute Async ICMP Ping Sweep (3 Probes)</text>

  <line x1="475" y1="260" x2="475" y2="295" stroke="#0f172a" stroke-width="2"/>

  <!-- DECISION 1: Ping Responded? -->
  <polygon points="475,295 565,340 475,385 385,340" fill="#f0f9ff" stroke="#0284c7" stroke-width="2"/>
  <text x="475" y="344" fill="#0369a1" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Ping Reply OK?</text>

  <!-- YES Path (Left) -->
  <line x1="385" y1="340" x2="230" y2="340" stroke="#16a34a" stroke-width="2"/>
  <text x="300" y="332" fill="#16a34a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial">[Yes / Healthy]</text>
  <line x1="230" y1="340" x2="230" y2="400" stroke="#16a34a" stroke-width="2"/>

  <rect x="110" y="400" width="240" height="45" rx="8" fill="#f0fdf4" stroke="#16a34a" stroke-width="2" filter="url(#actShadow)"/>
  <text x="230" y="420" fill="#166534" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Set Consecutive Failures = 0</text>
  <text x="230" y="435" fill="#15803d" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">Status = 'ONLINE' (Green)</text>

  <!-- NO Path (Right) -->
  <line x1="565" y1="340" x2="720" y2="340" stroke="#dc2626" stroke-width="2"/>
  <text x="635" y="332" fill="#dc2626" font-size="11" font-weight="bold" font-family="Segoe UI, Arial">[No / Timeout]</text>
  <line x1="720" y1="340" x2="720" y2="400" stroke="#dc2626" stroke-width="2"/>

  <rect x="600" y="400" width="240" height="45" rx="8" fill="#fef2f2" stroke="#dc2626" stroke-width="2" filter="url(#actShadow)"/>
  <text x="720" y="420" fill="#991b1b" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Increment Failures (+1)</text>
  <text x="720" y="435" fill="#b91c1c" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">Status = 'UNREACHABLE'</text>

  <!-- DECISION 2: Failures >= 3? -->
  <line x1="720" y1="445" x2="720" y2="480" stroke="#dc2626" stroke-width="2"/>
  <polygon points="720,480 810,520 720,560 630,520" fill="#fef2f2" stroke="#dc2626" stroke-width="2"/>
  <text x="720" y="524" fill="#991b1b" font-size="10.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Failures &gt;= 3?</text>

  <!-- Failures >= 3 YES -> Trigger RCA -->
  <line x1="720" y1="560" x2="720" y2="600" stroke="#dc2626" stroke-width="2"/>
  <text x="735" y="585" fill="#dc2626" font-size="11" font-weight="bold" font-family="Segoe UI, Arial">[Yes / Confirmed Outage]</text>

  <rect x="580" y="600" width="280" height="50" rx="8" fill="#fffbeb" stroke="#f59e0b" stroke-width="2" filter="url(#actShadow)"/>
  <text x="720" y="622" fill="#92400e" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Traverse Topology Dependency Graph</text>
  <text x="720" y="638" fill="#b45309" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">Evaluate Upstream Switch/Router Links</text>

  <!-- DECISION 3: Is Parent Link Down? -->
  <line x1="720" y1="650" x2="720" y2="685" stroke="#f59e0b" stroke-width="2"/>
  <polygon points="720,685 815,725 720,765 625,725" fill="#fffbeb" stroke="#f59e0b" stroke-width="2"/>
  <text x="720" y="729" fill="#92400e" font-size="10.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Parent Link Cut?</text>

  <!-- Parent Link YES -> Suppress Symptom -->
  <line x1="625" y1="725" x2="520" y2="725" stroke="#f59e0b" stroke-width="2"/>
  <text x="565" y="718" fill="#b45309" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">[Yes]</text>
  <line x1="520" y1="725" x2="520" y2="780" stroke="#f59e0b" stroke-width="2"/>

  <rect x="420" y="780" width="200" height="40" rx="6" fill="#f1f5f9" stroke="#64748b" stroke-width="1.5"/>
  <text x="520" y="805" fill="#475569" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Mark as Symptom Alert</text>

  <!-- Parent Link NO -> Root Cause! -->
  <line x1="815" y1="725" x2="890" y2="725" stroke="#dc2626" stroke-width="2"/>
  <text x="850" y="718" fill="#dc2626" font-size="10" font-weight="bold" font-family="Segoe UI, Arial">[No]</text>
  <line x1="890" y1="725" x2="890" y2="780" stroke="#dc2626" stroke-width="2"/>

  <rect x="790" y="780" width="200" height="40" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="2"/>
  <text x="890" y="805" fill="#b91c1c" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">FLAG PRIMARY ROOT CAUSE</text>

  <!-- Re-converge to DB Store -->
  <line x1="230" y1="445" x2="230" y2="860" stroke="#16a34a" stroke-width="2"/>
  <line x1="230" y1="860" x2="350" y2="860" stroke="#0f172a" stroke-width="2"/>

  <line x1="520" y1="820" x2="520" y2="860" stroke="#0f172a" stroke-width="2"/>
  <line x1="890" y1="820" x2="890" y2="860" stroke="#0f172a" stroke-width="2"/>
  <line x1="890" y1="860" x2="600" y2="860" stroke="#0f172a" stroke-width="2"/>

  <rect x="350" y="840" width="250" height="40" rx="8" fill="#0f172a"/>
  <text x="475" y="865" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Commit Telemetry &amp; Alerts to DB</text>

  <!-- END NODE -->
  <line x1="475" y1="880" x2="475" y2="905" stroke="#0f172a" stroke-width="2"/>
  <circle cx="475" cy="920" r="14" fill="#ffffff" stroke="#0f172a" stroke-width="2"/>
  <circle cx="475" cy="920" r="9" fill="#0f172a"/>
</svg>'''

# -------------------------------------------------------------
# 4. UML Sequence Diagram (CLI Command Execution with Lock)
# -------------------------------------------------------------
svg_04_sequence = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 680" width="100%" height="100%">
  <rect width="1000" height="680" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="950" height="42" rx="6" fill="#0f172a"/>
  <text x="500" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 4.4: Diagnostic CLI Command Execution Sequence Diagram with Mutex Lock
  </text>

  <!-- Lifeline Boxes -->
  <!-- 1. Operator -->
  <rect x="40" y="75" width="130" height="40" rx="6" fill="#0284c7"/>
  <text x="105" y="100" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">NOC Engineer</text>
  <line x1="105" y1="115" x2="105" y2="640" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4"/>

  <!-- 2. Web Client -->
  <rect x="220" y="75" width="140" height="40" rx="6" fill="#0369a1"/>
  <text x="290" y="100" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Browser (app.js)</text>
  <line x1="290" y1="115" x2="290" y2="640" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4"/>

  <!-- 3. FastAPI Route -->
  <rect x="410" y="75" width="140" height="40" rx="6" fill="#1e293b"/>
  <text x="480" y="100" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">FastAPI (/cli/exec)</text>
  <line x1="480" y1="115" x2="480" y2="640" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4"/>

  <!-- 4. CLIManager -->
  <rect x="600" y="75" width="150" height="40" rx="6" fill="#1e293b"/>
  <text x="675" y="100" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">CLIManager (Mutex)</text>
  <line x1="675" y1="115" x2="675" y2="640" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4"/>

  <!-- 5. Cisco Hardware -->
  <rect x="800" y="75" width="160" height="40" rx="6" fill="#0f172a"/>
  <text x="880" y="100" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Cisco Socket (Telnet)</text>
  <line x1="880" y1="115" x2="880" y2="640" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,4"/>

  <!-- Message 1 -->
  <line x1="105" y1="145" x2="290" y2="145" stroke="#0f172a" stroke-width="2"/>
  <polygon points="282,141 290,145 282,149" fill="#0f172a"/>
  <text x="195" y="138" fill="#0f172a" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">1. Types 'show ip route' &amp; Enter</text>

  <!-- Message 2 -->
  <line x1="290" y1="175" x2="480" y2="175" stroke="#0284c7" stroke-width="2"/>
  <polygon points="472,171 480,175 472,179" fill="#0284c7"/>
  <text x="385" y="168" fill="#0284c7" font-size="10" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">2. POST /api/devices/{id}/cli/exec</text>

  <!-- Message 3 -->
  <line x1="480" y1="205" x2="675" y2="205" stroke="#0f172a" stroke-width="2"/>
  <polygon points="667,201 675,205 667,209" fill="#0f172a"/>
  <text x="575" y="198" fill="#0f172a" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">3. execute_command(dev_id, cmd)</text>

  <!-- Message 4: Lock Acquire -->
  <line x1="675" y1="235" x2="730" y2="235" stroke="#b91c1c" stroke-width="2"/>
  <line x1="730" y1="235" x2="730" y2="255" stroke="#b91c1c" stroke-width="2"/>
  <line x1="730" y1="255" x2="675" y2="255" stroke="#b91c1c" stroke-width="2"/>
  <polygon points="683,251 675,255 683,259" fill="#b91c1c"/>
  <text x="738" y="248" fill="#b91c1c" font-size="9.5" font-weight="bold" font-family="Segoe UI, Arial">4. acquire(blocking=False)</text>

  <!-- ALT FRAGMENT BOX -->
  <rect x="250" y="280" width="710" height="235" rx="6" fill="#f8fafc" stroke="#64748b" stroke-width="1.5"/>
  <rect x="250" y="280" width="70" height="20" rx="4" fill="#64748b"/>
  <text x="285" y="294" fill="#ffffff" font-size="9" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">ALT [Lock Free]</text>

  <!-- Inside Alt: Lock Free -->
  <line x1="675" y1="320" x2="880" y2="320" stroke="#16a34a" stroke-width="2"/>
  <polygon points="872,316 880,320 872,324" fill="#16a34a"/>
  <text x="775" y="313" fill="#16a34a" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">5. write('show ip route\\n')</text>

  <line x1="880" y1="360" x2="675" y2="360" stroke="#16a34a" stroke-width="2" stroke-dasharray="5,4"/>
  <polygon points="683,356 675,360 683,364" fill="#16a34a"/>
  <text x="775" y="353" fill="#16a34a" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">6. read_until('#') [CLI Output]</text>

  <line x1="675" y1="390" x2="725" y2="390" stroke="#16a34a" stroke-width="2"/>
  <line x1="725" y1="390" x2="725" y2="405" stroke="#16a34a" stroke-width="2"/>
  <line x1="725" y1="405" x2="675" y2="405" stroke="#16a34a" stroke-width="2"/>
  <polygon points="683,401 675,405 683,409" fill="#16a34a"/>
  <text x="732" y="401" fill="#15803d" font-size="9.5" font-family="Segoe UI, Arial">7. release()</text>

  <line x1="675" y1="430" x2="480" y2="430" stroke="#0284c7" stroke-width="2" stroke-dasharray="5,4"/>
  <polygon points="488,426 480,430 488,434" fill="#0284c7"/>
  <text x="575" y="423" fill="#0369a1" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">8. Return Dict {success: True, output}</text>

  <line x1="480" y1="460" x2="290" y2="460" stroke="#0284c7" stroke-width="2" stroke-dasharray="5,4"/>
  <polygon points="298,456 290,460 298,464" fill="#0284c7"/>
  <text x="385" y="453" fill="#0369a1" font-size="10" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">9. HTTP 200 {success: True, output: "..."}</text>

  <line x1="290" y1="490" x2="105" y2="490" stroke="#0f172a" stroke-width="2"/>
  <polygon points="113,486 105,490 113,494" fill="#0f172a"/>
  <text x="195" y="483" fill="#0f172a" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">10. Display formatted text in terminal</text>

  <!-- ALT 2: Device Busy -->
  <line x1="250" y1="525" x2="960" y2="525" stroke="#64748b" stroke-width="1.5" stroke-dasharray="4,3"/>
  <text x="290" y="540" fill="#dc2626" font-size="9" font-weight="bold" font-family="Segoe UI, Arial">[Else: Lock Busy]</text>

  <line x1="675" y1="560" x2="480" y2="560" stroke="#dc2626" stroke-width="2" stroke-dasharray="5,4"/>
  <polygon points="488,556 480,560 488,564" fill="#dc2626"/>
  <text x="575" y="553" fill="#dc2626" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">{success: False, error: "Device currently busy"}</text>

  <line x1="480" y1="590" x2="290" y2="590" stroke="#dc2626" stroke-width="2" stroke-dasharray="5,4"/>
  <polygon points="298,586 290,590 298,594" fill="#dc2626"/>
  <text x="385" y="583" fill="#dc2626" font-size="10" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">HTTP 200 (Clean JSON Notice, No 429 Error)</text>

  <line x1="290" y1="620" x2="105" y2="620" stroke="#dc2626" stroke-width="2"/>
  <polygon points="113,616 105,620 113,624" fill="#dc2626"/>
  <text x="195" y="613" fill="#dc2626" font-size="10" font-family="Segoe UI, Arial" text-anchor="middle">Informative Toast: Device busy, please retry</text>
</svg>'''

# -------------------------------------------------------------
# 5. UML Class Diagram (Backend Architecture)
# -------------------------------------------------------------
svg_05_class = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" width="100%" height="100%">
  <rect width="1000" height="800" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="950" height="42" rx="6" fill="#0f172a"/>
  <text x="500" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 4.5: NetFault NOC Backend Architecture Class Diagram
  </text>

  <!-- CLASS 1: GNS3Client -->
  <g transform="translate(40, 80)">
    <rect x="0" y="0" width="270" height="220" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="0" width="270" height="28" rx="5" fill="#0284c7"/>
    <text x="135" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">GNS3Client</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- host: str = "127.0.0.1"</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- port: int = 3080</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- base_url: str</text>
    <line x1="0" y1="92" x2="270" y2="92" stroke="#bae6fd" stroke-width="1.5"/>
    <!-- Methods -->
    <text x="10" y="112" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_version(): Dict</text>
    <text x="10" y="130" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_projects(): List[Dict]</text>
    <text x="10" y="148" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_nodes(proj_id): List[Dict]</text>
    <text x="10" y="166" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_links(proj_id): List[Dict]</text>
    <text x="10" y="184" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ control_node(node_id, action): bool</text>
    <text x="10" y="202" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ sync_topology_to_db(): Dict</text>
  </g>

  <!-- CLASS 2: CLIManager -->
  <g transform="translate(360, 80)">
    <rect x="0" y="0" width="280" height="220" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="0" width="280" height="28" rx="5" fill="#0284c7"/>
    <text x="140" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">CLIManager</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- _device_locks: Dict[int, Lock]</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- timeout_vpcs: float = 2.5</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- timeout_cisco: float = 4.0</text>
    <line x1="0" y1="92" x2="280" y2="92" stroke="#bae6fd" stroke-width="1.5"/>
    <!-- Methods -->
    <text x="10" y="112" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ execute_command(dev_id, cmd): Dict</text>
    <text x="10" y="130" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ execute_device_ping(id, ip): Dict</text>
    <text x="10" y="148" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_live_config_section(id, sec)</text>
    <text x="10" y="166" fill="#0369a1" font-size="10" font-family="Consolas, monospace">+ get_supported_commands(platform)</text>
    <text x="10" y="184" fill="#0369a1" font-size="10" font-family="Consolas, monospace">- _sanitize_command(cmd): str</text>
    <text x="10" y="202" fill="#0369a1" font-size="10" font-family="Consolas, monospace">- _execute_telnet_socket(ip, port)</text>
  </g>

  <!-- CLASS 3: MonitoringScheduler -->
  <g transform="translate(685, 80)">
    <rect x="0" y="0" width="275" height="220" rx="6" fill="#ffffff" stroke="#16a34a" stroke-width="2"/>
    <rect x="0" y="0" width="275" height="28" rx="5" fill="#16a34a"/>
    <text x="137" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">MonitoringScheduler</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- poll_ping_seconds: int = 15</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- poll_intf_seconds: int = 30</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- rca_engine: RCAEngine</text>
    <line x1="0" y1="92" x2="275" y2="92" stroke="#bbf7d0" stroke-width="1.5"/>
    <!-- Methods -->
    <text x="10" y="112" fill="#166534" font-size="10" font-family="Consolas, monospace">+ start_all_schedulers(): void</text>
    <text x="10" y="130" fill="#166534" font-size="10" font-family="Consolas, monospace">+ poll_device_pings(): void</text>
    <text x="10" y="148" fill="#166534" font-size="10" font-family="Consolas, monospace">+ poll_interface_states(): void</text>
    <text x="10" y="166" fill="#166534" font-size="10" font-family="Consolas, monospace">+ poll_link_health(): void</text>
    <text x="10" y="184" fill="#166534" font-size="10" font-family="Consolas, monospace">+ trigger_rca_correlation(): void</text>
    <text x="10" y="202" fill="#166534" font-size="10" font-family="Consolas, monospace">+ log_metric(dev_id, rtt, loss)</text>
  </g>

  <!-- CLASS 4: Device (Model) -->
  <g transform="translate(370, 370)">
    <rect x="0" y="0" width="260" height="220" rx="6" fill="#ffffff" stroke="#1e293b" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="28" rx="5" fill="#1e293b"/>
    <text x="130" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Device</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ id: int [PK]</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ name: str</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ ip_address: str</text>
    <text x="10" y="100" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ device_type: str</text>
    <text x="10" y="118" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ gns3_node_id: str</text>
    <text x="10" y="136" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ power_state: str</text>
    <text x="10" y="154" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ status: str (online/offline)</text>
    <line x1="0" y1="164" x2="260" y2="164" stroke="#e2e8f0" stroke-width="1.5"/>
    <!-- Methods -->
    <text x="10" y="184" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ to_dict(): Dict</text>
    <text x="10" y="202" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ get_interfaces(): List[Interface]</text>
  </g>

  <!-- CLASS 5: RCAEngine -->
  <g transform="translate(695, 370)">
    <rect x="0" y="0" width="265" height="200" rx="6" fill="#ffffff" stroke="#f59e0b" stroke-width="2"/>
    <rect x="0" y="0" width="265" height="28" rx="5" fill="#f59e0b"/>
    <text x="132" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">RCAEngine</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- topology_dag: Dict[int, Set]</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- active_incidents: List[Incident]</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">- threshold_consecutive: int = 3</text>
    <line x1="0" y1="92" x2="265" y2="92" stroke="#fde68a" stroke-width="1.5"/>
    <!-- Methods -->
    <text x="10" y="112" fill="#b45309" font-size="10" font-family="Consolas, monospace">+ build_dependency_graph(): void</text>
    <text x="10" y="130" fill="#b45309" font-size="10" font-family="Consolas, monospace">+ analyze_failures(): List[Dict]</text>
    <text x="10" y="148" fill="#b45309" font-size="10" font-family="Consolas, monospace">+ is_root_cause(dev_id): bool</text>
    <text x="10" y="166" fill="#b45309" font-size="10" font-family="Consolas, monospace">+ isolate_cut_vertex(): Node</text>
    <text x="10" y="184" fill="#b45309" font-size="10" font-family="Consolas, monospace">+ resolve_recovered_faults()</text>
  </g>

  <!-- CLASS 6: Interface (Model) -->
  <g transform="translate(40, 420)">
    <rect x="0" y="0" width="260" height="170" rx="6" fill="#ffffff" stroke="#1e293b" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="28" rx="5" fill="#1e293b"/>
    <text x="130" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Interface</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ id: int [PK]</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ device_id: int [FK]</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ name: str (e.g. Fa0/1)</text>
    <text x="10" y="100" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ mac_address: str</text>
    <text x="10" y="118" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ admin_status: str (up/down)</text>
    <text x="10" y="136" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ oper_status: str (up/down)</text>
    <text x="10" y="154" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ vlan_id: int</text>
  </g>

  <!-- CLASS 7: FaultIncident (Model) -->
  <g transform="translate(370, 640)">
    <rect x="0" y="0" width="260" height="140" rx="6" fill="#ffffff" stroke="#dc2626" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="28" rx="5" fill="#dc2626"/>
    <text x="130" y="19" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">FaultIncident</text>
    <!-- Attributes -->
    <text x="10" y="46" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ id: int [PK]</text>
    <text x="10" y="64" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ device_id: int [FK]</text>
    <text x="10" y="82" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ fault_type: str</text>
    <text x="10" y="100" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ severity: str (critical/warning)</text>
    <text x="10" y="118" fill="#0f172a" font-size="10" font-family="Consolas, monospace">+ is_root_cause: bool</text>
  </g>

  <!-- RELATIONSHIPS -->
  <!-- CLIManager -> Device (connects) -->
  <line x1="500" y1="300" x2="500" y2="370" stroke="#0f172a" stroke-width="1.8"/>
  <polygon points="500,370 495,360 505,360" fill="#0f172a"/>
  <text x="510" y="335" fill="#64748b" font-size="10" font-family="Segoe UI, Arial">operates on</text>

  <!-- Device -> Interface (1:N) -->
  <line x1="370" y1="480" x2="300" y2="480" stroke="#0f172a" stroke-width="1.8"/>
  <text x="350" y="475" fill="#0f172a" font-size="10" font-weight="bold">1</text>
  <text x="310" y="475" fill="#0f172a" font-size="10" font-weight="bold">1..*</text>

  <!-- Device -> FaultIncident (1:N) -->
  <line x1="500" y1="590" x2="500" y2="640" stroke="#0f172a" stroke-width="1.8"/>
  <text x="505" y="605" fill="#0f172a" font-size="10" font-weight="bold">1</text>
  <text x="505" y="630" fill="#0f172a" font-size="10" font-weight="bold">0..*</text>

  <!-- Scheduler -> RCAEngine (triggers) -->
  <line x1="820" y1="300" x2="820" y2="370" stroke="#16a34a" stroke-width="1.8"/>
  <polygon points="820,370 815,360 825,360" fill="#16a34a"/>
  <text x="825" y="340" fill="#16a34a" font-size="10" font-family="Segoe UI, Arial">triggers</text>
</svg>'''

# -------------------------------------------------------------
# 6. Database Relational Schema (ERD) (Realistic Vector)
# -------------------------------------------------------------
svg_06_erd = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 700" width="100%" height="100%">
  <rect width="1000" height="700" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="950" height="42" rx="6" fill="#0f172a"/>
  <text x="500" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 4.6: Database Relational Schema (ERD) &amp; Cardinality Relationships
  </text>

  <!-- TABLE 1: DEVICES (Central Table) -->
  <g transform="translate(370, 80)">
    <rect x="0" y="0" width="260" height="230" rx="6" fill="#ffffff" stroke="#1e293b" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="26" rx="5" fill="#1e293b"/>
    <text x="130" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">DEVICES</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    name : VARCHAR(64)</text>
    <text x="10" y="85" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    ip_address : VARCHAR(45)</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    device_type : VARCHAR(32)</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    gns3_node_id : VARCHAR(64)</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    gns3_project_id : VARCHAR(64)</text>
    <text x="10" y="165" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    power_state : VARCHAR(16)</text>
    <text x="10" y="185" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    status : VARCHAR(16)</text>
    <text x="10" y="205" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    last_check_time : DATETIME</text>
    <text x="10" y="222" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    is_monitored : INTEGER</text>
  </g>

  <!-- TABLE 2: INTERFACES (Left) -->
  <g transform="translate(40, 100)">
    <rect x="0" y="0" width="250" height="190" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="0" width="250" height="26" rx="5" fill="#0284c7"/>
    <text x="125" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">INTERFACES</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  device_id : INTEGER</text>
    <text x="10" y="85" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    name : VARCHAR(64)</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    ip_address : VARCHAR(45)</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    mac_address : VARCHAR(32)</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    admin_status : VARCHAR(16)</text>
    <text x="10" y="165" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    oper_status : VARCHAR(16)</text>
    <text x="10" y="182" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    vlan_id : INTEGER</text>
  </g>

  <!-- TABLE 3: TOPOLOGY_LINKS (Right) -->
  <g transform="translate(710, 100)">
    <rect x="0" y="0" width="250" height="190" rx="6" fill="#ffffff" stroke="#10b981" stroke-width="2"/>
    <rect x="0" y="0" width="250" height="26" rx="5" fill="#10b981"/>
    <text x="125" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">TOPOLOGY_LINKS</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  source_device_id : INT</text>
    <text x="10" y="85" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  target_device_id : INT</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    source_port_label : VARCHAR</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    target_port_label : VARCHAR</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    health_status : VARCHAR</text>
    <text x="10" y="165" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    failure_reason : VARCHAR</text>
    <text x="10" y="182" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    gns3_link_id : VARCHAR(64)</text>
  </g>

  <!-- TABLE 4: FAULT_INCIDENTS (Bottom Left) -->
  <g transform="translate(40, 420)">
    <rect x="0" y="0" width="260" height="190" rx="6" fill="#ffffff" stroke="#ef4444" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="26" rx="5" fill="#ef4444"/>
    <text x="130" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">FAULT_INCIDENTS</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  device_id : INTEGER</text>
    <text x="10" y="85" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    component : VARCHAR(64)</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    fault_type : VARCHAR(64)</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    severity : VARCHAR(16)</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    is_root_cause : INTEGER</text>
    <text x="10" y="165" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    status : VARCHAR(16)</text>
    <text x="10" y="182" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    created_at : DATETIME</text>
  </g>

  <!-- TABLE 5: CONFIG_BACKUPS (Bottom Center) -->
  <g transform="translate(370, 420)">
    <rect x="0" y="0" width="260" height="170" rx="6" fill="#ffffff" stroke="#8b5cf6" stroke-width="2"/>
    <rect x="0" y="0" width="260" height="26" rx="5" fill="#8b5cf6"/>
    <text x="130" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">CONFIG_BACKUPS</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  device_id : INTEGER</text>
    <text x="10" y="85" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    backup_text : TEXT</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    backup_type : VARCHAR(16)</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    filename : VARCHAR(128)</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    file_size_bytes : INTEGER</text>
    <text x="10" y="162" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    created_at : DATETIME</text>
  </g>

  <!-- TABLE 6: PING_RESULTS (Bottom Right) -->
  <g transform="translate(710, 420)">
    <rect x="0" y="0" width="250" height="170" rx="6" fill="#ffffff" stroke="#f59e0b" stroke-width="2"/>
    <rect x="0" y="0" width="250" height="26" rx="5" fill="#f59e0b"/>
    <text x="125" y="18" fill="#ffffff" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">PING_RESULTS</text>
    <text x="10" y="45" fill="#0284c7" font-size="10" font-weight="bold" font-family="Consolas, monospace">PK  id : INTEGER</text>
    <text x="10" y="65" fill="#dc2626" font-size="10" font-weight="bold" font-family="Consolas, monospace">FK  device_id : INTEGER</text>
    <text x="10" y="85" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    response_time_ms : FLOAT</text>
    <text x="10" y="105" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    packet_loss_pct : FLOAT</text>
    <text x="10" y="125" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    status : VARCHAR(16)</text>
    <text x="10" y="145" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    timestamp : DATETIME</text>
    <text x="10" y="162" fill="#0f172a" font-size="10" font-family="Consolas, monospace">    raw_output : TEXT</text>
  </g>

  <!-- CONNECTIONS (Crow's foot / lines) -->
  <!-- DEVICES -> INTERFACES (1:N) -->
  <line x1="370" y1="180" x2="290" y2="180" stroke="#0284c7" stroke-width="2"/>
  <circle cx="360" cy="180" r="4" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
  <line x1="290" y1="173" x2="300" y2="180" stroke="#0284c7" stroke-width="2"/>
  <line x1="290" y1="187" x2="300" y2="180" stroke="#0284c7" stroke-width="2"/>
  <text x="325" y="173" fill="#0369a1" font-size="9" font-weight="bold">1:N</text>

  <!-- DEVICES -> TOPOLOGY_LINKS (1:N) -->
  <line x1="630" y1="180" x2="710" y2="180" stroke="#10b981" stroke-width="2"/>
  <circle cx="640" cy="180" r="4" fill="#ffffff" stroke="#10b981" stroke-width="1.5"/>
  <line x1="710" y1="173" x2="700" y2="180" stroke="#10b981" stroke-width="2"/>
  <line x1="710" y1="187" x2="700" y2="180" stroke="#10b981" stroke-width="2"/>
  <text x="660" y="173" fill="#047857" font-size="9" font-weight="bold">1:N</text>

  <!-- DEVICES -> FAULT_INCIDENTS (1:N) -->
  <line x1="430" y1="310" x2="200" y2="420" stroke="#ef4444" stroke-width="2"/>
  <text x="300" y="360" fill="#b91c1c" font-size="9" font-weight="bold">1:N</text>

  <!-- DEVICES -> CONFIG_BACKUPS (1:N) -->
  <line x1="500" y1="310" x2="500" y2="420" stroke="#8b5cf6" stroke-width="2"/>
  <text x="505" y="370" fill="#6d28d9" font-size="9" font-weight="bold">1:N</text>

  <!-- DEVICES -> PING_RESULTS (1:N) -->
  <line x1="570" y1="310" x2="770" y2="420" stroke="#f59e0b" stroke-width="2"/>
  <text x="680" y="360" fill="#b45309" font-size="9" font-weight="bold">1:N</text>
</svg>'''

# -------------------------------------------------------------
# 7. DFD Level 0 (Context Diagram) (Realistic Vector)
# -------------------------------------------------------------
svg_07_dfd0 = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 620" width="100%" height="100%">
  <defs>
    <linearGradient id="dfdGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0284c7"/>
      <stop offset="100%" stop-color="#0369a1"/>
    </linearGradient>
    <filter id="dfdShadow" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#000" flood-opacity="0.1"/>
    </filter>
  </defs>

  <rect width="1000" height="620" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="950" height="42" rx="6" fill="#0f172a"/>
  <text x="500" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 3.1: NetFault NOC Data Flow Diagram Level 0 (Context Diagram)
  </text>

  <!-- CENTRAL PROCESS 0.0 -->
  <circle cx="500" cy="330" r="115" fill="#ffffff" stroke="#0284c7" stroke-width="3" filter="url(#dfdShadow)"/>
  <circle cx="500" cy="330" r="105" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1.5"/>
  <text x="500" y="295" fill="#0284c7" font-size="14" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">0.0</text>
  <text x="500" y="325" fill="#0f172a" font-size="16" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">NetFault NOC</text>
  <text x="500" y="348" fill="#0369a1" font-size="14" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Central Controller</text>
  <text x="500" y="375" fill="#64748b" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">(FastAPI Engine Core)</text>

  <!-- ENTITY 1: Network Engineer / Operator (Top Left) -->
  <g transform="translate(60, 90)">
    <rect x="0" y="0" width="220" height="90" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="2" filter="url(#dfdShadow)"/>
    <rect x="0" y="0" width="220" height="24" rx="4" fill="#0f172a"/>
    <text x="110" y="17" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">EXTERNAL ENTITY</text>
    <text x="110" y="52" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">NOC Operator /</text>
    <text x="110" y="72" fill="#0369a1" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Network Administrator</text>
  </g>

  <!-- ENTITY 2: GNS3 Server Simulation (Top Right) -->
  <g transform="translate(720, 90)">
    <rect x="0" y="0" width="220" height="90" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="2" filter="url(#dfdShadow)"/>
    <rect x="0" y="0" width="220" height="24" rx="4" fill="#0f172a"/>
    <text x="110" y="17" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">EXTERNAL ENTITY</text>
    <text x="110" y="52" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">GNS3 Server Engine</text>
    <text x="110" y="72" fill="#0369a1" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">REST Controller (3080)</text>
  </g>

  <!-- ENTITY 3: Network Devices / Cisco IOS (Bottom Right) -->
  <g transform="translate(720, 480)">
    <rect x="0" y="0" width="220" height="90" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="2" filter="url(#dfdShadow)"/>
    <rect x="0" y="0" width="220" height="24" rx="4" fill="#0f172a"/>
    <text x="110" y="17" fill="#ffffff" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">EXTERNAL ENTITY</text>
    <text x="110" y="52" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Virtual &amp; Physical</text>
    <text x="110" y="72" fill="#0369a1" font-size="12" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Cisco IOS Nodes</text>
  </g>

  <!-- DATA STORE: SQLite Database (Bottom Left) -->
  <g transform="translate(60, 480)">
    <line x1="0" y1="0" x2="220" y2="0" stroke="#0284c7" stroke-width="2.5"/>
    <line x1="0" y1="80" x2="220" y2="80" stroke="#0284c7" stroke-width="2.5"/>
    <rect x="0" y="2" width="220" height="76" fill="#f0f9ff"/>
    <text x="25" y="32" fill="#0284c7" font-size="12" font-weight="bold" font-family="Segoe UI, Arial">D1</text>
    <text x="115" y="32" fill="#0f172a" font-size="13" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">SQLite3 Relational DB</text>
    <text x="115" y="58" fill="#64748b" font-size="10.5" font-family="Segoe UI, Arial" text-anchor="middle">Telemetry, Nodes, Links &amp; RCA</text>
  </g>

  <!-- FLOW ARROWS -->
  <!-- 1. Operator -> System (Commands) -->
  <path d="M 280 145 C 380 170, 400 230, 420 260" fill="none" stroke="#0284c7" stroke-width="2"/>
  <polygon points="420,260 412,252 422,250" fill="#0284c7"/>
  <text x="350" y="195" fill="#0369a1" font-size="10" font-weight="bold">Studio Form Inputs &amp; CLI Commands</text>

  <!-- 2. System -> Operator (Alerts & Metrics) -->
  <path d="M 405 285 C 360 250, 310 200, 280 175" fill="none" stroke="#16a34a" stroke-width="2"/>
  <polygon points="280,175 288,181 282,187" fill="#16a34a"/>
  <text x="270" y="250" fill="#15803d" font-size="10" font-weight="bold">Real-time Topology &amp; RCA Alerts</text>

  <!-- 3. System -> GNS3 Server (Sync request) -->
  <path d="M 590 260 C 620 220, 660 175, 720 150" fill="none" stroke="#0284c7" stroke-width="2"/>
  <polygon points="720,150 710,150 715,158" fill="#0284c7"/>
  <text x="640" y="195" fill="#0369a1" font-size="10" font-weight="bold">Node Control &amp; Sync Trigger</text>

  <!-- 4. GNS3 Server -> System (Topology JSON) -->
  <path d="M 720 125 C 650 160, 620 200, 580 235" fill="none" stroke="#16a34a" stroke-width="2"/>
  <polygon points="580,235 588,230 584,223" fill="#16a34a"/>
  <text x="635" y="145" fill="#15803d" font-size="10" font-weight="bold">Topology Coordinates &amp; Nodes JSON</text>

  <!-- 5. System -> Devices (Pings & CLI) -->
  <path d="M 590 390 C 640 430, 670 480, 720 515" fill="none" stroke="#0284c7" stroke-width="2"/>
  <polygon points="720,515 711,514 716,506" fill="#0284c7"/>
  <text x="645" y="445" fill="#0369a1" font-size="10" font-weight="bold">ICMP Pings &amp; Telnet Sockets</text>

  <!-- 6. Devices -> System (Echo Replies) -->
  <path d="M 720 540 C 660 520, 610 470, 575 425" fill="none" stroke="#16a34a" stroke-width="2"/>
  <polygon points="575,425 578,434 585,429" fill="#16a34a"/>
  <text x="650" y="510" fill="#15803d" font-size="10" font-weight="bold">ICMP Replies &amp; CLI Outputs</text>

  <!-- 7. System <-> DB -->
  <path d="M 420 395 C 360 440, 310 480, 280 505" fill="none" stroke="#334155" stroke-width="2"/>
  <polygon points="280,505 289,503 285,496" fill="#334155"/>
  <text x="290" y="440" fill="#334155" font-size="10" font-weight="bold">Persist Telemetry &amp; Backups</text>

  <path d="M 280 525 C 330 500, 380 470, 405 425" fill="none" stroke="#334155" stroke-width="2"/>
  <polygon points="405,425 397,429 403,435" fill="#334155"/>
  <text x="315" y="525" fill="#334155" font-size="10" font-weight="bold">Read Historical Logs &amp; Links</text>
</svg>'''

# -------------------------------------------------------------
# 8. DFD Level 1 (Process Decomposition) (Realistic Vector)
# -------------------------------------------------------------
svg_08_dfd1 = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 850" width="100%" height="100%">
  <defs>
    <filter id="pShadow" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000" flood-opacity="0.1"/>
    </filter>
  </defs>

  <rect width="1000" height="850" fill="#f8fafc" rx="8" stroke="#cbd5e1" stroke-width="2"/>

  <!-- Title -->
  <rect x="25" y="15" width="950" height="42" rx="6" fill="#0f172a"/>
  <text x="500" y="42" fill="#ffffff" font-size="17" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">
    Figure 3.2: NetFault NOC Data Flow Diagram Level 1 (Process Decomposition)
  </text>

  <!-- PROCESS 1.0 (Top Right) -->
  <g transform="translate(680, 80)">
    <circle cx="80" cy="50" r="48" fill="#f0f9ff" stroke="#0284c7" stroke-width="2" filter="url(#pShadow)"/>
    <text x="80" y="38" fill="#0284c7" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">1.0</text>
    <text x="80" y="56" fill="#0f172a" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">GNS3 Sync</text>
    <text x="80" y="72" fill="#64748b" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">&amp; Discovery</text>
  </g>

  <!-- PROCESS 2.0 (Center Left) -->
  <g transform="translate(180, 250)">
    <circle cx="80" cy="50" r="48" fill="#f0f9ff" stroke="#0284c7" stroke-width="2" filter="url(#pShadow)"/>
    <text x="80" y="38" fill="#0284c7" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">2.0</text>
    <text x="80" y="56" fill="#0f172a" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Telemetry</text>
    <text x="80" y="72" fill="#64748b" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">Sweeper Pool</text>
  </g>

  <!-- PROCESS 3.0 (Center) -->
  <g transform="translate(450, 390)">
    <circle cx="80" cy="50" r="50" fill="#fffbeb" stroke="#f59e0b" stroke-width="2.5" filter="url(#pShadow)"/>
    <text x="80" y="38" fill="#b45309" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">3.0</text>
    <text x="80" y="56" fill="#0f172a" font-size="11.5" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Graph RCA</text>
    <text x="80" y="72" fill="#b45309" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">Engine</text>
  </g>

  <!-- PROCESS 4.0 (Center Right) -->
  <g transform="translate(710, 250)">
    <circle cx="80" cy="50" r="48" fill="#f0fdf4" stroke="#16a34a" stroke-width="2" filter="url(#pShadow)"/>
    <text x="80" y="38" fill="#16a34a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">4.0</text>
    <text x="80" y="56" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">CLI &amp; Studio</text>
    <text x="80" y="72" fill="#166534" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">Provisioning</text>
  </g>

  <!-- PROCESS 5.0 (Bottom Center) -->
  <g transform="translate(450, 710)">
    <circle cx="80" cy="50" r="48" fill="#f0f9ff" stroke="#0284c7" stroke-width="2" filter="url(#pShadow)"/>
    <text x="80" y="38" fill="#0284c7" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">5.0</text>
    <text x="80" y="56" fill="#0f172a" font-size="11" font-weight="bold" font-family="Segoe UI, Arial" text-anchor="middle">Web Dashboard</text>
    <text x="80" y="72" fill="#0369a1" font-size="9.5" font-family="Segoe UI, Arial" text-anchor="middle">Service</text>
  </g>

  <!-- DATA STORES -->
  <!-- D1: Devices -->
  <g transform="translate(440, 190)">
    <line x1="0" y1="0" x2="180" y2="0" stroke="#0284c7" stroke-width="2"/>
    <line x1="0" y1="36" x2="180" y2="36" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="2" width="180" height="32" fill="#ffffff"/>
    <text x="15" y="22" fill="#0284c7" font-size="10" font-weight="bold">D1</text>
    <text x="95" y="22" fill="#0f172a" font-size="11" font-weight="bold" text-anchor="middle">Devices Table</text>
  </g>

  <!-- D2: Interfaces & Metrics -->
  <g transform="translate(140, 520)">
    <line x1="0" y1="0" x2="180" y2="0" stroke="#0284c7" stroke-width="2"/>
    <line x1="0" y1="36" x2="180" y2="36" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="2" width="180" height="32" fill="#ffffff"/>
    <text x="15" y="22" fill="#0284c7" font-size="10" font-weight="bold">D2</text>
    <text x="95" y="22" fill="#0f172a" font-size="11" font-weight="bold" text-anchor="middle">Metrics &amp; Interfaces</text>
  </g>

  <!-- D3: Topology Links -->
  <g transform="translate(440, 560)">
    <line x1="0" y1="0" x2="180" y2="0" stroke="#0284c7" stroke-width="2"/>
    <line x1="0" y1="36" x2="180" y2="36" stroke="#0284c7" stroke-width="2"/>
    <rect x="0" y="2" width="180" height="32" fill="#ffffff"/>
    <text x="15" y="22" fill="#0284c7" font-size="10" font-weight="bold">D3</text>
    <text x="95" y="22" fill="#0f172a" font-size="11" font-weight="bold" text-anchor="middle">Topology Links</text>
  </g>

  <!-- D4: Incidents & Alerts -->
  <g transform="translate(730, 520)">
    <line x1="0" y1="0" x2="180" y2="0" stroke="#ef4444" stroke-width="2"/>
    <line x1="0" y1="36" x2="180" y2="36" stroke="#ef4444" stroke-width="2"/>
    <rect x="0" y="2" width="180" height="32" fill="#ffffff"/>
    <text x="15" y="22" fill="#ef4444" font-size="10" font-weight="bold">D4</text>
    <text x="95" y="22" fill="#991b1b" font-size="11" font-weight="bold" text-anchor="middle">Fault Incidents Log</text>
  </g>

  <!-- EXTERNAL ENTITIES -->
  <!-- GNS3 Server -->
  <rect x="40" y="80" width="160" height="60" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="120" y="105" fill="#334155" font-size="11" font-weight="bold" text-anchor="middle">GNS3 Server (3080)</text>
  <text x="120" y="125" fill="#64748b" font-size="9.5" text-anchor="middle">External Emulation</text>

  <!-- NOC Operator -->
  <rect x="40" y="730" width="160" height="60" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
  <text x="120" y="755" fill="#0284c7" font-size="11" font-weight="bold" text-anchor="middle">NOC Operator / Admin</text>
  <text x="120" y="775" fill="#64748b" font-size="9.5" text-anchor="middle">Browser Dashboard</text>

  <!-- FLOWS -->
  <!-- GNS3 -> 1.0 -->
  <line x1="200" y1="110" x2="680" y2="110" stroke="#0284c7" stroke-width="2"/>
  <text x="440" y="102" fill="#0369a1" font-size="9.5" font-weight="bold">Nodes, Coordinates &amp; Links JSON</text>

  <!-- 1.0 -> D1 & D3 -->
  <line x1="720" y1="160" x2="600" y2="190" stroke="#0284c7" stroke-width="2"/>
  <text x="680" y="180" fill="#0369a1" font-size="9">Upsert Devices</text>

  <!-- D1 -> 2.0 -->
  <line x1="440" y1="215" x2="310" y2="270" stroke="#0284c7" stroke-width="2"/>
  <text x="350" y="235" fill="#0369a1" font-size="9">Active IPs</text>

  <!-- 2.0 -> D2 (Log Metrics) -->
  <line x1="260" y1="350" x2="230" y2="520" stroke="#0284c7" stroke-width="2"/>
  <text x="250" y="440" fill="#0369a1" font-size="9">RTT Latency</text>

  <!-- 2.0 -> 3.0 (Trigger RCA) -->
  <line x1="310" y1="325" x2="460" y2="415" stroke="#f59e0b" stroke-width="2"/>
  <text x="360" y="380" fill="#b45309" font-size="9.5" font-weight="bold">Link/Host Timeout</text>

  <!-- 3.0 -> D4 (Save RCA Alert) -->
  <line x1="600" y1="455" x2="730" y2="520" stroke="#ef4444" stroke-width="2"/>
  <text x="690" y="480" fill="#dc2626" font-size="9.5" font-weight="bold">Root Cause Incident</text>

  <!-- Operator -> 4.0 (Studio Provisioning) -->
  <path d="M 200 750 C 400 780, 850 600, 810 350" fill="none" stroke="#16a34a" stroke-width="2"/>
  <text x="730" y="650" fill="#15803d" font-size="9.5" font-weight="bold">VLAN/STP/OSPF Form Inputs</text>

  <!-- 4.0 -> D1 (Update Config) -->
  <line x1="740" y1="260" x2="620" y2="215" stroke="#16a34a" stroke-width="2"/>
  <text x="680" y="230" fill="#15803d" font-size="9">Verify CLI</text>

  <!-- D1, D2, D3, D4 -> 5.0 (Render Dashboard) -->
  <line x1="260" y1="560" x2="460" y2="720" stroke="#0284c7" stroke-width="1.8"/>
  <line x1="530" y1="600" x2="530" y2="710" stroke="#0284c7" stroke-width="1.8"/>
  <line x1="800" y1="560" x2="600" y2="720" stroke="#0284c7" stroke-width="1.8"/>

  <!-- 5.0 -> Operator (UI View) -->
  <line x1="450" y1="760" x2="200" y2="760" stroke="#0284c7" stroke-width="2.5"/>
  <text x="325" y="752" fill="#0284c7" font-size="10" font-weight="bold">Interactive Canvas &amp; Telemetry UI</text>
</svg>'''

# Save the 8 SVG files in docs/diagrams
files_to_save = {
    "vector_01_architecture.svg": svg_01_arch,
    "vector_02_use_case.svg": svg_02_use_case,
    "vector_03_activity.svg": svg_03_activity,
    "vector_04_sequence.svg": svg_04_sequence,
    "vector_05_class.svg": svg_05_class,
    "vector_06_erd.svg": svg_06_erd,
    "vector_07_dfd0.svg": svg_07_dfd0,
    "vector_08_dfd1.svg": svg_08_dfd1,
}

for name, content in files_to_save.items():
    p = os.path.join(DIAGRAMS_DIR, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved: {p}")

print("All 8 Vector SVGs generated successfully.")
