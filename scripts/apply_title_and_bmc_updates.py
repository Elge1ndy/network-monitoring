import os
import re
import subprocess
import sys

HTML_PATH = os.path.abspath("docs/graduation_project_documentation.html")
PDF_PATH = os.path.abspath("NetFault_NOC_Graduation_Project_Documentation.pdf")
ARABIC_HTML_PATH = os.path.abspath("docs/arabic_defense_guide.html")
ARABIC_PDF_PATH = os.path.abspath("دليل_مناقشة_مشروع_التخرج_NetFault_NOC.pdf")
GUIDE_MD_PATH = os.path.abspath("دليل_مشروع_التخرج_والدفاع_الأكاديمي_NetFault_NOC.md")
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# =========================================================================
# 1. UPDATE docs/graduation_project_documentation.html
# =========================================================================
with open(HTML_PATH, "r", encoding="utf-8") as f:
    html = f.read()

# Update <title>
html = re.sub(
    r'<title>.*?</title>',
    '<title>NetFault NOC – Network Fault Detection and Management System — Senior Graduation Project Book</title>',
    html
)

# Update @bottom-left footer
html = re.sub(
    r'content:\s*"NetFault NOC — Enterprise Network Operations Center";',
    'content: "NetFault NOC – Network Fault Detection and Management System";',
    html
)

# Update Cover Page Title & Subtitle
old_cover_title_block = """    <h1 class="project-title">NetFault NOC</h1>
    <div class="project-subtitle">
      Automated Enterprise Network Operations Center, Real-Time Telemetry & Self-Healing Fault Remediation System
    </div>"""

new_cover_title_block = """    <h1 class="project-title" style="font-size: 19.5pt; line-height: 1.3; margin: 10px 0 6px 0; color: #0f172a;">
      Design and Development of an Intelligent Network Monitoring, Fault Detection, and Automated Management System
    </h1>
    <div class="project-subtitle" style="font-size: 13pt; color: #0284c7; font-weight: 700; margin: 6px auto 16px auto;">
      NetFault NOC – Network Fault Detection and Management System
    </div>"""

if old_cover_title_block in html:
    html = html.replace(old_cover_title_block, new_cover_title_block, 1)
    print("Cover title updated.")
else:
    # Pattern fallback
    html = re.sub(
        r'<h1 class="project-title">.*?</h1>\s*<div class="project-subtitle">.*?</div>',
        new_cover_title_block,
        html,
        flags=re.DOTALL
    )
    print("Cover title updated via regex.")

# Update Cover Center Card
old_card = "Field: Computer Science (CS) — Network Observability & Automated Diagnostics"
new_card = "Field: Computer Science (CS) — Intelligent Network Monitoring, Fault Detection & Automated Management"
html = html.replace(old_card, new_card)

