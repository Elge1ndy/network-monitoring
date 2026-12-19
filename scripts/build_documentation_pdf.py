#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NetFault NOC — Senior Graduation Project Documentation Builder (2-Pass PDF + Synchronized DOCX)
1. Pass 1: Generates docs/graduation_project_documentation.html and compiles PDF via Chrome Headless.
2. Page Extraction: Uses pypdf to locate exact Roman (Lists) and Arabic (Chapter One+) page numbers.
3. Pass 2: Regenerates HTML with exact TOC/LOF/LOT page numbers, compiles final PDF,
   stamps clean Roman/Arabic headers & footers with reportlab + pypdf,
   and rebuilds NetFault_NOC_Graduation_Project_Documentation.docx with the same page map.
"""

import io
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(r"F:\Projects\network")
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import generate_complete_documentation_html as html_gen
import build_documentation_docx as docx_gen

HTML_PATH = ROOT / "docs" / "graduation_project_documentation.html"
PDF_PATH = ROOT / "NetFault_NOC_Graduation_Project_Documentation.pdf"
RAW_PDF_PATH = ROOT / "docs" / "_raw_compiled.pdf"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def int_to_roman(n: int) -> str:
    vals = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    res = []
    for v, sym in vals:
        while n >= v:
            res.append(sym)
            n -= v
    return "".join(res)


def compile_html_to_pdf(html_path: Path, out_pdf: Path):
    if out_pdf.exists():
        try:
            out_pdf.unlink()
        except PermissionError:
            print("Notice: PDF is locked by a viewer. Terminating Acrobat/Edge lock if possible...")
            subprocess.run(
                ["powershell", "-Command", "Stop-Process -Name Acrobat -Force -ErrorAction SilentlyContinue"],
                capture_output=True,
            )
            time.sleep(1)
            out_pdf.unlink()

    cmd = [
        CHROME_PATH,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={out_pdf}",
        str(html_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if not out_pdf.exists():
        raise RuntimeError(f"Chrome Headless failed to generate PDF:\n{res.stderr}")


def extract_page_map(pdf_path: Path) -> tuple[dict, int, int]:
    reader = PdfReader(str(pdf_path))
    pages_text = [(i + 1, (page.extract_text() or "")) for i, page in enumerate(reader.pages)]

    def find_heading_page(pattern: str, min_page: int = 1) -> int | None:
        rx = re.compile(pattern, re.MULTILINE)
        for pno, txt in pages_text:
            if pno < min_page:
                continue
            if rx.search(txt):
                return pno
        return None

    # Front lists start after Table of Contents
    toc_phys = find_heading_page(r"^\s*Table of Contents\s*$", min_page=1) or 6
    lof_phys = find_heading_page(r"^\s*List of Figures\s*$", min_page=toc_phys + 1) or (toc_phys + 1)
    lot_phys = find_heading_page(r"^\s*List of Tables\s*$", min_page=lof_phys + 1) or (lof_phys + 1)
    loa_phys = find_heading_page(r"^\s*List of Abbreviations\s*$", min_page=lot_phys + 1) or (lot_phys + 1)
    ch1_phys = find_heading_page(r"^\s*Chapter One\s*\|\s*Introduction\s*$", min_page=loa_phys + 1)
    if ch1_phys is None:
        raise RuntimeError("Could not locate 'Chapter One | Introduction' in Pass 1 PDF.")

    def body_pg(pattern: str, default: int = 1) -> int:
        p = find_heading_page(pattern, min_page=ch1_phys)
        return (p - ch1_phys + 1) if p else default

    pm = {
        "lof": int_to_roman(lof_phys - lof_phys + 1),
        "lot": int_to_roman(lot_phys - lof_phys + 1),
        "loa": int_to_roman(loa_phys - lof_phys + 1),
        "ch1": body_pg(r"^\s*Chapter One\s*\|\s*Introduction\s*$"),
        "s1_1": body_pg(r"^\s*1\.1\s+Overview\s*$"),
        "s1_2": body_pg(r"^\s*1\.2\s+Problem Definition\s*$"),
        "s1_3": body_pg(r"^\s*1\.3\s+Proposed Solution\s*$"),
        "s1_4": body_pg(r"^\s*1\.4\s+Aims and Objectives\s*$"),
        "s1_5": body_pg(r"^\s*1\.5\s+Challenges\s*$"),
        "s1_6": body_pg(r"^\s*1\.6\s+Timeline\s*$"),
        "s1_7": body_pg(r"^\s*1\.7\s+Documentation Overview\s*$"),
        "ch2": body_pg(r"^\s*Chapter Two\s*\|\s*Literature Review\s*$"),
        "s2_1": body_pg(r"^\s*2\.1\s+Overview\s*$"),
        "s2_2": body_pg(r"^\s*2\.2\s+Theory and Practice\s*$"),
        "s2_3": body_pg(r"^\s*2\.3\s+Related Work\s*$"),
        "ch3": body_pg(r"^\s*Chapter Three\s*\|\s*System Analysis\s*$"),
        "s3_1": body_pg(r"^\s*3\.1\s+Overview\s*$"),
        "s3_2": body_pg(r"^\s*3\.2\s+Gathering Requirements\s*$"),
        "s3_3": body_pg(r"^\s*3\.3\s+User Requirements\s*$"),
        "s3_4": body_pg(r"^\s*3\.4\s+System Requirements\s*$"),
        "s3_5": body_pg(r"^\s*3\.5\s+System Analysis\s*$"),
        "s3_5_1": body_pg(r"^\s*3\.5\.1\s+Data Modelling\s*$"),
        "s3_5_2": body_pg(r"^\s*3\.5\.2\s+Process Modelling\s*$"),
        "s3_6": body_pg(r"^\s*3\.6\s+Implementation Methodologies\s*$"),
        "ch4": body_pg(r"^\s*Chapter Four\s*\|\s*System Design\s*$"),
        "s4_1": body_pg(r"^\s*4\.1\s+Overview\s*$"),
        "s4_2": body_pg(r"^\s*4\.2\s+System Design\s*$"),
        "s4_3": body_pg(r"^\s*4\.3\s+Object Oriented Approach\s*$"),
        "s4_3_1": body_pg(r"^\s*4\.3\.1\s+Usecase Diagram\s*$"),
        "s4_3_2": body_pg(r"^\s*4\.3\.2\s+Sequence Diagram\s*$"),
        "s4_3_3": body_pg(r"^\s*4\.3\.3\s+Activity Diagram\s*$"),
        "s4_3_4": body_pg(r"^\s*4\.3\.4\s+Class Diagram\s*$"),
        "s4_4": body_pg(r"^\s*4\.4\s+Database Diagram\(s\)\s*$"),
        "ch5": body_pg(r"^\s*Chapter Five\s*\|\s*System Implementation\s*$"),
        "s5_1": body_pg(r"^\s*5\.1\s+Overview\s*$"),
        "s5_2": body_pg(r"^\s*5\.2\s+Tools and Techniques\s*$"),
        "s5_3": body_pg(r"^\s*5\.3\s+Implementation\s*$"),
        "s5_4": body_pg(r"^\s*5\.4\s+System Interfaces\s*$"),
        "ch6": body_pg(r"^\s*Chapter Six\s*\|\s*Testing\s*$"),
        "s6_1": body_pg(r"^\s*6\.1\s+Overview\s*$"),
        "s6_2": body_pg(r"^\s*6\.2\s+System Testing\s*$"),
        "s6_2_1": body_pg(r"^\s*6\.2\.1\s+Unit Testing\s*$"),
        "s6_2_2": body_pg(r"^\s*6\.2\.2\s+Integration Testing\s*$"),
        "s6_3": body_pg(r"^\s*6\.3\s+Users Testing\s*$"),
        "s6_4": body_pg(r"^\s*6\.4\s+Testing Summary\s*$"),
        "ch7": body_pg(r"^\s*Chapter Seven\s*\|\s*Conclusion & Future-work\s*$"),
        "s7_1": body_pg(r"^\s*7\.1\s+Overview\s*$"),
        "s7_2": body_pg(r"^\s*7\.2\s+Conclusion\s*$"),
        "s7_3": body_pg(r"^\s*7\.3\s+Future-work\s*$"),
        "refs": body_pg(r"^\s*References List\s*$"),
        "fig1": body_pg(r"^\s*Fig\(1\)\s+"),
        "fig2": body_pg(r"^\s*Fig\(2\)\s+"),
        "fig3": body_pg(r"^\s*Fig\(3\)\s+"),
        "fig4": body_pg(r"^\s*Fig\(4\)\s+"),
        "fig5": body_pg(r"^\s*Fig\(5\)\s+"),
        "fig6": body_pg(r"^\s*Fig\(6\)\s+"),
        "fig7": body_pg(r"^\s*Fig\(7\)\s+"),
        "fig8": body_pg(r"^\s*Fig\(8\)\s+"),
        "fig9": body_pg(r"^\s*Fig\(9\)\s+"),
    }
    for i in range(1, 22):
        pm[f"t{i}"] = body_pg(rf"^\s*Table\({i}\)\s+")

    return pm, lof_phys, ch1_phys


def make_overlay_page(width: float, height: float, header_text: str | None, page_label: str):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(width, height))
    if header_text:
        c.setFont("Helvetica", 8)
        c.setFillColor(HexColor("#64748B"))
        c.drawRightString(width - 45, height - 28, header_text)
        c.setStrokeColor(HexColor("#CBD5E1"))
        c.setLineWidth(0.5)
        c.line(45, height - 34, width - 45, height - 34)

    c.setStrokeColor(HexColor("#CBD5E1"))
    c.setLineWidth(0.5)
    c.line(45, 36, width - 45, 36)
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(HexColor("#000066"))
    c.drawCentredString(width / 2.0, 22, page_label)
    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


def stamp_headers_and_footers(src_pdf: Path, out_pdf: Path, lof_phys: int, ch1_phys: int):
    reader = PdfReader(str(src_pdf))
    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        phys = idx + 1
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        if lof_phys <= phys < ch1_phys:
            label = int_to_roman(phys - lof_phys + 1)
            overlay = make_overlay_page(w, h, None, label)
            page.merge_page(overlay)
        elif phys >= ch1_phys:
            label = str(phys - ch1_phys + 1)
            overlay = make_overlay_page(
                w, h, "NetFault NOC — Graduation Project Documentation (2026/2027)", label
            )
            page.merge_page(overlay)
        writer.add_page(page)

    if out_pdf.exists():
        try:
            out_pdf.unlink()
        except PermissionError:
            subprocess.run(
                ["powershell", "-Command", "Stop-Process -Name Acrobat -Force -ErrorAction SilentlyContinue"],
                capture_output=True,
            )
            time.sleep(1)
            out_pdf.unlink()

    with open(out_pdf, "wb") as f:
        writer.write(f)


def build_all():
    print("=== Pass 1: Generating HTML & compiling raw PDF ===")
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(html_gen.generate_html(), encoding="utf-8")
    compile_html_to_pdf(HTML_PATH, RAW_PDF_PATH)

    print("=== Extracting exact page map from Pass 1 PDF ===")
    page_map, lof_phys, ch1_phys = extract_page_map(RAW_PDF_PATH)
    print(f"Detected Lists start at physical page {lof_phys}, Chapter One starts at physical page {ch1_phys}")

    print("=== Pass 2: Regenerating HTML with exact page map & compiling final PDF ===")
    HTML_PATH.write_text(html_gen.generate_html(page_map=page_map), encoding="utf-8")
    compile_html_to_pdf(HTML_PATH, RAW_PDF_PATH)
    # Re-verify page map after TOC update
    page_map2, lof_phys2, ch1_phys2 = extract_page_map(RAW_PDF_PATH)
    if page_map2 != page_map:
        print("Notice: Page numbers shifted slightly after Pass 1; running Pass 3 to lock exact numbers...")
        HTML_PATH.write_text(html_gen.generate_html(page_map=page_map2), encoding="utf-8")
        compile_html_to_pdf(HTML_PATH, RAW_PDF_PATH)
        page_map, lof_phys, ch1_phys = page_map2, lof_phys2, ch1_phys2

    stamp_headers_and_footers(RAW_PDF_PATH, PDF_PATH, lof_phys, ch1_phys)
    if RAW_PDF_PATH.exists():
        RAW_PDF_PATH.unlink()

    size_mb = PDF_PATH.stat().st_size / (1024 * 1024)
    total_pages = len(PdfReader(str(PDF_PATH)).pages)
    print(f"SUCCESS: Generated PDF at '{PDF_PATH}' ({size_mb:.2f} MB, {total_pages} pages)")

    print("=== Rebuilding synchronized DOCX ===")
    docx_gen.build_docx(page_map=page_map)


if __name__ == "__main__":
    build_all()
