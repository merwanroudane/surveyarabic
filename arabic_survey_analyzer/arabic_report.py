# -*- coding: utf-8 -*-
"""
Arabic academic Word report (.docx) with true right-to-left layout.

python-docx has no public RTL API, so the ``<w:bidi/>`` paragraph property
and ``<w:bidiVisual/>`` table property are injected at the OOXML level.
"""

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

_NAVY = RGBColor(0x1F, 0x38, 0x64)
_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
_FONT = "Traditional Arabic"
_FONT_TABLE = "Arial"


# ----------------------------------------------------------- RTL plumbing --
def _set_rtl_paragraph(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    if pPr.find(qn("w:bidi")) is None:
        pPr.append(OxmlElement("w:bidi"))


def _set_rtl_run(run, font=_FONT, size=None, bold=None):
    rPr = run._r.get_or_add_rPr()
    rtl = OxmlElement("w:rtl")
    rPr.append(rtl)
    fonts = rPr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rPr.append(fonts)
    fonts.set(qn("w:cs"), font)
    fonts.set(qn("w:ascii"), font)
    fonts.set(qn("w:hAnsi"), font)
    if size is not None:
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), str(int(size * 2)))
        rPr.append(szCs)
    if bold:
        bCs = OxmlElement("w:bCs")
        rPr.append(bCs)


def _set_rtl_table(table):
    tblPr = table._tbl.tblPr
    if tblPr.find(qn("w:bidiVisual")) is None:
        tblPr.append(OxmlElement("w:bidiVisual"))


def _shade_cell(cell, hex_color):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shd)


# ------------------------------------------------------------- primitives --
def add_paragraph_ar(doc, text, size=13, bold=False, align="justify",
                     color=None, font=_FONT):
    p = doc.add_paragraph()
    _set_rtl_paragraph(p)
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}.get(align, WD_ALIGN_PARAGRAPH.JUSTIFY)
    run = p.add_run(str(text))
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font
    if color is not None:
        run.font.color.rgb = color
    _set_rtl_run(run, font=font, size=size, bold=bold)
    return p


def add_heading_ar(doc, text, level=1):
    sizes = {0: 24, 1: 17, 2: 14.5, 3: 13}
    p = add_paragraph_ar(doc, text, size=sizes.get(level, 13), bold=True,
                         align="center" if level == 0 else "right", color=_NAVY)
    p.space_after = Pt(6)
    return p


def add_table_ar(doc, df, font_size=9.5, max_rows=60):
    """Render a DataFrame as a styled RTL Word table."""
    if df is None or df.empty:
        return None
    show = df.head(max_rows)
    table = doc.add_table(rows=1, cols=len(show.columns))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_rtl_table(table)

    for j, col in enumerate(show.columns):
        cell = table.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        _set_rtl_paragraph(p)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(col))
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.color.rgb = _WHITE
        run.font.name = _FONT_TABLE
        _set_rtl_run(run, font=_FONT_TABLE, size=font_size, bold=True)
        _shade_cell(cell, "1F3864")

    for _, row in show.iterrows():
        cells = table.add_row().cells
        for j, value in enumerate(row):
            text = "" if pd.isna(value) else (f"{value:.3f}".rstrip("0").rstrip(".")
                                              if isinstance(value, float) else str(value))
            cell = cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            _set_rtl_paragraph(p)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(text)
            run.font.size = Pt(font_size)
            run.font.name = _FONT_TABLE
            _set_rtl_run(run, font=_FONT_TABLE, size=font_size)
    if len(df) > max_rows:
        add_paragraph_ar(doc, f"(عرضت أول {max_rows} صفاً من أصل {len(df)})",
                         size=9, align="center")
    return table


def add_image(doc, path, width_cm=15.5):
    if path:
        doc.add_picture(path, width=Cm(width_cm))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


# ------------------------------------------------------------ full report --
def build_report(results, path, title="تقرير تحليل الاستبيان",
                 researcher="", charts=None):
    """Assemble the full Arabic academic report.

    ``results``: the SurveyAnalyzer results dict (tables + paragraphs).
    ``charts``:  ``{section_key: [png paths]}`` images to embed.
    """
    charts = charts or {}
    doc = Document()

    # base style for any default text
    style = doc.styles["Normal"]
    style.font.name = _FONT
    style.font.size = Pt(13)
    style.element.rPr.rFonts.set(qn("w:cs"), _FONT)

    # ---- title page
    for _ in range(5):
        doc.add_paragraph()
    add_heading_ar(doc, title, level=0)
    add_paragraph_ar(doc, "تقرير آلي مُولد بواسطة مكتبة ArabicSurveyAnalyzer",
                     size=13, align="center")
    if researcher:
        add_paragraph_ar(doc, f"إعداد: {researcher}", size=14, bold=True, align="center")
    add_paragraph_ar(doc, "التاريخ: " + pd.Timestamp.today().strftime("%Y-%m-%d"),
                     size=12, align="center")
    doc.add_page_break()

    sections = [
        ("intro", "أولاً: مقدمة", None),
        ("sample", "ثانياً: وصف العينة", "demographics"),
        ("quality", "ثالثاً: جودة البيانات", None),
        ("descriptive", "رابعاً: التحليل الوصفي للفقرات", "items"),
        ("dimensions", "خامساً: تحليل المحاور", "dimensions"),
        ("reliability", "سادساً: الثبات", "reliability"),
        ("validity", "سابعاً: الصدق", "validity"),
        ("inferential", "ثامناً: الاختبارات الاستدلالية", "groups"),
        ("correlation", "تاسعاً: الارتباط بين المحاور", "correlation"),
        ("text", "عاشراً: تحليل الإجابات المفتوحة", "text"),
        ("summary", "حادي عشر: ملخص النتائج والتوصيات", None),
    ]

    for key, heading, chart_key in sections:
        block = results.get(key)
        if not block:
            continue
        add_heading_ar(doc, heading, level=1)
        for element in block:
            kind, payload = element
            if kind == "p":
                add_paragraph_ar(doc, payload)
            elif kind == "h":
                add_heading_ar(doc, payload, level=2)
            elif kind == "t":
                add_table_ar(doc, payload)
                doc.add_paragraph()
        for img in charts.get(chart_key, []):
            add_image(doc, img)
        doc.add_paragraph()

    doc.save(path)
    return path
