import os
import re
import subprocess
import sys

HTML_PATH = os.path.abspath("docs/graduation_project_documentation.html")
PDF_PATH = os.path.abspath("NetFault_NOC_Graduation_Project_Documentation.pdf")
DIAGRAMS_DIR = os.path.abspath("docs/diagrams")

def get_svg(filename):
    path = os.path.join(DIAGRAMS_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing {path}")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if content.startswith("<?xml"):
        content = content.split("?>", 1)[1].strip()
    return content

print("Loading 8 SVG vector files...")
svgs = {
    "dfd0": get_svg("vector_07_dfd0.svg"),
    "dfd1": get_svg("vector_08_dfd1.svg"),
    "arch": get_svg("vector_01_architecture.svg"),
    "use_case": get_svg("vector_02_use_case.svg"),
    "activity": get_svg("vector_03_activity.svg"),
    "sequence": get_svg("vector_04_sequence.svg"),
    "class": get_svg("vector_05_class.svg"),
    "erd": get_svg("vector_06_erd.svg"),
}

with open(HTML_PATH, "r", encoding="utf-8") as f:
    html = f.read()

# Update CSS for diagram figure and svg
old_css_rule = """.diagram-figure {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 8px;
    padding: 10px;
    margin: 12px auto;
    text-align: center;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.04);
    page-break-inside: avoid;
  }
  .diagram-img {
    max-width: 98%;
    height: auto;
    max-height: 440px;
    display: block;
    margin: 0 auto;
    object-fit: contain;
  }
  .diagram-img-tall {
    max-width: 95%;
    height: auto;
    max-height: 520px;
    display: block;
    margin: 0 auto;
    object-fit: contain;
  }"""

new_css_rule = """.diagram-figure {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 8px;
    padding: 10px;
    margin: 10px auto;
    text-align: center;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.04);
    page-break-inside: avoid;
  }
  .diagram-figure svg {
    width: 100%;
    max-width: 100%;
    height: auto !important;
    max-height: 520px;
    display: block;
    margin: 0 auto;
  }
  .diagram-img {
    max-width: 98%;
    height: auto;
    max-height: 440px;
    display: block;
    margin: 0 auto;
    object-fit: contain;
  }
  .diagram-img-tall {
    max-width: 95%;
    height: auto;
    max-height: 520px;
    display: block;
    margin: 0 auto;
    object-fit: contain;
  }"""

if old_css_rule in html:
    html = html.replace(old_css_rule, new_css_rule)
    print("Replaced diagram CSS rules.")
else:
    print("Notice: Exact old CSS rule not matched, ensuring svg styling present...")
    if ".diagram-figure svg" not in html:
        html = html.replace(".diagram-figure {", ".diagram-figure svg {\n    width: 100%;\n    max-width: 100%;\n    height: auto !important;\n    max-height: 520px;\n    display: block;\n    margin: 0 auto;\n  }\n  .diagram-figure {")

# Map of figure caption keywords to the replacement SVG
replacements = [
    ("Figure 3.1: NetFault NOC Data Flow Diagram Level 0", svgs["dfd0"]),
    ("Figure 3.2: NetFault NOC Data Flow Diagram Level 1", svgs["dfd1"]),
    ("Figure 4.1: NetFault NOC Multi-Tier System Architecture", svgs["arch"]),
    ("Figure 4.2: NetFault NOC UML Use Case Diagram", svgs["use_case"]),
    ("Figure 4.3: Fault Detection & Recovery Engine Activity Diagram", svgs["activity"]),
    ("Figure 4.4: Diagnostic CLI Command Execution Sequence Diagram", svgs["sequence"]),
    ("Figure 4.5: Backend Architecture Class Diagram", svgs["class"]),
    ("Figure 4.6: Database Relational Schema (ERD)", svgs["erd"]),
]

pattern = re.compile(r'(<div class="diagram-figure">\s*)<img[^>]+>(\s*<div class="diagram-caption">([^<]+)</div>\s*</div>)', re.DOTALL)

def replacer(match):
    prefix = match.group(1)
    suffix = match.group(2)
    caption = match.group(3)
    
    for key, svg_code in replacements:
        if key in caption:
            print(f"Embedding SVG for caption: '{caption.strip()}'")
            return f"{prefix}{svg_code}{suffix}"
    
    print(f"Warning: No matching SVG found for caption: '{caption.strip()}'")
    return match.group(0)

new_html, count = pattern.subn(replacer, html)
print(f"Total diagrams replaced with SVGs: {count}")

# Also ensure page break before Section 4.2 so Figure 4.1 stays on its own page
if '<div class="page-break"></div>\n\n<h2>4.2 The Core UML Modeling Diagrams</h2>' not in new_html:
    new_html = new_html.replace('<h2>4.2 The Core UML Modeling Diagrams</h2>', '<div class="page-break"></div>\n\n<h2>4.2 The Core UML Modeling Diagrams</h2>')
    print("Added page break before Section 4.2 for clean page layout.")

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(new_html)
print(f"Updated HTML file written to {HTML_PATH}")

print("Compiling PDF with Chrome Headless...")
chrome_cmd = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF_PATH}",
    HTML_PATH
]

res = subprocess.run(chrome_cmd, capture_output=True, text=True)
if os.path.exists(PDF_PATH):
    size_mb = os.path.getsize(PDF_PATH) / (1024 * 1024)
    print(f"SUCCESS: Generated PDF at '{PDF_PATH}' (Size: {size_mb:.2f} MB)")
    try:
        from pypdf import PdfReader
        reader = PdfReader(PDF_PATH)
        print(f"Total Pages: {len(reader.pages)}")
    except Exception as e:
        print(f"pypdf check error: {e}")
else:
    print(f"Error generating PDF: {res.stderr}")
    sys.exit(1)
