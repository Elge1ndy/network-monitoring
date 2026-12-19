#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates high-resolution vector (SVG) and raster (PNG) assets for the
Thebes Academy Graduation Project Documentation:
  1. images/vector/thebes_logo.svg & images/raster/thebes_logo.png
  2. images/vector/fig_5_1_ui_layout.svg & images/raster/fig_5_1_ui_layout.png
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"F:\Projects\network")
VEC_DIR = ROOT / "images" / "vector"
RAS_DIR = ROOT / "images" / "raster"
VEC_DIR.mkdir(parents=True, exist_ok=True)
RAS_DIR.mkdir(parents=True, exist_ok=True)

NAVY_THEBES = "#000066"


def get_font(size: int, bold: bool = False, mono: bool = False):
    candidates = []
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_thebes_logo():
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="200" height="200" role="img" aria-label="Thebes Academy Emblem">
  <!-- Circular outer ring (pure stroke, no mask so PDF export stays crisp) -->
  <circle cx="100" cy="100" r="79.5" fill="none" stroke="{NAVY_THEBES}" stroke-width="21"/>
  <!-- Triangular pediment roof -->
  <polygon points="100,34 56,62 144,62" fill="{NAVY_THEBES}"/>
  <!-- Solid T-shaped center (crossbar + central stem) -->
  <path d="M56,69 H144 V92 H112 V145 H88 V92 H56 Z" fill="{NAVY_THEBES}"/>
  <!-- Left & right pillars separated by crisp gaps -->
  <rect x="56" y="100" width="24" height="45" fill="{NAVY_THEBES}"/>
  <rect x="120" y="100" width="24" height="45" fill="{NAVY_THEBES}"/>
