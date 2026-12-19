#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates the 7-Chapter Academic Graduation Project Documentation matching the
Thebes Academy / Thebes Higher Institute for Computer and Management Sciences template:
- Master HTML: docs/graduation_project_documentation.html
- Output PDF: NetFault_NOC_Graduation_Project_Documentation.pdf
"""

import os
from pathlib import Path

ROOT = Path(r"F:\Projects\network")


def load_svg(filename: str) -> str:
    svg_path = ROOT / "images" / "vector" / filename
    if svg_path.exists():
        return svg_path.read_text(encoding="utf-8")
    return f"<!-- SVG {filename} not found -->"


def get_css() -> str:
    return """
<style>
  @page {
    size: A4 portrait;
    margin: 20mm 16mm 20mm 16mm;
  }

  @page front_clean {
    margin: 16mm 16mm 16mm 16mm;
  }

  body {
    font-family: 'Times New Roman', Georgia, serif;
    color: #1e293b;
    line-height: 1.48;
    font-size: 10.5pt;
    margin: 0;
    padding: 0;
  }

  .page-break { page-break-before: always; }
  .no-break { page-break-inside: avoid; }

  /* Institutional Header (Cover, Bonafide, Evaluation) */
  .inst-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 2.5px solid #000066;
    padding-bottom: 10px;
    margin-bottom: 18px;
  }
  .inst-logo {
    width: 96px;
    height: 96px;
    flex-shrink: 0;
  }
  .inst-logo svg {
    width: 96px;
    height: 96px;
    display: block;
  }
  .inst-titles {
    flex-grow: 1;
    text-align: center;
    padding-left: 14px;
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #000066;
  }
  .inst-titles .ministry {
    font-size: 12.5pt;
    font-weight: 700;
    letter-spacing: 0.4px;
  }
  .inst-titles .academy {
    font-size: 13.5pt;
    font-weight: 800;
    margin: 2px 0;
  }
  .inst-titles .institute {
    font-size: 11.5pt;
    font-weight: 700;
  }

  /* Cover Page */
  .cover-page {
    height: 238mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: 2px solid #000066;
    padding: 14px 22px;
    box-sizing: border-box;
    background: #ffffff;
    page-break-inside: avoid;
  }
  .cover-center {
    text-align: center;
    margin: 14px 0;
  }
  .cover-project-name {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 20pt;
    font-weight: 800;
    color: #000066;
    line-height: 1.28;
    margin: 10px 0 8px 0;
  }
  .cover-project-sub {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 11pt;
    font-weight: 600;
    color: #1e3a8a;
    max-width: 92%;
    margin: 0 auto 18px auto;
  }
  .cover-by-label {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 12pt;
    font-weight: 700;
    color: #000066;
    margin-top: 12px;
    margin-bottom: 6px;
  }
  .user-list {
    list-style: none;
    padding: 0;
    margin: 0 auto 16px auto;
    font-size: 11pt;
    line-height: 1.65;
    color: #0f172a;
    font-weight: 600;
  }
  .supervisor-block {
    margin: 14px 0;
    font-family: 'Segoe UI', Arial, sans-serif;
  }
  .supervisor-label {
    font-size: 11.5pt;
    font-weight: 700;
    color: #000066;
  }
  .supervisor-name {
    font-size: 12.5pt;
    font-weight: 700;
    color: #0f172a;
    margin-top: 3px;
  }
  .cover-footer {
    text-align: center;
    font-size: 10.5pt;
    line-height: 1.55;
    color: #1e293b;
    border-top: 1.5px solid #cbd5e1;
    padding-top: 12px;
  }
  .cover-location-year {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 700;
    color: #000066;
    margin-top: 8px;
    font-size: 11.5pt;
  }

  /* Certificates */
  .cert-page {
    height: 238mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: 1.5px solid #000066;
    padding: 14px 24px;
    box-sizing: border-box;
    page-break-inside: avoid;
  }
  .cert-title {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 17pt;
    font-weight: 800;
    color: #000066;
    text-align: center;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin: 14px 0 18px 0;
    text-decoration: underline;
  }
  .cert-body {
    font-size: 11.5pt;
    line-height: 1.7;
    color: #0f172a;
    text-align: justify;
  }
  .cert-signatures {
    display: flex;
    justify-content: space-between;
    margin-top: 48px;
    padding: 0 16px;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 10.5pt;
    font-weight: 700;
    color: #000066;
    text-align: center;
  }
  .sig-col {
    width: 42%;
  }
  .sig-line {
    border-top: 1.5px solid #000066;
    margin-top: 34px;
    padding-top: 6px;
  }
  .eval-checkbox-row {
    margin: 9px 0;
    font-size: 11pt;
    line-height: 1.6;
  }
  .blank-line {
    border-bottom: 1px dotted #475569;
    height: 22px;
    margin: 4px 0;
  }

  /* Headings & Body */
  h1 {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 16pt;
    color: #000066;
    border-bottom: 2px solid #0284c7;
    padding-bottom: 4px;
    margin-top: 8px;
    margin-bottom: 11px;
    letter-spacing: 0.3px;
  }
  h2 {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 12.2pt;
    color: #0f172a;
    border-left: 3.5px solid #0284c7;
    padding-left: 8px;
    margin-top: 13px;
    margin-bottom: 6px;
    page-break-after: avoid;
  }
  h3 {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 10.8pt;
    color: #000066;
    margin-top: 10px;
    margin-bottom: 5px;
    page-break-after: avoid;
  }
  p {
    margin-top: 0;
    margin-bottom: 8px;
    text-align: justify;
  }
  ul, ol {
    margin-top: 0;
    margin-bottom: 8px;
    padding-left: 22px;
  }
  li {
    margin-bottom: 4px;
    text-align: justify;
  }

  /* TOC styling */
  .toc-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 7.9pt;
    line-height: 1.22;
    margin-top: 2px;
  }
  .toc-table td {
    border: none;
    border-bottom: 1px dotted #cbd5e1;
    padding: 1.1px 4px;
    background: transparent !important;
  }
  .toc-chapter td {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 700;
    color: #000066;
    padding-top: 3px;
    border-bottom: 1px solid #94a3b8;
  }
  .toc-sub1 td:first-child {
    padding-left: 16px;
    font-weight: 600;
    color: #1e293b;
  }
  .toc-sub2 td:first-child {
    padding-left: 32px;
    color: #334155;
  }
  .toc-pg {
    text-align: right;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 700;
    color: #000066;
    width: 55px;
  }

  /* Callout boxes & UML framed boxes */
  .box {
    border-radius: 5px;
    padding: 9px 13px;
    margin: 9px 0;
    font-size: 9.6pt;
    border-left: 4px solid #0284c7;
    background: #f0f9ff;
    page-break-inside: avoid;
  }
  .box-title {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-weight: 700;
    color: #000066;
    margin-bottom: 4px;
  }
  .box-success { border-left-color: #10b981; background: #ecfdf5; }
  .box-success .box-title { color: #047857; }
  .box-warning { border-left-color: #f59e0b; background: #fffbeb; }
  .box-warning .box-title { color: #b45309; }
  .box-primary { border-left-color: #000066; background: #f1f5f9; }

  .uml-frame {
    border: 1.5px solid #334155;
    border-radius: 4px;
    padding: 8px 11px;
    margin: 6px 0 10px 0;
    background: #ffffff;
    page-break-inside: avoid;
  }
  .uml-frame .figure-box svg {
    max-height: 310px;
  }

  table.abbr-table th, table.abbr-table td {
    padding: 1.0px 6px;
    font-size: 7.4pt;
    line-height: 1.12;
  }

  /* Tables */
  table.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 12px 0;
    font-size: 8.8pt;
    background: white;
  }
  table.data-table th {
    font-family: 'Segoe UI', Arial, sans-serif;
    background: #000066;
    color: white;
    font-weight: 600;
    text-align: left;
    padding: 5.5px 8px;
    border: 1px solid #000066;
  }
  table.data-table td {
    padding: 4.5px 8px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }
  table.data-table tr:nth-child(even) td { background: #f8fafc; }
  .table-caption {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 9pt;
    font-weight: 700;
    color: #000066;
    margin: 8px 0 3px 0;
    page-break-after: avoid;
  }

  /* Figures */
  .figure-box {
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 8px;
    margin: 8px 0;
    background: #fafafa;
    text-align: center;
    page-break-inside: avoid;
  }
  .figure-box svg {
    width: 100%;
    max-width: 100%;
    height: auto !important;
    max-height: 460px;
    display: block;
    margin: 0 auto;
  }
  .figure-caption {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 9pt;
    font-weight: 700;
    color: #000066;
    margin-top: 6px;
  }

  .badge {
    display: inline-block;
    font-family: 'Segoe UI', Arial, sans-serif;
    padding: 1.5px 6px;
    border-radius: 4px;
    font-size: 7.8pt;
    font-weight: 700;
  }
  .badge-success { background: #d1fae5; color: #065f46; }
  .badge-info { background: #e0f2fe; color: #0369a1; }
  .badge-skipped { background: #f1f5f9; color: #475569; }
  .verify-tag {
    display: inline-block;
    background: #fef3c7;
    color: #92400e;
    border: 1px solid #f59e0b;
    padding: 0px 4px;
    border-radius: 3px;
    font-size: 7.8pt;
    font-weight: 700;
    font-family: Consolas, monospace;
  }

  pre, code { font-family: Consolas, 'Courier New', monospace; }
  code {
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.6pt;
    color: #0f172a;
  }
  pre {
    background: #0f172a;
    color: #f8fafc;
    padding: 8px 11px;
    border-radius: 5px;
    font-size: 8.2pt;
    line-height: 1.38;
    overflow-x: auto;
    margin: 6px 0;
    page-break-inside: avoid;
  }

  .bmc-grid-3x3 {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    margin: 8px 0;
    page-break-inside: avoid;
  }
  .bmc-cell {
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    background: #ffffff;
    padding: 6px 8px;
    display: flex;
    flex-direction: column;
  }
  .bmc-cell-title {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 8.3pt;
    font-weight: 700;
    color: #ffffff;
    padding: 3px 6px;
    border-radius: 3px;
    margin-bottom: 4px;
  }
  .bmc-cell-content {
    font-size: 8pt;
    line-height: 1.35;
    color: #334155;
  }
  .bmc-cell-content ul { margin: 0; padding-left: 13px; }
  .bmc-cell-content li { margin-bottom: 2px; text-align: left; }

  .ref-list div {
    margin-bottom: 6px;
    font-size: 9.2pt;
    line-height: 1.48;
    color: #1e293b;
    text-align: justify;
  }
</style>
"""


DEFAULT_PAGE_MAP = {
    "lof": "I", "lot": "II", "loa": "III",
    "ch1": 1, "s1_1": 1, "s1_2": 1, "s1_3": 2, "s1_4": 2, "s1_5": 3, "s1_6": 3, "s1_7": 4,
    "ch2": 5, "s2_1": 5, "s2_2": 5, "s2_3": 6,
    "ch3": 8, "s3_1": 8, "s3_2": 8, "s3_3": 9, "s3_4": 9, "s3_5": 11, "s3_5_1": 11, "s3_5_2": 12, "s3_6": 13,
    "ch4": 14, "s4_1": 14, "s4_2": 14, "s4_3": 16, "s4_3_1": 16, "s4_3_2": 17, "s4_3_3": 18, "s4_3_4": 19, "s4_4": 20,
    "ch5": 22, "s5_1": 22, "s5_2": 22, "s5_3": 23, "s5_4": 25,
    "ch6": 26, "s6_1": 26, "s6_2": 27, "s6_2_1": 27, "s6_2_2": 28, "s6_3": 29, "s6_4": 30,
    "ch7": 31, "s7_1": 31, "s7_2": 31, "s7_3": 32,
    "refs": 33,
    "fig1": 12, "fig2": 13, "fig3": 14, "fig4": 16, "fig5": 17, "fig6": 18, "fig7": 19, "fig8": 20, "fig9": 25,
    "t1": 3, "t2": 3, "t3": 7, "t4": 8, "t5": 9, "t6": 9, "t7": 10, "t8": 10, "t9": 13,
    "t10": 15, "t11": 21, "t12": 22, "t13": 24, "t14": 26, "t15": 27, "t16": 27, "t17": 28, "t18": 28, "t19": 29, "t20": 29, "t21": 31,
}


def inst_banner(logo_svg: str) -> str:
    return f"""
  <div class="inst-header">
    <div class="inst-logo">{logo_svg}</div>
    <div class="inst-titles">
      <div class="ministry">Ministry of Higher Education</div>
      <div class="academy">Thebes Academy</div>
      <div class="institute">Thebes Higher Institute for Computer and Management Sciences</div>
    </div>
  </div>
"""


def generate_html(page_map=None) -> str:
    pm = page_map or DEFAULT_PAGE_MAP

    def pg(key, default="-"):
        return str(pm.get(key, default))

    logo_svg = load_svg("thebes_logo.svg")
    svg_dfd0 = load_svg("fig_3_1_dfd_level_0.svg")
    svg_dfd1 = load_svg("fig_3_2_dfd_level_1.svg")
    svg_arch = load_svg("fig_4_1_system_architecture.svg")
    svg_usecase = load_svg("fig_4_2_use_case_diagram.svg")
    svg_sequence = load_svg("fig_4_4_sequence_diagram.svg")
    svg_activity = load_svg("fig_4_3_activity_diagram.svg")
    svg_class = load_svg("fig_4_5_class_diagram.svg")
    svg_erd = load_svg("fig_4_6_erd_diagram.svg")
    svg_ui = load_svg("fig_5_1_ui_layout.svg")

    user_placeholders = "\n".join("      <li>[User Name]</li>" for _ in range(6))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>NetFault NOC — Network Fault Detection and Management System | Thebes Academy</title>
{get_css()}
</head>
<body>

<!-- ========================================== -->
<!-- 1. COVER PAGE                              -->
<!-- ========================================== -->
<div class="cover-page front-clean">
  <div>
    {inst_banner(logo_svg)}
  </div>

  <div class="cover-center">
    <div class="cover-project-name">NetFault NOC — Network Fault Detection and Management System</div>
    <div class="cover-project-sub">
      Design and Development of an Integrated Network Monitoring, Topological Root Cause Analysis, and Safe Configuration Automation Platform
    </div>

    <div class="cover-by-label">By</div>
    <ul class="user-list">
{user_placeholders}
    </ul>

    <div class="supervisor-block">
      <div class="supervisor-label">Supervisor</div>
      <div class="supervisor-name">Dr. Abdel Moneim El-Sayed Mohamed Foda</div>
    </div>
  </div>

  <div class="cover-footer">
    A graduation project is submitted to the Computer Science Department in partial fulfillment of the requirements for the degree of Bachelor of Computer Science, Thebes Higher Institute for Computer and Management Sciences.
    <div class="cover-location-year">
      Cairo, Egypt.<br>
      2026/2027
    </div>
  </div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 2. BONAFIDE CERTIFICATE                    -->
<!-- ========================================== -->
<div class="cert-page front-clean">
  <div>
    {inst_banner(logo_svg)}
    <div class="cert-title">BONAFIDE CERTIFICATE</div>
    <div class="cert-body">
      <p style="text-align: center; font-weight: 600; margin-bottom: 14px;">
        Certified that this project Documentation<br>
        &ldquo;<strong>NetFault NOC — Network Fault Detection and Management System</strong>&rdquo;<br>
        is the bonafide work of
      </p>
      <ul class="user-list" style="text-align: center;">
{user_placeholders}
      </ul>
      <p style="text-align: center; font-weight: 600; margin-top: 12px;">
        who carried out the project work under my supervision.
      </p>
    </div>
  </div>

  <div class="cert-signatures">
    <div class="sig-col">
      <div>SIGNATURE</div>
      <div class="sig-line">HEAD OF THE DEPARTMENT</div>
    </div>
    <div class="sig-col">
      <div>SIGNATURE</div>
      <div class="sig-line">SUPERVISOR</div>
    </div>
  </div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 3. EVALUATION CERTIFICATE                  -->
<!-- ========================================== -->
<div class="cert-page front-clean">
  <div>
    {inst_banner(logo_svg)}
    <div class="cert-title">EVALUATION CERTIFICATE</div>
    <div class="cert-body">
      <p style="font-weight: 700; color: #000066; margin-bottom: 6px;">
        Evaluation of the chairman of the graduation project Committee:
      </p>
      <p style="font-weight: 600; margin-bottom: 14px;">
        Prof. ………………………………………………………………………………………….
      </p>

      <div class="eval-checkbox-row">&#9744; This project Documentation is accepted as it is.</div>
      <div class="eval-checkbox-row">&#9744; This project Documentation is rejected and I recommend the following modifications/editing to be accepted.</div>
      <div class="blank-line"></div>
      <div class="blank-line"></div>
      <div class="blank-line"></div>
      <div class="eval-checkbox-row">&#9744; This project Documentation is rejected and I recommend to be repeated.</div>

      <p style="font-weight: 700; color: #000066; margin-top: 18px; margin-bottom: 6px;">
        Eligibility of the project Documentation to be added to institution library:
      </p>
      <div class="eval-checkbox-row">
        &#9744; Eligible &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
        &#9744; Eligible after modifications &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
        &#9744; Not Eligible
      </div>

      <p style="font-weight: 700; color: #000066; margin-top: 18px; margin-bottom: 4px;">
        Comments/suggestions:
      </p>
      <div class="blank-line"></div>
      <div class="blank-line"></div>
      <div class="blank-line"></div>
      <div class="blank-line"></div>
    </div>
  </div>

  <div style="font-family: 'Segoe UI', Arial, sans-serif; font-weight: 700; color: #000066; font-size: 11pt; margin-top: 16px;">
    Date: ………………………………………………
  </div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 4. ACKNOWLEDGMENTS                         -->
<!-- ========================================== -->
<h1>ACKNOWLEDGMENTS</h1>
<p>
  First and foremost, we would like to thank the supervisor of our committee, <strong>Dr. Abdel Moneim El-Sayed Mohamed Foda</strong>, for his support, outstanding guidance, and encouragement throughout our senior project.
</p>
<p>
  We would also like to express our gratitude and appreciation to all professors for all the help and guidance they provided throughout our education, and to assistants for all their advice to us during our education.
</p>
<p>
  We would like to thank our family, especially our parents, for their encouragement, patience, and assistance over the years. We are forever indebted to our parents, who have always kept us in their prayers.
</p>
<p>
  Special thanks and appreciation to our colleagues who have helped us, advised us, or even smiled in our faces one day; thank you all, you have been a great asset to us.
</p>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 5. ABSTRACT                                -->
<!-- ========================================== -->
<h1>Abstract</h1>
<p>
  Modern enterprise and campus operations depend on reliable computer networks connecting routers, switches, links, and host addressing services. In practice, network operators and laboratory engineers face four recurring challenges: cascading alert storms that mask upstream link or router failures, concurrent Command-Line Interface (CLI) session contention on single-line console or VTY terminals, human syntax errors during manual Layer 2/Layer 3 configuration, and operational fragmentation between passive monitoring dashboards and manual remediation consoles.
</p>
<p>
  This graduation project presents <strong>NetFault NOC</strong>, a centralized, web-based Network Fault Detection and Management System designed primarily for enterprise network topologies in GNS3 running Cisco IOS C3725 routers, managed EtherSwitch switches, and Cisco IOS C3725 managed end-host workstations (<code>no ip routing</code> host mode), with additional support for SSH-managed hosts via Netmiko. The platform integrates four coordinated subsystems: (1) bidirectional GNS3 REST API (v3 JWT and v2 Basic auth) and Cisco Discovery Protocol (CDP) topology synchronization; (2) a unified nine-task monitoring scheduler combining OS-level ICMP reachability sweeps, Cisco CLI telemetry scraping, pure-Python ASN.1 BER SNMPv2c polling and trap decoding, and UDP Syslog ingestion; (3) an undirected graph-based Root Cause Analysis (RCA) engine with subnet impact analysis and approval-gated remediation; and (4) priority-aware per-device re-entrant mutex locking (<code>threading.RLock</code>) paired with validated configuration studios for IEEE 802.1Q VLANs, STP bridge priorities, OSPF routing, DHCP scopes, and SHA-256 configuration drift detection.
</p>
<p>
  Implemented with Python 3.11.9, FastAPI, SQLite 3 (WAL mode with foreign-key enforcement across 24 tables), and an HTML5/CSS3/ES6+ JavaScript Single-Page Application (SPA), the platform was evaluated through an automated Pytest suite of 69 test cases—achieving 66 passed tests (100% of runnable offline tests), 3 transparently skipped live-GNS3 integration tests when the GNS3 daemon was offline, and 0 failures—alongside manual live-emulation checks on a Cisco C3725 IOS enterprise topology (routers, managed switches, and Cisco IOS host-mode workstations).
</p>
<p>
  <strong>Keywords:</strong> Network Operations Center (NOC), Fault Detection, Root Cause Analysis (RCA), GNS3 REST Synchronization, Cisco IOS Automation, Concurrency Locking, SNMPv2c, Syslog, Configuration Drift.
</p>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 6. TABLE OF CONTENTS                       -->
<!-- ========================================== -->
<h1>Table of Contents</h1>
<table class="toc-table">
  <tbody>
    <tr class="toc-chapter"><td>List of Figures</td><td class="toc-pg">{pg("lof")}</td></tr>
    <tr class="toc-chapter"><td>List of Tables</td><td class="toc-pg">{pg("lot")}</td></tr>
    <tr class="toc-chapter"><td>List of Abbreviations</td><td class="toc-pg">{pg("loa")}</td></tr>

    <tr class="toc-chapter"><td>Chapter One | Introduction</td><td class="toc-pg">{pg("ch1")}</td></tr>
    <tr class="toc-sub1"><td>1.1 Overview</td><td class="toc-pg">{pg("s1_1")}</td></tr>
    <tr class="toc-sub1"><td>1.2 Problem Definition</td><td class="toc-pg">{pg("s1_2")}</td></tr>
    <tr class="toc-sub1"><td>1.3 Proposed Solution</td><td class="toc-pg">{pg("s1_3")}</td></tr>
    <tr class="toc-sub1"><td>1.4 Aims and Objectives</td><td class="toc-pg">{pg("s1_4")}</td></tr>
    <tr class="toc-sub1"><td>1.5 Challenges</td><td class="toc-pg">{pg("s1_5")}</td></tr>
    <tr class="toc-sub1"><td>1.6 Timeline</td><td class="toc-pg">{pg("s1_6")}</td></tr>
    <tr class="toc-sub1"><td>1.7 Documentation Overview</td><td class="toc-pg">{pg("s1_7")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Two | Literature Review</td><td class="toc-pg">{pg("ch2")}</td></tr>
    <tr class="toc-sub1"><td>2.1 Overview</td><td class="toc-pg">{pg("s2_1")}</td></tr>
    <tr class="toc-sub1"><td>2.2 Theory and Practice</td><td class="toc-pg">{pg("s2_2")}</td></tr>
    <tr class="toc-sub1"><td>2.3 Related Work</td><td class="toc-pg">{pg("s2_3")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Three | System Analysis</td><td class="toc-pg">{pg("ch3")}</td></tr>
    <tr class="toc-sub1"><td>3.1 Overview</td><td class="toc-pg">{pg("s3_1")}</td></tr>
    <tr class="toc-sub1"><td>3.2 Gathering Requirements</td><td class="toc-pg">{pg("s3_2")}</td></tr>
    <tr class="toc-sub1"><td>3.3 User Requirements</td><td class="toc-pg">{pg("s3_3")}</td></tr>
    <tr class="toc-sub1"><td>3.4 System Requirements</td><td class="toc-pg">{pg("s3_4")}</td></tr>
    <tr class="toc-sub1"><td>3.5 System Analysis</td><td class="toc-pg">{pg("s3_5")}</td></tr>
    <tr class="toc-sub2"><td>3.5.1 Data Modelling</td><td class="toc-pg">{pg("s3_5_1")}</td></tr>
    <tr class="toc-sub2"><td>3.5.2 Process Modelling</td><td class="toc-pg">{pg("s3_5_2")}</td></tr>
    <tr class="toc-sub1"><td>3.6 Implementation Methodologies</td><td class="toc-pg">{pg("s3_6")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Four | System Design</td><td class="toc-pg">{pg("ch4")}</td></tr>
    <tr class="toc-sub1"><td>4.1 Overview</td><td class="toc-pg">{pg("s4_1")}</td></tr>
    <tr class="toc-sub1"><td>4.2 System Design</td><td class="toc-pg">{pg("s4_2")}</td></tr>
    <tr class="toc-sub1"><td>4.3 Object Oriented Approach</td><td class="toc-pg">{pg("s4_3")}</td></tr>
    <tr class="toc-sub2"><td>4.3.1 Usecase Diagram</td><td class="toc-pg">{pg("s4_3_1")}</td></tr>
    <tr class="toc-sub2"><td>4.3.2 Sequence Diagram</td><td class="toc-pg">{pg("s4_3_2")}</td></tr>
    <tr class="toc-sub2"><td>4.3.3 Activity Diagram</td><td class="toc-pg">{pg("s4_3_3")}</td></tr>
    <tr class="toc-sub2"><td>4.3.4 Class Diagram</td><td class="toc-pg">{pg("s4_3_4")}</td></tr>
    <tr class="toc-sub1"><td>4.4 Database Diagram(s)</td><td class="toc-pg">{pg("s4_4")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Five | System Implementation</td><td class="toc-pg">{pg("ch5")}</td></tr>
    <tr class="toc-sub1"><td>5.1 Overview</td><td class="toc-pg">{pg("s5_1")}</td></tr>
    <tr class="toc-sub1"><td>5.2 Tools and Techniques</td><td class="toc-pg">{pg("s5_2")}</td></tr>
    <tr class="toc-sub1"><td>5.3 Implementation</td><td class="toc-pg">{pg("s5_3")}</td></tr>
    <tr class="toc-sub1"><td>5.4 System Interfaces</td><td class="toc-pg">{pg("s5_4")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Six | Testing</td><td class="toc-pg">{pg("ch6")}</td></tr>
    <tr class="toc-sub1"><td>6.1 Overview</td><td class="toc-pg">{pg("s6_1")}</td></tr>
    <tr class="toc-sub1"><td>6.2 System Testing</td><td class="toc-pg">{pg("s6_2")}</td></tr>
    <tr class="toc-sub2"><td>6.2.1 Unit Testing</td><td class="toc-pg">{pg("s6_2_1")}</td></tr>
    <tr class="toc-sub2"><td>6.2.2 Integration Testing</td><td class="toc-pg">{pg("s6_2_2")}</td></tr>
    <tr class="toc-sub1"><td>6.3 Users Testing</td><td class="toc-pg">{pg("s6_3")}</td></tr>
    <tr class="toc-sub1"><td>6.4 Testing Summary</td><td class="toc-pg">{pg("s6_4")}</td></tr>

    <tr class="toc-chapter"><td>Chapter Seven | Conclusion &amp; Future-work</td><td class="toc-pg">{pg("ch7")}</td></tr>
    <tr class="toc-sub1"><td>7.1 Overview</td><td class="toc-pg">{pg("s7_1")}</td></tr>
    <tr class="toc-sub1"><td>7.2 Conclusion</td><td class="toc-pg">{pg("s7_2")}</td></tr>
    <tr class="toc-sub1"><td>7.3 Future-work</td><td class="toc-pg">{pg("s7_3")}</td></tr>

    <tr class="toc-chapter"><td>References List</td><td class="toc-pg">{pg("refs")}</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 7. LIST OF FIGURES                         -->
<!-- ========================================== -->
<h1>List of Figures</h1>
<table class="data-table">
  <thead>
    <tr><th style="width: 14%;">Page</th><th style="width: 86%;">Figure Name</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>{pg("fig1")}</strong></td><td>Fig(1) NetFault NOC Data Flow Diagram Level 0 (Context Diagram)</td></tr>
    <tr><td><strong>{pg("fig2")}</strong></td><td>Fig(2) NetFault NOC Data Flow Diagram Level 1 (Process Decomposition)</td></tr>
    <tr><td><strong>{pg("fig3")}</strong></td><td>Fig(3) NetFault NOC Multi-Tier System Architecture &amp; Component Interconnects</td></tr>
    <tr><td><strong>{pg("fig4")}</strong></td><td>Fig(4) NetFault NOC UML Use Case Diagram</td></tr>
    <tr><td><strong>{pg("fig5")}</strong></td><td>Fig(5) Diagnostic CLI Command Execution Sequence Diagram with Mutex Lock</td></tr>
    <tr><td><strong>{pg("fig6")}</strong></td><td>Fig(6) Fault Detection, RCA Correlation &amp; Recovery Activity Diagram</td></tr>
    <tr><td><strong>{pg("fig7")}</strong></td><td>Fig(7) NetFault NOC Backend Architecture Class Diagram</td></tr>
    <tr><td><strong>{pg("fig8")}</strong></td><td>Fig(8) Core Database Relational Schema (ERD — 6 Core of 24 SQLite Tables)</td></tr>
    <tr><td><strong>{pg("fig9")}</strong></td><td>Fig(9) Conceptual Layout of the NetFault NOC Real-Time Web Interface</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 8. LIST OF TABLES                          -->
<!-- ========================================== -->
<h1>List of Tables</h1>
<table class="data-table">
  <thead>
    <tr><th style="width: 14%;">Page</th><th style="width: 86%;">Table Name</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>{pg("t1")}</strong></td><td>Table(1) Technical &amp; Operational Challenges and Design Mitigations</td></tr>
    <tr><td><strong>{pg("t2")}</strong></td><td>Table(2) Project Milestone Schedule &amp; Academic Timeline (2026/2027)</td></tr>
    <tr><td><strong>{pg("t3")}</strong></td><td>Table(3) Comparative Evaluation of Representative Network Management Systems</td></tr>
    <tr><td><strong>{pg("t4")}</strong></td><td>Table(4) Stakeholder Analysis &amp; Operational Matrix</td></tr>
    <tr><td><strong>{pg("t5")}</strong></td><td>Table(5) User Requirements Specification Matrix (UR-01 – UR-06)</td></tr>
    <tr><td><strong>{pg("t6")}</strong></td><td>Table(6) Functional Requirements Specification Matrix (FR1 – FR8)</td></tr>
    <tr><td><strong>{pg("t7")}</strong></td><td>Table(7) Non-Functional Requirements Specification Matrix (NFR1 – NFR6)</td></tr>
    <tr><td><strong>{pg("t8")}</strong></td><td>Table(8) System &amp; Environment Requirements</td></tr>
    <tr><td><strong>{pg("t9")}</strong></td><td>Table(9) Incremental Agile Delivery &amp; Review Plan</td></tr>
    <tr><td><strong>{pg("t10")}</strong></td><td>Table(10) Academic &amp; Open-Source Business Model Canvas (Blocks 1 – 9)</td></tr>
    <tr><td><strong>{pg("t11")}</strong></td><td>Table(11) Complete 24-Table SQLite Relational Schema Grouped by Functional Domain</td></tr>
    <tr><td><strong>{pg("t12")}</strong></td><td>Table(12) System Technology Stack &amp; Development Environment Specifications</td></tr>
    <tr><td><strong>{pg("t13")}</strong></td><td>Table(13) Unified Monitoring Scheduler Task Configuration &amp; Execution Intervals</td></tr>
    <tr><td><strong>{pg("t14")}</strong></td><td>Table(14) Automated Test Execution Summary Across Pytest Modules (69 Total Tests)</td></tr>
    <tr><td><strong>{pg("t15")}</strong></td><td>Table(15) Command Safety &amp; Whitelisting Test Cases (<code>TestCommandSafety</code>)</td></tr>
    <tr><td><strong>{pg("t16")}</strong></td><td>Table(16) Database Integrity &amp; API Security Test Cases</td></tr>
    <tr><td><strong>{pg("t17")}</strong></td><td>Table(17) Configuration Drift &amp; Telemetry Parsing Test Cases</td></tr>
    <tr><td><strong>{pg("t18")}</strong></td><td>Table(18) Network Automation &amp; Provisioning Endpoint Test Cases</td></tr>
    <tr><td><strong>{pg("t19")}</strong></td><td>Table(19) Advanced Protocol, RCA Engine &amp; Live GNS3 Integration Test Cases</td></tr>
    <tr><td><strong>{pg("t20")}</strong></td><td>Table(20) Manual Live-Emulation Verification &amp; Open <code>[VERIFY]</code> Checklist</td></tr>
    <tr><td><strong>{pg("t21")}</strong></td><td>Table(21) SMART Objectives Traceability Matrix &amp; Verification Evidence</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- 9. LIST OF ABBREVIATIONS                   -->
<!-- ========================================== -->
<h1>List of Abbreviations</h1>
<table class="data-table abbr-table">
  <thead>
    <tr><th style="width: 70%;">Term</th><th style="width: 30%;">Abbreviation</th></tr>
  </thead>
  <tbody>
    <tr><td>System Development Life Cycle</td><td><strong>SDLC</strong></td></tr>
    <tr><td>Application Programming Interface</td><td><strong>API</strong></td></tr>
    <tr><td>Asynchronous Server Gateway Interface</td><td><strong>ASGI</strong></td></tr>
    <tr><td>Basic Encoding Rules (ASN.1)</td><td><strong>BER</strong></td></tr>
    <tr><td>Border Gateway Protocol</td><td><strong>BGP</strong></td></tr>
    <tr><td>Bridge Protocol Data Unit</td><td><strong>BPDU</strong></td></tr>
    <tr><td>Cisco Discovery Protocol</td><td><strong>CDP</strong></td></tr>
    <tr><td>Command-Line Interface</td><td><strong>CLI</strong></td></tr>
    <tr><td>Cross-Origin Resource Sharing</td><td><strong>CORS</strong></td></tr>
    <tr><td>Create, Read, Update, Delete</td><td><strong>CRUD</strong></td></tr>
    <tr><td>Directed Acyclic Graph</td><td><strong>DAG</strong></td></tr>
    <tr><td>Data Flow Diagram</td><td><strong>DFD</strong></td></tr>
    <tr><td>Dynamic Host Configuration Protocol</td><td><strong>DHCP</strong></td></tr>
    <tr><td>Discover, Offer, Request, Acknowledge</td><td><strong>DORA</strong></td></tr>
    <tr><td>Enhanced Interior Gateway Routing Protocol</td><td><strong>EIGRP</strong></td></tr>
    <tr><td>Entity-Relationship Diagram</td><td><strong>ERD</strong></td></tr>
    <tr><td>Graphical Network Simulator-3</td><td><strong>GNS3</strong></td></tr>
    <tr><td>Internet Control Message Protocol</td><td><strong>ICMP</strong></td></tr>
    <tr><td>Institute of Electrical and Electronics Engineers</td><td><strong>IEEE</strong></td></tr>
    <tr><td>Internetwork Operating System (Cisco)</td><td><strong>IOS</strong></td></tr>
    <tr><td>JSON Web Token</td><td><strong>JWT</strong></td></tr>
    <tr><td>Management Information Base</td><td><strong>MIB</strong></td></tr>
    <tr><td>Mean Time to Repair</td><td><strong>MTTR</strong></td></tr>
    <tr><td>Network Management System</td><td><strong>NMS</strong></td></tr>
    <tr><td>Network Operations Center</td><td><strong>NOC</strong></td></tr>
    <tr><td>Object Identifier</td><td><strong>OID</strong></td></tr>
    <tr><td>Open Shortest Path First</td><td><strong>OSPF</strong></td></tr>
    <tr><td>Role-Based Access Control</td><td><strong>RBAC</strong></td></tr>
    <tr><td>Root Cause Analysis</td><td><strong>RCA</strong></td></tr>
    <tr><td>Representational State Transfer</td><td><strong>REST</strong></td></tr>
    <tr><td>Request for Comments</td><td><strong>RFC</strong></td></tr>
    <tr><td>Re-entrant Mutual Exclusion Lock</td><td><strong>RLock</strong></td></tr>
    <tr><td>Round-Trip Time</td><td><strong>RTT</strong></td></tr>
    <tr><td>Simple Network Management Protocol</td><td><strong>SNMP</strong></td></tr>
    <tr><td>Single-Page Application</td><td><strong>SPA</strong></td></tr>
    <tr><td>Secure Shell</td><td><strong>SSH</strong></td></tr>
    <tr><td>Spanning Tree Protocol</td><td><strong>STP</strong></td></tr>
    <tr><td>Virtual Local Area Network</td><td><strong>VLAN</strong></td></tr>
    <tr><td>Virtual PC Simulator</td><td><strong>VPCS</strong></td></tr>
    <tr><td>Virtual Teletype Terminal Line</td><td><strong>VTY</strong></td></tr>
    <tr><td>Write-Ahead Logging</td><td><strong>WAL</strong></td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER ONE | INTRODUCTION                 -->
<!-- ========================================== -->
<h1>Chapter One | Introduction</h1>

<h2>1.1 Overview</h2>
<p>
  Computer networks serve as the communication backbone for universities, enterprises, and service providers. Continuous service delivery depends on the reliable operation of routers, switches, physical or virtual links, and host addressing services. Even brief connectivity disruptions can interrupt instruction, delay business workflows, or mask deeper configuration defects. For this reason, organizations operate Network Operations Centers (NOCs) to supervise infrastructure health, detect failures early, diagnose the underlying cause, and execute corrective actions [1], [2].
</p>
<p>
  Day-to-day NOC engineering spans multiple layers of the network stack. At Layer 2 (Data Link Layer), engineers configure Virtual Local Area Networks (VLANs) to isolate broadcast domains [4] and manage Spanning Tree Protocol (STP) priorities to prevent switching loops across redundant links [5]. At Layer 3 (Network Layer), routing protocols such as Open Shortest Path First (OSPF) maintain loop-free reachability [6], while Dynamic Host Configuration Protocol (DHCP) services automate IPv4 host configuration [7]. When connectivity fails, engineers must determine whether the fault originates from an administrative port shutdown, a physical link cut, a routing adjacency drop, or a duplex mismatch.
</p>
<p>
  <strong>NetFault NOC</strong> is a centralized, web-based network fault detection and management system developed to consolidate monitoring, topology correlation, safe CLI access, and guided Cisco IOS configuration inside one lightweight application. Built around a Python/FastAPI backend and an interactive web dashboard, the system integrates directly with emulated Cisco topologies in GNS3 while also supporting standard SSH-managed devices through Netmiko.
</p>

<h2>1.2 Problem Definition</h2>
<p>
  Conventional network administration in academic labs and small-to-medium enterprise topologies suffers from four recurring operational problems:
</p>

<div class="box box-warning">
  <div class="box-title">Operational Challenges Addressed by NetFault NOC</div>
  <ol style="margin: 0; padding-left: 18px;">
    <li><strong>The Alert Storm Problem:</strong> In hierarchical topologies, a failure at an upstream router interface or distribution switch cuts reachability to all downstream switches and end hosts. Basic ICMP-only monitors raise independent outage alarms for every unreachable host, creating redundant alerts that obscure the true failure origin.</li>
    <li><strong>CLI Session Contention &amp; Overlapping Commands:</strong> Network devices expose stateful Command-Line Interfaces over single-session console ports or limited VTY lines. When background polling threads and human operators issue commands to the same device concurrently without mutual exclusion, outputs interleave, parsers fail, or interactive sessions block with busy errors.</li>
    <li><strong>Manual Configuration Fragility:</strong> Configuring VLAN access/trunk memberships, STP priorities, OSPF wildcard masks, or DHCP exclusion ranges manually via CLI is repetitive and susceptible to typographical mistakes that can isolate subnets or introduce loops.</li>
    <li><strong>Fragmentation Between Monitoring and Control:</strong> Many open-source monitoring systems visualize availability and counters well but lack integrated configuration studios, configuration drift diffing, and approval-gated fault recovery workflows in the same interface.</li>
  </ol>
</div>

<h2>1.3 Proposed Solution</h2>
<p>
  To resolve these issues, NetFault NOC integrates four coordinated subsystems inside a single web platform:
</p>
<ul>
  <li><strong>Live GNS3 &amp; CDP Topology Synchronization:</strong> Connects to the GNS3 controller REST API (supporting v3 and v2) and queries Cisco Discovery Protocol (CDP) neighbor tables to maintain an up-to-date inventory of devices, console ports, interfaces, and links in SQLite.</li>
  <li><strong>Multi-Source Telemetry &amp; Unified Scheduler:</strong> Combines active OS-level ICMP pings, scheduled Cisco CLI telemetry scraping, an ASN.1 BER SNMPv2c poller and trap receiver, and a UDP Syslog listener into one coordinated background scheduler.</li>
  <li><strong>Topological Root Cause Analysis &amp; Recovery Workflow:</strong> Models discovered links as an undirected graph relative to core gateway devices, isolates upstream cut links or down interfaces as primary root causes, classifies downstream outages as related symptoms, estimates subnet impact, and generates whitelist-checked, operator-approved recovery plans.</li>
  <li><strong>Priority-Aware Device Locking &amp; Configuration Studios:</strong> Serializes CLI socket and Netmiko access per device via re-entrant mutex locks (<code>threading.RLock</code>) with interactive user priority over background polling, and provides validated web studios for VLAN, STP, OSPF, and DHCP management.</li>
</ul>
<p>
  <strong>Scope &amp; Boundaries:</strong> In-scope capabilities cover GNS3 enterprise topologies running Cisco C3725 IOS <code>12.4(15)T14</code> across routers, EtherSwitch <code>NM-16ESW</code> managed switches, and Cisco IOS C3725 managed end-host workstations (<code>no ip routing</code> with full TCP/IP, ICMP, CDP, Telnet/VTY, and startup-config support—covering both the 7-node baseline <code>R1</code>, <code>SW1</code>, <code>SW2</code>, <code>PC1</code>–<code>PC4</code> and the extended 11-node <code>New_Lab_2R2S1FW6PC</code> topology with <code>FW1</code>, <code>R1</code>–<code>R2</code>, <code>SW1</code>–<code>SW2</code>, <code>PC1</code>–<code>PC6</code>), GNS3 REST v3/v2 synchronization, L2/L3 studios, configuration drift tracking, and 69 automated Pytest checks. Driver templates also retain legacy VPCS compatibility and include C7200 metadata and SSH/Linux targets via Netmiko <span class="verify-tag">[VERIFY]</span> (physical C7200 and live SSH appliances were not tested on hardware in this study). Out-of-scope items deferred to future work include non-Cisco OS vendors (Junos, EOS, VRP), BGP and automated EIGRP studios (EIGRP is read-only monitored), SNMPv3 encryption, NETCONF/RESTCONF/YANG, and multi-tenant RBAC.
</p>

<h2>1.4 Aims and Objectives</h2>
<p>
  The aim of this graduation project is to design, implement, and verify an integrated, web-based NOC platform capable of automated topology discovery, multi-source fault detection, topological root-cause correlation, concurrency-safe device access, and validated Cisco IOS configuration management. Six SMART (Specific, Measurable, Achievable, Relevant, Time-bound) objectives guide the work:
</p>

<div class="box box-primary">
  <div class="box-title">SMART Project Objectives</div>
  <ol style="margin: 0; padding-left: 18px;">
    <li><strong>Objective 1 (Automated Topology Discovery):</strong> Implement REST integration with the GNS3 server and CDP neighbor parsing to discover nodes, console ports, and topology links automatically and persist them to SQLite.</li>
    <li><strong>Objective 2 (Multi-Source Telemetry Pipeline):</strong> Build a unified background scheduler integrating real OS ICMP reachability checks (default 30s interval), CLI interface/CPU/memory/L2/routing polling, SNMPv2c polling/traps, and UDP Syslog parsing.</li>
    <li><strong>Objective 3 (Topological Root Cause Analysis):</strong> Implement a graph-based RCA engine that evaluates link and node outages against core router reachability, suppresses downstream symptom confusion, and computes multi-source evidence confidence scores.</li>
    <li><strong>Objective 4 (Concurrency Safety &amp; Command Guards):</strong> Implement per-device mutual exclusion locking (<code>threading.RLock</code>) with interactive user priority, platform command validation, and strict whitelist filtering for automated recovery scripts.</li>
    <li><strong>Objective 5 (Guided Configuration Studios):</strong> Deliver web-based studios for IEEE 802.1Q VLAN provisioning, STP bridge priority tuning (multiples of 4096), OSPF routing configuration, and DHCP scope management with server-side input validation.</li>
    <li><strong>Objective 6 (Systematic Verification):</strong> Construct an automated Pytest verification suite covering command safety, database integrity, API security, telemetry parsing, RCA logic, and provisioning endpoints, supplemented by live GNS3 emulation checks.</li>
  </ol>
</div>

<h2>1.5 Challenges</h2>
<p>
  Building a real-time NOC platform around emulated Cisco IOS hardware and multi-threaded telemetry polling required resolving five key technical and operational challenges summarized in Table(1).
</p>

<div class="table-caption">Table(1) Technical &amp; Operational Challenges and Design Mitigations</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 28%;">Challenge</th><th style="width: 72%;">Design Mitigation &amp; Technical Boundary</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Single-Session Console Contention</strong></td><td>GNS3 Dynamips serial consoles accept one active command stream at a time. NetFault NOC pairs per-device <code>threading.RLock</code> serialization with an <code>_interactive_waiters</code> counter so background pollers yield immediately to operator commands.</td></tr>
    <tr><td><strong>GNS3 &amp; Node Lifecycle Distinction</strong></td><td>A closed project or stopped node cannot answer live CLI or ICMP probes. The system tracks GNS3 power state separately from link state and distinguishes live console verification from next-start startup-file persistence.</td></tr>
    <tr><td><strong>Heterogeneous Node Capabilities</strong></td><td>Cisco IOS routers, managed EtherSwitch switches, Cisco IOS end-host workstations (<code>no ip routing</code>), unmanaged switches, and legacy endpoints expose different capabilities. Device identity and capability checks verify supported actions (rejecting switch VLAN/STP operations on PC hosts) before dispatching CLI commands.</td></tr>
    <tr><td><strong>Slow Serial Console Throughput</strong></td><td>Emulated C3725 consoles stream multi-page outputs slowly; bulk queries such as full <code>show interfaces</code> dumps are filtered and staggered across 15s–120s intervals so interactive shells stay responsive.</td></tr>
    <tr><td><strong>Incomplete / Unavailable Telemetry</strong></td><td>Some endpoints (such as unmanaged switches or legacy non-SNMP hosts) do not report CPU/RAM or SNMP metrics. Parsers and UI cards preserve unavailable fields cleanly without fabricating zero values.</td></tr>
  </tbody>
</table>

<h2>1.6 Timeline</h2>
<p>
  Project development spanned 36 weeks across the 2026/2027 academic calendar in seven structured phases, summarized in Table(2).
</p>

<div class="table-caption">Table(2) Project Milestone Schedule &amp; Academic Timeline (2026/2027)</div>
<table class="data-table">
  <thead>
    <tr>
      <th style="width: 11%;">Phase</th>
      <th style="width: 24%;">Academic Milestone</th>
      <th style="width: 15%;">Timeframe</th>
      <th style="width: 38%;">Key Deliverables</th>
      <th style="width: 12%;">Status</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>Phase 1</strong></td><td>Requirements &amp; Scope</td><td>Weeks 1 – 4</td><td>Problem statement, stakeholder matrix, FR1–FR8, NFR1–NFR6.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 2</strong></td><td>Literature Review &amp; Theory</td><td>Weeks 5 – 8</td><td>Protocol synthesis (ICMP, SNMP, VLAN, STP, OSPF, DHCP), comparative NMS review.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 3</strong></td><td>Analysis &amp; System Design</td><td>Weeks 9 – 14</td><td>DFD Levels 0–1, multi-tier architecture, UML models, 24-table SQLite schema.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 4</strong></td><td>Backend &amp; Concurrency</td><td>Weeks 15 – 20</td><td>FastAPI backend, <code>sqlite3</code> WAL persistence, GNS3 REST client, RLock mutex manager.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 5</strong></td><td>Telemetry &amp; Studios</td><td>Weeks 21 – 26</td><td>9-task scheduler, ICMP/CLI/SNMP/Syslog engines, VLAN/STP/OSPF/DHCP studios.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 6</strong></td><td>RCA, Drift &amp; SPA Frontend</td><td>Weeks 27 – 32</td><td>Graph RCA &amp; impact analysis, config drift/recovery engines, Chart.js &amp; Canvas UI.</td><td><span class="badge badge-success">Completed</span></td></tr>
    <tr><td><strong>Phase 7</strong></td><td>Testing &amp; Final Report</td><td>Weeks 33 – 36</td><td>69-case Pytest suite (66 passed, 3 skipped), GNS3 emulation checks, defense report.</td><td><span class="badge badge-success">Completed</span></td></tr>
  </tbody>
</table>

<h2>1.7 Documentation Overview</h2>
<p>
  This project introduces seven main chapters as follows:
</p>
<ul>
  <li><strong>Chapter One (Introduction):</strong> Introduces the operational context of Network Operations Centers, defines the core monitoring and automation problems, outlines the proposed NetFault NOC platform, establishes SMART objectives, identifies technical challenges, and presents the academic timeline.</li>
  <li><strong>Chapter Two (Literature Review):</strong> Reviews foundational networking protocols (ICMP, SNMP, IEEE 802.1Q VLAN, STP, OSPF, DHCP, Syslog), graph-theoretic fault localization, CLI concurrency paradigms, and existing NMS platforms to establish the research and operational gap.</li>
  <li><strong>Chapter Three (System Analysis):</strong> Details requirement gathering, stakeholder roles, user requirements, functional and non-functional system requirements, data and process modeling (DFD Level 0 and Level 1), and the incremental Agile SDLC methodology.</li>
  <li><strong>Chapter Four (System Design):</strong> Presents the four-tier system architecture, configuration studio blueprints, the Academic Business Model Canvas, Object-Oriented UML models (Use Case, Sequence, Activity, and Class diagrams), and the 24-table SQLite database ERD.</li>
  <li><strong>Chapter Five (System Implementation):</strong> Documents the verified Python/FastAPI/SQLite/SPA technology stack, Telnet vs. SSH transport mechanics, per-device <code>RLock</code> priority locking, GNS3 bidirectional sync, the 9-task scheduler, studios, RCA engine, and web user interfaces.</li>
  <li><strong>Chapter Six (Testing):</strong> Reports the two-stage verification strategy combining 69 automated Pytest cases (66 passed, 3 skipped live-GNS3, 0 failed) with manual live-emulation checks and an explicit <code>[VERIFY]</code> checklist.</li>
  <li><strong>Chapter Seven (Conclusion &amp; Future-work):</strong> Summarizes achievements against the SMART objectives, highlights key technical contributions and current limitations, and outlines future engineering extensions.</li>
</ul>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER TWO | LITERATURE REVIEW            -->
<!-- ========================================== -->
<h1>Chapter Two | Literature Review</h1>

<h2>2.1 Overview</h2>
<p>
  Designing a multi-layer Network Operations Center requires synthesizing standardized Internet protocols, graph-theoretic fault localization models, stateful device-control techniques, and lessons from established Network Management Systems (NMS). This chapter reviews the theoretical foundations underpinning NetFault NOC and evaluates representative open-source and commercial alternatives to clarify the technical gap addressed by this graduation project.
</p>

<h2>2.2 Theory and Practice</h2>
<p>
  NetFault NOC integrates standardized protocols across Layers 2 through 7 of the OSI model alongside graph algorithms and concurrency control:
</p>
<ul>
  <li><strong>Internet Control Message Protocol (ICMP — RFC 792):</strong> Operating at Layer 3, ICMP Echo Request (Type 8) and Echo Reply (Type 0) packets measure host reachability, packet loss percentage, and Round-Trip Time (RTT) [1]. In NetFault NOC, OS-level ICMP probes establish baseline device reachability without relying solely on simulator metadata.</li>
  <li><strong>Simple Network Management Protocol (SNMP — RFC 1157, RFC 3416) &amp; MIB-II (RFC 1213):</strong> SNMP organizes managed device variables into hierarchical Object Identifiers (OIDs) inside Management Information Bases (MIBs) [2], [3]. Agents respond to synchronous GET queries (such as <code>sysDescr</code>, <code>sysUpTime</code>, and IF-MIB interface counters) and emit asynchronous Trap notifications over UDP port 162 for events such as <code>linkDown</code> and <code>linkUp</code> [12].</li>
  <li><strong>Virtual Local Area Networks (VLANs — IEEE 802.1Q):</strong> VLANs partition a physical Ethernet switch fabric into isolated broadcast domains by inserting a 4-byte tag carrying a 12-bit VLAN Identifier (VID) into Ethernet frames [4]. Switchports operate either as untagged access ports assigned to a single VLAN or as 802.1Q trunk ports carrying multiple tagged VLANs between switches.</li>
  <li><strong>Spanning Tree Protocol (STP — IEEE 802.1D / 802.1w RSTP):</strong> Redundant Layer 2 links improve fault tolerance but create forwarding loops and broadcast storms unless loop prevention is active [5]. STP elects a Root Bridge using Bridge Protocol Data Units (BPDUs) and blocks redundant paths. Adjusting the bridge priority in increments of 4096 deterministically controls Root Bridge placement.</li>
  <li><strong>Open Shortest Path First (OSPF v2 — RFC 2328):</strong> OSPF is a link-state Interior Gateway Protocol that exchanges Hello packets to maintain neighbor adjacencies and floods Link State Advertisements (LSAs) within routing areas to compute shortest-path trees using Dijkstra's algorithm [6].</li>
  <li><strong>Dynamic Host Configuration Protocol (DHCP — RFC 2131):</strong> Operating over UDP ports 67 and 68, DHCP automates IPv4 lease allocation through the four-step Discover–Offer–Request–Acknowledge (DORA) exchange while respecting excluded static address ranges [7].</li>
  <li><strong>Syslog Event Logging (RFC 3164):</strong> Network devices transmit severity-tagged operational messages (such as <code>%LINK-3-UPDOWN</code> and <code>%OSPF-5-ADJCHANGE</code>) over UDP port 514, providing immediate diagnostic context alongside periodic polling [8].</li>
  <li><strong>Graph Theory &amp; Root Cause Analysis Paradigms:</strong> A managed network is modeled as an undirected graph <i>G</i> = (<i>V</i>, <i>E</i>), where vertices <i>V</i> denote devices and edges <i>E</i> denote physical or logical links. Fault detection combines active polling (ICMP, SNMP, CLI) with passive event listening (SNMP traps and Syslog). When an upstream link fails, Breadth-First Search (BFS) traversal from core gateway routers identifies disconnected downstream components and suppresses symptom noise while corroborating evidence from traps, Syslog, and interface polls.</li>
  <li><strong>Network Automation &amp; Concurrency Control Paradigms:</strong> Stateful Cisco IOS terminals over single-session GNS3 serial consoles or limited VTY lines cannot tolerate overlapping writes. Per-device mutex locking (<code>threading.RLock</code>) ensures atomic execution per device, while giving interactive operator sessions priority over periodic background pollers prevents telemetry tasks from starving user terminals.</li>
</ul>

<h2>2.3 Related Work</h2>
<p>
  Numerous open-source and commercial platforms address network monitoring or automation in their respective niches. Evaluating representative systems highlights the architectural trade-offs that motivate NetFault NOC:
</p>
<ul>
  <li><strong>Nagios Core:</strong> A mature, plugin-driven active monitoring tool focused on host/service availability checks and parent-child reachability suppression [13]. However, Nagios relies heavily on manual text configuration files, offers no built-in GNS3 synchronization, and does not provide integrated Cisco configuration studios.</li>
  <li><strong>Zabbix:</strong> An enterprise monitoring platform providing distributed SNMP/agent polling, trigger-based alerting, and time-series visualization [14]. While strong in passive telemetry and scalability, Zabbix requires a separate database server (PostgreSQL/MySQL) and lacks native GNS3 REST synchronization or guided Cisco VLAN/STP/OSPF provisioning studios.</li>
  <li><strong>LibreNMS:</strong> An auto-discovering PHP/MySQL NMS centered on SNMP polling and network mapping [15]. It excels at SNMP MIB graphing, yet relies on external tools (such as Oxidized or Ansible) for configuration backup and does not include interactive Cisco IOS studio workflows or console-socket mutex arbitration.</li>
  <li><strong>SolarWinds Network Performance Monitor (NPM):</strong> A commercial enterprise suite offering rich SNMP diagnostics and topology mapping, but requiring proprietary licensing and heavy Windows Server/SQL Server infrastructure unsuitable for lightweight academic labs.</li>
  <li><strong>NetBox + Ansible:</strong> A widely adopted automation pairing separating source-of-truth inventory (NetBox) from stateless CLI/API playbook execution (Ansible) [16]. While powerful for production provisioning, this pairing does not provide a unified continuous fault-monitoring dashboard, live Syslog/SNMP trap RCA correlation, or an embedded GNS3 console studio.</li>
</ul>

<div class="table-caption">Table(3) Comparative Evaluation of Representative Network Management Systems</div>
<table class="data-table">
  <thead>
    <tr>
      <th style="width: 17%;">Platform</th>
      <th style="width: 18%;">Primary Focus</th>
      <th style="width: 16%;">Topology Discovery</th>
      <th style="width: 16%;">RCA / Correlation</th>
      <th style="width: 18%;">Cisco Provisioning &amp; CLI Lock</th>
      <th style="width: 15%;">Deployment Footprint</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>Nagios Core</strong> [13]</td><td>Active service &amp; host availability</td><td>Manual host/parent definitions</td><td>Parent-child reachability</td><td>None (monitoring only)</td><td>Lightweight (C / CGI)</td></tr>
    <tr><td><strong>Zabbix</strong> [14]</td><td>Enterprise metrics &amp; trigger alerting</td><td>SNMP / agent / IP range rules</td><td>Trigger dependencies</td><td>Limited remote scripts; no studios</td><td>Medium (Server + SQL DB + Web)</td></tr>
    <tr><td><strong>LibreNMS</strong> [15]</td><td>SNMP polling &amp; device inventory</td><td>CDP / LLDP / ARP via SNMP</td><td>Alert rules &amp; syslog</td><td>External plugins (e.g., Oxidized)</td><td>Medium (PHP + MariaDB)</td></tr>
    <tr><td><strong>SolarWinds NPM</strong></td><td>Commercial enterprise monitoring</td><td>SNMP / CDP / WMI discovery</td><td>PerfStack &amp; dependency groups</td><td>Separate NCM module (paid)</td><td>Heavy (Commercial, Windows/SQL)</td></tr>
    <tr><td><strong>NetBox + Ansible</strong> [16]</td><td>IPAM/DCIM &amp; CLI automation</td><td>Manual / API-driven inventory</td><td>None (not an NMS)</td><td>YAML playbooks; no live NOC UI</td><td>Medium (Django + PostgreSQL)</td></tr>
    <tr><td><strong>NetFault NOC (Proposed)</strong></td><td>Unified NOC, RCA &amp; Cisco automation</td><td>GNS3 REST v3/v2 + CDP + CLI</td><td>BFS graph + multi-source evidence</td><td>Built-in VLAN/STP/OSPF/DHCP studios + RLock</td><td>Lightweight (Single Python/SQLite)</td></tr>
  </tbody>
</table>

<p>
  <strong>Identified Technical &amp; Operational Gap:</strong> As summarized in Table(3), existing tools separate passive network monitoring from active device configuration, or require complex multi-server stacks and commercial licenses. Meanwhile, network simulators such as GNS3 emulate Cisco IOS hardware faithfully but lack an integrated operational NOC dashboard, multi-source RCA correlation, configuration drift tracking, or concurrency-safe web automation studios. NetFault NOC bridges this gap in a self-contained Python and SQLite platform.
</p>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER THREE | SYSTEM ANALYSIS            -->
<!-- ========================================== -->
<h1>Chapter Three | System Analysis</h1>

<h2>3.1 Overview</h2>
<p>
  System analysis translates operational troubleshooting challenges into verifiable user, functional, non-functional, and environmental specifications, backed by data and process modeling. This chapter defines the stakeholders, requirements matrices, Data Flow Diagrams (DFDs), and incremental SDLC methodology guiding NetFault NOC.
</p>

<h2>3.2 Gathering Requirements</h2>
<p>
  System requirements were gathered by analyzing real NOC troubleshooting workflows, GNS3 console and REST API behaviors, Cisco IOS 12.4 command syntax constraints, and common failure modes (such as cascading downstream timeouts and concurrent terminal access). Table(4) maps the primary stakeholders to their operational needs and corresponding platform capabilities.
</p>

<div class="table-caption">Table(4) Stakeholder Analysis &amp; Operational Matrix</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 24%;">Stakeholder Role</th><th style="width: 36%;">Primary Operational Needs</th><th style="width: 40%;">System Capability Provided</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>NOC Operator (L1/L2)</strong></td><td>Clear visibility of network outages, suppression of cascading symptom noise, rapid triage.</td><td>Interactive topology canvas, RCA incident correlation, impact analysis, live telemetry charts.</td></tr>
    <tr><td><strong>Network Administrator</strong></td><td>Safe remote provisioning, protection against CLI conflicts, configuration backup and drift auditing.</td><td>Priority-locked web CLI console, VLAN/STP/OSPF/DHCP studios, SHA-256 config drift &amp; approval-gated recovery.</td></tr>
    <tr><td><strong>Academic Committee &amp; Supervisor</strong></td><td>Transparent engineering methodology, verifiable implementation, honest reporting of test scope and limits.</td><td>Aligned architecture/UML documentation, 69-case Pytest suite, reproducible GNS3 lab topology.</td></tr>
  </tbody>
</table>

<h2>3.3 User Requirements</h2>
<p>
  User requirements express the core capabilities expected by students, NOC operators, network administrators, and lab instructors in plain operational terms, as specified in Table(5).
</p>

<div class="table-caption">Table(5) User Requirements Specification Matrix (UR-01 – UR-06)</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 12%;">Req ID</th><th style="width: 88%;">User Requirement Statement</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>UR-01</strong></td><td>As an operator, I want the selected GNS3 lab topology and live device/link states to be visible in one dashboard so I can immediately see what is connected and operational.</td></tr>
    <tr><td><strong>UR-02</strong></td><td>As an operator, I want ICMP ping and traceroute diagnostics to display sent, received, lost counts, latency, and hop details clearly.</td></tr>
    <tr><td><strong>UR-03</strong></td><td>As an operator, I want a removed cable or failed upstream link to trigger a clear root-cause alert while grouping downstream unreachable hosts as symptoms.</td></tr>
    <tr><td><strong>UR-04</strong></td><td>As a network administrator, I want IP, interface, VLAN, STP, OSPF, and DHCP changes to be validated and applied cleanly without colliding with background polling.</td></tr>
    <tr><td><strong>UR-05</strong></td><td>As a network administrator, I want configuration backups, SHA-256 drift diffs, and operator-approved recovery plans with audit trails.</td></tr>
    <tr><td><strong>UR-06</strong></td><td>As an instructor or evaluator, I want unsupported operations to be rejected based on actual device capabilities and automated tests to report live-GNS3 dependencies honestly.</td></tr>
  </tbody>
</table>

<h2>3.4 System Requirements</h2>
<p>
  User needs are refined into eight Functional Requirements (Table(6)), six Non-Functional Requirements (Table(7)), and target Environment Requirements (Table(8)).
</p>

<div class="table-caption">Table(6) Functional Requirements Specification Matrix (FR1 – FR8)</div>
<table class="data-table">
  <thead>
    <tr>
      <th style="width: 10%;">Req ID</th>
      <th style="width: 24%;">Requirement Name</th>
      <th style="width: 54%;">Functional Specification &amp; Behavioral Description</th>
      <th style="width: 12%;">Priority</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>FR1</strong></td><td>Automated Topology Discovery</td><td>Query the GNS3 REST API (v3/v2) and Cisco CDP neighbor tables to discover nodes, console ports, interfaces, and links, persisting updates in SQLite.</td><td><span class="badge badge-success">High</span></td></tr>
    <tr><td><strong>FR2</strong></td><td>Multi-Source Health Polling</td><td>Execute scheduled OS ICMP reachability checks, Cisco CLI interface/CPU/memory/L2/routing polling, SNMPv2c queries/traps, and UDP Syslog ingestion.</td><td><span class="badge badge-success">High</span></td></tr>
    <tr><td><strong>FR3</strong></td><td>Topological Fault &amp; RCA Engine</td><td>Build a topology graph from active links, identify upstream failures isolating downstream nodes from core routers, and compute confidence scores from multi-source evidence.</td><td><span class="badge badge-success">High</span></td></tr>
    <tr><td><strong>FR4</strong></td><td>Concurrency Locking &amp; Safety</td><td>Serialize CLI and Netmiko access per <code>device_id</code> via <code>threading.RLock</code> with user priority over background tasks, and validate commands against platform rules and safety whitelists.</td><td><span class="badge badge-success">High</span></td></tr>
    <tr><td><strong>FR5</strong></td><td>VLAN Configuration Studio</td><td>Provide web endpoints and forms to list, create, rename, delete, and assign IEEE 802.1Q VLANs and advanced switchport modes (trunk, port-security, PortFast, EtherChannel).</td><td><span class="badge badge-info">Medium</span></td></tr>
    <tr><td><strong>FR6</strong></td><td>STP Priority Studio</td><td>Allow operators to tune Spanning Tree bridge priorities per VLAN in valid increments of 4096 while inspecting STP port states.</td><td><span class="badge badge-info">Medium</span></td></tr>
    <tr><td><strong>FR7</strong></td><td>OSPF &amp; Routing Management</td><td>Provide a studio to configure OSPF process IDs, router IDs, network statements, and area IDs while monitoring OSPF/EIGRP neighbors and IP routing tables.</td><td><span class="badge badge-info">Medium</span></td></tr>
    <tr><td><strong>FR8</strong></td><td>DHCP, Drift &amp; Recovery Control</td><td>Support DHCP scope provisioning, SHA-256 running-config backups with unified diff drift detection, and operator-approved fault recovery execution with verification.</td><td><span class="badge badge-info">Medium</span></td></tr>
  </tbody>
</table>

<div class="table-caption">Table(7) Non-Functional Requirements Specification Matrix (NFR1 – NFR6)</div>
<table class="data-table">
  <thead>
    <tr>
      <th style="width: 12%;">Req ID</th>
      <th style="width: 24%;">Quality Attribute</th>
      <th style="width: 64%;">Design Criteria &amp; Verification Basis</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><strong>NFR1</strong></td><td>Responsiveness &amp; Scheduling</td><td>ICMP probes run concurrently across a thread pool (5 workers), and heavy CLI background tasks are staggered and throttled so interactive UI console requests do not wait behind bulk dumps.</td></tr>
    <tr><td><strong>NFR2</strong></td><td>Concurrency Safety</td><td>Per-device <code>RLock</code> serialization prevents concurrent threads from writing simultaneously to the same console socket; timed-out lock acquisitions return clean JSON busy notices without crashing the API.</td></tr>
    <tr><td><strong>NFR3</strong></td><td>Security &amp; Sanitization</td><td>Automated recovery scripts enforce a strict regex whitelist blocking destructive commands (<code>reload</code>, <code>write erase</code>, <code>format flash:</code>); CORS restricts origins; optional <code>X-API-Key</code> protects mutating routes; credentials are masked in responses and config backups.</td></tr>
    <tr><td><strong>NFR4</strong></td><td>Usability &amp; Visualization</td><td>The SPA follows standard NOC status indicators (green online, red offline/critical, amber warning), provides cached device configuration tabs, and preserves command history in the web terminal.</td></tr>
    <tr><td><strong>NFR5</strong></td><td>Database Reliability</td><td>SQLite connections enable <code>PRAGMA journal_mode = WAL</code> and <code>PRAGMA foreign_keys = ON</code> with a 15-second lock timeout to support concurrent reads and writes across background threads.</td></tr>
    <tr><td><strong>NFR6</strong></td><td>Modularity &amp; Maintainability</td><td>Responsibilities are separated into dedicated backend modules (discovery, monitoring, CLI driver, RCA, drift, recovery, database) and a decoupled SPA frontend communicating via REST JSON APIs.</td></tr>
  </tbody>
</table>

<div class="table-caption">Table(8) System &amp; Environment Requirements</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 26%;">Category</th><th style="width: 74%;">Operational Environment Requirement</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Application Host</strong></td><td>Windows 11 (x64) running Python 3.11.9 (64-bit) with packages defined in <code>requirements.txt</code> (FastAPI, Uvicorn, httpx, Pydantic, Netmiko).</td></tr>
    <tr><td><strong>Web Browser Client</strong></td><td>Modern desktop browser (Google Chrome, Microsoft Edge, or Mozilla Firefox) with JavaScript and HTML5 Canvas enabled.</td></tr>
    <tr><td><strong>Database Engine</strong></td><td>SQLite 3 via Python standard <code>sqlite3</code> module with WAL journaling and foreign-key enforcement.</td></tr>
    <tr><td><strong>Network Emulator</strong></td><td>GNS3 Server (v3.1.0a6 or v2.2+) on port 3080 with Dynamips Cisco C3725 IOS <code>12.4(15)T14</code> templates for routers, switches, and host-mode workstations.</td></tr>
    <tr><td><strong>Security Configuration</strong></td><td>Configure <code>NETFAULT_API_KEY</code> when exposing mutating API endpoints beyond localhost; store GNS3 credentials securely via masked settings.</td></tr>
  </tbody>
</table>

<h2>3.5 System Analysis</h2>

<h3>3.5.1 Data Modelling</h3>
<p>
  Logical data modeling organizes NetFault NOC state around the central <code>devices</code> entity, which anchors GNS3 UUIDs, IPv4 addresses, platform types, and operational status. Four cohesive data domains span 24 SQLite tables:
</p>
<ul>
  <li><strong>Inventory &amp; Topology Domain:</strong> <code>devices</code>, <code>device_connections</code> (Telnet/SSH ports and credentials), <code>topology_links</code>, <code>network_discovery_runs</code>, and <code>discovered_topology_changes</code>.</li>
  <li><strong>Telemetry &amp; L2/L3 State Domain:</strong> <code>monitoring_results</code> (ICMP RTT and loss), <code>device_interfaces</code>, <code>interface_history</code>, <code>interface_traffic_metrics</code>, <code>device_performance_metrics</code> (CPU/RAM), <code>routing_neighbors</code> (OSPF/EIGRP), and <code>l2_vlan_stp</code>.</li>
  <li><strong>Events, Faults &amp; RCA Domain:</strong> <code>fault_incidents</code>, <code>link_status</code>, <code>rca_incidents</code>, <code>network_impact_reports</code>, <code>syslog_messages</code>, and <code>snmp_traps</code>.</li>
  <li><strong>Configuration, Recovery &amp; Settings Domain:</strong> <code>config_backups</code>, <code>config_drift_records</code>, <code>interface_audit_logs</code>, <code>recovery_recommendations</code>, <code>recovery_audit_logs</code>, and <code>settings</code>.</li>
</ul>

<h3>3.5.2 Process Modelling</h3>
<p>
  Data Flow Diagrams (DFDs) illustrate how topology state, telemetry observations, and operator commands move across NetFault NOC boundaries and internal subsystems.
</p>

<div class="figure-box">
  {svg_dfd0}
  <div class="figure-caption">Fig(1) NetFault NOC Data Flow Diagram Level 0 (Context Diagram)</div>
</div>
<p>
  As shown in Fig(1), the central FastAPI controller (Process 0.0) exchanges data with three external entities: the <strong>NOC Operator / Network Administrator</strong> (submits studio inputs and CLI commands; receives live topology status and RCA alerts), the <strong>GNS3 Server Engine</strong> on port 3080 (supplies node, port, and link metadata; receives lifecycle control triggers), and <strong>Managed Cisco IOS Network &amp; Host-Mode Nodes</strong> (receive ICMP probes and CLI commands; return echo replies, command outputs, SNMP traps, and Syslog events), backed by the SQLite3 database (D1).
</p>

<div class="figure-box">
  {svg_dfd1}
  <div class="figure-caption">Fig(2) NetFault NOC Data Flow Diagram Level 1 (Process Decomposition)</div>
</div>
<p>
  Fig(2) decomposes the system into five internal processes interacting with four logical data stores: Process 1.0 (<strong>GNS3 Sync &amp; Discovery</strong>) updates Devices (D1) and Topology Links (D3); Process 2.0 (<strong>Telemetry Sweeper Pool</strong>) records latency and interface metrics into D2; Process 3.0 (<strong>Graph RCA Engine</strong>) correlates link/host timeouts and records root-cause incidents in D4; Process 4.0 (<strong>CLI &amp; Studio Provisioning</strong>) executes validated configuration changes; and Process 5.0 (<strong>Web Dashboard Service</strong>) serves the SPA interface.
</p>

<h2>3.6 Implementation Methodologies</h2>
<p>
  The project followed an iterative Agile/Scrum System Development Life Cycle (SDLC) organized into two-week sprints. Delivering thin vertical slices allowed early validation of GNS3 synchronization, console socket locking, and RCA correlation before layering advanced studios and UI visualizations, as summarized in Table(9).
</p>

<div class="table-caption">Table(9) Incremental Agile Delivery &amp; Review Plan</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 18%;">Sprint Cycle</th><th style="width: 44%;">Delivered Vertical Slice</th><th style="width: 38%;">Verification Gate</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Sprints 1 – 2</strong></td><td>GNS3 REST v3/v2 client, SQLite 24-table WAL schema, core device CRUD APIs.</td><td>Schema initialization and controller discovery checks.</td></tr>
    <tr><td><strong>Sprints 3 – 4</strong></td><td>OS ICMP ping pool, Telnet console socket driver, per-device <code>RLock</code> priority mutex.</td><td>Concurrency locking and reachability unit tests.</td></tr>
    <tr><td><strong>Sprints 5 – 6</strong></td><td>Cisco CLI telemetry parsers, pure-Python SNMPv2c BER engine, UDP Syslog receiver.</td><td>Parser and BER encoding/decoding test suite.</td></tr>
    <tr><td><strong>Sprints 7 – 8</strong></td><td>Topological BFS RCA engine, subnet impact analyzer, SHA-256 config drift diffing.</td><td>Graph isolation and drift sanitization tests.</td></tr>
    <tr><td><strong>Sprints 9 – 10</strong></td><td>VLAN, STP, OSPF, and DHCP studios, approval-gated recovery, SPA Canvas &amp; Chart.js UI.</td><td>Studio API validation and live UI dashboard tests.</td></tr>
    <tr><td><strong>Sprints 11 – 12</strong></td><td>69-case Pytest regression suite, 7-node GNS3 emulation validation, final documentation.</td><td>Full offline suite pass and manual lab verification.</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER FOUR | SYSTEM DESIGN               -->
<!-- ========================================== -->
<h1>Chapter Four | System Design</h1>

<h2>4.1 Overview</h2>
<p>
  This chapter translates the analyzed requirements into concrete architectural, behavioral, structural, and relational blueprints. It presents the four-tier system architecture, Cisco IOS configuration studio blueprints, Academic Business Model Canvas, Object-Oriented UML models (Use Case, Sequence, Activity, and Class diagrams), and the SQLite Entity-Relationship Diagram (ERD).
</p>

<h2>4.2 System Design</h2>
<p>
  NetFault NOC adopts a four-tier decoupled architecture so background telemetry polling, interactive operator commands, relational storage, and network emulation remain cleanly separated.
</p>

<div class="figure-box">
  {svg_arch}
  <div class="figure-caption">Fig(3) NetFault NOC Multi-Tier System Architecture &amp; Component Interconnects</div>
</div>

<ul>
  <li><strong>Presentation Tier (Web Client SPA):</strong> Implemented in vanilla HTML5, CSS3, ES6+ JavaScript, and Chart.js (<code>frontend/</code>). Renders the HTML5 Canvas topology map, device detail tabs, interactive diagnostic terminal, configuration drift viewer, and provisioning studios via asynchronous <code>fetch()</code> calls.</li>
  <li><strong>Application &amp; Logic Tier (FastAPI Core):</strong> Served by Uvicorn on port 8000 (<code>backend/main.py</code>). Coordinates the 9-task <code>UnifiedMonitoringScheduler</code>, <code>GNS3SyncManager</code>, <code>CLIManager</code> (<code>RLock</code> priority mutex), <code>RCAEngine</code>, <code>ImpactAnalyzer</code>, <code>ConfigDriftEngine</code>, <code>RecoveryManager</code>, and UDP Syslog/SNMP listeners.</li>
  <li><strong>Data Persistence Tier (SQLite 3):</strong> Managed directly through Python's standard <code>sqlite3</code> module (<code>backend/database.py</code>) with WAL journaling and foreign-key constraints across 24 tables.</li>
  <li><strong>Network Emulation &amp; Device Tier:</strong> Connects to the GNS3 REST controller (port 3080, API v3/v2), local Dynamips Cisco C3725 Telnet console ports (5001–5045 across routers, switches, and host-mode workstations), and optional Netmiko SSH targets.</li>
</ul>

<h3>Interactive Configuration Studio Blueprints</h3>
<p>
  Each configuration studio generates validated Cisco IOS command templates and executes them atomically under the per-device mutex lock:
</p>
<div class="box box-primary">
  <div class="box-title">VLAN, STP, OSPF, and DHCP Studio Command Blueprints</div>
  <pre><code>! 1. VLAN &amp; Switchport Studio (rejects reserved 1, 1002-1005 &amp; PC workstation endpoints)
configure terminal
vlan {{vlan_id}}
 name {{vlan_name}}
exit
interface {{interface_name}}
 switchport mode access
 switchport access vlan {{vlan_id}}
 no shutdown
end

! 2. Spanning Tree Protocol (STP) Priority Studio (multiples of 4096: 0..61440)
configure terminal
spanning-tree vlan {{vlan_id}} priority {{priority_value}}
end

! 3. OSPF Dynamic Routing Studio &amp; 4. DHCP Server Scope Studio
configure terminal
router ospf {{process_id}}
 router-id {{router_id_ip}}
 network {{network_ip}} {{wildcard_mask}} area {{area_id}}
ip dhcp excluded-address {{start_ip}} {{end_ip}}
ip dhcp pool {{pool_name}}
 network {{network_ip}} {{subnet_mask}}
 default-router {{gateway_ip}}
 dns-server {{dns_ip}}
end</code></pre>
</div>

<h3>Operational Sustainability &amp; Academic Business Model Canvas</h3>
<p>
  Table(10) and the 3&times;3 Canvas summarize the open-core academic sustainability model using Osterwalder's nine building blocks without speculative financial projections.
</p>
<div class="table-caption">Table(10) Academic &amp; Open-Source Business Model Canvas (Blocks 1 – 9)</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 28%;">BMC Building Block</th><th style="width: 72%;">NetFault NOC Academic &amp; Open-Source Model</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>1. Value Propositions</strong></td><td>Unified open-source NOC &amp; automation dashboard; topological BFS RCA reducing alert storms; per-device RLock safety; guided VLAN/STP/OSPF/DHCP studios.</td></tr>
    <tr><td><strong>2. Customer Segments</strong></td><td>University networking &amp; distributed systems labs; small-to-medium IT operations teams; Cisco CCNA/CCNP learners on GNS3; network support engineers.</td></tr>
    <tr><td><strong>3. Customer Relationships</strong></td><td>Self-service local launcher (<code>launcher.py</code>); open-source documentation &amp; issue tracking; academic workshop walkthrough guides.</td></tr>
    <tr><td><strong>4. Channels</strong></td><td>Source repository &amp; packaged project bundle; portable GNS3 project template (<code>.gns3p</code>); graduation defense showcase &amp; guides.</td></tr>
    <tr><td><strong>5. Sustainability Model</strong></td><td>Free open-source core for academic &amp; laboratory usage; potential future custom driver integration or institutional support services.</td></tr>
    <tr><td><strong>6. Key Resources</strong></td><td>FastAPI backend, RCA &amp; drift modules, SPA UI; GNS3 Cisco C3725 IOS testbed; 69-case Pytest verification suite.</td></tr>
    <tr><td><strong>7. Key Activities</strong></td><td>Scheduler tuning and console socket reliability work; protocol parser maintenance &amp; whitelist auditing; automated &amp; manual testing.</td></tr>
    <tr><td><strong>8. Key Partners</strong></td><td>University computer science faculty &amp; lab staff; open-source GNS3, Python, and FastAPI ecosystems.</td></tr>
    <tr><td><strong>9. Cost Structure</strong></td><td>Engineering and testing workstation resources; documentation and lab topology maintenance.</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<h2>4.3 Object Oriented Approach</h2>
<p>
  Following the Object-Oriented Analysis and Design (OOAD) workflow, four UML diagrams model system actors, synchronized message sequences, fault-detection activities, and core backend classes.
</p>

<h3>4.3.1 Usecase Diagram</h3>
<div class="uml-frame">
  <p>
    Fig(4) models interactions among the <strong>NOC Operator</strong> (topology monitoring, latency charts, fault inspection, ping/CLI diagnostics), <strong>Network Admin</strong> (VLAN, STP, OSPF, DHCP provisioning and configuration backups), <strong>GNS3 REST Server</strong> (topology state synchronization), and <strong>Background Scheduler</strong> (autonomous polling and RCA correlation), highlighting the mandatory <code>&lt;&lt;include&gt;&gt;</code> dependency from CLI execution to mutex lock acquisition.
  </p>
  <div class="figure-box">
    {svg_usecase}
    <div class="figure-caption">Fig(4) NetFault NOC UML Use Case Diagram</div>
  </div>
  <p style="margin-bottom: 4px;"><strong>Usecase Descriptions:</strong></p>
  <ul style="margin-bottom: 0;">
    <li><strong>UC-01 (Synchronize GNS3 Topology):</strong> Operator triggers or scheduler executes periodic sync with GNS3 REST v3/v2, reconciling nodes, console ports, and topology links by UUID.</li>
    <li><strong>UC-02 (Monitor Health &amp; Telemetry):</strong> Scheduler runs OS ICMP sweeps, CLI interface/CPU/RAM/L2/routing polling, SNMPv2c queries, and Syslog listening.</li>
    <li><strong>UC-03 (Correlate Faults &amp; Run RCA):</strong> RCA Engine evaluates topology graph reachability, groups downstream symptoms, scores multi-source evidence, and computes subnet impact.</li>
    <li><strong>UC-04 (Provision Cisco Studios &amp; Drift Audit):</strong> Network Admin applies validated VLAN, STP, OSPF, or DHCP configurations and inspects SHA-256 running-config diffs.</li>
    <li><strong>UC-05 (Execute Interactive CLI &amp; Recovery):</strong> Operator executes CLI commands or approves whitelisted recovery scripts, <code>&lt;&lt;include&gt;&gt;</code> acquiring per-device <code>RLock</code> mutex safety.</li>
  </ul>
</div>

<div class="page-break"></div>

<h3>4.3.2 Sequence Diagram</h3>
<div class="uml-frame">
  <p>
    Fig(5) details the synchronized execution sequence when an operator submits a command from the web terminal. The browser sends <code>POST /api/devices/{{id}}/cli/exec</code> to FastAPI, invoking <code>CLIManager.execute_command()</code>. After identity, capability, and command validation, the interactive thread registers priority in <code>_interactive_waiters</code> and acquires <code>_device_locks[device_id]</code> (15-second timeout), executes over Telnet or Netmiko SSH, reads until prompt, and releases the lock cleanly in a <code>finally</code> block.
  </p>
  <div class="figure-box">
    {svg_sequence}
    <div class="figure-caption">Fig(5) Diagnostic CLI Command Execution Sequence Diagram with Mutex Lock</div>
  </div>
</div>

<div class="page-break"></div>

<h3>4.3.3 Activity Diagram</h3>
<div class="uml-frame">
  <p>
    Fig(6) traces the telemetry and fault-correlation lifecycle. Each monitoring cycle queries active devices and dispatches OS ICMP echo probes. Successful replies reset <code>consecutive_failures</code> to zero; failed probes increment the counter until reaching the threshold (default: <code>2</code>), marking the device <code>offline</code> and invoking graph traversal in <code>RCAEngine</code> to isolate upstream root causes from downstream symptoms and propose whitelist-checked recovery actions.
  </p>
  <div class="figure-box">
    {svg_activity}
    <div class="figure-caption">Fig(6) Fault Detection, RCA Correlation &amp; Recovery Activity Diagram</div>
  </div>
</div>

<div class="page-break"></div>

<h3>4.3.4 Class Diagram</h3>
<div class="uml-frame">
  <p>
    Fig(7) presents the core backend components and domain structures: <code>GNS3Client</code> (v3/v2 REST communication), <code>CLIManager</code> (<code>_device_locks</code>, interactive priority counters, platform command validation, and socket drivers), <code>UnifiedMonitoringScheduler</code> (9 scheduled tasks), <code>RCAEngine</code> (topology graph construction and multi-source correlation), and the SQLite domain records <code>Device</code>, <code>DeviceInterface</code>, and <code>FaultIncident</code>.
  </p>
  <div class="figure-box">
    {svg_class}
    <div class="figure-caption">Fig(7) NetFault NOC Backend Architecture Class Diagram</div>
  </div>
</div>

<div class="page-break"></div>

<h2>4.4 Database Diagram(s)</h2>
<p>
  Fig(8) illustrates the six primary relational entities and their 1:N foreign-key relationships centered on <code>devices</code> (<code>device_interfaces</code>, <code>topology_links</code>, <code>fault_incidents</code>, <code>config_backups</code>, and <code>monitoring_results</code>). To support advanced monitoring, drift tracking, and recovery auditing, the production schema in <code>backend/database.py</code> defines 24 tables in total, grouped by functional domain in Table(11).
</p>

<div class="figure-box">
  {svg_erd}
  <div class="figure-caption">Fig(8) Core Database Relational Schema (ERD — 6 Core of 24 SQLite Tables)</div>
</div>

<div class="table-caption">Table(11) Complete 24-Table SQLite Relational Schema Grouped by Functional Domain</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 24%;">Functional Domain</th><th style="width: 48%;">Implemented SQLite Tables</th><th style="width: 28%;">Primary Role</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Inventory &amp; Topology (5)</strong></td><td><code>devices</code>, <code>device_connections</code>, <code>topology_links</code>, <code>network_discovery_runs</code>, <code>discovered_topology_changes</code></td><td>Stores GNS3 UUIDs, Telnet/SSH credentials, topology edges, and CDP/discovery change history.</td></tr>
    <tr><td><strong>Telemetry &amp; L2/L3 State (7)</strong></td><td><code>monitoring_results</code>, <code>device_interfaces</code>, <code>interface_history</code>, <code>interface_traffic_metrics</code>, <code>device_performance_metrics</code>, <code>routing_neighbors</code>, <code>l2_vlan_stp</code></td><td>Records ICMP latency, interface counters/rates, CPU/RAM metrics, OSPF/EIGRP neighbors, and VLAN/STP JSON state.</td></tr>
    <tr><td><strong>Events, Faults &amp; RCA (6)</strong></td><td><code>fault_incidents</code>, <code>link_status</code>, <code>rca_incidents</code>, <code>network_impact_reports</code>, <code>syslog_messages</code>, <code>snmp_traps</code></td><td>Stores device/link outages, correlated root causes, subnet impact reports, Syslog events, and SNMP traps.</td></tr>
    <tr><td><strong>Config, Recovery &amp; Settings (6)</strong></td><td><code>config_backups</code>, <code>config_drift_records</code>, <code>interface_audit_logs</code>, <code>recovery_recommendations</code>, <code>recovery_audit_logs</code>, <code>settings</code></td><td>Tracks SHA-256 config backups, unified diffs, interface audit trails, approval-gated recovery, and system settings.</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER FIVE | SYSTEM IMPLEMENTATION       -->
<!-- ========================================== -->
<h1>Chapter Five | System Implementation</h1>

<h2>5.1 Overview</h2>
<p>
  This chapter documents how the NetFault NOC design was realized in Python, FastAPI, SQLite 3, and vanilla web technologies. It covers the verified software stack, device transport adapters (Telnet sockets and Netmiko SSH), priority-aware concurrency locking, GNS3 synchronization, the 9-task telemetry scheduler, configuration studios, RCA engine, and SPA user interfaces.
</p>

<h2>5.2 Tools and Techniques</h2>
<p>
  NetFault NOC was implemented and tested on Windows 11 using standard open-source Python libraries and GNS3 virtualization tools. Table(12) reflects the exact libraries and platforms declared in <code>requirements.txt</code> and the backend codebase.
</p>

<div class="table-caption">Table(12) System Technology Stack &amp; Development Environment Specifications</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 22%;">Component Layer</th><th style="width: 30%;">Selected Technology &amp; Version</th><th style="width: 48%;">Operational Function &amp; Rationale</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Host Operating System</strong></td><td>Microsoft Windows 11 (x64)</td><td>Development, GNS3/Dynamips virtualization, and Pytest execution host.</td></tr>
    <tr><td><strong>Programming Language</strong></td><td>Python 3.11.9 (64-bit)</td><td>Backend execution runtime supporting asyncio, multi-threading, and raw sockets.</td></tr>
    <tr><td><strong>Application Framework</strong></td><td>FastAPI (&ge;0.100.0) &amp; Uvicorn (&ge;0.23.0)</td><td>ASGI web server exposing RESTful JSON APIs and serving static SPA assets on port 8000.</td></tr>
    <tr><td><strong>Relational Database</strong></td><td>SQLite 3 via Python <code>sqlite3</code> (WAL)</td><td>Zero-server relational storage across 24 tables with Write-Ahead Logging and foreign keys.</td></tr>
    <tr><td><strong>HTTP &amp; Validation</strong></td><td><code>httpx</code> (&ge;0.24.0), Pydantic (&ge;2.0.0)</td><td>REST communication with GNS3 controller and strict request payload schema validation.</td></tr>
    <tr><td><strong>Network Emulation</strong></td><td>GNS3 Server (v3.1.0a6 / v2.2+) &amp; Dynamips</td><td>Runs Cisco C3725 IOS <code>12.4(15)T14</code> across routers, NM-16ESW switches, and host-mode PCs (7-node baseline and 11-node <code>New_Lab_2R2S1FW6PC</code>).</td></tr>
    <tr><td><strong>Device Transports</strong></td><td>Raw TCP/Telnet Sockets &amp; Netmiko (&ge;4.2.0)</td><td>Direct TCP sockets for GNS3 console ports; Netmiko for SSH-configured Cisco/Linux hosts.</td></tr>
    <tr><td><strong>Frontend Web Stack</strong></td><td>HTML5, CSS3, ES6+ JavaScript, Chart.js</td><td>Responsive SPA dashboard, HTML5 Canvas topology renderer, and interactive web terminal.</td></tr>
  </tbody>
</table>

<h2>5.3 Implementation</h2>

<h3>Device Communication, Telnet vs. SSH, &amp; Concurrency Locking</h3>
<p>
  Device CLI automation distinguishes between two transport modes configured per device in the <code>device_connections</code> table:
</p>
<ul>
  <li><strong>Direct Console Sockets (Telnet / TCP):</strong> Managed Cisco C3725 IOS routers, switches, and host-mode workstations expose raw TCP console ports (e.g., <code>127.0.0.1:5001–5045</code>). In <code>backend/cli_manager.py</code>, <code>_exec_cisco_socket()</code> opens direct TCP sockets, drains stale ring-buffer bytes within a bounded deadline, synchronizes the IOS prompt, sends <code>terminal length 0</code> (and <code>terminal width 0</code> for long commands) prior to <code>show</code> commands, handles <code>--More--</code> paging if encountered, and reads until a line-anchored prompt returns (<code>_exec_vpcs_console()</code> is also retained for backward compatibility with legacy VPCS nodes). A helper script, <code>backend/console_client.py</code>, provides standalone interactive terminal windows invoked by launchers in <code>consoles/</code>.</li>
  <li><strong>SSH Transport via Netmiko:</strong> Devices configured with <code>connection_type="ssh"</code> (or generic Linux platforms) use Netmiko's <code>ConnectHandler</code> (<code>cisco_ios</code> or <code>linux</code>) with configured credentials and enable secret <span class="verify-tag">[VERIFY]</span> (verified structurally in code; live SSH execution against physical hardware was not part of the GNS3 console testbed).</li>
</ul>

<pre><code># Implemented Per-Device RLock &amp; Interactive Priority Pattern (backend/cli_manager.py)
_device_locks: Dict[int, threading.RLock] = {{}}
_interactive_waiters: Dict[int, int] = {{}}
_locks_guard = threading.Lock()

# Inside CLIManager.execute_command(device_id, command, priority="user"):
# - Background pollers (priority="background") defer immediately if _interactive_waiters[device_id] &gt; 0
#   and use a short 1.5s lock timeout so scheduled jobs never block operator console sessions.
# - Interactive user commands (priority="user") increment _interactive_waiters[device_id]
#   and acquire _device_locks[device_id] with a 15.0s timeout, releasing cleanly in finally.</code></pre>

<div class="box box-success">
  <div class="box-title">Multi-Layer Command Safety &amp; API Security Controls</div>
  Command safety operates at two levels: (1) <code>CLIManager.is_command_allowed()</code> validates incoming commands against platform rules (rejecting empty inputs, null bytes, shell chaining characters <code>; &amp;&amp; || ` $</code> on generic hosts, and unrecognized commands on legacy VPCS drivers), while (2) <code>recovery_manager.is_command_safe()</code> enforces a strict regex whitelist (<code>PERMITTED_COMMAND_PATTERNS</code>) on automated recovery scripts, deterministically blocking destructive commands such as <code>reload</code>, <code>erase startup-config</code>, <code>write erase</code>, <code>format flash:</code>, and <code>rm -rf /</code>. Additionally, <code>main.py</code> enforces CORS origin allowlisting, optional <code>X-API-Key</code> verification (<code>NETFAULT_API_KEY</code>), credential masking in API responses, and password sanitization in configuration backups.
</div>

<h3>Network Discovery &amp; Bidirectional GNS3 Synchronization</h3>
<p>
  Implemented across <code>backend/gns3_client.py</code>, <code>backend/gns3_sync.py</code>, and <code>backend/network_discovery.py</code>, discovery supports both GNS3 REST API v3 (JWT login via <code>/v3/access/users/login</code>) and v2 (HTTP Basic auth). The background <code>GNS3SyncManager</code> polls every 2.5 seconds to reconcile node names, power states, console ports, startup IP configurations, and topology links by authoritative GNS3 node UUID, logging events and bumping <code>sync_version</code> only when real topology or state changes occur. Manual discovery runs in <code>network_discovery.py</code> augment this topology by parsing <code>show cdp neighbors detail</code> outputs from Cisco devices.
</p>

<h3>Multi-Source Monitoring &amp; Unified Scheduler Pipeline</h3>
<p>
  The <code>UnifiedMonitoringScheduler</code> (<code>backend/monitoring_scheduler.py</code>) coordinates nine independent monitoring tasks with staggered startup delays so console-based tasks do not collide on startup, as detailed in Table(13). In parallel, <code>backend/syslog_receiver.py</code> binds UDP sockets on ports <code>514</code>/<code>1514</code> to parse Cisco <code>%FACILITY-SEVERITY-MNEMONIC</code> events, and <code>snmp_trap_receiver</code> listens on UDP ports <code>162</code>/<code>1162</code> to decode incoming SNMPv2c trap PDUs.
</p>

<div class="table-caption">Table(13) Unified Monitoring Scheduler Task Configuration &amp; Execution Intervals</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 22%;">Task Name</th><th style="width: 12%;">Interval</th><th style="width: 28%;">Backend Module</th><th style="width: 38%;">Telemetry Collected</th></tr>
  </thead>
  <tbody>
    <tr><td><code>device_ping</code></td><td>30s</td><td><code>monitoring.py</code></td><td>Real OS ICMP echo requests (RTT, packet loss, consecutive failures).</td></tr>
    <tr><td><code>link_monitoring</code></td><td>15s</td><td><code>link_monitor.py</code></td><td>Correlates GNS3 port states, interface states, and ICMP reachability.</td></tr>
    <tr><td><code>root_cause_analysis</code></td><td>15s</td><td><code>rca_engine.py</code></td><td>Topological BFS isolation, evidence aggregation, confidence scoring.</td></tr>
    <tr><td><code>interface_status</code></td><td>30s</td><td><code>interface_monitor.py</code></td><td>Background <code>show ip interface brief</code> polling for up/down transitions.</td></tr>
    <tr><td><code>cpu_memory</code></td><td>60s</td><td><code>performance_monitor.py</code></td><td>Cisco 5s/1m/5m CPU load and processor memory statistics.</td></tr>
    <tr><td><code>snmp_polling</code></td><td>60s</td><td><code>snmp_engine.py</code></td><td>Pure-Python ASN.1 BER SNMPv2c queries (system/interface MIBs).</td></tr>
    <tr><td><code>bandwidth_errors</code></td><td>90s</td><td><code>interface_monitor.py</code></td><td>Filtered <code>show interfaces</code> counters (octets, errors, drops, duplex/MTU).</td></tr>
    <tr><td><code>routing_ospf</code></td><td>120s</td><td><code>routing_monitor.py</code></td><td>Polls OSPF neighbors, EIGRP neighbors, and IP routing tables.</td></tr>
    <tr><td><code>vlan_stp</code></td><td>120s</td><td><code>l2_monitor.py</code></td><td>Inspects VLAN tables, STP port roles/states, and duplex mismatches.</td></tr>
  </tbody>
</table>

<h3>Configuration Studios, Drift Detection, Recovery &amp; RCA Engine</h3>
<p>
  The VLAN, STP, OSPF, and DHCP studios expose validated FastAPI endpoints backed by <code>cli_manager.py</code>. <code>config_drift.py</code> retrieves <code>show running-config</code>, strips volatile lines, masks sensitive passwords, computes SHA-256 checksums, and generates unified diffs against baseline snapshots. <code>recovery_manager.py</code> proposes whitelisted CLI remediation scripts requiring explicit operator approval and post-recovery verification. Simultaneously, <code>RCAEngine</code> (<code>backend/rca_engine.py</code>) builds an undirected adjacency graph from <code>topology_links</code>, runs BFS traversal from core gateways (<code>find_downstream_nodes()</code>) to separate primary root causes from downstream symptoms, and pairs with <code>impact_analysis.py</code> to report affected devices, links, and subnets.
</p>

<div class="page-break"></div>

<h2>5.4 System Interfaces</h2>
<p>
  The SPA in <code>frontend/</code> (<code>index.html</code>, <code>app.js</code>, <code>styles.css</code>) refreshes active dashboard metrics every 8 seconds and polls GNS3 sync status every 2.5 seconds. It renders an interactive HTML5 Canvas topology map with clear health encoding (green operational, amber degraded, red down/root-cause, slate stopped/unknown), device profile views with cached configuration tabs (<code>deviceConfigCache</code>), Chart.js telemetry timelines, an embedded priority-locked web CLI terminal, and modal forms for all four Cisco IOS configuration studios, as illustrated in Fig(9).
</p>

<div class="figure-box">
  {svg_ui}
  <div class="figure-caption">Fig(9) Conceptual Layout of the NetFault NOC Real-Time Web Interface</div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER SIX | TESTING                      -->
<!-- ========================================== -->
<h1>Chapter Six | Testing</h1>

<h2>6.1 Overview</h2>
<p>
  To evaluate functional correctness without misrepresenting test conditions, verification was divided into two distinct stages: (1) <strong>Automated Verification</strong> using <strong>Pytest 8.3.2</strong> on Python 3.11.9 with FastAPI's <code>TestClient</code> (validating deterministic safety, database, security, parser, SNMP BER, RCA, and API contracts), and (2) <strong>Manual Live-Emulation Verification</strong> against the 7-node GNS3 topology (<code>R1</code>, <code>SW1</code>, <code>SW2</code>, <code>PC1</code>–<code>PC4</code>). Live GNS3 integration tests in Pytest are explicitly guarded with <code>@pytest.mark.skipif(not is_gns3_live())</code> so offline runs skip them transparently rather than failing or fabricating results.
</p>
<p>
  Table(14) summarizes the baseline automated test run across all three test modules (69 total automated test cases).
</p>

<div class="table-caption">Table(14) Automated Test Execution Summary Across Pytest Modules (69 Total Tests)</div>
<table class="data-table">
  <thead>
    <tr>
      <th style="width: 34%;">Test Suite Module</th>
      <th style="width: 15%; text-align: center;">Total Tests</th>
      <th style="width: 15%; text-align: center;">Passed</th>
      <th style="width: 18%; text-align: center;">Skipped</th>
      <th style="width: 18%; text-align: center;">Outcome</th>
    </tr>
  </thead>
  <tbody>
    <tr><td><code>tests/test_system.py</code></td><td style="text-align: center;">56</td><td style="text-align: center;">53</td><td style="text-align: center;">3 (Live GNS3)</td><td style="text-align: center;"><span class="badge badge-success">53 Passed / 0 Failed</span></td></tr>
    <tr><td><code>tests/test_advanced_features.py</code></td><td style="text-align: center;">8</td><td style="text-align: center;">8</td><td style="text-align: center;">0</td><td style="text-align: center;"><span class="badge badge-success">8 Passed / 0 Failed</span></td></tr>
    <tr><td><code>tests/test_vlan_and_provisioning.py</code></td><td style="text-align: center;">5</td><td style="text-align: center;">5</td><td style="text-align: center;">0</td><td style="text-align: center;"><span class="badge badge-success">5 Passed / 0 Failed</span></td></tr>
    <tr style="font-weight: 700; background: #eef2f8;">
      <td><strong>Total Automated Baseline</strong></td>
      <td style="text-align: center;"><strong>69</strong></td>
      <td style="text-align: center;"><strong>66</strong></td>
      <td style="text-align: center;"><strong>3</strong></td>
      <td style="text-align: center;"><span class="badge badge-success">66 Passed, 3 Skipped, 0 Failed</span></td>
    </tr>
  </tbody>
</table>

<h2>6.2 System Testing</h2>

<h3>6.2.1 Unit Testing</h3>
<p>
  Unit testing verified command whitelisting, SQLite schema integrity, API security/CORS/masking rules, and telemetry/drift parsers across Tables(15)–(17).
</p>

<div class="table-caption">Table(15) Command Safety &amp; Whitelisting Test Cases (<code>TestCommandSafety</code>)</div>
<table class="data-table">
  <thead><tr><th style="width: 14%;">Test ID</th><th style="width: 31%;">Test Description</th><th style="width: 24%;">Expected Behavior</th><th style="width: 21%;">Observed Result</th><th style="width: 10%;">Status</th></tr></thead>
  <tbody>
    <tr><td><strong>TC-CMD-01</strong></td><td>Safe operational &amp; interface recovery commands (18 parametrized cases)</td><td><code>is_command_safe()</code> returns <code>True</code></td><td>All 18 safe command strings accepted</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-CMD-02</strong></td><td>Destructive reload &amp; erase commands (<code>reload</code>, <code>erase startup-config</code>, <code>write erase</code>)</td><td><code>is_command_safe()</code> returns <code>False</code></td><td>Blocked deterministically by whitelist</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-CMD-03</strong></td><td>Storage &amp; boot commands (<code>format flash:</code>, <code>delete nvram:</code>, <code>boot system flash</code>)</td><td><code>is_command_safe()</code> returns <code>False</code></td><td>Rejected prior to socket dispatch</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-CMD-04</strong></td><td>OS shell injection &amp; unauthorized config lines (<code>rm -rf /</code>, <code>cat /etc/passwd</code>, <code>username ...</code>)</td><td><code>is_command_safe()</code> returns <code>False</code></td><td>Blocked even inside multi-line scripts</td><td><span class="badge badge-success">Passed</span></td></tr>
  </tbody>
</table>

<div class="table-caption">Table(16) Database Integrity &amp; API Security Test Cases</div>
<table class="data-table">
  <thead><tr><th style="width: 14%;">Test ID</th><th style="width: 31%;">Test Description</th><th style="width: 24%;">Expected Behavior</th><th style="width: 21%;">Observed Result</th><th style="width: 10%;">Status</th></tr></thead>
  <tbody>
    <tr><td><strong>TC-SEC-01</strong></td><td>Fresh SQLite database initialization</td><td>Tables created with WAL mode and FK constraints</td><td>Schema initialized without errors</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-SEC-02</strong></td><td>Device CRUD &amp; unassigned IP handling</td><td>Create/read/delete works with null/unassigned IP</td><td>Handled safely without exceptions</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-SEC-03</strong></td><td>CORS unauthorized origin rejection</td><td>Unauthorized <code>Origin</code> header denied</td><td>Allow-Origin header omitted</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-SEC-04</strong></td><td>CORS authorized origin acceptance</td><td>Localhost origins receive CORS headers</td><td>Allowed for 127.0.0.1 / localhost:8000</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-SEC-05</strong></td><td>API key enforcement (<code>NETFAULT_API_KEY</code>)</td><td>Mutating HTTP calls require valid <code>X-API-Key</code></td><td>HTTP 401 when missing/invalid; GET passes</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-SEC-06</strong></td><td>Password masking in <code>/api/settings</code></td><td>GNS3 password never exposed in cleartext</td><td>Returned masked (<code>********</code> or empty)</td><td><span class="badge badge-success">Passed</span></td></tr>
  </tbody>
</table>

<div class="table-caption">Table(17) Configuration Drift &amp; Telemetry Parsing Test Cases</div>
<table class="data-table">
  <thead><tr><th style="width: 14%;">Test ID</th><th style="width: 31%;">Test Description</th><th style="width: 24%;">Expected Behavior</th><th style="width: 21%;">Observed Result</th><th style="width: 10%;">Status</th></tr></thead>
  <tbody>
    <tr><td><strong>TC-TEL-01</strong></td><td>Cisco <code>show ip int brief</code> &amp; CPU/memory parsers</td><td>Extract interface states, CPU %, RAM stats</td><td>Structured dicts and floats verified</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-TEL-02</strong></td><td>Syslog &amp; CDP neighbor detail parsing</td><td>Extract facility, severity, mnemonic, CDP peer</td><td>Parsed accurately from sample payloads</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-TEL-03</strong></td><td>Real OS ICMP ping (localhost &amp; unreachable <code>192.0.2.1</code>)</td><td>Localhost online; unreachable 100% loss</td><td>Verified real OS ping output &amp; missing-bin fallback</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-TEL-04</strong></td><td>Fault state transitions &amp; invalid ping IP guard</td><td>Threshold transitions <code>online</code>/<code>warning</code>/<code>offline</code></td><td>Evaluated accurately; invalid IP rejected</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-TEL-05</strong></td><td>Config cleaning, secret sanitization &amp; drift diffing</td><td>Mask secrets; categorize hostname/IP/routing/ACL drift</td><td>Secrets masked; all drift categories detected</td><td><span class="badge badge-success">Passed</span></td></tr>
  </tbody>
</table>

<h3>6.2.2 Integration Testing</h3>
<p>
  Integration testing evaluated FastAPI provisioning endpoints, the 9-task monitoring scheduler, pure-Python SNMP ASN.1 BER decoding, multi-source RCA graph isolation, and live GNS3 integration hooks across Table(18) and Table(19).
</p>

<div class="table-caption">Table(18) Network Automation &amp; Provisioning Endpoint Test Cases</div>
<table class="data-table">
  <thead><tr><th style="width: 14%;">Test ID</th><th style="width: 31%;">Test Description</th><th style="width: 24%;">Expected Behavior</th><th style="width: 21%;">Observed Result</th><th style="width: 10%;">Status</th></tr></thead>
  <tbody>
    <tr><td><strong>TC-AUT-01</strong></td><td>VLAN creation validation guards</td><td>Reject reserved (1, 1002) and out-of-range IDs</td><td><code>ValueError</code> raised deterministically</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-AUT-02</strong></td><td>VLAN capability guard on PC workstation</td><td>Reject VLAN operations on PC devices</td><td><code>ValueError</code> raised for PC capability (legacy VPCS &amp; IOS host guards)</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-AUT-03</strong></td><td>VLAN REST endpoints (GET &amp; POST error cases)</td><td>Reject reserved/invalid VLAN IDs via API</td><td>HTTP 400/422 returned as expected</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-AUT-04</strong></td><td>OSPF &amp; DHCP provisioning endpoints</td><td>Validate payloads and handle live/offline console</td><td>Returned expected 200 or 400 status</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-AUT-05</strong></td><td>Advanced switchport &amp; STP API validation (mocked CLI)</td><td>Validate trunk, port-sec, PortFast, LACP, STP</td><td>Endpoints validated and returned 200/400</td><td><span class="badge badge-success">Passed</span></td></tr>
  </tbody>
</table>

<div class="table-caption">Table(19) Advanced Protocol, RCA Engine &amp; Live GNS3 Integration Test Cases</div>
<table class="data-table">
  <thead><tr><th style="width: 14%;">Test ID</th><th style="width: 31%;">Test Description</th><th style="width: 24%;">Expected Behavior</th><th style="width: 21%;">Observed Result</th><th style="width: 10%;">Status</th></tr></thead>
  <tbody>
    <tr><td><strong>TC-ADV-01</strong></td><td>Scheduler initialization &amp; task config updates</td><td>9 tasks registered; interval/enable/trigger work</td><td>Verified all 9 tasks &amp; REST status API</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-ADV-02</strong></td><td>SNMP ASN.1 BER encoding/decoding &amp; trap parsing</td><td>Encode/decode ints, strings, OIDs, linkDown trap</td><td>BER primitives &amp; trap PDU decoded accurately</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-ADV-03</strong></td><td>RCA multi-source evidence &amp; impact graph isolation</td><td>Detect cut-vertex isolation &amp; confidence score</td><td>Downstream symptoms grouped accurately</td><td><span class="badge badge-success">Passed</span></td></tr>
    <tr><td><strong>TC-GNS-01</strong></td><td><code>test_gns3_live_connection</code></td><td>Connect to GNS3 server on port 3080</td><td>Skipped (GNS3 daemon offline during run)</td><td><span class="badge badge-skipped">Skipped</span></td></tr>
    <tr><td><strong>TC-GNS-02</strong></td><td><code>test_gns3_live_project_discovery</code></td><td>Retrieve GNS3 projects list</td><td>Skipped (GNS3 daemon offline during run)</td><td><span class="badge badge-skipped">Skipped</span></td></tr>
    <tr><td><strong>TC-GNS-03</strong></td><td><code>test_gns3_live_node_and_link_discovery</code></td><td>Fetch nodes and links from active project</td><td>Skipped (GNS3 daemon offline during run)</td><td><span class="badge badge-skipped">Skipped</span></td></tr>
  </tbody>
</table>

<div class="box">
  <div class="box-title">Transparency Note on Skipped GNS3 Tests</div>
  During the automated baseline run (completed in 59.20 seconds), the GNS3 server daemon on port 3080 was inactive. Consequently, Pytest automatically skipped the three live integration tests in <code>TestGNS3IntegrationLive</code> (<code>test_gns3_live_connection</code>, <code>test_gns3_live_project_discovery</code>, and <code>test_gns3_live_node_and_link_discovery</code>). All 66 runnable automated tests passed with 0 failures; no automated pass is claimed for the 3 skipped GNS3 cases.
</div>

<h2>6.3 Users Testing</h2>
<p>
  Users and manual emulation acceptance testing evaluated interactive GNS3 synchronization, Cisco C3725 Telnet console execution, SPA rendering, and operator workflows against the 7-node lab, while explicitly tagging unexecuted hardware/scale paths with <span class="verify-tag">[VERIFY]</span> in Table(20).
</p>

<div class="table-caption">Table(20) Manual Live-Emulation Verification &amp; Open <code>[VERIFY]</code> Checklist</div>
<table class="data-table">
  <thead><tr><th style="width: 26%;">Verification Item</th><th style="width: 22%;">Verification Mode</th><th style="width: 52%;">Observed Evidence / Required Verification Scope</th></tr></thead>
  <tbody>
    <tr><td><strong>GNS3 v3 Sync &amp; 7-Node Topology</strong></td><td>Manual Emulation Check</td><td>Verified REST v3 connectivity (GNS3 v3.1.0a6) and synchronization of <code>R1</code>, <code>SW1</code>, <code>SW2</code>, and <code>PC1</code>–<code>PC4</code> with SQLite.</td></tr>
    <tr><td><strong>Cisco C3725 Telnet Console CLI</strong></td><td>Manual Emulation Check</td><td>Verified direct TCP/Telnet socket execution of diagnostic commands (e.g., <code>show version</code>, <code>show ip interface brief</code>) on emulated switches and routers.</td></tr>
    <tr><td><strong>SSH Execution via Netmiko</strong></td><td><span class="verify-tag">[VERIFY]</span></td><td>Verify Netmiko <code>cisco_ios</code> and <code>linux</code> SSH paths against a physical or SSH-enabled virtual router with RSA keys/passwords configured.</td></tr>
    <tr><td><strong>Live SNMPv2c Agent Polling</strong></td><td><span class="verify-tag">[VERIFY]</span></td><td>Verify live <code>snmp-server community RO</code> MIB polling between the host OS and GNS3 Cisco IOS interfaces over routed/bridged tap interfaces.</td></tr>
    <tr><td><strong>Multi-User Load Under Scale</strong></td><td><span class="verify-tag">[VERIFY]</span></td><td>Benchmark scheduler latency and SQLite WAL lock behavior on topologies larger than the 7-node GNS3 lab (e.g., 25–50 devices).</td></tr>
  </tbody>
</table>

<h2>6.4 Testing Summary</h2>
<p>
  Across all verification stages, NetFault NOC achieved 66/66 passes (0 failures) on every runnable automated unit, security, parser, RCA, and provisioning API test, with 3 live-GNS3 tests skipped cleanly when the GNS3 server was offline. Manual live-emulation checks confirmed GNS3 REST v3 synchronization and Cisco C3725 Telnet CLI operation, while live Netmiko SSH appliances, bridged SNMPv2c polling, and larger multi-user scale benchmarks remain clearly documented as pre-production <code>[VERIFY]</code> gates.
</p>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- CHAPTER SEVEN | CONCLUSION & FUTURE-WORK   -->
<!-- ========================================== -->
<h1>Chapter Seven | Conclusion &amp; Future-work</h1>

<h2>7.1 Overview</h2>
<p>
  This final chapter synthesizes the engineering outcomes of the NetFault NOC graduation project, traces implemented deliverables back to the six SMART objectives, summarizes key contributions and current operational constraints, and defines a structured roadmap for future extensions.
</p>

<h2>7.2 Conclusion</h2>
<p>
  NetFault NOC demonstrates an integrated network fault detection and management system uniting GNS3 topology synchronization, a 9-task telemetry scheduler, graph-based RCA correlation, priority-locked CLI control, SHA-256 config drift auditing, approval-gated recovery, and guided Cisco IOS configuration studios inside a self-contained FastAPI and SQLite architecture. Table(21) maps each SMART objective to its implemented modules and verification evidence.
</p>

<div class="table-caption">Table(21) SMART Objectives Traceability Matrix &amp; Verification Evidence</div>
<table class="data-table">
  <thead>
    <tr><th style="width: 20%;">Objective</th><th style="width: 40%;">Implemented Deliverable</th><th style="width: 40%;">Verification Evidence</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Objective 1: Discovery</strong></td><td><code>gns3_client.py</code>, <code>gns3_sync.py</code>, and <code>network_discovery.py</code> (REST v3/v2 + CDP).</td><td>Automated CDP parser tests passed; GNS3 REST sync verified manually in live lab.</td></tr>
    <tr><td><strong>Objective 2: Telemetry</strong></td><td><code>monitoring.py</code>, <code>monitoring_scheduler.py</code>, <code>snmp_engine.py</code>, <code>syslog_receiver.py</code>.</td><td>ICMP, CPU/memory, interface, BER SNMP, and Syslog parser tests passed.</td></tr>
    <tr><td><strong>Objective 3: RCA Engine</strong></td><td><code>rca_engine.py</code> and <code>impact_analysis.py</code> (BFS graph isolation + evidence).</td><td><code>test_rca_engine_multi_source_evidence_and_subnets</code> and impact tests passed.</td></tr>
    <tr><td><strong>Objective 4: Concurrency</strong></td><td><code>cli_manager.py</code> (<code>threading.RLock</code> + interactive priority) and <code>recovery_manager.py</code> whitelist.</td><td>Command safety tests passed; interactive priority behavior verified against live console.</td></tr>
    <tr><td><strong>Objective 5: Studios</strong></td><td>VLAN, STP, OSPF, and DHCP REST APIs and SPA forms; <code>config_drift.py</code>.</td><td>Validation guards, drift diffing, and provisioning API tests passed.</td></tr>
    <tr><td><strong>Objective 6: Testing</strong></td><td>3 Pytest test modules covering unit, security, parsing, and API contracts.</td><td>Baseline run: 69 total tests — 66 passed, 3 skipped (live GNS3), 0 failed.</td></tr>
  </tbody>
</table>

<h3>Key Technical Contributions</h3>
<ol>
  <li><strong>Unified NOC &amp; Automation Architecture:</strong> Combines live monitoring, topological RCA, drift auditing, and guided configuration studios inside a self-contained Python/SQLite stack without external database servers.</li>
  <li><strong>Priority-Aware Console Synchronization:</strong> Resolves contention on shared GNS3 serial consoles by pairing per-device <code>RLock</code> mutexes with interactive user priority so background polling yields to operator commands.</li>
  <li><strong>Multi-Source Evidence RCA:</strong> Correlates topological graph isolation with real Syslog, SNMP, and interface state evidence rather than relying solely on isolated ICMP timeouts.</li>
  <li><strong>Approval-Gated Remediation with Whitelisting:</strong> Separates fault recommendation from execution, enforcing strict whitelist checks and post-recovery verification before closing incidents.</li>
</ol>

<h3>Current Limitations &amp; Practical Lessons Learned</h3>
<p>
  FastAPI and the scheduler execute in a single Python process backed by SQLite WAL, targeting small-to-medium topologies; emulated Cisco C3725 serial consoles have low throughput requiring filtered background queries; studios target Cisco IOS and IPv4; and multi-user RBAC and TLS termination remain outside the current baseline. Building and testing against live Dynamips consoles demonstrated that background polling must always defer to interactive terminals, sync loops must log only actual state deltas, and separating automated unit checks from live-GNS3 tests preserves experimental honesty.
</p>

<div class="box box-success">
  <div class="box-title">Final Conclusion</div>
  NetFault NOC delivers a practical, empirically tested Network Operations Center tailored for GNS3 and Cisco IOS environments, providing a solid foundation for academic instruction, graduation defense evaluation, and open-source extension.
</div>

<h2>7.3 Future-work</h2>
<ul>
  <li><strong>Distributed Worker Scaling:</strong> Offload periodic ICMP and SNMP polling to distributed Celery/Redis workers backed by PostgreSQL for larger enterprise deployments.</li>
  <li><strong>Model-Driven Telemetry &amp; Security:</strong> Add SNMPv3 USM encryption, NETCONF/RESTCONF with YANG models, and multi-vendor Netmiko/NAPALM abstractions (Juniper, Arista, Huawei).</li>
  <li><strong>Enterprise Access Control:</strong> Introduce OAuth2/OIDC authentication, Role-Based Access Control (RBAC), and TLS reverse-proxy packaging.</li>
  <li><strong>Predictive Analytics:</strong> Apply time-series anomaly detection on historical CPU, memory, and interface error rates to flag gradual hardware degradation before outages occur.</li>
</ul>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- REFERENCES LIST                            -->
<!-- ========================================== -->
<h1>References List</h1>
<div class="ref-list">
  <div><code>[1]</code> J. Postel, &ldquo;Internet Control Message Protocol,&rdquo; <em>RFC 792</em>, IETF Standards Track, Sept. 1981.</div>
  <div><code>[2]</code> J. Case, M. Fedor, M. Schoffstall, and J. Davin, &ldquo;A Simple Network Management Protocol (SNMP),&rdquo; <em>RFC 1157</em>, IETF Standards Track, May 1990.</div>
  <div><code>[3]</code> K. McCloghrie and M. Rose, &ldquo;Management Information Base for Network Management of TCP/IP-based Internets: MIB-II,&rdquo; <em>RFC 1213</em>, IETF Standards Track, Mar. 1991.</div>
  <div><code>[4]</code> IEEE Standards Association, &ldquo;IEEE Standard for Local and Metropolitan Area Networks—Bridges and Bridged Networks,&rdquo; <em>IEEE Std 802.1Q-2018</em>, July 2018.</div>
  <div><code>[5]</code> IEEE Standards Association, &ldquo;IEEE Standard for Local and Metropolitan Area Networks: Media Access Control (MAC) Bridges,&rdquo; <em>IEEE Std 802.1D-2004</em>, June 2004.</div>
  <div><code>[6]</code> J. Moy, &ldquo;OSPF Version 2,&rdquo; <em>RFC 2328</em>, IETF Standards Track, Apr. 1998.</div>
  <div><code>[7]</code> R. Droms, &ldquo;Dynamic Host Configuration Protocol,&rdquo; <em>RFC 2131</em>, IETF Standards Track, Mar. 1997.</div>
  <div><code>[8]</code> C. Lonvick, &ldquo;The BSD Syslog Protocol,&rdquo; <em>RFC 3164</em>, IETF Informational, Aug. 2001.</div>
  <div><code>[9]</code> S. Ramirez, &ldquo;FastAPI: Modern, High-Performance Web Framework for Python,&rdquo; Documentation &amp; Source Repository, 2023. Available: https://fastapi.tiangolo.com/</div>
  <div><code>[10]</code> GNS3 Technologies Inc., &ldquo;GNS3 Documentation &amp; Controller REST API Reference,&rdquo; Technical Documentation, 2024. Available: https://docs.gns3.com/</div>
  <div><code>[11]</code> K. Byers, &ldquo;Netmiko: Multi-Vendor Library to Simplify Paramiko SSH Connections to Network Devices,&rdquo; GitHub Repository, 2024. Available: https://github.com/ktbyers/netmiko</div>
  <div><code>[12]</code> R. Presuhn, J. Case, K. McCloghrie, M. Rose, and S. Waldbusser, &ldquo;Version 2 of the Protocol Operations for the Simple Network Management Protocol (SNMP),&rdquo; <em>RFC 3416</em>, Dec. 2002.</div>
  <div><code>[13]</code> Nagios Enterprises, &ldquo;Nagios Core Documentation: Determining Status and Reachability of Network Hosts,&rdquo; 2023. Available: https://assets.nagios.com/downloads/nagioscore/docs/</div>
  <div><code>[14]</code> Zabbix LLC, &ldquo;Zabbix Documentation: Network Monitoring &amp; Trigger Dependencies,&rdquo; 2024. Available: https://www.zabbix.com/documentation/</div>
  <div><code>[15]</code> LibreNMS Project, &ldquo;LibreNMS Auto-Discovery &amp; SNMP Monitoring Architecture,&rdquo; 2024. Available: https://docs.librenms.org/</div>
  <div><code>[16]</code> NetBox Labs &amp; Red Hat Ansible, &ldquo;Network Source of Truth and Automated CLI Provisioning Patterns,&rdquo; 2024. Available: https://docs.netbox.dev/</div>
</div>

</body>
</html>
"""
    return html


def main():
    print("Generating Thebes Academy 7-chapter HTML documentation...")
    html_content = generate_html()
    output_path = ROOT / "docs" / "graduation_project_documentation.html"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_content, encoding="utf-8")
    print(f"Master HTML generated at: {output_path} ({len(html_content)} bytes)")


if __name__ == "__main__":
    main()