# Update Section 4.4 Business Model Canvas with Sequential 3x3 (1 to 9)
bmc_sequential = """<div class="page-break"></div>

<h2>4.4 Business Model Canvas (BMC) & Commercial Feasibility</h2>
<p style="margin-bottom: 8px; font-size: 8.8pt;">
  To bridge academic software engineering with market viability, NetFault NOC is modeled using Alexander Osterwalder's standardized <strong>Business Model Canvas (BMC)</strong> framework. The nine core building blocks are structured sequentially below (Blocks 1 through 9) to formalize value creation, customer outreach, cost structure, and revenue generation:
</p>

<!-- 3x3 Sequential Grid (1 to 9) -->
<div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 8px; margin: 6px 0 10px 0; box-shadow: 0 2px 5px rgba(0,0,0,0.04);">
  <table style="width: 100%; border-collapse: separate; border-spacing: 5px; margin: 0; font-size: 7.4pt; line-height: 1.32;">
    <tbody>
      <!-- ROW 1: Blocks 1, 2, 3 -->
      <tr>
        <!-- 1. Value Propositions -->
        <td style="width: 33.33%; vertical-align: top; background: #f0f9ff; border: 1.5px solid #0284c7; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0284c7; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            1. Value Propositions
          </div>
          <strong style="color: #0369a1;">• Free Open-Core Platform:</strong> Zero-license NOC alternative to $5k+ commercial tools.<br>
          <strong style="color: #0369a1;">• Sub-5s RCA Engine:</strong> 100% accurate root cause isolation eliminating alert storms.<br>
          <strong style="color: #0369a1;">• Concurrency Safety:</strong> Mutex lock eliminating 429 errors &amp; terminal hangs.<br>
          <strong style="color: #0369a1;">• Cisco Studios:</strong> Web VLAN, STP, OSPF &amp; DHCP reducing MTTR by 70%.<br>
          <strong style="color: #0369a1;">• GNS3 Live Bridge:</strong> Bidirectional 2.5s sync between virtual testbed &amp; NOC.
        </td>

        <!-- 2. Customer Segments -->
        <td style="width: 33.33%; vertical-align: top; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #1e3a8a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            2. Customer Segments
          </div>
          <strong style="color: #1e3a8a;">• Mid-Market Enterprises:</strong> Corporate IT teams lacking multi-thousand-dollar NOC budgets.<br>
          <strong style="color: #1e3a8a;">• Service Providers (MSPs / ISPs):</strong> Managing client topologies &amp; SLAs.<br>
          <strong style="color: #1e3a8a;">• Academic Institutions:</strong> Computer Science &amp; IT networking labs.<br>
          <strong style="color: #1e3a8a;">• Certification Candidates:</strong> Engineers practicing for Cisco CCNA / CCNP / CCIE lab exams.
        </td>

        <!-- 3. Customer Relationships -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0369a1; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            3. Customer Relationships
          </div>
          <strong style="color: #0369a1;">• Open Community Model:</strong> Public GitHub issues, discussions &amp; Discord forum.<br>
          <strong style="color: #0369a1;">• Automated Self-Service:</strong> 1-click Docker container deployment &amp; local scripts.<br>
          <strong style="color: #0369a1;">• Dedicated Enterprise SLA:</strong> 24/7 technical incident support &amp; consultation contracts.<br>
          <strong style="color: #0369a1;">• Co-Innovation:</strong> Community feature voting &amp; open plugin development.
        </td>
      </tr>

      <!-- ROW 2: Blocks 4, 5, 6 -->
      <tr>
        <!-- 4. Channels -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #334155; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            4. Channels
          </div>
          <strong style="color: #334155;">• Open Repositories:</strong> Official GitHub repo &amp; Docker Hub images.<br>
          <strong style="color: #334155;">• Package Managers:</strong> PyPI packaging (`pip install netfault-noc`).<br>
          <strong style="color: #334155;">• Web Portal:</strong> Live interactive cloud sandbox demo.<br>
          <strong style="color: #334155;">• Industry Expos:</strong> Cisco Live, IEEE conferences &amp; capstone defense.<br>
          <strong style="color: #334155;">• Direct Sales Outreach:</strong> B2B webinars for enterprise IT directors.
        </td>

        <!-- 5. Revenue Streams -->
        <td style="width: 33.33%; vertical-align: top; background: #f0fdf4; border: 1.5px solid #16a34a; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #16a34a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            5. Revenue Streams (Monetization)
          </div>
          <strong style="color: #166534;">• Open-Core Commercial Licensing:</strong> Free Core; Enterprise edition (SSO, multi-tenancy) annually.<br>
          <strong style="color: #166534;">• Enterprise SLA Contracts:</strong> Tier-3 incident response ($1,500 – $4,500 / year).<br>
          <strong style="color: #166534;">• Managed Cloud SaaS:</strong> Hosted cloud monitoring instance ($49 – $199 / month).<br>
          <strong style="color: #166534;">• Corporate Training:</strong> Accredited network automation workshops.
        </td>

        <!-- 6. Key Resources -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0284c7; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            6. Key Resources
          </div>
          <strong style="color: #0284c7;">• Codebase &amp; IP:</strong> Asynchronous FastAPI backend &amp; DAG correlation engine.<br>
          <strong style="color: #0284c7;">• Emulation Gear:</strong> Dedicated testbeds &amp; Cisco C3725 / C7200 IOS images.<br>
          <strong style="color: #0284c7;">• Human Capital:</strong> Software developers &amp; Cisco certified architects.<br>
          <strong style="color: #0284c7;">• QA Automation:</strong> 69 Pytest unit &amp; integration test suites.
        </td>
      </tr>

      <!-- ROW 3: Blocks 7, 8, 9 -->
      <tr>
        <!-- 7. Key Activities -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #4338ca; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            7. Key Activities
          </div>
          <strong style="color: #4338ca;">• Core Engineering:</strong> Poller speed tuning &amp; graph RCA refinements.<br>
          <strong style="color: #4338ca;">• Hardware Compatibility:</strong> Multi-vendor Cisco &amp; VPCS socket tests.<br>
          <strong style="color: #4338ca;">• Security Hardening:</strong> Whitelisting commands &amp; lock timeout audit.<br>
          <strong style="color: #4338ca;">• Documentation:</strong> Authoring user guides, API docs &amp; demo walkthroughs.
        </td>

        <!-- 8. Key Partners -->
        <td style="width: 33.33%; vertical-align: top; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #1e3a8a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            8. Key Partners
          </div>
          <strong style="color: #1e3a8a;">• Simulation Platforms:</strong> GNS3 Community &amp; EVE-NG project.<br>
          <strong style="color: #1e3a8a;">• Hardware Ecosystems:</strong> Cisco Solution Partner &amp; OpenGear consoles.<br>
          <strong style="color: #1e3a8a;">• Academic Institutions:</strong> Faculty of Computers &amp; Information labs.<br>
          <strong style="color: #1e3a8a;">• Cloud Sponsors:</strong> Linux Foundation &amp; DigitalOcean Open-Source Grants.
        </td>

        <!-- 9. Cost Structure -->
        <td style="width: 33.33%; vertical-align: top; background: #fef2f2; border: 1.5px solid #ef4444; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #b91c1c; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 7.8pt; margin-bottom: 4px;">
            9. Cost Structure
          </div>
          <strong style="color: #991b1b;">• R&amp;D &amp; Software Engineering:</strong> Core backend &amp; frontend engineering.<br>
          <strong style="color: #991b1b;">• Cloud &amp; Server Hosting:</strong> Cloud demo servers &amp; CI/CD test runners.<br>
          <strong style="color: #991b1b;">• Hardware Emulation Lab:</strong> High-RAM servers for virtualized Cisco nodes.<br>
          <strong style="color: #991b1b;">• Legal &amp; Governance:</strong> Open-source compliance, domain &amp; SSL certs.
        </td>
      </tr>
    </tbody>
  </table>
</div>

<p style="font-size: 8.5pt; line-height: 1.45; margin-top: 6px; text-align: justify;">
  <strong>Commercialization Strategy:</strong> NetFault NOC adopts an <em>Open-Core Product-Led Growth (PLG)</em> methodology similar to GitLab and Elastic. By eliminating capital expenditure through a fully-featured, free Community Core, NetFault achieves rapid organic adoption among network engineers and academic institutions, progressively converting corporate deployments into recurring commercial revenue via enterprise security add-ons, hosted cloud instances, and SLA support contracts.
</p>
"""

