#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NetFault NOC — Graduation Project Documentation (DOCX Builder)
Builds an editable, professionally formatted Microsoft Word (.docx) document
matching the 7-chapter academic template, verified codebase, and synchronized page map.
"""

from pathlib import Path
import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = Path(r"F:\Projects\network")
DOCX_PATH = ROOT / "NetFault_NOC_Graduation_Project_Documentation.docx"
RASTER_DIR = ROOT / "images" / "raster"

NAVY_THEBES = "000066"
BLUE_ACCENT = "0284C7"
TEXT_DARK = "1E293B"
MUTED = "64748B"
PALE_BG = "F8FAFC"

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


def rgb(hex_str: str) -> RGBColor:
    return RGBColor.from_string(hex_str)


def set_cell_background(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    for existing in tcPr.findall(qn("w:shd")):
        tcPr.remove(existing)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    for existing in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(existing)
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_table_borders(table, color="CBD5E1", sz="4", inside=True):
    tblPr = table._tbl.tblPr
    for existing in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(existing)
    inside_xml = (
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        if inside
        else '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
    )
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'{inside_xml}'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def clear_table_borders(table):
    tblPr = table._tbl.tblPr
    for existing in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(existing)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def set_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_section_page_numbering(section, fmt: str, start: int = 1):
    sectPr = section._sectPr
    for existing in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(existing)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:fmt"), fmt)
    pgNum.set(qn("w:start"), str(start))
    sectPr.append(pgNum)


def add_page_number_field(paragraph, font_name="Segoe UI", font_size=9.0, color_hex=NAVY_THEBES):
    run = paragraph.add_run()
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.color.rgb = rgb(color_hex)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    fld.append(run._r)
    paragraph._p.append(fld)


def configure_a4_section(section):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)


def add_institutional_header(doc):
    logo_path = RASTER_DIR / "thebes_logo.png"
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    clear_table_borders(tbl)

    c_logo = tbl.cell(0, 0)
    c_text = tbl.cell(0, 1)
    c_logo.width = Inches(1.35)
    c_text.width = Inches(5.2)
    c_logo.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    c_text.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(c_logo, top=40, bottom=80, left=40, right=40)
    set_cell_margins(c_text, top=40, bottom=80, left=80, right=40)

    p_logo = c_logo.paragraphs[0]
    p_logo.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_logo.paragraph_format.space_before = Pt(0)
    p_logo.paragraph_format.space_after = Pt(0)
    if logo_path.exists():
        p_logo.add_run().add_picture(str(logo_path), width=Inches(1.1))

    p_txt = c_text.paragraphs[0]
    p_txt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_txt.paragraph_format.space_before = Pt(0)
    p_txt.paragraph_format.space_after = Pt(0)
    p_txt.paragraph_format.line_spacing = 1.25
    for idx, (line, sz) in enumerate([
        ("Ministry of Higher Education\n", 12),
        ("Thebes Academy\n", 13.5),
        ("Thebes Higher Institute for Computer\nand Management Sciences", 11.5),
    ]):
        r = p_txt.add_run(line)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(sz)
        r.font.color.rgb = rgb(NAVY_THEBES)

    # Navy bottom rule beneath header table
    for cell in (c_logo, c_text):
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:bottom w:val="single" w:sz="18" w:space="0" w:color="{NAVY_THEBES}"/>'
                '</w:tcBorders>'
            )
        )


def add_callout(doc, title: str, text: str, border_color="0284C7", fill_color="F0F9FF"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.55)
    set_cell_background(cell, fill_color)
    set_cell_margins(cell, top=100, bottom=100, left=160, right=160)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>'
            '<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
            '</w:tcBorders>'
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    rt = p.add_run(f"{title}\n")
    rt.bold = True
    rt.font.name = "Segoe UI"
    rt.font.size = Pt(10)
    rt.font.color.rgb = rgb(NAVY_THEBES)

    rx = p.add_run(text)
    rx.font.name = "Times New Roman"
    rx.font.size = Pt(10)
    rx.font.color.rgb = rgb(TEXT_DARK)

    pa = doc.add_paragraph()
    pa.paragraph_format.space_before = Pt(0)
    pa.paragraph_format.space_after = Pt(4)


def add_code_box(doc, title: str, code_text: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.55)
    set_cell_background(cell, "0F172A")
    set_cell_margins(cell, top=95, bottom=95, left=140, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.1
    rt = p.add_run(f"! {title}\n")
    rt.bold = True
    rt.font.name = "Consolas"
    rt.font.size = Pt(8.8)
    rt.font.color.rgb = rgb("38BDF8")
    rc = p.add_run(code_text)
    rc.font.name = "Consolas"
    rc.font.size = Pt(8.3)
    rc.font.color.rgb = rgb("F8FAFC")

    pa = doc.add_paragraph()
    pa.paragraph_format.space_before = Pt(0)
    pa.paragraph_format.space_after = Pt(4)


def add_figure(doc, img_filename: str, caption: str, width: float = 6.2):
    img_path = RASTER_DIR / img_filename
    if img_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.keep_with_next = True
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(str(img_path), width=Inches(width))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.bold = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(9.2)
    rc.font.color.rgb = rgb(NAVY_THEBES)


def add_uml_boxed_section(doc, intro_text: str, img_filename: str, caption: str, extra_bullets=None):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, color="334155", sz="8", inside=False)
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.55)
    set_cell_margins(cell, top=110, bottom=110, left=140, right=140)

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(intro_text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)
    r.font.color.rgb = rgb(TEXT_DARK)

    img_path = RASTER_DIR / img_filename
    if img_path.exists():
        pi = cell.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.space_before = Pt(4)
        pi.paragraph_format.space_after = Pt(3)
        pi.add_run().add_picture(str(img_path), width=Inches(6.05))

    pc = cell.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_before = Pt(2)
    pc.paragraph_format.space_after = Pt(6 if extra_bullets else 2)
    rc = pc.add_run(caption)
    rc.bold = True
    rc.font.name = "Segoe UI"
    rc.font.size = Pt(9.2)
    rc.font.color.rgb = rgb(NAVY_THEBES)

    if extra_bullets:
        ph = cell.add_paragraph()
        ph.paragraph_format.space_before = Pt(4)
        ph.paragraph_format.space_after = Pt(3)
        rh = ph.add_run("Usecase Descriptions:")
        rh.bold = True
        rh.font.name = "Segoe UI"
        rh.font.size = Pt(9.8)
        rh.font.color.rgb = rgb(NAVY_THEBES)
        for prefix, desc in extra_bullets:
            pb = cell.add_paragraph()
            pb.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pb.paragraph_format.left_indent = Inches(0.2)
            pb.paragraph_format.space_before = Pt(0)
            pb.paragraph_format.space_after = Pt(2.5)
            pb.paragraph_format.line_spacing = 1.12
            rp = pb.add_run(f"• {prefix}: ")
            rp.bold = True
            rp.font.name = "Times New Roman"
            rp.font.size = Pt(9.8)
            rp.font.color.rgb = rgb(TEXT_DARK)
            rd = pb.add_run(desc)
            rd.font.name = "Times New Roman"
            rd.font.size = Pt(9.8)
            rd.font.color.rgb = rgb(TEXT_DARK)

    pa = doc.add_paragraph()
    pa.paragraph_format.space_before = Pt(0)
    pa.paragraph_format.space_after = Pt(6)


def add_table_data(doc, headers, rows, col_widths=None, caption=None, font_size=8.6):
    if caption:
        pc = doc.add_paragraph()
        pc.paragraph_format.keep_with_next = True
        pc.paragraph_format.space_before = Pt(6)
        pc.paragraph_format.space_after = Pt(2)
        rc = pc.add_run(caption)
        rc.bold = True
        rc.font.name = "Segoe UI"
        rc.font.size = Pt(9.2)
        rc.font.color.rgb = rgb(NAVY_THEBES)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, color="CBD5E1", sz="4", inside=True)

    set_repeat_header(tbl.rows[0])
    for col_idx, h in enumerate(headers):
        cell = tbl.cell(0, col_idx)
        if col_widths and col_idx < len(col_widths):
            cell.width = Inches(col_widths[col_idx])
        set_cell_background(cell, NAVY_THEBES)
        set_cell_margins(cell, 70, 70, 95, 95)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h)
        run.bold = True
        run.font.name = "Segoe UI"
        run.font.size = Pt(font_size)
        run.font.color.rgb = rgb("FFFFFF")

    for r_idx, row in enumerate(rows):
        set_cant_split(tbl.rows[r_idx + 1])
        bg = PALE_BG if r_idx % 2 == 1 else "FFFFFF"
        for col_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, col_idx)
            if col_widths and col_idx < len(col_widths):
                cell.width = Inches(col_widths[col_idx])
            set_cell_background(cell, bg)
            set_cell_margins(cell, 55, 55, 95, 95)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(str(val))
            run.font.name = "Times New Roman"
            run.font.size = Pt(font_size)
            run.font.color.rgb = rgb(TEXT_DARK)

    pa = doc.add_paragraph()
    pa.paragraph_format.space_before = Pt(0)
    pa.paragraph_format.space_after = Pt(4)


def build_docx(page_map=None):
    print("Building NetFault NOC editable DOCX documentation (Thebes Academy template)...")
    pm = page_map or DEFAULT_PAGE_MAP

    def pg(k, default="-"):
        return str(pm.get(k, default))

    doc = docx.Document()

    # Configure base styles
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = rgb(TEXT_DARK)

    # Section 1: Front Matter (Cover, Bonafide, Evaluation, Acknowledgments, Abstract, TOC)
    sec1 = doc.sections[0]
    configure_a4_section(sec1)

    def add_p(text, bold_prefix="", space_after=5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.line_spacing = 1.2
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        if bold_prefix:
            rp = p.add_run(bold_prefix)
            rp.bold = True
            rp.font.name = "Times New Roman"
            rp.font.size = Pt(size)
            rp.font.color.rgb = rgb(NAVY_THEBES)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.font.color.rgb = rgb(TEXT_DARK)
        return p

    def add_bullet(bold_prefix, text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.15)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        rb = p.add_run(f"• {bold_prefix}")
        rb.bold = True
        rb.font.name = "Times New Roman"
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = rgb(NAVY_THEBES)
        rt = p.add_run(text)
        rt.font.name = "Times New Roman"
        rt.font.size = Pt(10.5)
        rt.font.color.rgb = rgb(TEXT_DARK)
        return p

    def add_h1(text):
        h = doc.add_heading(level=1)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(6)
        h.paragraph_format.space_after = Pt(8)
        r = h.add_run(text)
        r.font.name = "Segoe UI"
        r.font.size = Pt(16)
        r.bold = True
        r.font.color.rgb = rgb(NAVY_THEBES)
        # Bottom border under H1
        pPr = h._p.get_or_add_pPr()
        pPr.append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                f'<w:bottom w:val="single" w:sz="12" w:space="4" w:color="{BLUE_ACCENT}"/>'
                '</w:pBdr>'
            )
        )
        return h

    def add_h2(text):
        h = doc.add_heading(level=2)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
        h.paragraph_format.left_indent = Pt(6)
        r = h.add_run(text)
        r.font.name = "Segoe UI"
        r.font.size = Pt(12.5)
        r.bold = True
        r.font.color.rgb = rgb("0F172A")
        pPr = h._p.get_or_add_pPr()
        pPr.append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="18" w:space="6" w:color="{BLUE_ACCENT}"/>'
                '</w:pBdr>'
            )
        )
        return h

    def add_h3(text):
        h = doc.add_heading(level=3)
        h.paragraph_format.keep_with_next = True
        h.paragraph_format.space_before = Pt(7)
        h.paragraph_format.space_after = Pt(3)
        r = h.add_run(text)
        r.font.name = "Segoe UI"
        r.font.size = Pt(10.8)
        r.bold = True
        r.font.color.rgb = rgb(NAVY_THEBES)
        return h

    # ==========================================================
    # 1. COVER PAGE
    # ==========================================================
    add_institutional_header(doc)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(28)
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run("NetFault NOC — Network Fault Detection and Management System")
    rt.bold = True
    rt.font.name = "Segoe UI"
    rt.font.size = Pt(20)
    rt.font.color.rgb = rgb(NAVY_THEBES)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(18)
    rs = p_sub.add_run(
        "Design and Development of an Integrated Network Monitoring, Topological Root Cause Analysis, "
        "and Safe Configuration Automation Platform"
    )
    rs.bold = True
    rs.font.name = "Segoe UI"
    rs.font.size = Pt(11)
    rs.font.color.rgb = rgb("1E3A8A")

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_after = Pt(4)
    rby = p_by.add_run("By")
    rby.bold = True
    rby.font.name = "Segoe UI"
    rby.font.size = Pt(12)
    rby.font.color.rgb = rgb(NAVY_THEBES)

    p_users = doc.add_paragraph()
    p_users.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_users.paragraph_format.line_spacing = 1.45
    p_users.paragraph_format.space_after = Pt(16)
    ru = p_users.add_run("\n".join("[User Name]" for _ in range(6)))
    ru.bold = True
    ru.font.name = "Times New Roman"
    ru.font.size = Pt(11.5)
    ru.font.color.rgb = rgb("0F172A")

    p_sup = doc.add_paragraph()
    p_sup.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sup.paragraph_format.space_after = Pt(28)
    rsl = p_sup.add_run("Supervisor\n")
    rsl.bold = True
    rsl.font.name = "Segoe UI"
    rsl.font.size = Pt(11.5)
    rsl.font.color.rgb = rgb(NAVY_THEBES)
    rsn = p_sup.add_run("Dr. Abdel Moneim El-Sayed Mohamed Foda")
    rsn.bold = True
    rsn.font.name = "Segoe UI"
    rsn.font.size = Pt(12.5)
    rsn.font.color.rgb = rgb("0F172A")

    p_decl = doc.add_paragraph()
    p_decl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_decl.paragraph_format.line_spacing = 1.35
    p_decl.paragraph_format.space_after = Pt(10)
    rd = p_decl.add_run(
        "A graduation project is submitted to the Computer Science Department in partial fulfillment of "
        "the requirements for the degree of Bachelor of Computer Science, Thebes Higher Institute for "
        "Computer and Management Sciences.\n\n"
    )
    rd.font.name = "Times New Roman"
    rd.font.size = Pt(10.8)
    rd.font.color.rgb = rgb(TEXT_DARK)
    rloc = p_decl.add_run("Cairo, Egypt.\n2026/2027")
    rloc.bold = True
    rloc.font.name = "Segoe UI"
    rloc.font.size = Pt(11.5)
    rloc.font.color.rgb = rgb(NAVY_THEBES)

    doc.add_page_break()

    # ==========================================================
    # 2. BONAFIDE CERTIFICATE
    # ==========================================================
    add_institutional_header(doc)

    p_bt = doc.add_paragraph()
    p_bt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bt.paragraph_format.space_before = Pt(20)
    p_bt.paragraph_format.space_after = Pt(16)
    rbt = p_bt.add_run("BONAFIDE CERTIFICATE")
    rbt.bold = True
    rbt.underline = True
    rbt.font.name = "Segoe UI"
    rbt.font.size = Pt(17)
    rbt.font.color.rgb = rgb(NAVY_THEBES)

    p_bc = doc.add_paragraph()
    p_bc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bc.paragraph_format.line_spacing = 1.45
    p_bc.paragraph_format.space_after = Pt(12)
    r1 = p_bc.add_run("Certified that this project Documentation\n")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(12)
    r2 = p_bc.add_run("“NetFault NOC — Network Fault Detection and Management System”\n")
    r2.bold = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(12.5)
    r2.font.color.rgb = rgb(NAVY_THEBES)
    r3 = p_bc.add_run("is the bonafide work of\n\n")
    r3.font.name = "Times New Roman"
    r3.font.size = Pt(12)
    r4 = p_bc.add_run("\n".join("[User Name]" for _ in range(6)))
    r4.bold = True
    r4.font.name = "Times New Roman"
    r4.font.size = Pt(12)
    r5 = p_bc.add_run("\n\nwho carried out the project work under my supervision.")
    r5.font.name = "Times New Roman"
    r5.font.size = Pt(12)

    sig_tbl = doc.add_table(rows=1, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_tbl.autofit = False
    clear_table_borders(sig_tbl)
    for idx, role in enumerate(["HEAD OF THE DEPARTMENT", "SUPERVISOR"]):
        c = sig_tbl.cell(0, idx)
        c.width = Inches(3.25)
        p_s = c.paragraphs[0]
        p_s.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_s.paragraph_format.space_before = Pt(48)
        rs1 = p_s.add_run("SIGNATURE\n\n\n___________________________\n")
        rs1.bold = True
        rs1.font.name = "Segoe UI"
        rs1.font.size = Pt(10.5)
        rs1.font.color.rgb = rgb(NAVY_THEBES)
        rs2 = p_s.add_run(role)
        rs2.bold = True
        rs2.font.name = "Segoe UI"
        rs2.font.size = Pt(10.5)
        rs2.font.color.rgb = rgb(NAVY_THEBES)

    doc.add_page_break()

    # ==========================================================
    # 3. EVALUATION CERTIFICATE
    # ==========================================================
    add_institutional_header(doc)

    p_et = doc.add_paragraph()
    p_et.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_et.paragraph_format.space_before = Pt(16)
    p_et.paragraph_format.space_after = Pt(14)
    ret = p_et.add_run("EVALUATION CERTIFICATE")
    ret.bold = True
    ret.underline = True
    ret.font.name = "Segoe UI"
    ret.font.size = Pt(17)
    ret.font.color.rgb = rgb(NAVY_THEBES)

    add_p(
        "Evaluation of the chairman of the graduation project Committee:",
        space_after=4,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        size=11.5,
    )
    add_p(
        "Prof. ………………………………………………………………………………………….",
        space_after=12,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        size=11.5,
    )

    add_p("☐  This project Documentation is accepted as it is.", space_after=8, align=WD_ALIGN_PARAGRAPH.LEFT, size=11)
    add_p(
        "☐  This project Documentation is rejected and I recommend the following modifications/editing to be accepted.",
        space_after=6,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        size=11,
    )
    for _ in range(3):
        add_p("………………………………………………………………………………………………………………", space_after=6, align=WD_ALIGN_PARAGRAPH.LEFT, size=10.5)
    add_p("☐  This project Documentation is rejected and I recommend to be repeated.", space_after=14, align=WD_ALIGN_PARAGRAPH.LEFT, size=11)

    add_p(
        "Eligibility of the project Documentation to be added to institution library:",
        bold_prefix="",
        space_after=6,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        size=11.5,
    )
    add_p("☐  Eligible          ☐  Eligible after modifications          ☐  Not Eligible", space_after=14, align=WD_ALIGN_PARAGRAPH.LEFT, size=11)

    add_p("Comments/suggestions:", space_after=6, align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5)
    for _ in range(4):
        add_p("………………………………………………………………………………………………………………", space_after=6, align=WD_ALIGN_PARAGRAPH.LEFT, size=10.5)
    add_p("Date: ………………………………………………", space_after=6, align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5)

    doc.add_page_break()

    # ==========================================================
    # 4. ACKNOWLEDGMENTS
    # ==========================================================
    add_h1("ACKNOWLEDGMENTS")
    add_p(
        "First and foremost, we would like to thank the supervisor of our committee, Dr. Abdel Moneim El-Sayed Mohamed Foda, "
        "for his support, outstanding guidance, and encouragement throughout our senior project."
    )
    add_p(
        "We would also like to express our gratitude and appreciation to all professors for all the help and guidance they provided "
        "throughout our education, and to assistants for all their advice to us during our education."
    )
    add_p(
        "We would like to thank our family, especially our parents, for their encouragement, patience, and assistance over the years. "
        "We are forever indebted to our parents, who have always kept us in their prayers."
    )
    add_p(
        "Special thanks and appreciation to our colleagues who have helped us, advised us, or even smiled in our faces one day; "
        "thank you all, you have been a great asset to us."
    )

    doc.add_page_break()

    # ==========================================================
    # 5. ABSTRACT
    # ==========================================================
    add_h1("Abstract")
    add_p(
        "Modern enterprise and campus operations depend on reliable computer networks connecting routers, switches, links, and host addressing services. "
        "In practice, network operators and laboratory engineers face four recurring challenges: cascading alert storms that mask upstream link or router failures, "
        "concurrent Command-Line Interface (CLI) session contention on single-line console or VTY terminals, human syntax errors during manual Layer 2/Layer 3 configuration, "
        "and operational fragmentation between passive monitoring dashboards and manual remediation consoles."
    )
    add_p(
        "This graduation project presents NetFault NOC, a centralized, web-based Network Fault Detection and Management System designed primarily for enterprise "
        "topologies in GNS3 running Cisco IOS C3725 routers, managed EtherSwitch switches, and Cisco IOS C3725 managed end-host workstations (no ip routing host mode), with additional support for SSH-managed hosts via Netmiko. The platform integrates four coordinated subsystems: "
        "(1) bidirectional GNS3 REST API (v3 JWT and v2 Basic auth) and Cisco Discovery Protocol (CDP) topology synchronization; (2) a unified nine-task monitoring scheduler "
        "combining OS-level ICMP reachability sweeps, Cisco CLI telemetry scraping, pure-Python ASN.1 BER SNMPv2c polling and trap decoding, and UDP Syslog ingestion; "
        "(3) an undirected graph-based Root Cause Analysis (RCA) engine with subnet impact analysis and approval-gated remediation; and (4) priority-aware per-device re-entrant "
        "mutex locking (threading.RLock) paired with validated configuration studios for IEEE 802.1Q VLANs, STP bridge priorities, OSPF routing, DHCP scopes, and SHA-256 configuration drift detection."
    )
    add_p(
        "Implemented with Python 3.11.9, FastAPI, SQLite 3 (WAL mode with foreign-key enforcement across 24 tables), and an HTML5/CSS3/ES6+ JavaScript Single-Page Application (SPA), "
        "the platform was evaluated through an automated Pytest suite of 69 test cases—achieving 66 passed tests (100% of runnable offline tests), 3 transparently skipped live-GNS3 "
        "integration tests when the GNS3 daemon was offline, and 0 failures—alongside manual live-emulation checks on a Cisco C3725 IOS enterprise topology (routers, managed switches, and Cisco IOS host-mode workstations)."
    )
    add_p(
        "Network Operations Center (NOC), Fault Detection, Root Cause Analysis (RCA), GNS3 REST Synchronization, Cisco IOS Automation, Concurrency Locking, SNMPv2c, Syslog, Configuration Drift.",
        bold_prefix="Keywords: ",
    )

    doc.add_page_break()

    # ==========================================================
    # 6. TABLE OF CONTENTS
    # ==========================================================
    add_h1("Table of Contents")
    toc_rows = [
        ["List of Figures", pg("lof")],
        ["List of Tables", pg("lot")],
        ["List of Abbreviations", pg("loa")],
        ["Chapter One | Introduction", pg("ch1")],
        ["    1.1 Overview", pg("s1_1")],
        ["    1.2 Problem Definition", pg("s1_2")],
        ["    1.3 Proposed Solution", pg("s1_3")],
        ["    1.4 Aims and Objectives", pg("s1_4")],
        ["    1.5 Challenges", pg("s1_5")],
        ["    1.6 Timeline", pg("s1_6")],
        ["    1.7 Documentation Overview", pg("s1_7")],
        ["Chapter Two | Literature Review", pg("ch2")],
        ["    2.1 Overview", pg("s2_1")],
        ["    2.2 Theory and Practice", pg("s2_2")],
        ["    2.3 Related Work", pg("s2_3")],
        ["Chapter Three | System Analysis", pg("ch3")],
        ["    3.1 Overview", pg("s3_1")],
        ["    3.2 Gathering Requirements", pg("s3_2")],
        ["    3.3 User Requirements", pg("s3_3")],
        ["    3.4 System Requirements", pg("s3_4")],
        ["    3.5 System Analysis", pg("s3_5")],
        ["        3.5.1 Data Modelling", pg("s3_5_1")],
        ["        3.5.2 Process Modelling", pg("s3_5_2")],
        ["    3.6 Implementation Methodologies", pg("s3_6")],
        ["Chapter Four | System Design", pg("ch4")],
        ["    4.1 Overview", pg("s4_1")],
        ["    4.2 System Design", pg("s4_2")],
        ["    4.3 Object Oriented Approach", pg("s4_3")],
        ["        4.3.1 Usecase Diagram", pg("s4_3_1")],
        ["        4.3.2 Sequence Diagram", pg("s4_3_2")],
        ["        4.3.3 Activity Diagram", pg("s4_3_3")],
        ["        4.3.4 Class Diagram", pg("s4_3_4")],
        ["    4.4 Database Diagram(s)", pg("s4_4")],
        ["Chapter Five | System Implementation", pg("ch5")],
        ["    5.1 Overview", pg("s5_1")],
        ["    5.2 Tools and Techniques", pg("s5_2")],
        ["    5.3 Implementation", pg("s5_3")],
        ["    5.4 System Interfaces", pg("s5_4")],
        ["Chapter Six | Testing", pg("ch6")],
        ["    6.1 Overview", pg("s6_1")],
        ["    6.2 System Testing", pg("s6_2")],
        ["        6.2.1 Unit Testing", pg("s6_2_1")],
        ["        6.2.2 Integration Testing", pg("s6_2_2")],
        ["    6.3 Users Testing", pg("s6_3")],
        ["    6.4 Testing Summary", pg("s6_4")],
        ["Chapter Seven | Conclusion & Future-work", pg("ch7")],
        ["    7.1 Overview", pg("s7_1")],
        ["    7.2 Conclusion", pg("s7_2")],
        ["    7.3 Future-work", pg("s7_3")],
        ["References List", pg("refs")],
    ]
    add_table_data(doc, ["Section / Heading", "Page"], toc_rows, [5.65, 0.9], font_size=8.7)

    # ==========================================================
    # SECTION 2: LISTS (Roman numerals I, II, III)
    # ==========================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_a4_section(sec2)
    sec2.header.is_linked_to_previous = False
    sec2.footer.is_linked_to_previous = False
    set_section_page_numbering(sec2, "upperRoman", 1)
    f2 = sec2.footer.paragraphs[0]
    f2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(f2)

    add_h1("List of Figures")
    fig_rows = [
        [pg("fig1"), "Fig(1) NetFault NOC Data Flow Diagram Level 0 (Context Diagram)"],
        [pg("fig2"), "Fig(2) NetFault NOC Data Flow Diagram Level 1 (Process Decomposition)"],
        [pg("fig3"), "Fig(3) NetFault NOC Multi-Tier System Architecture & Component Interconnects"],
        [pg("fig4"), "Fig(4) NetFault NOC UML Use Case Diagram"],
        [pg("fig5"), "Fig(5) Diagnostic CLI Command Execution Sequence Diagram with Mutex Lock"],
        [pg("fig6"), "Fig(6) Fault Detection, RCA Correlation & Recovery Activity Diagram"],
        [pg("fig7"), "Fig(7) NetFault NOC Backend Architecture Class Diagram"],
        [pg("fig8"), "Fig(8) Core Database Relational Schema (ERD — 6 Core of 24 SQLite Tables)"],
        [pg("fig9"), "Fig(9) Conceptual Layout of the NetFault NOC Real-Time Web Interface"],
    ]
    add_table_data(doc, ["Page", "Figure Name"], fig_rows, [0.9, 5.65], font_size=9.0)

    doc.add_page_break()

    add_h1("List of Tables")
    tab_rows = [
        [pg("t1"), "Table(1) Technical & Operational Challenges and Design Mitigations"],
        [pg("t2"), "Table(2) Project Milestone Schedule & Academic Timeline (2026/2027)"],
        [pg("t3"), "Table(3) Comparative Evaluation of Representative Network Management Systems"],
        [pg("t4"), "Table(4) Stakeholder Analysis & Operational Matrix"],
        [pg("t5"), "Table(5) User Requirements Specification Matrix (UR-01 – UR-06)"],
        [pg("t6"), "Table(6) Functional Requirements Specification Matrix (FR1 – FR8)"],
        [pg("t7"), "Table(7) Non-Functional Requirements Specification Matrix (NFR1 – NFR6)"],
        [pg("t8"), "Table(8) System & Environment Requirements"],
        [pg("t9"), "Table(9) Incremental Agile Delivery & Review Plan"],
        [pg("t10"), "Table(10) Academic & Open-Source Business Model Canvas (Blocks 1 – 9)"],
        [pg("t11"), "Table(11) Complete 24-Table SQLite Relational Schema Grouped by Functional Domain"],
        [pg("t12"), "Table(12) System Technology Stack & Development Environment Specifications"],
        [pg("t13"), "Table(13) Unified Monitoring Scheduler Task Configuration & Execution Intervals"],
        [pg("t14"), "Table(14) Automated Test Execution Summary Across Pytest Modules (69 Total Tests)"],
        [pg("t15"), "Table(15) Command Safety & Whitelisting Test Cases (TestCommandSafety)"],
        [pg("t16"), "Table(16) Database Integrity & API Security Test Cases"],
        [pg("t17"), "Table(17) Configuration Drift & Telemetry Parsing Test Cases"],
        [pg("t18"), "Table(18) Network Automation & Provisioning Endpoint Test Cases"],
        [pg("t19"), "Table(19) Advanced Protocol, RCA Engine & Live GNS3 Integration Test Cases"],
        [pg("t20"), "Table(20) Manual Live-Emulation Verification & Open [VERIFY] Checklist"],
        [pg("t21"), "Table(21) SMART Objectives Traceability Matrix & Verification Evidence"],
    ]
    add_table_data(doc, ["Page", "Table Name"], tab_rows, [0.9, 5.65], font_size=8.8)

    doc.add_page_break()

    add_h1("List of Abbreviations")
    abbr_rows = [
        ["System Development Life Cycle", "SDLC"],
        ["Application Programming Interface", "API"],
        ["Asynchronous Server Gateway Interface", "ASGI"],
        ["Basic Encoding Rules (ASN.1)", "BER"],
        ["Border Gateway Protocol", "BGP"],
        ["Bridge Protocol Data Unit", "BPDU"],
        ["Cisco Discovery Protocol", "CDP"],
        ["Command-Line Interface", "CLI"],
        ["Cross-Origin Resource Sharing", "CORS"],
        ["Create, Read, Update, Delete", "CRUD"],
        ["Directed Acyclic Graph", "DAG"],
        ["Data Flow Diagram", "DFD"],
        ["Dynamic Host Configuration Protocol", "DHCP"],
        ["Discover, Offer, Request, Acknowledge", "DORA"],
        ["Enhanced Interior Gateway Routing Protocol", "EIGRP"],
        ["Entity-Relationship Diagram", "ERD"],
        ["Graphical Network Simulator-3", "GNS3"],
        ["Internet Control Message Protocol", "ICMP"],
        ["Institute of Electrical and Electronics Engineers", "IEEE"],
        ["Internetwork Operating System (Cisco)", "IOS"],
        ["JSON Web Token", "JWT"],
        ["Management Information Base", "MIB"],
        ["Mean Time to Repair", "MTTR"],
        ["Network Management System", "NMS"],
        ["Network Operations Center", "NOC"],
        ["Object Identifier", "OID"],
        ["Open Shortest Path First", "OSPF"],
        ["Role-Based Access Control", "RBAC"],
        ["Root Cause Analysis", "RCA"],
        ["Representational State Transfer", "REST"],
        ["Request for Comments", "RFC"],
        ["Re-entrant Mutual Exclusion Lock", "RLock"],
        ["Round-Trip Time", "RTT"],
        ["Simple Network Management Protocol", "SNMP"],
        ["Single-Page Application", "SPA"],
        ["Secure Shell", "SSH"],
        ["Spanning Tree Protocol", "STP"],
        ["Virtual Local Area Network", "VLAN"],
        ["Virtual PC Simulator", "VPCS"],
        ["Virtual Teletype Terminal Line", "VTY"],
        ["Write-Ahead Logging", "WAL"],
    ]
    add_table_data(doc, ["Term", "Abbreviation"], abbr_rows, [4.55, 2.0], font_size=8.8)

    # ==========================================================
    # SECTION 3: MAIN BODY (Arabic numerals starting at 1)
    # ==========================================================
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_a4_section(sec3)
    sec3.header.is_linked_to_previous = False
    sec3.footer.is_linked_to_previous = False
    set_section_page_numbering(sec3, "decimal", 1)

    hp = sec3.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("NetFault NOC — Graduation Project Documentation (2026/2027)")
    hr.font.name = "Segoe UI"
    hr.font.size = Pt(8.5)
    hr.font.color.rgb = rgb(MUTED)

    fp = sec3.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_number_field(fp)

    # CHAPTER ONE
    add_h1("Chapter One | Introduction")
    add_h2("1.1 Overview")
    add_p(
        "Computer networks serve as the communication backbone for universities, enterprises, and service providers. Continuous service delivery depends on the reliable operation of routers, switches, physical or virtual links, and host addressing services. Organizations operate Network Operations Centers (NOCs) to supervise infrastructure health, detect failures early, diagnose the underlying cause, and execute corrective actions [1], [2]."
    )
    add_p(
        "Day-to-day NOC engineering spans Layer 2 (VLAN broadcast isolation [4] and STP loop prevention [5]) and Layer 3 (OSPF dynamic routing [6] and DHCP address leasing [7]). NetFault NOC is a centralized, web-based network fault detection and management system developed to consolidate monitoring, topology correlation, safe CLI access, and guided Cisco IOS configuration inside one lightweight application."
    )

    add_h2("1.2 Problem Definition")
    add_callout(
        doc,
        "Operational Challenges Addressed by NetFault NOC",
        "1. The Alert Storm Problem: When an upstream router interface or distribution link fails, all downstream switches and workstations fail reachability simultaneously, causing independent alarms that obscure the true failure origin.\n"
        "2. CLI Session Contention & Overlapping Commands: Network devices expose stateful CLIs over single-session console ports or limited VTY lines. Concurrent polling and operator commands without mutual exclusion cause interleaved outputs, parser failures, or busy errors.\n"
        "3. Manual Configuration Fragility: Typing multi-line VLAN, STP, OSPF, or DHCP syntax manually under time pressure risks typographical errors that can isolate subnets or introduce loops.\n"
        "4. Fragmentation Between Monitoring and Control: Conventional monitoring tools visualize metrics without providing integrated configuration studios or approval-gated recovery workflows.",
        border_color="F59E0B",
        fill_color="FFFBEB",
    )

    add_h2("1.3 Proposed Solution")
    add_p("NetFault NOC integrates four coordinated subsystems inside a single web platform:")
    add_bullet("Live GNS3 & CDP Topology Synchronization: ", "Connects to the GNS3 REST API (v3 and v2) and queries CDP neighbor tables to persist devices, console ports, interfaces, and links in SQLite.")
    add_bullet("Multi-Source Telemetry & Unified Scheduler: ", "Combines OS-level ICMP pings, scheduled Cisco CLI telemetry scraping, an ASN.1 BER SNMPv2c poller and trap receiver, and a UDP Syslog listener.")
    add_bullet("Topological Root Cause Analysis & Recovery: ", "Models links as an undirected graph relative to core routers, isolates upstream root causes, groups downstream symptoms, estimates subnet impact, and generates whitelist-checked recovery plans.")
    add_bullet("Priority-Aware Device Locking & Configuration Studios: ", "Serializes CLI and Netmiko access per device via threading.RLock with interactive user priority, and provides validated web studios for VLAN, STP, OSPF, and DHCP.")
    add_p(
        "In-scope capabilities cover GNS3 enterprise topologies using Cisco C3725 IOS 12.4(15)T14 across routers, EtherSwitch NM-16ESW switches, and Cisco IOS C3725 managed end-host workstations (no ip routing with full TCP/IP, ICMP, CDP, Telnet/VTY, and startup-config support—covering both the 7-node baseline R1, SW1, SW2, PC1–PC4 and the extended 11-node New_Lab_2R2S1FW6PC topology with FW1, R1–R2, SW1–SW2, PC1–PC6), GNS3 REST v3/v2 sync, L2/L3 studios, config drift tracking, and 69 Pytest checks. Driver templates also retain legacy VPCS compatibility and support C7200 metadata and SSH/Linux targets via Netmiko [VERIFY] (not tested on physical appliances). Out-of-scope items include non-Cisco OS vendors (Junos, EOS, VRP), BGP and automated EIGRP studios (EIGRP is read-only monitored), SNMPv3 encryption, NETCONF/RESTCONF/YANG, and multi-tenant RBAC.",
        bold_prefix="Scope & Boundaries: ",
    )

    add_h2("1.4 Aims and Objectives")
    add_callout(
        doc,
        "SMART Project Objectives",
        "1. Objective 1 (Automated Topology Discovery): Query GNS3 REST APIs and Cisco CDP neighbor tables to persist devices, console ports, interfaces, and links in SQLite.\n"
        "2. Objective 2 (Multi-Source Telemetry Pipeline): Build a unified scheduler integrating real OS ICMP pings (default 30s), CLI polling, SNMPv2c, and UDP Syslog parsing.\n"
        "3. Objective 3 (Topological Root Cause Analysis): Build a graph-based RCA engine isolating upstream outages from downstream symptoms with multi-source evidence confidence scores.\n"
        "4. Objective 4 (Concurrency Safety & Command Guards): Implement per-device threading.RLock locking with interactive user priority, platform command validation, and recovery whitelisting.\n"
        "5. Objective 5 (Guided Configuration Studios): Deliver validated web studios for IEEE 802.1Q VLAN, STP priority (multiples of 4096), OSPF routing, and DHCP server scopes.\n"
        "6. Objective 6 (Systematic Verification): Build and run a Pytest suite covering safety, security, parsing, RCA, and APIs, complemented by live GNS3 emulation checks.",
    )

    add_h2("1.5 Challenges")
    add_p("Building a real-time NOC platform around emulated Cisco IOS hardware required resolving five key technical challenges summarized in Table(1).")
    add_table_data(
        doc,
        ["Challenge", "Design Mitigation & Technical Boundary"],
        [
            ["Single-Session Console Contention", "GNS3 Dynamips serial consoles accept one active stream. NetFault NOC pairs per-device threading.RLock with _interactive_waiters so background pollers yield immediately to operator commands."],
            ["GNS3 & Node Lifecycle Distinction", "Closed projects or stopped nodes cannot answer live probes. The system tracks GNS3 power state separately from link state and distinguishes live verification from startup-file persistence."],
            ["Heterogeneous Node Capabilities", "Cisco IOS routers, managed EtherSwitch switches, Cisco IOS end-host workstations (no ip routing), unmanaged switches, and legacy endpoints expose different capabilities. Identity and capability checks verify supported actions (rejecting switch VLAN/STP operations on PC hosts) prior to CLI dispatch."],
            ["Slow Serial Console Throughput", "Emulated C3725 consoles stream multi-page output slowly; bulk queries such as show interfaces are filtered and staggered across 15s–120s intervals."],
            ["Incomplete / Unavailable Telemetry", "Some endpoints (such as unmanaged switches or legacy non-SNMP hosts) lack CPU/RAM or SNMP metrics. Parsers and UI cards preserve unavailable fields cleanly without fabricating zero values."],
        ],
        [2.0, 4.55],
        caption="Table(1) Technical & Operational Challenges and Design Mitigations",
    )

    add_h2("1.6 Timeline")
    add_p("Project development spanned 36 weeks across the 2026/2027 academic calendar in seven structured phases, summarized in Table(2).")
    add_table_data(
        doc,
        ["Phase", "Academic Milestone", "Timeframe", "Key Deliverables", "Status"],
        [
            ["Phase 1", "Requirements & Scope", "Weeks 1 – 4", "Problem statement, stakeholder matrix, FR1–FR8, NFR1–NFR6.", "Completed"],
            ["Phase 2", "Literature Review & Theory", "Weeks 5 – 8", "Protocol synthesis, comparative NMS study, gap analysis.", "Completed"],
            ["Phase 3", "Analysis & System Design", "Weeks 9 – 14", "DFD Levels 0–1, architecture, UML models, 24-table SQLite schema.", "Completed"],
            ["Phase 4", "Backend & Concurrency", "Weeks 15 – 20", "FastAPI backend, sqlite3 WAL persistence, GNS3 REST client, RLock mutex.", "Completed"],
            ["Phase 5", "Telemetry & Studios", "Weeks 21 – 26", "9-task scheduler, ICMP/CLI/SNMP/Syslog, VLAN/STP/OSPF/DHCP studios.", "Completed"],
            ["Phase 6", "RCA, Drift & SPA Frontend", "Weeks 27 – 32", "Graph RCA & impact analysis, config drift/recovery, Chart.js & Canvas UI.", "Completed"],
            ["Phase 7", "Testing & Final Report", "Weeks 33 – 36", "69-case Pytest suite (66 passed, 3 skipped), GNS3 emulation checks, defense report.", "Completed"],
        ],
        [0.8, 1.55, 1.0, 2.4, 0.8],
        caption="Table(2) Project Milestone Schedule & Academic Timeline (2026/2027)",
    )

    add_h2("1.7 Documentation Overview")
    add_p("This project introduces seven main chapters as follows:")
    add_bullet("Chapter One (Introduction): ", "Operational context, problem definition, proposed solution, SMART objectives, technical challenges, and academic timeline.")
    add_bullet("Chapter Two (Literature Review): ", "Foundational networking protocols, graph-theoretic fault localization, CLI concurrency paradigms, and comparative NMS analysis.")
    add_bullet("Chapter Three (System Analysis): ", "Requirement gathering, stakeholder roles, user/functional/non-functional requirements, DFDs, and Agile SDLC methodology.")
    add_bullet("Chapter Four (System Design): ", "Four-tier architecture, studio blueprints, Academic Business Model Canvas, Object-Oriented UML models, and 24-table SQLite ERD.")
    add_bullet("Chapter Five (System Implementation): ", "Technology stack, Telnet vs. SSH transport, RLock priority locking, GNS3 sync, 9-task scheduler, studios, RCA, and UI interfaces.")
    add_bullet("Chapter Six (Testing): ", "Two-stage verification covering 69 automated Pytest cases (66 passed, 3 skipped live-GNS3, 0 failed) and manual emulation checks.")
    add_bullet("Chapter Seven (Conclusion & Future-work): ", "Objectives traceability, technical contributions, limitations, lessons learned, and future engineering roadmap.")

    doc.add_page_break()

    # CHAPTER TWO
    add_h1("Chapter Two | Literature Review")
    add_h2("2.1 Overview")
    add_p(
        "Designing a multi-layer Network Operations Center requires synthesizing standardized Internet protocols, graph-theoretic fault localization models, "
        "stateful device-control techniques, and lessons from established Network Management Systems (NMS). This chapter reviews the theoretical foundations "
        "underpinning NetFault NOC and evaluates representative open-source and commercial alternatives."
    )

    add_h2("2.2 Theory and Practice")
    add_bullet("ICMP (RFC 792): ", "Operating at Layer 3, ICMP Echo Request/Reply packets measure host reachability, packet loss, and Round-Trip Time (RTT) [1].")
    add_bullet("SNMP (RFC 1157, RFC 3416) & MIB-II (RFC 1213): ", "Organizes device variables into hierarchical OIDs, supporting synchronous GET polling and asynchronous UDP port 162 trap notifications [2], [3], [12].")
    add_bullet("VLANs (IEEE 802.1Q): ", "Segments Ethernet broadcast domains using 4-byte 802.1Q tags (12-bit VID) across access and trunk switchports [4].")
    add_bullet("STP (IEEE 802.1D / 802.1w): ", "Elects a Root Bridge via BPDUs and blocks redundant paths; bridge priority multiples of 4096 govern root election [5].")
    add_bullet("OSPF v2 (RFC 2328): ", "Link-state IGP computing shortest-path trees using Dijkstra's algorithm across backbone and secondary areas [6].")
    add_bullet("DHCP (RFC 2131): ", "Automates IPv4 address leasing via the four-step DORA exchange while honoring excluded static ranges [7].")
    add_bullet("Syslog (RFC 3164): ", "Transmits severity-tagged event logs (such as %LINK-3-UPDOWN) over UDP port 514 [8].")
    add_bullet("Graph Theory & RCA Paradigms: ", "Models the network as G = (V, E); active polling (ICMP, SNMP, CLI) combines with passive events (traps, Syslog) and BFS traversal from core gateways to isolate upstream failures from downstream symptoms.")
    add_bullet("Network Automation & Concurrency Control: ", "Per-device mutex locking (threading.RLock) with interactive user priority guarantees atomic execution on stateful single-session GNS3 consoles.")

    add_h2("2.3 Related Work")
    add_p(
        "Established tools such as Nagios Core [13], Zabbix [14], LibreNMS [15], SolarWinds NPM, and NetBox + Ansible [16] address monitoring or "
        "automation effectively in their respective niches, but typically separate monitoring from configuration or require multi-server enterprise stacks."
    )
    add_table_data(
        doc,
        ["Platform", "Primary Focus", "Topology Discovery", "RCA / Correlation", "Cisco Studios & Lock", "Footprint"],
        [
            ["Nagios Core [13]", "Availability checks", "Manual definitions", "Parent-child reachability", "None (monitoring only)", "Lightweight (C/CGI)"],
            ["Zabbix [14]", "Metrics & triggers", "SNMP / agent rules", "Trigger dependencies", "Scripts only; no studios", "Medium (Server + SQL)"],
            ["LibreNMS [15]", "SNMP inventory", "CDP / LLDP via SNMP", "Alert rules & syslog", "External tools (Oxidized)", "Medium (PHP/MariaDB)"],
            ["SolarWinds NPM", "Commercial monitoring", "SNMP / CDP / WMI", "Dependency groups", "Paid NCM module", "Heavy (Commercial)"],
            ["NetBox+Ansible [16]", "IPAM & automation", "Manual / API inventory", "None (not an NMS)", "YAML playbooks; no UI", "Medium (Django/PG)"],
            ["NetFault NOC", "Unified NOC + automation", "GNS3 REST v3/v2 + CDP", "BFS + multi-source evidence", "Built-in 4 studios + RLock", "Lightweight (Python/SQLite)"],
        ],
        [1.05, 1.05, 1.1, 1.15, 1.25, 0.95],
        caption="Table(3) Comparative Evaluation of Representative Network Management Systems",
        font_size=8.2,
    )
    add_p(
        "As summarized in Table(3), existing tools separate passive network monitoring from active device configuration or require complex multi-server stacks. "
        "NetFault NOC bridges this gap by unifying GNS3 synchronization, multi-source RCA correlation, priority-locked CLI execution, and guided Cisco configuration studios in one Python/SQLite platform.",
        bold_prefix="Identified Technical & Operational Gap: ",
    )

    doc.add_page_break()

    # CHAPTER THREE
    add_h1("Chapter Three | System Analysis")
    add_h2("3.1 Overview")
    add_p(
        "System analysis translates operational troubleshooting challenges into verifiable user, functional, non-functional, and environmental specifications, "
        "backed by data and process modeling and an incremental Agile SDLC methodology."
    )

    add_h2("3.2 Gathering Requirements")
    add_p(
        "Requirements were gathered by analyzing NOC troubleshooting workflows, GNS3 console and REST API behaviors, Cisco IOS 12.4 command syntax constraints, "
        "and common operational failure modes. Table(4) maps primary stakeholders to their operational needs."
    )
    add_table_data(
        doc,
        ["Stakeholder Role", "Primary Operational Needs", "System Capability Provided"],
        [
            ["NOC Operator (L1/L2)", "Clear outage visibility, suppression of symptom noise, rapid triage.", "Interactive topology canvas, RCA incident center, impact analysis, live charts."],
            ["Network Administrator", "Safe remote provisioning, CLI conflict prevention, drift auditing.", "Priority-locked web CLI, VLAN/STP/OSPF/DHCP studios, SHA-256 config drift & recovery."],
            ["Academic Committee & Supervisor", "Transparent methodology, verifiable implementation, honest test scope.", "Aligned architecture/UML report, 69-case Pytest suite, reproducible GNS3 lab."],
        ],
        [1.7, 2.35, 2.5],
        caption="Table(4) Stakeholder Analysis & Operational Matrix",
    )

    add_h2("3.3 User Requirements")
    add_table_data(
        doc,
        ["Req ID", "User Requirement Statement"],
        [
            ["UR-01", "As an operator, I want the selected GNS3 lab topology and live device/link states to be visible in one dashboard."],
            ["UR-02", "As an operator, I want ICMP ping and traceroute diagnostics to display sent, received, lost counts, latency, and hop details clearly."],
            ["UR-03", "As an operator, I want a removed cable or failed upstream link to trigger a clear root-cause alert while grouping downstream hosts as symptoms."],
            ["UR-04", "As a network administrator, I want IP, interface, VLAN, STP, OSPF, and DHCP changes to be validated and applied cleanly without colliding with polling."],
            ["UR-05", "As a network administrator, I want configuration backups, SHA-256 drift diffs, and operator-approved recovery plans with audit trails."],
            ["UR-06", "As an evaluator, I want unsupported operations rejected by device capability and automated tests to report live-GNS3 dependencies honestly."],
        ],
        [0.85, 5.7],
        caption="Table(5) User Requirements Specification Matrix (UR-01 – UR-06)",
    )

    add_h2("3.4 System Requirements")
    add_table_data(
        doc,
        ["Req ID", "Requirement Name", "Functional Specification & Behavioral Description", "Priority"],
        [
            ["FR1", "Automated Topology Discovery", "Query GNS3 REST API (v3/v2) and Cisco CDP tables to persist devices, console ports, interfaces, and links in SQLite.", "High"],
            ["FR2", "Multi-Source Health Polling", "Execute scheduled OS ICMP sweeps, CLI interface/CPU/RAM/L2/routing polling, SNMPv2c queries/traps, and Syslog ingestion.", "High"],
            ["FR3", "Topological Fault & RCA Engine", "Build topology graph from active links, isolate upstream outages disconnecting downstream nodes, and score multi-source evidence.", "High"],
            ["FR4", "Concurrency Locking & Safety", "Serialize CLI and Netmiko access per device_id via threading.RLock with user priority, platform validation, and safety whitelisting.", "High"],
            ["FR5", "VLAN Configuration Studio", "List, create, rename, delete, and assign 802.1Q VLANs and advanced switchport modes (trunk, port-sec, PortFast, EtherChannel).", "Medium"],
            ["FR6", "STP Priority Studio", "Tune Spanning Tree bridge priorities per VLAN in valid increments of 4096 while inspecting STP port states.", "Medium"],
            ["FR7", "OSPF & Routing Management", "Configure OSPF process IDs, router IDs, network statements, and areas while monitoring OSPF/EIGRP neighbors and routes.", "Medium"],
            ["FR8", "DHCP, Drift & Recovery", "Configure DHCP scopes, capture SHA-256 config backups with unified diff drift detection, and execute approved recovery plans.", "Medium"],
        ],
        [0.7, 1.65, 3.4, 0.8],
        caption="Table(6) Functional Requirements Specification Matrix (FR1 – FR8)",
    )
    add_table_data(
        doc,
        ["Req ID", "Quality Attribute", "Design Criteria & Verification Basis"],
        [
            ["NFR1", "Responsiveness & Scheduling", "ICMP probes run concurrently across 5 workers; heavy CLI background polls are staggered and throttled so interactive UI requests stay responsive."],
            ["NFR2", "Concurrency Safety", "Per-device RLock serialization prevents simultaneous socket writes; lock timeouts return clean JSON busy notices without server crashes."],
            ["NFR3", "Security & Sanitization", "Recovery scripts enforce a strict regex whitelist blocking destructive commands; CORS allowlists origins; optional X-API-Key protects mutating routes; secrets are masked."],
            ["NFR4", "Usability & Visualization", "SPA follows standard NOC color conventions, caches live config tabs (deviceConfigCache), and preserves command history in the web shell."],
            ["NFR5", "Database Reliability", "SQLite enables PRAGMA journal_mode = WAL and PRAGMA foreign_keys = ON with a 15-second timeout for concurrent readers and writers."],
            ["NFR6", "Modularity & Maintainability", "Clean modular separation across discovery, monitoring, CLI, RCA, drift, recovery, database, and SPA frontend layers."],
        ],
        [0.8, 1.85, 3.9],
        caption="Table(7) Non-Functional Requirements Specification Matrix (NFR1 – NFR6)",
    )
    add_table_data(
        doc,
        ["Category", "Operational Environment Requirement"],
        [
            ["Application Host", "Windows 11 (x64) running Python 3.11.9 (64-bit) with packages in requirements.txt (FastAPI, Uvicorn, httpx, Pydantic, Netmiko)."],
            ["Web Browser Client", "Modern desktop browser (Chrome, Edge, Firefox) with JavaScript and HTML5 Canvas enabled."],
            ["Database Engine", "SQLite 3 via Python standard sqlite3 module with WAL journaling and foreign-key enforcement."],
            ["Network Emulator", "GNS3 Server (v3.1.0a6 or v2.2+) on port 3080 with Dynamips Cisco C3725 IOS 12.4(15)T14 templates for routers, switches, and host-mode workstations."],
            ["Security Configuration", "Configure NETFAULT_API_KEY when exposing mutating routes beyond localhost; store GNS3 credentials securely."],
        ],
        [1.75, 4.8],
        caption="Table(8) System & Environment Requirements",
    )

    add_h2("3.5 System Analysis")
    add_h3("3.5.1 Data Modelling")
    add_p("Logical data modeling organizes NetFault NOC state around the central devices entity across four cohesive data domains spanning 24 SQLite tables:")
    add_bullet("Inventory & Topology Domain: ", "devices, device_connections, topology_links, network_discovery_runs, and discovered_topology_changes.")
    add_bullet("Telemetry & L2/L3 State Domain: ", "monitoring_results, device_interfaces, interface_history, interface_traffic_metrics, device_performance_metrics, routing_neighbors, and l2_vlan_stp.")
    add_bullet("Events, Faults & RCA Domain: ", "fault_incidents, link_status, rca_incidents, network_impact_reports, syslog_messages, and snmp_traps.")
    add_bullet("Configuration, Recovery & Settings Domain: ", "config_backups, config_drift_records, interface_audit_logs, recovery_recommendations, recovery_audit_logs, and settings.")

    add_h3("3.5.2 Process Modelling")
    add_figure(doc, "fig_3_1_dfd_level_0.png", "Fig(1) NetFault NOC Data Flow Diagram Level 0 (Context Diagram)")
    add_p("Fig(1) depicts the system boundary between the FastAPI engine (0.0), the NOC Operator/Administrator, GNS3 REST Server (3080), managed Cisco IOS network & host-mode nodes, and SQLite3 database (D1).")
    add_figure(doc, "fig_3_2_dfd_level_1.png", "Fig(2) NetFault NOC Data Flow Diagram Level 1 (Process Decomposition)")
    add_p("Fig(2) decomposes NetFault NOC into five processes: 1.0 GNS3 Sync & Discovery, 2.0 Telemetry Sweeper Pool, 3.0 Graph RCA Engine, 4.0 CLI & Studio Provisioning, and 5.0 Web Dashboard Service.")

    add_h2("3.6 Implementation Methodologies")
    add_p("Development followed an iterative Agile/Scrum SDLC organized in two-week sprints delivering thin vertical slices, summarized in Table(9).")
    add_table_data(
        doc,
        ["Sprint Cycle", "Delivered Vertical Slice", "Verification Gate"],
        [
            ["Sprints 1 – 2", "GNS3 REST v3/v2 client, SQLite 24-table WAL schema, core device CRUD APIs.", "Schema initialization and controller discovery checks."],
            ["Sprints 3 – 4", "OS ICMP ping pool, Telnet console socket driver, per-device RLock priority mutex.", "Concurrency locking and reachability unit tests."],
            ["Sprints 5 – 6", "Cisco CLI telemetry parsers, pure-Python SNMPv2c BER engine, UDP Syslog receiver.", "Parser and BER encoding/decoding test suite."],
            ["Sprints 7 – 8", "Topological BFS RCA engine, subnet impact analyzer, SHA-256 config drift diffing.", "Graph isolation and drift sanitization tests."],
            ["Sprints 9 – 10", "VLAN, STP, OSPF, and DHCP studios, approval-gated recovery, SPA UI.", "Studio API validation and live UI dashboard tests."],
            ["Sprints 11 – 12", "69-case Pytest regression suite, 7-node GNS3 emulation validation, final report.", "Full offline suite pass and manual lab verification."],
        ],
        [1.2, 3.1, 2.25],
        caption="Table(9) Incremental Agile Delivery & Review Plan",
    )

    doc.add_page_break()

    # CHAPTER FOUR
    add_h1("Chapter Four | System Design")
    add_h2("4.1 Overview")
    add_p(
        "This chapter translates analyzed requirements into concrete architectural, behavioral, structural, and relational blueprints, "
        "including the four-tier architecture, Cisco studio blueprints, Academic Business Model Canvas, Object-Oriented UML models, and the database ERD."
    )

    add_h2("4.2 System Design")
    add_figure(doc, "fig_4_1_system_architecture.png", "Fig(3) NetFault NOC Multi-Tier System Architecture & Component Interconnects")
    add_p(
        "Fig(3) shows the four architectural tiers: Presentation Tier (HTML5/CSS3/ES6+/Chart.js SPA), Application Tier (FastAPI/Uvicorn, 9-task scheduler, "
        "RLock CLI manager, Graph RCA, Syslog/SNMP listeners), Data Persistence Tier (SQLite3 WAL across 24 tables), and Emulation/Device Tier (GNS3 REST v3/v2 + Dynamips Cisco IOS Telnet across routers/switches/hosts + Netmiko SSH)."
    )
    add_code_box(
        doc,
        "Interactive Configuration Studio Blueprints (VLAN, STP, OSPF, DHCP)",
        "! 1. VLAN & Switchport Studio (rejects reserved 1, 1002-1005 & PC workstation endpoints)\n"
        "configure terminal\nvlan {vlan_id}\n name {vlan_name}\nexit\ninterface {interface_name}\n switchport mode access\n switchport access vlan {vlan_id}\n no shutdown\nend\n\n"
        "! 2. Spanning Tree Protocol (STP) Priority Studio (multiples of 4096: 0..61440)\n"
        "configure terminal\nspanning-tree vlan {vlan_id} priority {priority_value}\nend\n\n"
        "! 3. OSPF Dynamic Routing Studio & 4. DHCP Server Scope Studio\n"
        "configure terminal\nrouter ospf {process_id}\n router-id {router_id_ip}\n network {network_ip} {wildcard_mask} area {area_id}\n"
        "ip dhcp excluded-address {start_ip} {end_ip}\nip dhcp pool {pool_name}\n network {network_ip} {subnet_mask}\n default-router {gateway_ip}\n dns-server {dns_ip}\nend",
    )
    bmc_rows = [
        ["1. Value Propositions", "Unified open-source NOC & automation dashboard; topological RCA; per-device RLock CLI safety; guided VLAN/STP/OSPF/DHCP studios."],
        ["2. Customer Segments", "University networking labs; small-to-medium IT operations teams; Cisco learners using GNS3; network support engineers."],
        ["3. Customer Relationships", "Self-service local launcher (launcher.py); open-source documentation & issue tracking; academic lab walkthroughs."],
        ["4. Channels", "Source repository & packaged project bundle; portable GNS3 project template (.gns3p); capstone defense & technical guides."],
        ["5. Sustainability Model", "Free open-source core for academic & lab deployment; optional future custom driver integration or institutional support."],
        ["6. Key Resources", "FastAPI backend, RCA & drift modules, SPA UI; GNS3 Cisco C3725 testbed; 69-case Pytest verification suite."],
        ["7. Key Activities", "Scheduler tuning and console socket reliability work; protocol parser maintenance; automated and manual emulation testing."],
        ["8. Key Partners", "University computer science faculty & lab staff; open-source GNS3, Python, and FastAPI ecosystems."],
        ["9. Cost Structure", "Engineering and testing workstation resources; documentation and lab topology maintenance."],
    ]
    add_table_data(
        doc,
        ["BMC Building Block", "NetFault NOC Academic & Open-Source Model"],
        bmc_rows,
        [1.95, 4.6],
        caption="Table(10) Academic & Open-Source Business Model Canvas (Blocks 1 – 9)",
    )

    doc.add_page_break()

    add_h2("4.3 Object Oriented Approach")
    add_p("Four UML models specify system actors, synchronized command sequences, fault-detection activities, and core backend classes.")

    add_h3("4.3.1 Usecase Diagram")
    add_uml_boxed_section(
        doc,
        "Fig(4) models interactions among the NOC Operator, Network Admin, GNS3 REST Server, and Background Scheduler, highlighting the <<include>> dependency from CLI execution to mutex lock acquisition.",
        "fig_4_2_use_case_diagram.png",
        "Fig(4) NetFault NOC UML Use Case Diagram",
        extra_bullets=[
            ("UC-01 (Synchronize GNS3 Topology)", "Reconciles nodes, console ports, and topology links by UUID via GNS3 REST v3/v2."),
            ("UC-02 (Monitor Health & Telemetry)", "Runs OS ICMP sweeps, CLI interface/CPU/RAM/L2/routing polling, SNMPv2c queries, and Syslog listening."),
            ("UC-03 (Correlate Faults & Run RCA)", "Evaluates topology graph reachability, groups downstream symptoms, scores evidence, and computes subnet impact."),
            ("UC-04 (Provision Cisco Studios & Drift Audit)", "Applies validated VLAN, STP, OSPF, or DHCP configurations and inspects SHA-256 running-config diffs."),
            ("UC-05 (Execute Interactive CLI & Recovery)", "Executes CLI commands or approves whitelisted recovery scripts, <<include>> acquiring per-device RLock safety."),
        ],
    )

    doc.add_page_break()

    add_h3("4.3.2 Sequence Diagram")
    add_uml_boxed_section(
        doc,
        "Fig(5) illustrates browser-to-FastAPI-to-CLIManager synchronization via POST /api/devices/{id}/cli/exec using _interactive_waiters priority and _device_locks[device_id].acquire(timeout=15.0).",
        "fig_4_4_sequence_diagram.png",
        "Fig(5) Diagnostic CLI Command Execution Sequence Diagram with Mutex Lock",
    )

    doc.add_page_break()

    add_h3("4.3.3 Activity Diagram")
    add_uml_boxed_section(
        doc,
        "Fig(6) traces OS ICMP polling, failure threshold counting (default threshold: 2), graph traversal on confirmed outages, symptom suppression vs. primary root cause flagging, and database persistence.",
        "fig_4_3_activity_diagram.png",
        "Fig(6) Fault Detection, RCA Correlation & Recovery Activity Diagram",
    )

    doc.add_page_break()

    add_h3("4.3.4 Class Diagram")
    add_uml_boxed_section(
        doc,
        "Fig(7) details GNS3Client, CLIManager, UnifiedMonitoringScheduler, RCAEngine, Device, DeviceInterface, and FaultIncident.",
        "fig_4_5_class_diagram.png",
        "Fig(7) NetFault NOC Backend Architecture Class Diagram",
    )

    doc.add_page_break()

    add_h2("4.4 Database Diagram(s)")
    add_figure(doc, "fig_4_6_erd_diagram.png", "Fig(8) Core Database Relational Schema (ERD — 6 Core of 24 SQLite Tables)")
    add_table_data(
        doc,
        ["Functional Domain", "Implemented SQLite Tables", "Primary Role"],
        [
            ["Inventory & Topology (5)", "devices, device_connections, topology_links, network_discovery_runs, discovered_topology_changes", "GNS3 UUIDs, console/SSH settings, links, CDP discovery history."],
            ["Telemetry & L2/L3 (7)", "monitoring_results, device_interfaces, interface_history, interface_traffic_metrics, device_performance_metrics, routing_neighbors, l2_vlan_stp", "ICMP RTT, interface counters/rates, CPU/RAM, OSPF/EIGRP, VLAN/STP."],
            ["Events, Faults & RCA (6)", "fault_incidents, link_status, rca_incidents, network_impact_reports, syslog_messages, snmp_traps", "Outages, correlated root causes, subnet impact, Syslog & traps."],
            ["Config & Recovery (6)", "config_backups, config_drift_records, interface_audit_logs, recovery_recommendations, recovery_audit_logs, settings", "SHA-256 backups, drift diffs, audit trails, approved recovery, settings."],
        ],
        [1.55, 3.05, 1.95],
        caption="Table(11) Complete 24-Table SQLite Relational Schema Grouped by Functional Domain",
    )

    doc.add_page_break()

    # CHAPTER FIVE
    add_h1("Chapter Five | System Implementation")
    add_h2("5.1 Overview")
    add_p(
        "This chapter documents how NetFault NOC was realized in Python, FastAPI, SQLite 3, and vanilla web technologies, covering the verified stack, "
        "Telnet vs. SSH transports, priority-aware RLock concurrency control, GNS3 sync, the 9-task scheduler, studios, RCA engine, and web interfaces."
    )

    add_h2("5.2 Tools and Techniques")
    add_table_data(
        doc,
        ["Component Layer", "Selected Technology & Version", "Operational Function & Rationale"],
        [
            ["Host OS", "Microsoft Windows 11 (x64)", "Development, GNS3/Dynamips emulation, and Pytest execution host."],
            ["Language", "Python 3.11.9 (64-bit)", "Backend runtime supporting asyncio, threading, and raw TCP/UDP sockets."],
            ["Web Framework", "FastAPI (>=0.100.0) & Uvicorn (>=0.23.0)", "ASGI server exposing REST JSON APIs and serving static SPA assets on port 8000."],
            ["Database", "SQLite 3 via Python sqlite3 (WAL)", "Zero-server relational persistence across 24 tables with WAL & foreign keys."],
            ["HTTP & Schemas", "httpx (>=0.24.0), Pydantic (>=2.0.0)", "GNS3 REST client transport and strict API payload validation."],
            ["Network Emulator", "GNS3 Server (v3.1.0a6 / v2.2+) & Dynamips", "Runs Cisco C3725 IOS 12.4(15)T14 across routers, NM-16ESW switches, and host-mode PCs (7-node baseline and 11-node New_Lab_2R2S1FW6PC)."],
            ["Device Transports", "Raw TCP/Telnet Sockets & Netmiko (>=4.2.0)", "Direct TCP sockets for GNS3 consoles; Netmiko for SSH-configured Cisco/Linux hosts."],
            ["Frontend Stack", "HTML5, CSS3, ES6+ JavaScript, Chart.js", "Responsive SPA dashboard, Canvas topology map, and interactive web terminal."],
        ],
        [1.45, 2.15, 2.95],
        caption="Table(12) System Technology Stack & Development Environment Specifications",
    )

    add_h2("5.3 Implementation")
    add_h3("Device Communication, Telnet vs. SSH, & Concurrency Locking")
    add_p(
        "Managed Cisco C3725 IOS routers, switches, and host-mode workstations expose raw TCP/Telnet console ports (5001–5045), accessed directly via CLIManager._exec_cisco_socket() "
        "in backend/cli_manager.py (_exec_vpcs_console() is also retained for backward compatibility with legacy VPCS nodes), while backend/console_client.py provides standalone interactive terminal windows for "
        "batch launchers in consoles/. Devices configured with connection_type='ssh' (or Linux targets) route through Netmiko ConnectHandler [VERIFY]. "
        "Each device is protected by a per-device threading.RLock (_device_locks[device_id]) with interactive user priority (_interactive_waiters) "
        "so background pollers yield immediately when an operator submits a command."
    )
    add_code_box(
        doc,
        "Implemented RLock & Priority Pattern (backend/cli_manager.py)",
        "_device_locks: Dict[int, threading.RLock] = {}\n"
        "_interactive_waiters: Dict[int, int] = {}\n"
        "# priority='background' yields immediately if _interactive_waiters[device_id] > 0 (1.5s timeout)\n"
        "# priority='user' increments _interactive_waiters[device_id] and acquires lock (15.0s timeout)",
    )
    add_callout(
        doc,
        "Multi-Layer Command Safety & API Security Controls",
        "CLIManager.is_command_allowed() validates commands per platform, while recovery_manager.is_command_safe() enforces a strict regex whitelist "
        "(PERMITTED_COMMAND_PATTERNS) blocking destructive commands (reload, erase startup-config, write erase, format flash:, rm -rf /). "
        "main.py enforces CORS origin allowlisting, optional X-API-Key headers, and credential masking.",
        border_color="10B981",
        fill_color="ECFDF5",
    )

    add_h3("Network Discovery & Bidirectional GNS3 Synchronization")
    add_p(
        "gns3_client.py supports both GNS3 REST v3 (JWT auth) and v2 (Basic auth). GNS3SyncManager (gns3_sync.py) reconciles nodes, power states, "
        "console ports, startup IPs, and topology links every 2.5 seconds by node UUID, logging events only on actual deltas. network_discovery.py "
        "augments topology mapping via Cisco 'show cdp neighbors detail' parsing."
    )

    add_h3("Multi-Source Monitoring & Unified Scheduler Pipeline")
    add_table_data(
        doc,
        ["Task Name", "Interval", "Backend Module", "Telemetry Collected"],
        [
            ["device_ping", "30s", "monitoring.py", "Real OS ICMP echo requests (RTT, packet loss, failure counts)."],
            ["link_monitoring", "15s", "link_monitor.py", "Correlates GNS3 port states, interface states, and ICMP reachability."],
            ["root_cause_analysis", "15s", "rca_engine.py", "Topological BFS isolation, evidence aggregation, confidence scoring."],
            ["interface_status", "30s", "interface_monitor.py", "Background 'show ip interface brief' polling for up/down transitions."],
            ["cpu_memory", "60s", "performance_monitor.py", "Cisco 5s/1m/5m CPU load and processor memory statistics."],
            ["snmp_polling", "60s", "snmp_engine.py", "Pure-Python ASN.1 BER SNMPv2c queries (system/interface MIBs)."],
            ["bandwidth_errors", "90s", "interface_monitor.py", "Filtered 'show interfaces' counters (octets, errors, drops, duplex/MTU)."],
            ["routing_ospf", "120s", "routing_monitor.py", "Polls OSPF neighbors, EIGRP neighbors, and IP routing tables."],
            ["vlan_stp", "120s", "l2_monitor.py", "Inspects VLAN tables, STP port roles/states, and duplex mismatches."],
        ],
        [1.45, 0.7, 1.55, 2.85],
        caption="Table(13) Unified Monitoring Scheduler Task Configuration & Execution Intervals",
    )

    add_h3("Configuration Studios, Drift Detection, Recovery & RCA Engine")
    add_p(
        "Validated REST endpoints in main.py and cli_manager.py drive the VLAN, STP, OSPF, and DHCP studios. config_drift.py computes SHA-256 "
        "checksums and unified diffs on sanitized running configurations, while recovery_manager.py generates operator-approved remediation plans "
        "with multi-stage verification. RCAEngine (rca_engine.py) builds an undirected adjacency graph from topology_links, runs BFS from core "
        "gateway routers to isolate disconnected downstream nodes, and aggregates Syslog, SNMP trap, and interface evidence alongside impact_analysis.py."
    )

    doc.add_page_break()

    add_h2("5.4 System Interfaces")
    add_p(
        "The SPA in frontend/ (index.html, app.js, styles.css) refreshes active dashboard metrics every 8 seconds and polls GNS3 sync status "
        "every 2.5 seconds. It renders an interactive HTML5 Canvas topology map, device profile views with cached configuration tabs (deviceConfigCache), "
        "Chart.js telemetry timelines, an embedded priority-locked web CLI terminal, and modal forms for all four Cisco IOS configuration studios, as shown in Fig(9)."
    )
    add_figure(doc, "fig_5_1_ui_layout.png", "Fig(9) Conceptual Layout of the NetFault NOC Real-Time Web Interface")

    doc.add_page_break()

    # CHAPTER SIX
    add_h1("Chapter Six | Testing")
    add_h2("6.1 Overview")
    add_p(
        "Verification combined (1) Automated Verification using Pytest 8.3.2 on Python 3.11.9 with FastAPI TestClient (validating command safety, "
        "database integrity, CORS/API-key security, secret masking, telemetry parsers, SNMP BER decoding, RCA logic, and mocked CLI provisioning endpoints), "
        "and (2) Manual Live-Emulation Verification against the 7-node GNS3 lab topology. Live GNS3 tests in Pytest are guarded with "
        "@pytest.mark.skipif(not is_gns3_live()) so offline automated runs skip them transparently."
    )
    add_table_data(
        doc,
        ["Test Suite Module", "Total Tests", "Passed", "Skipped", "Outcome"],
        [
            ["tests/test_system.py", "56", "53", "3 (Live GNS3)", "53 Passed / 0 Failed"],
            ["tests/test_advanced_features.py", "8", "8", "0", "8 Passed / 0 Failed"],
            ["tests/test_vlan_and_provisioning.py", "5", "5", "0", "5 Passed / 0 Failed"],
            ["Total Automated Baseline", "69", "66", "3", "66 Passed, 3 Skipped, 0 Failed"],
        ],
        [2.25, 0.95, 0.85, 1.1, 1.4],
        caption="Table(14) Automated Test Execution Summary Across Pytest Modules (69 Total Tests)",
    )

    add_h2("6.2 System Testing")
    add_h3("6.2.1 Unit Testing")
    add_table_data(
        doc,
        ["Test ID", "Test Description", "Expected Behavior", "Observed Result", "Status"],
        [
            ["TC-CMD-01", "Safe operational & recovery commands (18 cases)", "is_command_safe() returns True", "All 18 safe command strings accepted", "Passed"],
            ["TC-CMD-02", "Destructive reload/erase (reload, write erase)", "is_command_safe() returns False", "Blocked deterministically by whitelist", "Passed"],
            ["TC-CMD-03", "Storage & boot commands (format flash:, delete nvram:)", "is_command_safe() returns False", "Rejected prior to socket dispatch", "Passed"],
            ["TC-CMD-04", "Shell injection & unauthorized lines (rm -rf /, cat /etc/passwd)", "is_command_safe() returns False", "Blocked even inside multi-line scripts", "Passed"],
        ],
        [0.9, 1.95, 1.45, 1.55, 0.7],
        caption="Table(15) Command Safety & Whitelisting Test Cases (TestCommandSafety)",
    )
    add_table_data(
        doc,
        ["Test ID", "Test Description", "Expected Behavior", "Observed Result", "Status"],
        [
            ["TC-SEC-01", "Fresh SQLite initialization", "Tables created with WAL & FK", "Schema initialized without errors", "Passed"],
            ["TC-SEC-02", "Device CRUD & unassigned IP", "Works safely with null/unassigned IP", "Handled without exceptions", "Passed"],
            ["TC-SEC-03", "CORS unauthorized origin", "Unauthorized Origin denied", "Allow-Origin header omitted", "Passed"],
            ["TC-SEC-04", "CORS authorized origin", "Localhost origins accepted", "Allowed for 127.0.0.1 / localhost:8000", "Passed"],
            ["TC-SEC-05", "API key enforcement", "X-API-Key required on POST/PUT/DEL", "HTTP 401 on missing/invalid key", "Passed"],
            ["TC-SEC-06", "Password masking in settings", "GNS3 password never cleartext", "Returned masked ('********' or '')", "Passed"],
        ],
        [0.9, 1.85, 1.45, 1.65, 0.7],
        caption="Table(16) Database Integrity & API Security Test Cases",
    )
    add_table_data(
        doc,
        ["Test ID", "Test Description", "Expected Behavior", "Observed Result", "Status"],
        [
            ["TC-TEL-01", "Cisco show ip int brief & CPU/RAM parsers", "Extract states, CPU %, RAM stats", "Structured dicts & floats verified", "Passed"],
            ["TC-TEL-02", "Syslog & CDP neighbor parsing", "Extract facility, mnemonic, peer", "Parsed accurately from samples", "Passed"],
            ["TC-TEL-03", "Real OS ICMP ping (localhost & 192.0.2.1)", "Localhost online; unreachable 100% loss", "Real OS ping & missing-bin fallback OK", "Passed"],
            ["TC-TEL-04", "Fault transitions & invalid IP guard", "Evaluate online/warning/offline", "Transitions & IP guard verified", "Passed"],
            ["TC-TEL-05", "Config clean, secret mask & drift diff", "Mask secrets; categorize drift", "Secrets masked; drift categories found", "Passed"],
        ],
        [0.9, 1.95, 1.45, 1.55, 0.7],
        caption="Table(17) Configuration Drift & Telemetry Parsing Test Cases",
    )

    add_h3("6.2.2 Integration Testing")
    add_table_data(
        doc,
        ["Test ID", "Test Description", "Expected Behavior", "Observed Result", "Status"],
        [
            ["TC-AUT-01", "VLAN creation validation guards", "Reject reserved (1, 1002) & >4094", "ValueError raised deterministically", "Passed"],
            ["TC-AUT-02", "VLAN capability guard on PC workstation", "Reject VLAN operations on PC nodes", "ValueError raised for PC capability (legacy VPCS & IOS host guards)", "Passed"],
            ["TC-AUT-03", "VLAN REST API error handling", "Reject reserved/invalid VLAN IDs", "HTTP 400/422 returned", "Passed"],
            ["TC-AUT-04", "OSPF & DHCP endpoints", "Validate payloads & console state", "Returned expected 200 or 400 status", "Passed"],
            ["TC-AUT-05", "Advanced switchport & STP (mocked CLI)", "Validate trunk, port-sec, LACP, STP", "Endpoints validated (200/400)", "Passed"],
        ],
        [0.9, 1.95, 1.45, 1.55, 0.7],
        caption="Table(18) Network Automation & Provisioning Endpoint Test Cases",
    )
    add_table_data(
        doc,
        ["Test ID", "Test Description", "Expected Behavior", "Observed Result", "Status"],
        [
            ["TC-ADV-01", "Scheduler init & task updates", "9 tasks registered; config/trigger OK", "All 9 tasks & REST API verified", "Passed"],
            ["TC-ADV-02", "SNMP BER primitives & trap decode", "Encode/decode ints, OIDs, linkDown", "BER & trap PDU decoded accurately", "Passed"],
            ["TC-ADV-03", "RCA evidence & impact isolation", "Detect cut-vertex & confidence", "Downstream symptoms grouped", "Passed"],
            ["TC-GNS-01", "test_gns3_live_connection", "Connect to GNS3 on port 3080", "Skipped (GNS3 offline in run)", "Skipped"],
            ["TC-GNS-02", "test_gns3_live_project_discovery", "Retrieve GNS3 projects list", "Skipped (GNS3 offline in run)", "Skipped"],
            ["TC-GNS-03", "test_gns3_live_node_and_link_discovery", "Fetch active nodes & links", "Skipped (GNS3 offline in run)", "Skipped"],
        ],
        [0.9, 1.95, 1.45, 1.55, 0.7],
        caption="Table(19) Advanced Protocol, RCA Engine & Live GNS3 Integration Test Cases",
    )
    add_callout(
        doc,
        "Transparency Note on Skipped GNS3 Tests",
        "During the baseline automated test run (59.20 seconds), the GNS3 daemon on port 3080 was inactive, so Pytest skipped the 3 live GNS3 integration tests "
        "(test_gns3_live_connection, test_gns3_live_project_discovery, test_gns3_live_node_and_link_discovery). All 66 runnable automated tests passed with 0 failures; "
        "no automated pass is claimed for the skipped GNS3 cases.",
    )

    add_h2("6.3 Users Testing")
    add_p(
        "Users and manual emulation acceptance testing verified interactive GNS3 synchronization, Cisco C3725 Telnet console execution, "
        "and SPA rendering on the 7-node lab, while keeping unexecuted hardware/scale paths explicitly marked with [VERIFY] in Table(20)."
    )
    add_table_data(
        doc,
        ["Verification Item", "Mode", "Observed Evidence / Required Verification Scope"],
        [
            ["GNS3 v3 Sync & 7-Node Topology", "Manual Emulation", "Verified REST v3 connectivity (GNS3 v3.1.0a6) and sync of R1, SW1, SW2, PC1–PC4."],
            ["Cisco C3725 Telnet Console CLI", "Manual Emulation", "Verified direct TCP/Telnet execution of show version and show ip interface brief on SW1/R1."],
            ["SSH Execution via Netmiko", "[VERIFY]", "Verify Netmiko cisco_ios and linux SSH execution against physical or SSH-enabled devices."],
            ["Live SNMPv2c Agent Polling", "[VERIFY]", "Verify live SNMPv2c GET polling between host OS and Cisco IOS SNMP agents over bridged interfaces."],
            ["Multi-User Load Under Scale", "[VERIFY]", "Benchmark scheduler latency and SQLite WAL lock behavior on 25–50 node topologies."],
        ],
        [1.85, 1.15, 3.55],
        caption="Table(20) Manual Live-Emulation Verification & Open [VERIFY] Checklist",
    )

    add_h2("6.4 Testing Summary")
    add_p(
        "Across all verification stages, NetFault NOC achieved 66/66 passes (0 failures) on every runnable automated unit, security, parser, RCA, "
        "and provisioning API test, with 3 live-GNS3 tests skipped cleanly when the GNS3 server was offline. Manual live-emulation checks confirmed "
        "GNS3 REST v3 synchronization and Cisco C3725 Telnet CLI operation, while live Netmiko SSH appliances, bridged SNMPv2c polling, and larger "
        "multi-user scale benchmarks remain clearly documented as pre-production [VERIFY] gates."
    )

    doc.add_page_break()

    # CHAPTER SEVEN
    add_h1("Chapter Seven | Conclusion & Future-work")
    add_h2("7.1 Overview")
    add_p(
        "This final chapter synthesizes the engineering outcomes of the NetFault NOC graduation project, traces implemented deliverables back to "
        "the six SMART objectives, summarizes key contributions and current operational constraints, and defines a roadmap for future extensions."
    )

    add_h2("7.2 Conclusion")
    add_p(
        "NetFault NOC demonstrates an integrated network fault detection and management system uniting GNS3 topology discovery, a 9-task telemetry "
        "scheduler, graph-based RCA correlation, priority-locked CLI control, SHA-256 drift auditing, approval-gated recovery, and guided Cisco IOS "
        "configuration studios inside a self-contained FastAPI and SQLite architecture."
    )
    add_table_data(
        doc,
        ["Objective", "Implemented Deliverable", "Verification Evidence"],
        [
            ["Objective 1: Discovery", "gns3_client.py, gns3_sync.py, network_discovery.py (REST v3/v2 + CDP).", "CDP parser tests passed; GNS3 REST sync verified manually in live lab."],
            ["Objective 2: Telemetry", "monitoring.py, monitoring_scheduler.py, snmp_engine.py, syslog_receiver.py.", "ICMP, CPU/RAM, interface, SNMP BER, and Syslog parser tests passed."],
            ["Objective 3: RCA Engine", "rca_engine.py and impact_analysis.py (BFS isolation + evidence).", "RCA multi-source evidence and impact analysis tests passed."],
            ["Objective 4: Concurrency", "cli_manager.py (RLock + interactive priority) and recovery_manager.py whitelist.", "Command safety tests passed; interactive priority verified on live console."],
            ["Objective 5: Studios", "VLAN, STP, OSPF, DHCP REST APIs & SPA forms; config_drift.py.", "Validation guards, drift diffing, and provisioning API tests passed."],
            ["Objective 6: Testing", "3 Pytest test modules covering unit, security, parsing, and API contracts.", "Baseline run: 69 total tests — 66 passed, 3 skipped (live GNS3), 0 failed."],
        ],
        [1.45, 2.65, 2.45],
        caption="Table(21) SMART Objectives Traceability Matrix & Verification Evidence",
    )

    add_h3("Key Technical Contributions & Current Limitations")
    add_bullet("Unified NOC & Automation Architecture: ", "Combines live monitoring, topological RCA, drift auditing, and guided configuration studios inside a self-contained Python/SQLite stack.")
    add_bullet("Priority-Aware Console Synchronization: ", "Pairs per-device RLock mutexes with interactive user priority so background polling yields to operator terminals on shared GNS3 consoles.")
    add_bullet("Multi-Source Evidence RCA: ", "Correlates BFS topological isolation with real Syslog, SNMP, and interface state evidence.")
    add_bullet("Approval-Gated Remediation: ", "Enforces strict whitelist validation and post-recovery checks before closing incidents.")
    add_p(
        "Single-process FastAPI and SQLite WAL architecture targets small-to-medium topologies; GNS3 emulated C3725 serial consoles have low throughput "
        "requiring filtered background queries; studios target Cisco IOS and IPv4; multi-user RBAC and TLS termination are deferred to future work."
    )
    add_callout(
        doc,
        "Final Conclusion",
        "NetFault NOC delivers a practical, empirically tested Network Operations Center tailored for GNS3 and Cisco IOS environments, providing a solid "
        "foundation for academic instruction, graduation defense evaluation, and open-source extension.",
        border_color="10B981",
        fill_color="ECFDF5",
    )

    add_h2("7.3 Future-work")
    add_bullet("Distributed Worker Scaling: ", "Offload periodic ICMP and SNMP polling to distributed Celery/Redis workers backed by PostgreSQL.")
    add_bullet("Model-Driven Telemetry & Security: ", "Add SNMPv3 USM encryption, NETCONF/RESTCONF with YANG models, and multi-vendor Netmiko/NAPALM abstractions.")
    add_bullet("Enterprise Access Control: ", "Introduce OAuth2/OIDC authentication, Role-Based Access Control (RBAC), and TLS reverse-proxy packaging.")
    add_bullet("Predictive Analytics: ", "Apply time-series anomaly detection on historical CPU, memory, and interface error rates to flag hardware degradation early.")

    doc.add_page_break()

    # REFERENCES LIST
    add_h1("References List")
    refs = [
        "[1] J. Postel, 'Internet Control Message Protocol,' RFC 792, IETF Standards Track, Sept. 1981.",
        "[2] J. Case, M. Fedor, M. Schoffstall, and J. Davin, 'A Simple Network Management Protocol (SNMP),' RFC 1157, May 1990.",
        "[3] K. McCloghrie and M. Rose, 'Management Information Base for Network Management of TCP/IP-based Internets: MIB-II,' RFC 1213, Mar. 1991.",
        "[4] IEEE Standards Association, 'IEEE Standard for Local and Metropolitan Area Networks—Bridges and Bridged Networks,' IEEE Std 802.1Q-2018, July 2018.",
        "[5] IEEE Standards Association, 'IEEE Standard for Local and Metropolitan Area Networks: Media Access Control (MAC) Bridges,' IEEE Std 802.1D-2004, June 2004.",
        "[6] J. Moy, 'OSPF Version 2,' RFC 2328, IETF Standards Track, Apr. 1998.",
        "[7] R. Droms, 'Dynamic Host Configuration Protocol,' RFC 2131, IETF Standards Track, Mar. 1997.",
        "[8] C. Lonvick, 'The BSD Syslog Protocol,' RFC 3164, IETF Informational, Aug. 2001.",
        "[9] S. Ramirez, 'FastAPI: Modern, High-Performance Web Framework for Python,' 2023. Available: https://fastapi.tiangolo.com/",
        "[10] GNS3 Technologies Inc., 'GNS3 Documentation & Controller REST API Reference,' 2024. Available: https://docs.gns3.com/",
        "[11] K. Byers, 'Netmiko: Multi-Vendor Library to Simplify Paramiko SSH Connections to Network Devices,' 2024. Available: https://github.com/ktbyers/netmiko",
        "[12] R. Presuhn et al., 'Version 2 of the Protocol Operations for the Simple Network Management Protocol (SNMP),' RFC 3416, Dec. 2002.",
        "[13] Nagios Enterprises, 'Nagios Core Documentation: Determining Status and Reachability of Network Hosts,' 2023.",
        "[14] Zabbix LLC, 'Zabbix Documentation: Network Monitoring & Trigger Dependencies,' 2024.",
        "[15] LibreNMS Project, 'LibreNMS Auto-Discovery & SNMP Monitoring Architecture,' 2024.",
        "[16] NetBox Labs & Red Hat Ansible, 'Network Source of Truth and Automated CLI Provisioning Patterns,' 2024.",
    ]
    for r_txt in refs:
        add_p(r_txt, space_after=4, size=10.0)

    props = doc.core_properties
    props.title = "NetFault NOC — Network Fault Detection and Management System"
    props.subject = "Graduation Project Documentation — Thebes Academy (2026/2027)"
    props.author = "NetFault NOC Graduation Project Team"

    doc.save(str(DOCX_PATH))
    size_mb = os.path.getsize(DOCX_PATH) / (1024 * 1024)
    print(f"SUCCESS: Generated editable DOCX at '{DOCX_PATH}' ({size_mb:.2f} MB)")


if __name__ == "__main__":
    build_docx()