</svg>
"""
    svg_path = VEC_DIR / "thebes_logo.svg"
    svg_path.write_text(svg, encoding="utf-8")

    # Render crisp 600x600 transparent PNG (3x supersampled from 1800x1800)
    scale = 9  # 200 * 9 = 1800 -> downsample to 600x600
    W = 200 * scale
    img = Image.new("RGBA", (W, W), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    navy_rgba = (0, 0, 102, 255)

    # Outer ring using a dedicated mask
    ring_mask = Image.new("L", (W, W), 0)
    md = ImageDraw.Draw(ring_mask)
    c = 100 * scale
    r_out = 90 * scale
    r_in = 69 * scale
    md.ellipse((c - r_out, c - r_out, c + r_out, c + r_out), fill=255)
    md.ellipse((c - r_in, c - r_in, c + r_in, c + r_in), fill=0)
    ring_layer = Image.new("RGBA", (W, W), navy_rgba)
    img.paste(ring_layer, (0, 0), ring_mask)

    # Pediment triangle
    d.polygon(
        [(100 * scale, 34 * scale), (56 * scale, 62 * scale), (144 * scale, 62 * scale)],
        fill=navy_rgba,
    )
    # T-shaped crossbar and central stem
    d.rectangle((56 * scale, 69 * scale, 144 * scale, 92 * scale), fill=navy_rgba)
    d.rectangle((88 * scale, 92 * scale, 112 * scale, 145 * scale), fill=navy_rgba)
    # Flanking pillars
    d.rectangle((56 * scale, 100 * scale, 80 * scale, 145 * scale), fill=navy_rgba)
    d.rectangle((120 * scale, 100 * scale, 144 * scale, 145 * scale), fill=navy_rgba)

    out_png = img.resize((600, 600), Image.Resampling.LANCZOS)
    png_path = RAS_DIR / "thebes_logo.png"
    out_png.save(png_path)
    print(f"Generated logo: {svg_path} & {png_path}")


def generate_ui_layout_figure():
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900" role="img" aria-label="NetFault NOC Real-Time Web Interface Layout">
  <defs>
    <style>
      .t-sans { font-family: 'Segoe UI', Arial, sans-serif; }
      .t-mono { font-family: Consolas, 'Courier New', monospace; }
    </style>
  </defs>
  <!-- Background Frame -->
  <rect x="0" y="0" width="1600" height="900" rx="14" fill="#0f172a"/>
  <!-- Top Navigation & Sync Status Bar -->
  <rect x="20" y="18" width="1560" height="72" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <circle cx="56" cy="54" r="14" fill="#0284c7"/>
  <text x="56" y="59" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="700" class="t-sans">NF</text>
  <text x="84" y="49" fill="#f8fafc" font-size="20" font-weight="700" class="t-sans">NetFault NOC — Operational Dashboard</text>
  <text x="84" y="72" fill="#94a3b8" font-size="13" class="t-sans">FastAPI SPA (Port 8000) | GNS3 REST v3/v2 Sync Bridge</text>

  <!-- Top Status Pills -->
  <rect x="690" y="34" width="215" height="40" rx="8" fill="#064e3b" stroke="#10b981" stroke-width="1.5"/>
  <text x="797" y="59" text-anchor="middle" fill="#6ee7b7" font-size="13" font-weight="700" class="t-sans">GNS3 Sync: 2.5s (7 Nodes)</text>

  <rect x="920" y="34" width="195" height="40" rx="8" fill="#0c4a6e" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="1017" y="59" text-anchor="middle" fill="#7dd3fc" font-size="13" font-weight="700" class="t-sans">UI Poll: 8s | ICMP: 30s</text>

  <rect x="1130" y="34" width="210" height="40" rx="8" fill="#1e3a8a" stroke="#60a5fa" stroke-width="1.5"/>
  <text x="1235" y="59" text-anchor="middle" fill="#bfdbfe" font-size="13" font-weight="700" class="t-sans">RCA Graph Eval: 15s</text>

  <rect x="1355" y="34" width="205" height="40" rx="8" fill="#312e81" stroke="#818cf8" stroke-width="1.5"/>
  <text x="1457" y="59" text-anchor="middle" fill="#c7d2fe" font-size="13" font-weight="700" class="t-sans">CLI Lock: RLock Priority</text>

  <!-- Left Navigation Sidebar -->
  <rect x="20" y="106" width="220" height="774" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <text x="40" y="140" fill="#94a3b8" font-size="13" font-weight="700" class="t-sans">NAVIGATION</text>
  <rect x="34" y="158" width="192" height="42" rx="6" fill="#0284c7"/>
  <text x="50" y="184" fill="#ffffff" font-size="14" font-weight="700" class="t-sans">Topology &amp; Health Map</text>
  <rect x="34" y="210" width="192" height="40" rx="6" fill="#0f172a" stroke="#334155"/>
  <text x="50" y="235" fill="#cbd5e1" font-size="14" class="t-sans">RCA &amp; Fault Incidents</text>
  <rect x="34" y="260" width="192" height="40" rx="6" fill="#0f172a" stroke="#334155"/>
  <text x="50" y="285" fill="#cbd5e1" font-size="14" class="t-sans">Device Telemetry Charts</text>
  <rect x="34" y="310" width="192" height="40" rx="6" fill="#0f172a" stroke="#334155"/>
  <text x="50" y="335" fill="#cbd5e1" font-size="14" class="t-sans">Priority-Locked CLI Shell</text>

  <text x="40" y="392" fill="#94a3b8" font-size="13" font-weight="700" class="t-sans">CISCO IOS STUDIOS</text>
  <rect x="34" y="408" width="192" height="38" rx="6" fill="#0f172a" stroke="#0284c7" stroke-width="1.2"/>
  <text x="50" y="432" fill="#7dd3fc" font-size="13.5" class="t-sans">VLAN 802.1Q Studio</text>
  <rect x="34" y="454" width="192" height="38" rx="6" fill="#0f172a" stroke="#0284c7" stroke-width="1.2"/>
  <text x="50" y="478" fill="#7dd3fc" font-size="13.5" class="t-sans">STP Priority Studio</text>
  <rect x="34" y="500" width="192" height="38" rx="6" fill="#0f172a" stroke="#0284c7" stroke-width="1.2"/>
  <text x="50" y="524" fill="#7dd3fc" font-size="13.5" class="t-sans">OSPF Routing Studio</text>
  <rect x="34" y="546" width="192" height="38" rx="6" fill="#0f172a" stroke="#0284c7" stroke-width="1.2"/>
  <text x="50" y="570" fill="#7dd3fc" font-size="13.5" class="t-sans">DHCP Scope Studio</text>
  <rect x="34" y="592" width="192" height="38" rx="6" fill="#0f172a" stroke="#334155"/>
  <text x="50" y="616" fill="#cbd5e1" font-size="13.5" class="t-sans">Config Drift (SHA-256)</text>
  <rect x="34" y="638" width="192" height="38" rx="6" fill="#0f172a" stroke="#334155"/>
  <text x="50" y="662" fill="#cbd5e1" font-size="13.5" class="t-sans">Recovery &amp; Audit Logs</text>

  <!-- Legend Box in Sidebar -->
  <rect x="34" y="710" width="192" height="150" rx="8" fill="#0f172a" stroke="#334155"/>
  <text x="48" y="736" fill="#e2e8f0" font-size="13" font-weight="700" class="t-sans">STATUS ENCODING</text>
  <circle cx="56" cy="764" r="7" fill="#22c55e"/>
  <text x="72" y="769" fill="#cbd5e1" font-size="12.5" class="t-sans">Operational / Online</text>
  <circle cx="56" cy="794" r="7" fill="#f59e0b"/>
  <text x="72" y="799" fill="#cbd5e1" font-size="12.5" class="t-sans">Degraded / Warning</text>
  <circle cx="56" cy="824" r="7" fill="#ef4444"/>
  <text x="72" y="829" fill="#cbd5e1" font-size="12.5" class="t-sans">Down / Root Cause</text>
  <circle cx="56" cy="850" r="7" fill="#64748b"/>
  <text x="72" y="855" fill="#94a3b8" font-size="12.5" class="t-sans">Stopped / Unknown</text>

  <!-- Main Panel 1: Interactive HTML5 Canvas Topology Map -->
  <rect x="256" y="106" width="840" height="420" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <text x="278" y="138" fill="#f8fafc" font-size="16" font-weight="700" class="t-sans">Interactive HTML5 Canvas Topology Map (7-Node Cisco C3725 Enterprise Lab: Routers, Switches &amp; IOS Hosts)</text>
  <rect x="276" y="152" width="800" height="354" rx="8" fill="#0b1220" stroke="#334155"/>

  <!-- Topology Links -->
  <line x1="676" y1="215" x2="496" y2="325" stroke="#22c55e" stroke-width="4"/>
  <line x1="676" y1="215" x2="856" y2="325" stroke="#ef4444" stroke-width="4" stroke-dasharray="8,5"/>
  <line x1="496" y1="325" x2="856" y2="325" stroke="#f59e0b" stroke-width="3"/>
  <line x1="496" y1="325" x2="396" y2="442" stroke="#22c55e" stroke-width="3"/>
  <line x1="496" y1="325" x2="576" y2="442" stroke="#22c55e" stroke-width="3"/>
  <line x1="856" y1="325" x2="776" y2="442" stroke="#ef4444" stroke-width="3"/>
  <line x1="856" y1="325" x2="956" y2="442" stroke="#ef4444" stroke-width="3"/>

  <!-- Core Router R1 -->
  <rect x="616" y="182" width="120" height="58" rx="10" fill="#064e3b" stroke="#22c55e" stroke-width="2.5"/>
  <text x="676" y="207" text-anchor="middle" fill="#ffffff" font-size="15" font-weight="700" class="t-sans">R1 (Core)</text>
  <text x="676" y="227" text-anchor="middle" fill="#a7f3d0" font-size="12" class="t-mono">C3725 IOS 12.4</text>

  <!-- Switch SW1 -->
  <rect x="436" y="298" width="120" height="54" rx="8" fill="#064e3b" stroke="#22c55e" stroke-width="2.5"/>
  <text x="496" y="322" text-anchor="middle" fill="#ffffff" font-size="15" font-weight="700" class="t-sans">SW1</text>
  <text x="496" y="341" text-anchor="middle" fill="#a7f3d0" font-size="12" class="t-mono">NM-16ESW</text>

  <!-- Switch SW2 (Degraded/Down downstream example) -->
  <rect x="796" y="298" width="120" height="54" rx="8" fill="#451a03" stroke="#f59e0b" stroke-width="2.5"/>
  <text x="856" y="322" text-anchor="middle" fill="#ffffff" font-size="15" font-weight="700" class="t-sans">SW2</text>
  <text x="856" y="341" text-anchor="middle" fill="#fde68a" font-size="12" class="t-mono">Link Fault</text>

  <!-- Root Cause Pill on broken link -->
  <rect x="740" y="236" width="146" height="26" rx="5" fill="#7f1d1d" stroke="#ef4444"/>
  <text x="813" y="253" text-anchor="middle" fill="#fecaca" font-size="11.5" font-weight="700" class="t-sans">ROOT CAUSE: Link Down</text>

  <!-- PC1..PC4 -->
  <rect x="347" y="422" width="98" height="44" rx="6" fill="#0f172a" stroke="#22c55e" stroke-width="2"/>
  <text x="396" y="448" text-anchor="middle" fill="#dcfce7" font-size="12" font-weight="700" class="t-sans">PC1 (IOS Host)</text>
  <rect x="529" y="422" width="98" height="44" rx="6" fill="#0f172a" stroke="#22c55e" stroke-width="2"/>
  <text x="578" y="448" text-anchor="middle" fill="#dcfce7" font-size="12" font-weight="700" class="t-sans">PC2 (IOS Host)</text>
  <rect x="731" y="422" width="90" height="44" rx="6" fill="#450a0a" stroke="#ef4444" stroke-width="2"/>
  <text x="776" y="448" text-anchor="middle" fill="#fecaca" font-size="13.5" font-weight="700" class="t-sans">PC3 (Symp.)</text>
  <rect x="911" y="422" width="90" height="44" rx="6" fill="#450a0a" stroke="#ef4444" stroke-width="2"/>
  <text x="956" y="448" text-anchor="middle" fill="#fecaca" font-size="13.5" font-weight="700" class="t-sans">PC4 (Symp.)</text>

  <!-- Right Top Panel: RCA & Approval-Gated Recovery -->
  <rect x="1112" y="106" width="468" height="420" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <text x="1134" y="138" fill="#f8fafc" font-size="16" font-weight="700" class="t-sans">RCA &amp; Approval-Gated Recovery Center</text>
  <rect x="1132" y="154" width="428" height="122" rx="8" fill="#450a0a" stroke="#ef4444" stroke-width="1.5"/>
  <text x="1148" y="180" fill="#fecaca" font-size="14" font-weight="700" class="t-sans">Active Root Cause #RC-104 (Confidence: 92%)</text>
  <text x="1148" y="204" fill="#fee2e2" font-size="12.5" class="t-sans">Origin: R1 Fa0/1 &lt;-&gt; SW2 Fa0/0 (Link / Interface Down)</text>
  <text x="1148" y="226" fill="#fca5a5" font-size="12.5" class="t-sans">Suppressed Downstream Symptoms: PC3, PC4</text>
  <text x="1148" y="248" fill="#cbd5e1" font-size="12" class="t-sans">Corroborated by: ICMP Loss + %LINK-3-UPDOWN Syslog</text>

  <rect x="1132" y="292" width="428" height="214" rx="8" fill="#0f172a" stroke="#334155"/>
  <text x="1148" y="318" fill="#38bdf8" font-size="13.5" font-weight="700" class="t-sans">Proposed Recovery Plan (Whitelist Verified)</text>
  <text x="1148" y="346" fill="#e2e8f0" font-size="12.5" class="t-mono">configure terminal</text>
  <text x="1148" y="368" fill="#e2e8f0" font-size="12.5" class="t-mono">interface FastEthernet0/1</text>
  <text x="1148" y="390" fill="#e2e8f0" font-size="12.5" class="t-mono"> no shutdown</text>
  <text x="1148" y="412" fill="#e2e8f0" font-size="12.5" class="t-mono">end</text>
  <rect x="1148" y="438" width="190" height="44" rx="6" fill="#059669"/>
  <text x="1243" y="465" text-anchor="middle" fill="#ffffff" font-size="13" font-weight="700" class="t-sans">Approve &amp; Execute Fix</text>
  <rect x="1354" y="438" width="188" height="44" rx="6" fill="#334155"/>
  <text x="1448" y="465" text-anchor="middle" fill="#e2e8f0" font-size="13" font-weight="700" class="t-sans">Inspect Impact Report</text>

  <!-- Bottom Left Panel: Chart.js Telemetry & Config Cache -->
  <rect x="256" y="542" width="650" height="338" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <text x="278" y="574" fill="#f8fafc" font-size="16" font-weight="700" class="t-sans">Live Telemetry &amp; Chart.js Metrics (RTT, CPU/RAM, SNMPv2c)</text>
  <rect x="276" y="590" width="610" height="270" rx="8" fill="#0f172a" stroke="#334155"/>
  <!-- Simulated Chart Grid & Trend Line -->
  <line x1="316" y1="630" x2="856" y2="630" stroke="#1e293b" stroke-width="1.5"/>
  <line x1="316" y1="680" x2="856" y2="680" stroke="#1e293b" stroke-width="1.5"/>
  <line x1="316" y1="730" x2="856" y2="730" stroke="#1e293b" stroke-width="1.5"/>
  <line x1="316" y1="780" x2="856" y2="780" stroke="#334155" stroke-width="2"/>
  <polyline points="326,745 400,722 474,734 548,690 622,704 696,670 770,685 846,658" fill="none" stroke="#38bdf8" stroke-width="4"/>
  <polyline points="326,765 400,760 474,752 548,748 622,756 696,738 770,744 846,730" fill="none" stroke="#10b981" stroke-width="3"/>
  <text x="326" y="818" fill="#7dd3fc" font-size="13" font-weight="700" class="t-sans">ICMP RTT Avg: 4.2 ms   |   CPU 1m: 12%   |   RAM Free: 74%</text>
  <text x="326" y="842" fill="#94a3b8" font-size="12" class="t-sans">deviceConfigCache active: Running-config SHA-256 baseline verified (No Drift)</text>

  <!-- Bottom Right Panel: Priority-Locked Web CLI Terminal -->
  <rect x="922" y="542" width="658" height="338" rx="10" fill="#1e293b" stroke="#334155" stroke-width="2"/>
  <text x="944" y="574" fill="#f8fafc" font-size="16" font-weight="700" class="t-sans">Embedded Web CLI Terminal (RLock + User Priority)</text>
  <rect x="942" y="590" width="618" height="270" rx="8" fill="#020617" stroke="#334155"/>
  <text x="960" y="622" fill="#38bdf8" font-size="13" font-weight="700" class="t-mono">POST /api/devices/1/cli/exec [priority="user", RLock acquired]</text>
  <text x="960" y="654" fill="#4ade80" font-size="13" class="t-mono">R1# show ip interface brief</text>
  <text x="960" y="680" fill="#cbd5e1" font-size="12.5" class="t-mono">Interface       IP-Address      OK? Method Status                Protocol</text>
  <text x="960" y="704" fill="#cbd5e1" font-size="12.5" class="t-mono">FastEthernet0/0 192.168.10.1    YES NVRAM  up                    up</text>
  <text x="960" y="728" fill="#f87171" font-size="12.5" class="t-mono">FastEthernet0/1 192.168.20.1    YES NVRAM  administratively down down</text>
  <text x="960" y="758" fill="#94a3b8" font-size="12.5" class="t-mono">R1# show spanning-tree summary | include Root</text>
  <text x="960" y="782" fill="#cbd5e1" font-size="12.5" class="t-mono">Switch is in pvst mode | Root bridge for: VLAN0010, VLAN0020</text>
  <rect x="960" y="806" width="582" height="36" rx="5" fill="#0f172a" stroke="#0284c7"/>
  <text x="974" y="829" fill="#7dd3fc" font-size="13" class="t-mono">R1# _  (Command history &amp; platform guard enabled)</text>
</svg>
"""
    svg_path = VEC_DIR / "fig_5_1_ui_layout.svg"
    svg_path.write_text(svg, encoding="utf-8")

    # Also build crisp 1600x900 PNG for DOCX embedding
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), "#0f172a")
    d = ImageDraw.Draw(img)

    # Top Bar
    d.rounded_rectangle((20, 18, 1580, 90), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.ellipse((42, 40, 70, 68), fill="#0284c7")
    d.text((48, 46), "NF", font=get_font(14, True), fill="white")
    d.text((84, 30), "NetFault NOC - Operational Dashboard", font=get_font(20, True), fill="#f8fafc")
    d.text((84, 58), "FastAPI SPA (Port 8000) | GNS3 REST v3/v2 Sync Bridge", font=get_font(13), fill="#94a3b8")

    pills = [
        (690, 905, "#064e3b", "#10b981", "#6ee7b7", "GNS3 Sync: 2.5s (7 Nodes)"),
        (920, 1115, "#0c4a6e", "#38bdf8", "#7dd3fc", "UI Poll: 8s | ICMP: 30s"),
        (1130, 1340, "#1e3a8a", "#60a5fa", "#bfdbfe", "RCA Graph Eval: 15s"),
        (1355, 1560, "#312e81", "#818cf8", "#c7d2fe", "CLI Lock: RLock Priority"),
    ]
    for x1, x2, fill, outline, tc, label in pills:
        d.rounded_rectangle((x1, 34, x2, 74), radius=8, fill=fill, outline=outline, width=2)
        bb = d.textbbox((0, 0), label, font=get_font(13, True))
        d.text(((x1 + x2 - (bb[2] - bb[0])) // 2, 46), label, font=get_font(13, True), fill=tc)

    # Left Sidebar
    d.rounded_rectangle((20, 106, 240, 880), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.text((40, 126), "NAVIGATION", font=get_font(13, True), fill="#94a3b8")
    nav_items = [
        ("Topology & Health Map", True),
        ("RCA & Fault Incidents", False),
        ("Device Telemetry Charts", False),
        ("Priority-Locked CLI Shell", False),
    ]
    y = 158
    for label, active in nav_items:
        d.rounded_rectangle(
            (34, y, 226, y + 40),
            radius=6,
            fill="#0284c7" if active else "#0f172a",
            outline=None if active else "#334155",
            width=1,
        )
        d.text((48, y + 12), label, font=get_font(13, active), fill="#ffffff" if active else "#cbd5e1")
        y += 50

    d.text((40, 376), "CISCO IOS STUDIOS", font=get_font(13, True), fill="#94a3b8")
    studios = [
        ("VLAN 802.1Q Studio", True),
        ("STP Priority Studio", True),
        ("OSPF Routing Studio", True),
        ("DHCP Scope Studio", True),
        ("Config Drift (SHA-256)", False),
        ("Recovery & Audit Logs", False),
    ]
    y = 408
    for label, hl in studios:
        d.rounded_rectangle(
            (34, y, 226, y + 38),
            radius=6,
            fill="#0f172a",
            outline="#0284c7" if hl else "#334155",
            width=1,
        )
        d.text((48, y + 11), label, font=get_font(13), fill="#7dd3fc" if hl else "#cbd5e1")
        y += 46

    d.rounded_rectangle((34, 710, 226, 860), radius=8, fill="#0f172a", outline="#334155", width=1)
    d.text((48, 722), "STATUS ENCODING", font=get_font(13, True), fill="#e2e8f0")
    legend = [
        (756, "#22c55e", "Operational / Online"),
        (786, "#f59e0b", "Degraded / Warning"),
        (816, "#ef4444", "Down / Root Cause"),
        (842, "#64748b", "Stopped / Unknown"),
    ]
    for ly, col, txt in legend:
        d.ellipse((49, ly, 63, ly + 14), fill=col)
        d.text((72, ly), txt, font=get_font(12), fill="#cbd5e1")

    # Main Panel 1: Topology Map
    d.rounded_rectangle((256, 106, 1096, 526), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.text((278, 122), "Interactive HTML5 Canvas Topology Map (7-Node Cisco C3725 Lab: Routers, Switches & IOS Hosts)", font=get_font(16, True), fill="#f8fafc")
    d.rounded_rectangle((276, 152, 1076, 506), radius=8, fill="#0b1220", outline="#334155", width=1)

    d.line((676, 215, 496, 325), fill="#22c55e", width=4)
    d.line((676, 215, 856, 325), fill="#ef4444", width=4)
    d.line((496, 325, 856, 325), fill="#f59e0b", width=3)
    d.line((496, 325, 396, 442), fill="#22c55e", width=3)
    d.line((496, 325, 576, 442), fill="#22c55e", width=3)
    d.line((856, 325, 776, 442), fill="#ef4444", width=3)
    d.line((856, 325, 956, 442), fill="#ef4444", width=3)

    # Nodes
    d.rounded_rectangle((616, 182, 736, 240), radius=10, fill="#064e3b", outline="#22c55e", width=3)
    d.text((642, 193), "R1 (Core)", font=get_font(15, True), fill="#ffffff")
    d.text((630, 215), "C3725 IOS 12.4", font=get_font(12, False, True), fill="#a7f3d0")

    d.rounded_rectangle((436, 298, 556, 352), radius=8, fill="#064e3b", outline="#22c55e", width=3)
    d.text((478, 307), "SW1", font=get_font(15, True), fill="#ffffff")
    d.text((462, 329), "NM-16ESW", font=get_font(12, False, True), fill="#a7f3d0")

    d.rounded_rectangle((796, 298, 916, 352), radius=8, fill="#451a03", outline="#f59e0b", width=3)
    d.text((838, 307), "SW2", font=get_font(15, True), fill="#ffffff")
    d.text((826, 329), "Link Fault", font=get_font(12, False, True), fill="#fde68a")

    d.rounded_rectangle((736, 236, 890, 262), radius=5, fill="#7f1d1d", outline="#ef4444", width=1)
    d.text((744, 242), "ROOT CAUSE: Link Down", font=get_font(11, True), fill="#fecaca")

    for px, lbl, bg, bd, tc in [
        (349, "PC1 (IOS Host)", "#0f172a", "#22c55e", "#dcfce7"),
        (529, "PC2 (IOS Host)", "#0f172a", "#22c55e", "#dcfce7"),
        (731, "PC3 (Symp.)", "#450a0a", "#ef4444", "#fecaca"),
        (911, "PC4 (Symp.)", "#450a0a", "#ef4444", "#fecaca"),
    ]:
        d.rounded_rectangle((px, 422, px + 96, 466), radius=6, fill=bg, outline=bd, width=2)
        d.text((px + 7, 437), lbl, font=get_font(11.5, True), fill=tc)

    # Right Top Panel: RCA & Recovery
    d.rounded_rectangle((1112, 106, 1580, 526), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.text((1134, 122), "RCA & Approval-Gated Recovery Center", font=get_font(16, True), fill="#f8fafc")
    d.rounded_rectangle((1132, 154, 1560, 276), radius=8, fill="#450a0a", outline="#ef4444", width=2)
    d.text((1148, 166), "Active Root Cause #RC-104 (Confidence: 92%)", font=get_font(14, True), fill="#fecaca")
    d.text((1148, 192), "Origin: R1 Fa0/1 <-> SW2 Fa0/0 (Link / Interface Down)", font=get_font(12), fill="#fee2e2")
    d.text((1148, 214), "Suppressed Downstream Symptoms: PC3, PC4", font=get_font(12), fill="#fca5a5")
    d.text((1148, 236), "Corroborated by: ICMP Loss + %LINK-3-UPDOWN Syslog", font=get_font(12), fill="#cbd5e1")

    d.rounded_rectangle((1132, 292, 1560, 506), radius=8, fill="#0f172a", outline="#334155", width=1)
    d.text((1148, 304), "Proposed Recovery Plan (Whitelist Verified)", font=get_font(13, True), fill="#38bdf8")
    for idx, line in enumerate(["configure terminal", "interface FastEthernet0/1", " no shutdown", "end"]):
        d.text((1148, 334 + idx * 22), line, font=get_font(13, False, True), fill="#e2e8f0")
    d.rounded_rectangle((1148, 438, 1338, 482), radius=6, fill="#059669")
    d.text((1166, 452), "Approve & Execute Fix", font=get_font(13, True), fill="#ffffff")
    d.rounded_rectangle((1354, 438, 1542, 482), radius=6, fill="#334155")
    d.text((1376, 452), "Inspect Impact Report", font=get_font(13, True), fill="#e2e8f0")

    # Bottom Left Panel: Telemetry Charts
    d.rounded_rectangle((256, 542, 906, 880), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.text((278, 558), "Live Telemetry & Chart.js Metrics (RTT, CPU/RAM, SNMPv2c)", font=get_font(16, True), fill="#f8fafc")
    d.rounded_rectangle((276, 590, 886, 860), radius=8, fill="#0f172a", outline="#334155", width=1)
    for gy in (630, 680, 730, 780):
        d.line((316, gy, 856, gy), fill="#1e293b" if gy < 780 else "#334155", width=2)
    d.line([(326, 745), (400, 722), (474, 734), (548, 690), (622, 704), (696, 670), (770, 685), (846, 658)], fill="#38bdf8", width=4)
    d.line([(326, 765), (400, 760), (474, 752), (548, 748), (622, 756), (696, 738), (770, 744), (846, 730)], fill="#10b981", width=3)
    d.text((326, 804), "ICMP RTT Avg: 4.2 ms  |  CPU 1m: 12%  |  RAM Free: 74%", font=get_font(13, True), fill="#7dd3fc")
    d.text((326, 830), "deviceConfigCache active: Running-config SHA-256 verified (No Drift)", font=get_font(12), fill="#94a3b8")

    # Bottom Right Panel: Embedded Web CLI Terminal
    d.rounded_rectangle((922, 542, 1580, 880), radius=10, fill="#1e293b", outline="#334155", width=2)
    d.text((944, 558), "Embedded Web CLI Terminal (RLock + User Priority)", font=get_font(16, True), fill="#f8fafc")
    d.rounded_rectangle((942, 590, 1560, 860), radius=8, fill="#020617", outline="#334155", width=1)
    d.text((960, 608), 'POST /api/devices/1/cli/exec [priority="user", RLock acquired]', font=get_font(13, True, True), fill="#38bdf8")
    d.text((960, 640), "R1# show ip interface brief", font=get_font(13, False, True), fill="#4ade80")
    d.text((960, 666), "Interface       IP-Address   OK? Method Status               Protocol", font=get_font(12, False, True), fill="#cbd5e1")
    d.text((960, 690), "FastEthernet0/0 192.168.10.1 YES NVRAM  up                   up", font=get_font(12, False, True), fill="#cbd5e1")
    d.text((960, 714), "FastEthernet0/1 192.168.20.1 YES NVRAM  administratively dn  down", font=get_font(12, False, True), fill="#f87171")
    d.text((960, 744), "R1# show spanning-tree summary | include Root", font=get_font(12, False, True), fill="#94a3b8")
    d.text((960, 768), "Switch is in pvst mode | Root bridge for: VLAN0010, VLAN0020", font=get_font(12, False, True), fill="#cbd5e1")
    d.rounded_rectangle((960, 804, 1542, 842), radius=5, fill="#0f172a", outline="#0284c7", width=1)
    d.text((974, 816), "R1# _  (Command history & platform guard enabled)", font=get_font(13, False, True), fill="#7dd3fc")

    png_path = RAS_DIR / "fig_5_1_ui_layout.png"
    img.save(png_path)
    print(f"Generated UI diagram: {svg_path} & {png_path}")


if __name__ == "__main__":
    generate_thebes_logo()
    generate_ui_layout_figure()