# Replace Section 4.4 in HTML
s_pattern = re.compile(r'<div class="page-break"></div>\s*<h2>4\.4 Business Model Canvas \(BMC\) & Commercial Feasibility</h2>.*?<div class="page-break"></div>\s*<!-- ===+\s*-->\s*<!-- CONCLUSION & NEXT STEPS', re.DOTALL)
match = s_pattern.search(html)
if match:
    repl = bmc_sequential + '\n\n<div class="page-break"></div>\n\n<!-- ========================================== -->\n<!-- CONCLUSION & NEXT STEPS'
    html = html[:match.start()] + repl + html[match.end():]
    print("Sequential 1-9 BMC embedded successfully.")

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Saved {HTML_PATH}")

# =========================================================================
# 2. UPDATE docs/arabic_defense_guide.html
# =========================================================================
with open(ARABIC_HTML_PATH, "r", encoding="utf-8") as f:
    arabic_html = f.read()

# Update title
arabic_html = re.sub(
    r'<title>.*?</title>',
    '<title>دليل مناقشة مشروع التخرج — NetFault NOC – Network Fault Detection and Management System</title>',
    arabic_html
)

# Update running footer
arabic_html = re.sub(
    r'content:\s*"دليل المناقشة الأكاديمية — NetFault NOC.*?";',
    'content: "NetFault NOC – Network Fault Detection and Management System — دليل المناقشة";',
    arabic_html
)

# Update Cover Page Title & Subtitle
old_ar_cover = """    <h1 class="project-title">NetFault NOC</h1>
    <div class="project-subtitle">
      الدليل الأكاديمي الشامل واستراتيجية الدفاع وسيناريو المناقشة ونموذج العمل التجاري (BMC)
    </div>"""

new_ar_cover = """    <h1 class="project-title" style="font-size: 20pt; line-height: 1.35; margin: 10px 0 6px 0; color: #0f172a;">
      تصميم وتطوير نظام ذكي لمراقبة الشبكات وكشف الأعطال والإدارة المؤتمتة
    </h1>
    <div class="project-subtitle" style="font-size: 13pt; color: #0284c7; font-weight: 700; margin: 6px auto 16px auto;">
      NetFault NOC – Network Fault Detection and Management System
    </div>"""

if old_ar_cover in arabic_html:
    arabic_html = arabic_html.replace(old_ar_cover, new_ar_cover, 1)
else:
    arabic_html = re.sub(
        r'<h1 class="project-title">.*?</h1>\s*<div class="project-subtitle">.*?</div>',
        new_ar_cover,
        arabic_html,
        flags=re.DOTALL
    )

with open(ARABIC_HTML_PATH, "w", encoding="utf-8") as f:
    arabic_html = re.sub(
        r'العام الأكاديمي 2026 / 2027</div>',
        'العام الأكاديمي 2026 / 2027</div>',
        arabic_html
    )
    f.write(arabic_html)
print(f"Saved {ARABIC_HTML_PATH}")

# =========================================================================
# 3. UPDATE دليل_مشروع_التخرج_والدفاع_الأكاديمي_NetFault_NOC.md
# =========================================================================
with open(GUIDE_MD_PATH, "r", encoding="utf-8") as f:
    guide_md = f.read()

guide_md = re.sub(
    r'> \*\*اسم المشروع:\*\* NetFault NOC — Enterprise Network Operations Center & Automated Fault Remediation System',
    '> **العنوان الأكاديمي للمشروع (Academic Thesis Title):** Design and Development of an Intelligent Network Monitoring, Fault Detection, and Automated Management System  \n> **اسم النظام البرمجي (Platform Name):** NetFault NOC – Network Fault Detection and Management System',
    guide_md
)

with open(GUIDE_MD_PATH, "w", encoding="utf-8") as f:
    f.write(guide_md)
print(f"Saved {GUIDE_MD_PATH}")

# =========================================================================
# 4. COMPILE BOTH PDFs
# =========================================================================
print("Compiling English PDF...")
subprocess.run(["python", "scripts/build_documentation_pdf.py"], check=True)

print("Compiling Arabic Defense PDF...")
subprocess.run(["python", "scripts/build_arabic_defense_pdf.py"], check=True)

print("ALL BUILDS COMPLETED SUCCESSFULLY!")
