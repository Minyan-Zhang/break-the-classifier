from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
ASSETS = REPORT / "assets"
EVAL = ROOT / "evaluation" / "technical-benchmark"
OUTPUT = REPORT / "MSc_project_SUBMISSION_DRAFT.docx"
TOC_MAP_PATH = REPORT / "toc-pages.json"

NAVY = "173F5F"
TEAL = "147D74"
INK = "20262B"
MUTED = "66727D"
LIGHT = "EEF2F4"
LINE = "C9D1D6"
ORANGE = "B24C16"
RED = "A83232"
YELLOW = "FFF2CC"
PAGE_WIDTH_DXA = 11906  # A4
MARGIN_DXA = 1417      # 2.5 cm
CONTENT_DXA = PAGE_WIDTH_DXA - 2 * MARGIN_DXA


def rgb(hex_value: str) -> RGBColor:
    return RGBColor.from_string(hex_value)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=110, bottom=80, end=110) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths_dxa: list[int], indent=110) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths_dxa)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(indent))
    tbl_ind.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        grid_col = OxmlElement("w:gridCol")
        grid_col.set(qn("w:w"), str(width))
        grid.append(grid_col)

    for row in table.rows:
        for index, cell in enumerate(row.cells):
            width = widths_dxa[min(index, len(widths_dxa) - 1)]
            cell.width = Inches(width / 1440)
            tc_w = cell._tc.get_or_add_tcPr().find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                cell._tc.get_or_add_tcPr().append(tc_w)
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_run_font(run, name="Calibri", size=None, bold=None, italic=None, color=INK) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = rgb(color)


def shade_run(run, fill=YELLOW) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    run._element.get_or_add_rPr().append(shd)


def add_page_field(paragraph) -> None:
    paragraph.add_run("Page ")
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])


def add_heading_numbering(doc: Document) -> int:
    numbering = doc.part.numbering_part.element
    abstract_ids = [int(node.get(qn("w:abstractNumId"))) for node in numbering.findall(qn("w:abstractNum"))]
    num_ids = [int(node.get(qn("w:numId"))) for node in numbering.findall(qn("w:num"))]
    abstract_id = max(abstract_ids, default=0) + 1
    num_id = max(num_ids, default=0) + 1

    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    multi = OxmlElement("w:multiLevelType")
    multi.set(qn("w:val"), "multilevel")
    abstract.append(multi)
    for level, text in enumerate(("%1", "%1.%2", "%1.%2.%3")):
        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), str(level))
        start = OxmlElement("w:start"); start.set(qn("w:val"), "1"); lvl.append(start)
        fmt = OxmlElement("w:numFmt"); fmt.set(qn("w:val"), "decimal"); lvl.append(fmt)
        lvl_text = OxmlElement("w:lvlText"); lvl_text.set(qn("w:val"), text); lvl.append(lvl_text)
        suff = OxmlElement("w:suff"); suff.set(qn("w:val"), "space"); lvl.append(suff)
        p_style = OxmlElement("w:pStyle"); p_style.set(qn("w:val"), f"Heading{level + 1}"); lvl.append(p_style)
        abstract.append(lvl)
    numbering.append(abstract)
    num = OxmlElement("w:num"); num.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId"); abstract_ref.set(qn("w:val"), str(abstract_id)); num.append(abstract_ref)
    numbering.append(num)
    return num_id


def apply_heading_number(paragraph, num_id: int, level: int) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    num_pr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl"); ilvl.set(qn("w:val"), str(level)); num_pr.append(ilvl)
    num = OxmlElement("w:numId"); num.set(qn("w:val"), str(num_id)); num_pr.append(num)
    p_pr.insert(0, num_pr)


def add_bookmark(paragraph, name: str, bookmark_id: int) -> None:
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    paragraph._p.insert(0, start)
    paragraph._p.append(end)


def configure_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"; normal.font.size = Pt(10.5); normal.font.color.rgb = rgb(INK)
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.18

    for style_name, size, color, before, after in (
        ("Heading 1", 16, NAVY, 16, 8), ("Heading 2", 13, NAVY, 12, 5), ("Heading 3", 11.5, TEAL, 8, 4)
    ):
        style = styles[style_name]
        style.font.name = "Calibri"; style.font.size = Pt(size); style.font.bold = True; style.font.color.rgb = rgb(color)
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri"); style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.paragraph_format.space_before = Pt(before); style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    styles["Heading 1"].paragraph_format.page_break_before = True

    caption = styles["Caption"]
    caption.font.name = "Calibri"; caption.font.size = Pt(9); caption.font.italic = True; caption.font.color.rgb = rgb(MUTED)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(3); caption.paragraph_format.space_after = Pt(8)
    caption.paragraph_format.keep_with_next = False

    if "Table Text" not in styles:
        table_style = styles.add_style("Table Text", WD_STYLE_TYPE.PARAGRAPH)
    else:
        table_style = styles["Table Text"]
    table_style.font.name = "Calibri"; table_style.font.size = Pt(8.5); table_style.font.color.rgb = rgb(INK)
    table_style.paragraph_format.space_after = Pt(0); table_style.paragraph_format.line_spacing = 1.05

    if "Source Note" not in styles:
        source = styles.add_style("Source Note", WD_STYLE_TYPE.PARAGRAPH)
    else:
        source = styles["Source Note"]
    source.font.name = "Calibri"; source.font.size = Pt(8.5); source.font.italic = True; source.font.color.rgb = rgb(MUTED)
    source.paragraph_format.space_before = Pt(4); source.paragraph_format.space_after = Pt(4)

    for style_name in ("List Bullet", "List Number"):
        style = styles[style_name]
        style.font.name = "Calibri"; style.font.size = Pt(10.5)
        style.paragraph_format.left_indent = Inches(0.38)
        style.paragraph_format.first_line_indent = Inches(-0.19)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.15


def configure_sections(doc: Document) -> None:
    for section in doc.sections:
        section.page_width = Cm(21.0); section.page_height = Cm(29.7)
        section.top_margin = Cm(2.35); section.bottom_margin = Cm(2.25)
        section.left_margin = Cm(2.5); section.right_margin = Cm(2.5)
        section.header_distance = Cm(1.1); section.footer_distance = Cm(1.1)
        section.different_first_page_header_footer = True

        header = section.header
        p = header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run("BREAK THE CLASSIFIER  |  COMPSCI5086P MSc Project")
        set_run_font(run, size=8.5, bold=True, color=MUTED)
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(0)
        add_page_field(p)
        for run in p.runs:
            set_run_font(run, size=8.5, color=MUTED)


def make_diagrams() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    expected = [ASSETS / "iterative-process.png", ASSETS / "system-architecture.png", ASSETS / "low-fidelity-wireframe.png"]
    if all(path.exists() for path in expected):
        return
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, Rectangle

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})

    fig, axis = plt.subplots(figsize=(8.6, 3.0)); axis.set_xlim(0, 10); axis.set_ylim(0, 3); axis.axis("off")
    labels = [("1", "Scope and\nrequirements", "#1769aa"), ("2", "Prototype and\nimplementation", "#147d74"), ("3", "Technical and\nworkflow evaluation", "#b24c16"), ("4", "Revision and\ntraceability", "#7a5195")]
    positions = [(1.5, 1.5), (4.0, 1.5), (6.5, 1.5), (9.0, 1.5)]
    for (number, label, colour), (x, y) in zip(labels, positions):
        axis.add_patch(Rectangle((x - .85, y - .58), 1.7, 1.16, facecolor="white", edgecolor=colour, linewidth=2))
        axis.text(x, y + .18, number, ha="center", va="center", fontsize=13, weight="bold", color=colour)
        axis.text(x, y - .18, label, ha="center", va="center", fontsize=9)
    for index in range(3):
        axis.add_patch(FancyArrowPatch((positions[index][0] + .9, 1.5), (positions[index + 1][0] - .9, 1.5), arrowstyle="-|>", mutation_scale=13, color="#65737e"))
    axis.add_patch(FancyArrowPatch((9.0, .82), (1.5, .82), connectionstyle="arc3,rad=.18", arrowstyle="-|>", mutation_scale=13, color="#65737e"))
    fig.tight_layout(); fig.savefig(ASSETS / "iterative-process.png", dpi=220, transparent=False); plt.close(fig)

    fig, axis = plt.subplots(figsize=(8.6, 4.2)); axis.set_xlim(0, 10); axis.set_ylim(0, 6); axis.axis("off")
    layers = [
        (4.95, 5.2, 8.5, .75, "Browser interface", "HTML / CSS / JavaScript", "#e7f0f8", "#1769aa"),
        (4.95, 4.05, 8.5, .75, "Application API", "FastAPI validation and session endpoints", "#e5f3f0", "#147d74"),
        (2.65, 2.7, 4.0, .9, "Inference and explanation", "MobileNetV3-Small + Grad-CAM", "#f8ebdf", "#b24c16"),
        (7.25, 2.7, 4.0, .9, "Transformation core", "Six deterministic visible transforms", "#f1eaf5", "#7a5195"),
        (2.65, 1.25, 4.0, .9, "Local evidence store", "SQLite + filtered CSV export", "#edf0f2", "#66727d"),
        (7.25, 1.25, 4.0, .9, "Technical benchmark", "240 trials + JSON / CSV / PNG", "#f7f1df", "#8b6d1f"),
    ]
    for x, y, w, h, title, subtitle, fill, edge in layers:
        axis.add_patch(Rectangle((x - w/2, y - h/2), w, h, facecolor=fill, edgecolor=edge, linewidth=1.5))
        axis.text(x, y + .12, title, ha="center", va="center", weight="bold", color=edge)
        axis.text(x, y - .17, subtitle, ha="center", va="center", fontsize=8.5, color="#38434b")
    for start, end in [((4.95,4.8),(4.95,4.45)),((4.95,3.67),(2.65,3.2)),((4.95,3.67),(7.25,3.2)),((2.65,2.22),(2.65,1.74)),((7.25,2.22),(7.25,1.74))]:
        axis.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, color="#65737e"))
    fig.tight_layout(); fig.savefig(ASSETS / "system-architecture.png", dpi=220); plt.close(fig)

    fig, axis = plt.subplots(figsize=(8.6, 3.6)); axis.set_xlim(0, 10); axis.set_ylim(0, 5.2); axis.axis("off")
    axis.text(.5, 4.72, "BREAK THE CLASSIFIER", weight="bold", fontsize=12, color="#555")
    axis.add_patch(Rectangle((.5, 1.0), 5.8, 3.35, facecolor="#f7f7f7", edgecolor="#777", linewidth=1.4))
    axis.add_patch(Rectangle((.8, 1.55), 2.35, 2.25, facecolor="#dedede", edgecolor="#999"))
    axis.text(1.98, 2.67, "IMAGE +\nMOVABLE PATCH", ha="center", va="center", color="#555")
    axis.add_patch(Rectangle((3.45, 3.15), 2.5, .65, facecolor="white", edgecolor="#999")); axis.text(4.7,3.48,"ATTACK CONTROLS",ha="center",va="center",fontsize=8)
    axis.add_patch(Rectangle((3.45, 2.2), 2.5, .65, facecolor="white", edgecolor="#999")); axis.text(4.7,2.52,"RUN ATTACK",ha="center",va="center",fontsize=8)
    axis.add_patch(Rectangle((3.45, 1.25), 2.5, .65, facecolor="white", edgecolor="#999")); axis.text(4.7,1.57,"REFLECTION",ha="center",va="center",fontsize=8)
    axis.add_patch(Rectangle((6.75, 1.0), 2.75, 3.35, facecolor="#f7f7f7", edgecolor="#777", linewidth=1.4))
    axis.text(8.12,3.93,"RESULT",ha="center",va="center",weight="bold",fontsize=9)
    for y, label in [(3.35,"Top-1 and confidence"),(2.72,"Baseline confidence drop"),(2.09,"Prediction changed?"),(1.46,"Session history")]:
        axis.add_patch(Rectangle((7.05,y-.22),2.15,.44,facecolor="white",edgecolor="#aaa")); axis.text(8.12,y,label,ha="center",va="center",fontsize=7.5)
    fig.tight_layout(); fig.savefig(ASSETS / "low-fidelity-wireframe.png", dpi=220); plt.close(fig)


class ThesisBuilder:
    def __init__(self, toc_pages: dict[str, int] | None = None):
        self.doc = Document()
        configure_styles(self.doc)
        configure_sections(self.doc)
        self.heading_num_id = add_heading_numbering(self.doc)
        self.toc_pages = toc_pages or {}
        self.toc_entries: list[dict] = []
        self.chapter = 0
        self.sections = [0, 0]
        self.bookmark_id = 1
        self.figure_no = 0
        self.table_no = 0

    def add_para(self, text: str, bold_lead: str | None = None, style=None, align=None):
        p = self.doc.add_paragraph(style=style)
        if align is not None:
            p.alignment = align
        if bold_lead and text.startswith(bold_lead):
            r = p.add_run(bold_lead); r.bold = True
            p.add_run(text[len(bold_lead):])
        else:
            p.add_run(text)
        return p

    def add_bullets(self, items: list[str], numbered=False):
        for item in items:
            self.add_para(item, style="List Number" if numbered else "List Bullet")

    def add_chapter(self, title: str):
        self.chapter += 1; self.sections = [0, 0]
        p = self.doc.add_paragraph(title, style="Heading 1")
        apply_heading_number(p, self.heading_num_id, 0)
        key = f"h-{self.chapter}"
        add_bookmark(p, key, self.bookmark_id); self.bookmark_id += 1
        self.toc_entries.append({"key": key, "level": 1, "label": f"{self.chapter}  {title}"})
        return p

    def add_section(self, title: str, level=2):
        if level == 2:
            self.sections[0] += 1; self.sections[1] = 0
            number = f"{self.chapter}.{self.sections[0]}"
        else:
            self.sections[1] += 1
            number = f"{self.chapter}.{self.sections[0]}.{self.sections[1]}"
        p = self.doc.add_paragraph(title, style=f"Heading {level}")
        apply_heading_number(p, self.heading_num_id, level - 1)
        key = f"h-{number.replace('.', '-')}"
        add_bookmark(p, key, self.bookmark_id); self.bookmark_id += 1
        self.toc_entries.append({"key": key, "level": level, "label": f"{number}  {title}"})
        return p

    def add_unnumbered_heading(self, title: str, toc=True):
        p = self.doc.add_paragraph(title, style="Heading 1")
        key = "front-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        add_bookmark(p, key, self.bookmark_id); self.bookmark_id += 1
        if toc:
            self.toc_entries.append({"key": key, "level": 1, "label": title})
        return p

    def add_table(self, headers: list[str], rows: list[list[str]], widths: list[int], caption: str, source: str | None = None):
        self.table_no += 1
        p = self.doc.add_paragraph(f"Table {self.table_no}. {caption}", style="Caption")
        p.paragraph_format.keep_with_next = True
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        set_table_geometry(table, widths)
        for index, header in enumerate(headers):
            cell = table.rows[0].cells[index]
            cell.text = ""
            p = cell.paragraphs[0]; p.style = "Table Text"; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(header); run.bold = True; run.font.color.rgb = rgb("FFFFFF")
            set_cell_shading(cell, NAVY)
        tr_pr = table.rows[0]._tr.get_or_add_trPr(); repeat = OxmlElement("w:tblHeader"); repeat.set(qn("w:val"), "true"); tr_pr.append(repeat)
        for row_index, values in enumerate(rows):
            cells = table.add_row().cells
            for index, value in enumerate(values):
                cells[index].text = ""
                p = cells[index].paragraphs[0]; p.style = "Table Text"
                p.add_run(str(value))
                if row_index % 2 == 1:
                    set_cell_shading(cells[index], "F5F7F8")
        set_table_geometry(table, widths)
        if source:
            self.add_para(source, style="Source Note")
        return table

    def add_figure(self, path: Path, caption: str, width_inches=6.15, alt_text=None):
        self.figure_no += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        run = p.add_run()
        inline = run.add_picture(str(path), width=Inches(width_inches))
        doc_pr = inline._inline.docPr
        doc_pr.set("descr", alt_text or caption)
        self.doc.add_paragraph(f"Figure {self.figure_no}. {caption}", style="Caption")

    def add_callout(self, label: str, text: str, colour=TEAL):
        table = self.doc.add_table(rows=1, cols=1)
        set_table_geometry(table, [CONTENT_DXA], indent=110)
        cell = table.cell(0, 0); set_cell_shading(cell, "EDF5F3")
        p = cell.paragraphs[0]; p.style = "Normal"; p.paragraph_format.space_after = Pt(0)
        r = p.add_run(f"{label}: "); r.bold = True; r.font.color.rgb = rgb(colour)
        p.add_run(text)

    def title_page(self):
        for _ in range(4):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("MSc PROJECT DISSERTATION"); set_run_font(r, size=10, bold=True, color=TEAL)
        p.paragraph_format.space_after = Pt(18)
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("Break the Classifier"); set_run_font(r, size=28, bold=True, color=NAVY)
        p.paragraph_format.space_after = Pt(7)
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("An Interactive Educational System for Exploring the Robustness and Failure Modes of Image Classifiers")
        set_run_font(r, size=14, color=MUTED); p.paragraph_format.space_after = Pt(28)
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("SUBMISSION DRAFT - STUDENT DETAILS AND DECLARATIONS REQUIRE CONFIRMATION")
        set_run_font(r, size=9, bold=True, color=RED); shade_run(r)
        p.paragraph_format.space_after = Pt(42)
        for label, value in (("Student", "[STUDENT NAME]"), ("Student number", "[STUDENT NUMBER]"), ("Supervisor", "[SUPERVISOR NAME]"), ("Course", "COMPSCI5086P MSc Project for Computing Science+")):
            p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(f"{label}: "); set_run_font(r, size=11, bold=True, color=INK)
            r = p.add_run(value); set_run_font(r, size=11, color=INK)
            if value.startswith("["):
                shade_run(r)
            p.paragraph_format.space_after = Pt(4)
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(24)
        r = p.add_run("School of Computing Science | University of Glasgow | September 2026")
        set_run_font(r, size=10, color=MUTED)
        self.doc.add_page_break()

    def declarations(self):
        self.add_unnumbered_heading("Contribution and Originality Declaration")
        self.add_callout("Student confirmation required", "Replace the highlighted identity fields, compare this wording with the official School form, and sign the separate originality form before submission.", RED)
        self.add_para("I declare that this dissertation and the associated software artefact are my own work except where sources and assistance are explicitly acknowledged. The project uses open-source frameworks, pretrained model weights, public demonstration images and generative-AI assistance as described in the references, third-party notice and AI-use declaration. I have not presented synthetic or self-test records as human-participant evidence.")
        p = self.add_para("Name: [STUDENT NAME]    Student number: [STUDENT NUMBER]    Date: [DATE]")
        for run in p.runs:
            shade_run(run)

        self.add_unnumbered_heading("Generative AI Use Declaration")
        self.add_para("OpenAI Codex was used as an interactive development and writing assistant during this project. Uses included requirements synthesis, code drafting and revision, test generation, debugging support, literature-search assistance, figure and document generation, and language editing. The generated software, numerical outputs and dissertation draft were checked through executable tests, fixed benchmark scripts, browser inspection and document rendering. The student remains responsible for understanding the work, checking every claim and citation, adapting the declaration to the University's exact required wording, and ensuring that the submitted version truthfully reflects permitted use.")
        self.add_para("No generated synthetic persona or simulated interaction is reported as a real participant. No ethics approval, participant consent, signature, personal identity or supervisor endorsement is asserted by the generated material.")

    def abstract(self):
        self.add_unnumbered_heading("Abstract")
        self.add_para("Image classifiers can change their predictions when an input is visibly altered, yet learners often encounter robustness through equations or isolated adversarial examples rather than through inspectable model behaviour. This project presents Break the Classifier, an offline-first educational laboratory that lets students compare an unmodified image with six human-interpretable transformations: occlusion, Gaussian blur, rotation, brightness reduction, contrast reduction and Gaussian noise. The implemented system uses a pinned ImageNet-pretrained MobileNetV3-Small model, displays Top-3 outputs and baseline-class confidence change, offers paired Grad-CAM visualisations, and records anonymous local sessions in SQLite. A participant-study mode is disabled by default until the School's ethics procedure has been satisfied.")
        self.add_para("The evaluation deliberately separates technical evidence from unapproved human-subject claims. A deterministic benchmark applied six transformations at five severity levels to eight fixed demonstration images, producing 240 model trials. Gaussian blur caused the highest overall Top-1 prediction flip rate (60.0%) and the largest mean baseline-class confidence decrease (26.93 percentage points); brightness caused the lowest flip rate (20.0%). At maximum severity, blur changed all eight baseline predictions. Effects were strongly image-dependent: one image changed in 25 of 30 trials while another changed in one. Severity trends were not uniformly monotonic, and five changed predictions retained at least 70% confidence. Eight automated tests, API workflow checks and responsive browser inspection verified the main functional and traceability requirements.")
        self.add_para("The results show that a small, reproducible interactive artefact can expose prediction instability, confidence behaviour and attribution limits without claiming ground-truth accuracy. They also demonstrate why educational interfaces must distinguish confidence, baseline stability and correctness. The benchmark is intentionally scoped to one model and a small heterogeneous image set; a preregistered, ethics-compliant participant study is proposed as future work to test learning and usability outcomes.")
        p = self.add_para("Keywords: image classification; robustness; common corruptions; occlusion; Grad-CAM; interactive learning; MobileNetV3; reproducibility")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def contents(self):
        self.add_unnumbered_heading("Contents", toc=False)
        if not self.toc_entries:
            self.add_para("The contents list is populated during the second build pass.")
            return
        for entry in self.toc_entries:
            p = self.doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.55 * (entry["level"] - 1))
            p.paragraph_format.space_after = Pt(2 if entry["level"] > 1 else 4)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(15.5))
            r = p.add_run(entry["label"])
            set_run_font(r, size=9.5 if entry["level"] == 1 else 9, bold=entry["level"] == 1, color=NAVY if entry["level"] == 1 else INK)
            p.add_run("\t")
            page = self.toc_pages.get(entry["key"], "??")
            r = p.add_run(str(page)); set_run_font(r, size=9, bold=entry["level"] == 1, color=MUTED)
        self.doc.add_page_break()

    def save(self):
        settings = self.doc.settings._element
        update_fields = OxmlElement("w:updateFields"); update_fields.set(qn("w:val"), "true"); settings.append(update_fields)
        props = self.doc.core_properties
        props.title = "Break the Classifier: MSc Project Dissertation"
        props.subject = "Interactive image-classifier robustness education"
        props.author = "Student - details to be completed"
        props.keywords = "robustness, image classification, Grad-CAM, MobileNetV3"
        self.doc.save(OUTPUT)


def build() -> None:
    make_diagrams()
    toc_pages = json.loads(TOC_MAP_PATH.read_text(encoding="utf-8")) if TOC_MAP_PATH.exists() else {}
    b = ThesisBuilder(toc_pages)
    b.title_page()
    b.declarations()
    b.abstract()

    # Build the chapter content into a temporary list of callables so the full
    # contents structure is known before the contents page is emitted.
    chapters = []

    def chapter_one():
        b.add_chapter("Introduction")
        b.add_section("Context and motivation")
        b.add_para("Image classification is one of the most recognisable applications of deep learning. A classifier accepts an image, produces scores for a fixed set of classes and usually presents the largest score as its decision. This compact interaction can make the system appear more certain and stable than it is. The user sees a label and a percentage, while the dependence of that output on texture, pose, lighting, background and local image regions remains hidden. The educational problem is therefore not only to explain how a classifier works, but to make its limitations inspectable without requiring a learner to construct an attack pipeline or interpret raw tensors.")
        b.add_para("Robustness research has shown that model output can be disrupted by deliberately optimised perturbations and by ordinary corruptions such as blur, noise, brightness changes and rotation. These are related but not identical situations. An adversarial example is selected against a model to produce a harmful output, whereas a common corruption can arise from acquisition or environment without optimisation. Both reveal a mismatch between a learner's expectation of semantic continuity and the model's response. An interactive artefact can make that mismatch visible: the person changes one understandable property, observes the original and modified images together, and inspects the resulting confidence trajectory.")
        b.add_para("The supervisor-provided project examples suggested a recurring design pattern: identify a model failure, translate it into a playable or exploratory mechanic, evaluate the prototype against explicit requirements, and iterate. Break the Classifier follows that pattern while tightening research integrity. Earlier versions centred on a movable occlusion patch. The final version broadens the mechanic to six transformations, pins all experimental components, separates self-tests from approved participants, and embeds a reproducible benchmark in the same application.")

        b.add_section("Problem statement")
        b.add_para("Students need a way to explore classifier instability that is concrete enough to manipulate, precise enough to measure and cautious enough not to confuse confidence with correctness. Existing notebooks and robustness benchmarks are powerful for researchers but do not naturally support repeated, visible, student-led comparison. Conversely, a purely gamified mock-up may be engaging but provides no trustworthy evidence if it is disconnected from a real model. The project problem is to combine real inference, understandable attacks, transparent measures, explanation and traceable evaluation in a small local system.")
        b.add_callout("Problem", "How can an interactive local application expose the prediction stability and confidence behaviour of a real image classifier under visible image transformations, while producing reproducible evidence and avoiding unsupported claims about correctness or learning effectiveness?")

        b.add_section("Aim and objectives")
        b.add_para("The aim is to design, implement and technically evaluate an educational system through which students can investigate robustness and failure modes of an image classifier. The objectives are:")
        b.add_bullets([
            "implement real, pinned inference for a resource-efficient pretrained classifier;",
            "support several transformations whose effects can be understood visually and controlled by severity;",
            "present original and transformed inputs, Top-3 output, baseline-class confidence and attribution evidence without equating confidence with correctness;",
            "record anonymous interactions and requirement-specific feedback in a traceable local store;",
            "create a deterministic benchmark and analyse transformation, severity and image effects;",
            "verify the artefact through automated, API and responsive-browser tests; and",
            "prepare an ethics-gated participant-study protocol without fabricating or retroactively treating development records as participant evidence."
        ])

        b.add_section("Research questions")
        b.add_table(["RQ", "Question", "Evidence"], [
            ["RQ1", "How do six human-interpretable image transformations and their severity affect prediction stability and baseline-class confidence for a fixed MobileNetV3-Small model on a fixed demonstration set?", "240-trial benchmark; severity curves"],
            ["RQ2", "Which transformations cause prediction flips or high-confidence changed predictions at the lowest severity, and how variable are effects between images?", "Per-transform summary; minimum severity; per-image counts"],
            ["RQ3", "Can a local interactive educational system expose these behaviours while satisfying functional, accessibility-support, logging and reproducibility requirements?", "Requirements traceability; unit/API/browser tests"],
        ], [740, 5630, 2704], "Research questions and evidence")
        b.add_para("A separate human-computer interaction question - whether use of the system improves students' conceptual understanding - is not claimed as answered. It requires the School's participant procedure and authentic data. The system and questionnaire are prepared for that later study, but this dissertation's conclusions rest on technical evidence.")

        b.add_section("Contributions")
        b.add_bullets([
            "A working offline-first web laboratory connecting a responsive interface to real MobileNetV3-Small inference.",
            "A unified transformation model covering occlusion, blur, rotation, brightness, contrast and deterministic Gaussian noise.",
            "A result design that separates unmodified baseline, transformed Top-1, baseline-class confidence change and high-confidence changed output.",
            "A paired Grad-CAM view targeted at the baseline class, accompanied by an explicit warning that attribution is not causal proof.",
            "A typed SQLite evidence model with record categories and an ethics gate for genuine participant mode.",
            "A reproducible 240-trial benchmark, source data, charts, tests, requirements matrix and proposed participant-study pack."
        ])

        b.add_section("Scope and terminology")
        b.add_para("The evaluated artefact uses one pretrained model and eight heterogeneous demonstration images. It measures prediction stability relative to each image's unmodified Top-1 class. The term prediction flip means that the transformed Top-1 class differs from that baseline. It does not mean that the baseline was correct or that the transformed output is wrong. The term attack is used in the interface as an educational mechanic; only the occlusion is positioned interactively, and none of the benchmark transformations is optimised against gradients. The work is therefore a robustness exploration rather than a security evaluation or a new adversarial-attack algorithm.")

        b.add_section("Dissertation structure")
        b.add_para("Chapter 2 reviews classifier robustness, confidence and explanation. Chapter 3 defines the iterative method, ethics boundary, requirements and benchmark. Chapter 4 documents system design and implementation. Chapter 5 reports the technical and verification results. Chapter 6 answers the research questions critically and discusses validity. Chapter 7 concludes and identifies future work. Appendices contain the complete traceability, instruments, data schema, tests, ethics draft and reproduction material.")

    def chapter_two():
        b.add_chapter("Background and Related Work")
        b.add_section("Image classification and softmax output")
        b.add_para("A convolutional image classifier converts spatial pixel patterns into increasingly abstract feature representations and finally into one logit per class. Applying softmax turns the logits into non-negative values that sum to one. The largest value is often shown as confidence, but it is conditional on the model, preprocessing and its closed class vocabulary. It is not a direct probability that the visible object is correct. Guo et al. (2017) formalise calibration as agreement between predicted confidence and empirical correctness likelihood and show that modern neural networks can be poorly calibrated. This distinction motivates the project's wording: the interface reports model confidence and baseline-class confidence change but never labels a flip as an error without ground truth.")
        b.add_para("MobileNetV3 combines hardware-aware neural architecture search with efficient architectural components to target mobile CPU inference (Howard et al., 2019). The small variant is suitable for a local educational system because it reduces start-up and per-interaction cost while retaining a genuine ImageNet model. Torchvision's pinned ImageNet-1K V1 weights contain 2.54 million parameters, require approximately 0.06 GFLOPS and use a defined resize, centre-crop and normalisation pipeline (PyTorch, 2026). Pinning the named weight version is important: a mutable DEFAULT alias may change between library versions, undermining reproduction.")

        b.add_section("Adversarial examples and common corruptions")
        b.add_para("Goodfellow, Shlens and Szegedy (2015) describe adversarial examples as intentionally constructed inputs that cause a model to make an incorrect output, often with high confidence, and propose the fast gradient sign method. Brown et al. (2017) later demonstrate a universal targeted adversarial patch that remains effective across transformations and physical presentation. Those attacks optimise a perturbation toward a model objective. Break the Classifier instead emphasises visible, interpretable manipulations. This choice reduces the mathematical barrier for beginners and makes the changed evidence observable, but it also means the word attack should not be interpreted as a claim of optimality.")
        b.add_para("Common-corruption work provides the closer methodological precedent. Hendrycks and Dietterich (2019) introduce ImageNet-C and ImageNet-P to compare behaviour across corruption categories and five severity levels. Their categories include Gaussian noise, several blurs, brightness, contrast and geometric perturbations. They evaluate large labelled datasets using accuracy-derived measures. The present project borrows the idea of transformation families and five severities, but uses a small unlabelled demonstration set and therefore reports disagreement with the clean prediction rather than corruption error. This deliberate metric change prevents an invalid accuracy claim.")

        b.add_section("Occlusion as attack and explanation")
        b.add_para("Occlusion has two educationally useful roles. First, a learner can cover part of an object or context and observe whether the decision changes. The action is local, visible and easy to reverse. Second, systematic occlusion can reveal regions to which a model is sensitive. Zeiler and Fergus (2014) used visualisation and ablation to understand convolutional network representations. Unlike a learned adversarial patch, the black, grey or blurred square in this project is not optimised or universal. Its purpose is to expose local dependence and to support hypotheses such as whether a face, texture or background region carries evidence.")
        b.add_para("The final benchmark fixes the occlusion at the image centre so trials are deterministic. The interactive mode remains movable because position is part of the learning mechanic. This creates a productive distinction between exploration and measurement: free interaction supports hypothesis generation, while the fixed benchmark supports comparison. The affected area is recorded as a percentage of original pixels, allowing an exploratory result to be interpreted in relation to patch size.")

        b.add_section("Visual explanation with Grad-CAM")
        b.add_para("Grad-CAM uses gradients flowing into a convolutional layer to weight its activation maps and produce a coarse class-discriminative localisation (Selvaraju et al., 2017). It can be applied without retraining and is therefore appropriate for a fixed pretrained classifier. In Break the Classifier, both maps target the original baseline class. Holding the target constant answers a focused question: how does the evidence for the same class redistribute after transformation? If each map targeted its own current Top-1, visual differences would conflate input transformation with a change of explanation target.")
        b.add_para("Attribution images carry interpretation risks. A colourful heatmap may be mistaken for a segmentation mask, an account of causal reasoning or a guarantee of faithfulness. The interface consequently describes Grad-CAM as model evidence rather than causal proof. It places the original and transformed heatmaps together, labels the target class and retains the numerical outputs. This implements explanation as one view among several rather than as an authoritative answer.")

        b.add_section("Interaction and educational framing")
        b.add_para("The system adopts an inspect-manipulate-reflect loop. Learners first see the clean prediction, choose a transformation and severity, run real inference, compare outputs, optionally inspect Grad-CAM, and then consult the session history. The approach makes model limitations deliberately visible. It is aligned with the supervisor's exemplar pattern of converting an adversarial phenomenon into a mechanic and repeatedly evaluating requirements, although this project does not reuse their code or report their participant findings as evidence.")
        b.add_para("The learning design is intentionally modest. Four matched concept questions test distinctions central to the interface: confidence is not correctness, response to severity can be non-linear, attribution is not causal proof, and robustness varies by input and transform. These questions are instruments for a future study. In this dissertation they define intended learning outcomes and are tested only as software fields and scoring functions.")

        b.add_section("Related systems and project gap")
        b.add_table(["Approach", "Strength", "Limitation for this project", "Design response"], [
            ["Research corruption benchmark", "Broad labelled evaluation", "High setup cost; limited learner interaction", "Small fixed benchmark embedded in the artefact"],
            ["Adversarial-attack notebook", "Precise optimisation and metrics", "Requires code and attack knowledge", "Visible transformations with direct manipulation"],
            ["Static explainability demo", "Low barrier to view attribution", "Weak control over counterfactual change", "Paired original/transformed Grad-CAM"],
            ["Game-only mock-up", "Engaging and approachable", "Can be disconnected from model evidence", "Real pinned inference and traceable logs"],
            ["User-study prototype", "Can assess learning and usability", "Requires prior ethics procedure", "Prepared protocol; participant mode disabled by default"],
        ], [1600, 1800, 2800, 2874], "Related approaches and the addressed gap")
        b.add_para("The gap is therefore integrative rather than algorithmic: an educational interface that combines real inference, several understandable transformations, explicit confidence semantics, paired attribution, local traceability, deterministic technical evidence and an enforceable ethics boundary. The resulting contribution is evaluated as a software and empirical design artefact, not as a new classifier or defence.")

    def chapter_three():
        b.add_chapter("Methodology and Requirements")
        b.add_section("Iterative design-science approach")
        b.add_para("The project follows an iterative design-science structure in which an artefact is built to investigate a defined problem and evaluated against explicit criteria. The process is not treated as a chronological diary. Each iteration resolves a research or design uncertainty: whether the mechanic communicates local sensitivity; whether it is connected to real inference; whether evidence is persistent; whether the scope supports comparative research; and whether claims can be reproduced and made ethically.")
        b.add_figure(ASSETS / "iterative-process.png", "Iterative process used to connect requirements, implementation and evaluation.", alt_text="Four-stage cycle from requirements to prototype, evaluation and revision")
        b.add_para("The initial low-fidelity design established the core workflow. Version 1 demonstrated a movable patch and result concept. Version 2 connected four images to MobileNetV3-Small, added three patch materials, local sessions, questionnaires and CSV export. Scripted personas were used only to test whether fields and result rows worked. The final iteration generalised attempts to six transformations, added four images, pinned the weights, implemented paired Grad-CAM, separated record types, added an ethics guard and generated a deterministic benchmark. This sequence links evaluation findings to concrete design revisions.")

        b.add_section("Evidence sources and research integrity")
        b.add_para("Requirements were derived from the project aim, supervisor feedback, two provided dissertation examples, primary robustness and explanation literature, and inspection of the existing prototype. The examples were used to understand expected iterative structure; they were not copied and are not technical authorities. Numerical claims come from the version-controlled benchmark CSV. Browser claims come from the tested v3 workflow. Synthetic records remain labelled synthetic and are excluded from empirical claims.")
        b.add_para("The University of Glasgow School of Computing Science states that projects involving participants must follow its checklist and, where necessary, receive approval before evaluation begins (University of Glasgow, 2026b). No evidence of completed approval or genuine participant recruitment was supplied for this finalisation. Accordingly, this dissertation conducts no participant analysis. Self-test data generated during development demonstrate persistence only. The proposed participant materials are included in Appendix E for supervisor review and future use.")

        b.add_section("Target users and use context")
        b.add_para("The primary audience is students who understand that a classifier maps images to labels but may not yet distinguish confidence, calibration, correctness, robustness and explanation. The system assumes no programming during use. A session can run locally in a browser with a mouse, touch or keyboard-operated controls. A tutor may use the technical-study tab to discuss aggregate behaviour, while an individual learner may use the laboratory to form and test hypotheses.")
        b.add_para("Three usage goals shape the design: conceptual clarity, experimental agency and traceability. Conceptual clarity requires unambiguous terms and side-by-side evidence. Agency requires a choice of images, transformations, severity and patch position. Traceability requires that a learner can inspect prior attempts and export structured data. The interface is work-focused rather than decorative because repeated comparison is the dominant task.")

        b.add_section("Functional requirements")
        b.add_table(["ID", "Requirement", "Priority", "Verification"], [
            ["F1", "Load a pinned ImageNet classifier and show clean Top-3 output for every fixed image.", "Must", "API/model test"],
            ["F2", "Provide occlusion, blur, rotation, brightness, contrast and noise with constrained severity.", "Must", "Unit/UI test"],
            ["F3", "Show original and transformed images together without destructive replacement.", "Must", "Responsive browser QA"],
            ["F4", "Report current Top-3, clean-class confidence change, prediction flip and high-confidence change.", "Must", "API and content test"],
            ["F5", "Generate paired Grad-CAM for the clean baseline class and state its limitation.", "Should", "Endpoint/browser test"],
            ["F6", "Create anonymous local sessions and append every attempt to history.", "Must", "SQLite/API test"],
            ["F7", "Export filtered session, attempt and feedback records to CSV.", "Should", "API test"],
            ["F8", "Collect matched concepts, SUS, requirement ratings and open comments.", "Should", "Scoring/unit test"],
            ["F9", "Display the reproducible benchmark and charts inside the application.", "Should", "Browser QA"],
            ["F10", "Prevent genuine participant mode unless an explicit post-approval flag is set.", "Must", "Negative API test"],
        ], [620, 5250, 900, 2304], "Functional requirements", "Priority uses Must/Should for final scope control.")

        b.add_section("Non-functional and ethical requirements")
        b.add_table(["ID", "Requirement", "Acceptance criterion"], [
            ["N1", "Reproducibility", "Named weights, fixed files, five severities and deterministic noise seed produce 240 trials."],
            ["N2", "Responsiveness", "No page-level horizontal overflow at 390px and 1440px; fixed-format images retain aspect ratio."],
            ["N3", "Accessibility support", "Semantic labels, headings, tables, form groups and visible focus-compatible controls."],
            ["N4", "Privacy", "No names, email, IP address or device fingerprint; anonymous codes only; delete endpoint available."],
            ["N5", "Integrity", "Self-test, synthetic and approved-participant records remain distinguishable in schema and exports."],
            ["N6", "Performance", "Interactive inference completes without a remote application server once weights are cached."],
            ["N7", "Maintainability", "Transformation logic shared by API and benchmark; typed requests; tests cover transformations and workflow."],
        ], [720, 2500, 5854], "Non-functional and ethical requirements")

        b.add_section("Requirement-specific evaluation questions")
        b.add_para("The supervisor requested different questions for different requirements. A single usability total cannot diagnose whether image comparison, severity controls, explanation or history works. The evaluation therefore maps each major requirement to a distinct question and behavioural check. The in-system 1-5 statements ask whether images are easy to compare (R1), controls make severity understandable (R2), the result separates confidence from correctness (R3), Grad-CAM supports inspection (R4), and history makes experiments traceable (R5). These are complemented by observable acceptance criteria rather than used alone.")
        b.add_para("SUS remains a separate ten-item standardised instrument that can summarise perceived usability in a future approved study (Brooke, 1996). Matched pre/post concepts address intended learning rather than interface preference. Open questions ask what was useful, confusing and worth improving. The software stores each instrument independently so an analysis can preserve construct boundaries.")

        b.add_section("Technical benchmark design")
        b.add_para("The benchmark crosses eight images, six transformations and five severities, yielding 8 x 6 x 5 = 240 trials. Images are fixed files from the scikit-image demonstration collection. Every clean image is passed through the weight-specific preprocessing and model once to define its baseline class and confidence. A transformed image is then predicted with the same pipeline. Occlusion uses a centred black square; other transformations apply globally. Noise uses seed 5086. The design is deterministic and small enough to rerun during assessment.")
        b.add_table(["Transformation", "Severity mapping at normalised s", "Interpretation"], [
            ["Occlusion", "side = 8% + 30%s", "Centred black square; area recorded"],
            ["Gaussian blur", "radius = 0.2 + 8s pixels", "Removes fine texture"],
            ["Rotation", "angle = 35s degrees", "Tests orientation sensitivity"],
            ["Brightness", "factor = 1 - 0.75s", "Darkens while retaining geometry"],
            ["Contrast", "factor = 1 - 0.90s", "Compresses intensity differences"],
            ["Gaussian noise", "sigma = 0.22s; seed 5086", "Adds repeatable pixel noise"],
        ], [1600, 3300, 4174], "Transformation severity definitions")

        b.add_section("Measures and analysis")
        b.add_para("Let f(x) be the model's softmax vector for image x, c0 = argmax f(x) the clean baseline class, and T_t(x,s) transformation t at severity s. The prediction-flip indicator is I[argmax f(T_t(x,s)) != c0]. Flip rate is the mean of that indicator over the relevant trials. Baseline-class confidence drop is 100[f(x)c0 - f(T_t(x,s))c0] percentage points. A negative value means the transformation increased confidence in the clean class. A high-confidence changed prediction is a flip for which max f(T_t(x,s)) is at least 0.70.")
        b.add_para("For each transformation the analysis reports 40 trials, overall flip rate, mean baseline-class confidence drop, high-confidence changed-prediction rate, number of images that ever flipped, and median minimum flip severity among images that flipped. Curves aggregate eight images at each severity. Per-image counts expose heterogeneity. No significance test or confidence interval is used because the eight images are a fixed demonstration set rather than a random sample from a defined population.")

        b.add_section("Validity and reproducibility strategy")
        b.add_para("Internal validity is supported by sharing exactly the same transformation and prediction functions between the interactive API and the benchmark script. Model weights are named, the noise generator is seeded, images are included in the source package and trial-level CSV is preserved. Construct validity is protected by calling the main metric prediction flip rather than error. External validity is explicitly limited: the benchmark cannot represent all images, models or perceptually equivalent severities. Repetition on a larger labelled dataset and additional architectures is future work.")

    def chapter_four():
        b.add_chapter("System Design and Implementation")
        b.add_section("Design evolution")
        b.add_figure(ASSETS / "low-fidelity-wireframe.png", "Low-fidelity interface concept used to define the original experiment flow.", alt_text="Wireframe with image patch area, attack controls, result panel and history")
        b.add_para("The low-fidelity concept separated the image workspace, attack controls and result panel. Its main uncertainty was whether a local visible manipulation could communicate model dependence. Version 1 implemented the movable patch but used mock values. This was sufficient to test layout and interaction, not research behaviour. Version 2 introduced real inference and local recording. It also exposed two weaknesses: an occlusion-only project could not support comparative robustness questions, and simulated personas could be misread as participants if record provenance were not prominent.")
        b.add_para("Version 3 responds directly. The transformation choice becomes a segmented control; each transformation shares a normalised severity but has an explicit physical mapping. A technical-study tab displays the fixed benchmark. The database uses a generic transformation schema rather than patch-specific columns. Record type is constrained to self-test, synthetic or approved participant, and the latter is rejected unless an environment flag is deliberately set after approval. The result language uses baseline and current prediction rather than correct and incorrect.")

        b.add_section("Architecture")
        b.add_figure(ASSETS / "system-architecture.png", "Implemented architecture and evidence flow.", alt_text="Layered architecture from browser through FastAPI to model, transforms, SQLite and benchmark outputs")
        b.add_para("The architecture is deliberately local and compact. A vanilla HTML/CSS/JavaScript client provides the interaction without a build step. FastAPI validates requests and exposes challenge, prediction, explanation, history, feedback, summary and export endpoints. The shared Python core implements every transformation and data-URL encoding. Torchvision supplies the model, weight metadata and preprocessing. SQLite stores sessions, attempts and feedback. A separate script imports the same core and model functions to generate benchmark CSV, JSON and charts, which are then served by the interface.")
        b.add_para("This structure keeps ownership boundaries clear. The client does not fabricate predictions or calculate research metrics. The API does not encode presentation layout. The transform core is independent of HTTP and can be unit-tested. The benchmark does not call a running server or write usage sessions, so technical evidence remains separate from user traces.")

        b.add_section("Model and preprocessing")
        b.add_para("The model is created with MobileNet_V3_Small_Weights.IMAGENET1K_V1 and evaluation mode. The associated torchvision transform resizes the shorter image dimension to 256 pixels, takes a 224 x 224 centre crop, scales values to [0,1] and normalises by the documented ImageNet channel statistics. Category names are read from the same weight metadata. All inference is protected by a re-entrant lock because forward and backward hooks used by Grad-CAM must not interleave with another request.")
        b.add_para("Clean predictions are cached by image ID. A transformed request obtains the clean class index, applies the requested visible transform at original resolution, preprocesses the result and computes Top-3 probabilities. It then indexes the transformed probability vector at the clean class to calculate confidence drop. Returning the transformed image generated by the backend ensures that the user sees exactly the pixels passed to preprocessing rather than an approximate CSS effect.")

        b.add_section("Transformation implementation")
        b.add_para("The transform API accepts a type, severity in [0,1] and optional parameters. Occlusion parameters include normalised centre coordinates and black, grey or blurred material. Coordinates and patch boundaries are clamped, and affected area is measured against the original image dimensions. Gaussian blur uses Pillow's filter; rotation uses bilinear resampling and a neutral grey fill; brightness and contrast use explicit multiplicative factors; noise uses NumPy's seeded generator and clipping.")
        b.add_para("Normalisation supports a common slider but does not imply perceptual equivalence. A severity of 0.6 represents a 26% occlusion side, a 21 degree rotation and a different physical change for blur or noise. The interface therefore names the control according to transformation and the benchmark retains both normalised severity and physical parameter values. This makes cross-transform plots convenient while preserving the mapping needed for interpretation.")

        b.add_section("Interaction design")
        b.add_figure(ASSETS / "system-desktop.png", "Final laboratory after a maximum-severity blur and paired Grad-CAM generation.", width_inches=6.2, alt_text="Desktop laboratory comparing a sharp cat with a blurred version and Grad-CAM maps")
        b.add_para("The final desktop layout has three working areas. The top toolbar selects image and transformation. The central workspace aligns original and transformed images with stable aspect ratios. The right control panel describes the current transformation, presents severity and transformation-specific controls, and exposes two clear commands. The result band below separates baseline prediction, current prediction, baseline-class confidence change and outcome. Top-3 results add context when classes exchange rank.")
        b.add_para("Occlusion is directly manipulable: pointer coordinates on the original stage update a patch preview and the same normalised centre is sent to the backend. Other transformations remove that control to avoid irrelevant options. Grad-CAM remains disabled until a transformed result exists, ensuring that its parameters correspond to the currently observed comparison. Changing image or transformation resets stale results.")

        b.add_section("Grad-CAM implementation")
        b.add_para("Forward and backward hooks are registered on the final feature layer. A normal autograd tensor is passed through the model, the clean-class logit is backpropagated, and channel weights are obtained by spatially averaging the gradients. The weighted activations are summed, rectified, normalised and resized to the original image. A fixed colour map is blended over the image. Hooks are removed in a finally block so repeated explanations do not accumulate state.")
        b.add_para("The same clean class index is used for both images. The explanation endpoint returns the target label, two JPEG data URLs and a limitation note. The client presents the maps immediately below their corresponding inputs. The implementation is intentionally minimal and inspectable; it does not claim to improve Grad-CAM faithfulness or compare explanation methods.")

        b.add_section("Session records and feedback")
        b.add_para("The v3 database uses three related tables. Sessions contain a UUID, anonymous code, record type, local-storage acknowledgement, timestamps, baseline answers, score and app version. Attempts contain transformation, severity, JSON parameters, optional affected area, clean and current outputs, clean-class confidence, confidence change, two flip flags and elapsed time. Feedback stores SUS, post concepts, requirement ratings and optional comments. Foreign keys cascade deletion so a session can be removed without orphaned rows.")
        b.add_para("Every successful prediction inserts one attempt before the response returns. The history endpoint converts parameter JSON back to a structured object, and the client reloads history after each run. CSV exports can be filtered by record type and session ID. This addresses the earlier report that repeated experiments did not appear in Results: the v3 flow binds history to a session UUID, increments an attempt number and refreshes the table after the API confirms insertion.")

        b.add_section("Privacy and ethics guard")
        b.add_para("The system does not request names, email addresses, IP addresses, demographics or device fingerprints. The default screen explicitly starts a self-test and states that data remain local and do not constitute an approved participant study. The approved-participant record type receives an HTTP 403 response unless BTC_ETHICS_APPROVED=1 is set. This is not a substitute for governance, but it makes the compliant state the default and prevents an accidental menu choice from relabelling development records.")
        b.add_para("Synthetic data generated by the older walkthrough remain in separate v2 artefacts and are not imported into the v3 benchmark or dissertation results. The source package excludes live databases from the final submission ZIP, preventing accidental disclosure of local comments or codes. A delete-session endpoint supports removal during development.")

        b.add_section("Responsive and accessible implementation")
        b.add_para("Semantic HTML provides headings, navigation, fieldsets, legends, labels, native ranges, selects, tables and buttons. Images have descriptive alternative text. Controls preserve stable sizes and visible state changes. At widths below 900 pixels the workspace and study views become single-column; below 620 pixels transformations form a two-column grid and image comparisons stack. The navigation remains horizontally scrollable on very narrow screens rather than compressing labels into overlap.")
        b.add_para("Browser inspection at 1440 x 900 and 390 x 844 found document scroll width equal to client width, so there was no page-level horizontal overflow. At mobile width the tab strip itself scrolls intentionally. The design supports accessibility but has not undergone a full assistive-technology study; keyboard-only and screen-reader evaluation remain future work.")

        b.add_section("Installation and execution")
        b.add_para("The source package can run with Python and the dependencies in requirements.txt. Uvicorn serves the application at 127.0.0.1:8770. The README provides commands that invoke the virtual-environment interpreter directly, avoiding PowerShell execution-policy problems. It also documents how to inspect stale pip proxy settings after the repeated ProxyError/WinError 10061 observed during earlier local setup. Clearing a proxy is recommended only when it is stale; managed network settings should follow institutional IT guidance.")

    def chapter_five():
        b.add_chapter("Evaluation and Results")
        b.add_section("Evaluation overview")
        b.add_para("Evaluation combines four evidence types: deterministic model trials, unit tests of transformation and scoring logic, API workflow tests of logging and integrity constraints, and browser inspection of the implemented interaction. This triangulation addresses the research questions without converting development self-tests into participant evidence. The benchmark was rerun from source after the final transformation implementation, and the output files are included in the project package.")

        b.add_section("Clean baseline behaviour")
        b.add_table(["Image", "Clean Top-1 label", "Confidence"], [
            ["Cat", "tiger cat", "49.31%"], ["Coffee", "espresso", "96.40%"], ["Rocket", "missile", "22.36%"],
            ["Astronaut", "torch", "37.06%"], ["Camera", "tripod", "98.54%"], ["Clock", "bubble", "30.21%"],
            ["Horse silhouette", "curly-coated retriever", "29.22%"], ["Motorcycle", "moped", "92.45%"],
        ], [2500, 3900, 2674], "Clean baseline predictions used by the benchmark", "Source: generated benchmark-trials.csv. Labels are model outputs, not audited ground truth.")
        b.add_para("Several clean labels are not semantically correct for the visible image. This is not a defect in the metric but an important limitation and educational opportunity. The benchmark asks whether a transform changes the model's own starting decision. For example, a changed astronaut prediction is a flip even though the clean class torch is already questionable. Reporting accuracy would require verified ground-truth labels, an appropriate dataset sampling design and class mapping.")

        b.add_section("Overall transformation sensitivity")
        b.add_figure(EVAL / "overall-flip-rate.png", "Overall Top-1 prediction flip rate across 40 trials per transformation.", width_inches=5.9, alt_text="Bar chart showing blur highest at 60 percent and brightness lowest at 20 percent")
        b.add_table(["Transformation", "Flip rate", "Mean clean-class drop", "High-conf. changes", "Images flipped", "Median minimum severity"], [
            ["Occlusion", "40.0%", "13.52 pp", "5.0%", "5/8", "0.60"],
            ["Gaussian blur", "60.0%", "26.93 pp", "2.5%", "8/8", "0.70"],
            ["Rotation", "37.5%", "10.30 pp", "5.0%", "6/8", "0.80"],
            ["Brightness", "20.0%", "2.00 pp", "0.0%", "3/8", "0.40"],
            ["Contrast", "27.5%", "2.18 pp", "0.0%", "4/8", "0.50"],
            ["Gaussian noise", "40.0%", "8.48 pp", "0.0%", "4/8", "0.30"],
        ], [1400, 1050, 1550, 1250, 1150, 1674], "Benchmark summary by transformation", "Source: generated benchmark-summary.csv; 40 fixed trials per row.")
        b.add_para("Blur is the most disruptive transformation by both aggregate measures. It changes 24 of 40 predictions and reduces clean-class confidence by 26.93 percentage points on average. Every image flips at some blur severity. Occlusion and noise tie at 40.0% flip rate, but occlusion has a larger mean clean-class decrease and two high-confidence changed outputs. Brightness produces the fewest flips and smallest mean confidence decrease. The ranking is specific to the chosen mappings and images, not an intrinsic scale of attack power.")

        b.add_section("Severity trajectories")
        b.add_figure(EVAL / "flip-rate-by-severity.png", "Prediction flip rate by normalised severity.", width_inches=6.1, alt_text="Six lines showing prediction flip rates across five severities")
        b.add_para("Blur flip rate rises from 37.5% at severity 0.2 to 100% at 1.0. Rotation rises from 12.5% to 75.0%, and occlusion from 12.5% to 62.5%. Noise reaches 50.0% at 0.8 and remains there. Brightness changes no predictions at 0.2 and 25.0% at each later level. Contrast is non-monotonic: 37.5% at 0.6, 25.0% at 0.8 and 50.0% at 1.0. These discrete reversals can occur when classes exchange rank as the input moves through a complex decision surface.")
        b.add_figure(EVAL / "confidence-drop-by-severity.png", "Mean baseline-class confidence drop by normalised severity.", width_inches=6.1, alt_text="Six lines showing mean clean-class confidence change across five severities")
        b.add_para("Mean confidence decrease generally grows with severity for blur, occlusion, rotation and noise, but mild transformations can increase clean-class confidence. At severity 0.2 the mean drop is -1.69 points for blur, -7.89 for rotation, -0.57 for brightness and -2.68 for contrast. A negative mean is not improved correctness; it states only that the model assigned more probability to its original class. The observation supports the interface decision to show signed confidence change and complete trajectories rather than a success score alone.")

        b.add_section("Variation between images")
        b.add_table(["Image", "Flips / 30", "Mean clean-class drop", "Interpretive note"], [
            ["Clock", "25", "18.6 pp", "Highly unstable across families"], ["Astronaut", "17", "15.2 pp", "Ambiguous clean class and scene context"],
            ["Rocket", "17", "1.5 pp", "Many rank changes near a low-confidence baseline"], ["Cat", "16", "10.2 pp", "Texture and fine features affected"],
            ["Horse", "9", "-7.9 pp", "Several transforms strengthen the questionable clean class"], ["Coffee", "3", "10.7 pp", "High clean confidence; mostly stable Top-1"],
            ["Motorcycle", "2", "16.4 pp", "Confidence can fall without a Top-1 flip"], ["Camera", "1", "19.9 pp", "Very high clean confidence and stable class"],
        ], [1750, 1050, 1800, 4474], "Variation across the eight fixed images")
        b.add_para("The range from one to 25 flips is larger than several between-transformation differences. Clean confidence partly explains but does not determine stability: the camera and coffee are highly confident and stable, while the motorcycle is stable despite a 16.4-point mean clean-class decrease. Rocket begins at only 22.36% and flips often with a small mean change, consistent with several classes already competing. The benchmark therefore supports image-level inspection and warns against presenting a single overall robustness score without composition details.")

        b.add_section("High-confidence changed predictions")
        b.add_para("Five of 240 trials (2.08%) changed Top-1 while the new class retained at least 70% confidence: two occlusion, one blur and two rotation trials. At the transformation-summary level, occlusion and rotation each report 5.0% and blur 2.5%; the other transformations report none. These events are uncommon under the selected threshold but directly demonstrate that a confident output can differ from the clean decision. They do not prove either decision correct.")
        b.add_para("The threshold is a design choice, not a calibration analysis. A proper calibration study would require labelled samples and compare confidence bins with empirical accuracy. Here the flag is used as an educational cue and a searchable event in logs.")

        b.add_section("Automated and API verification")
        b.add_table(["Test group", "Checks", "Result"], [
            ["Transformation unit tests", "All six retain dimensions/RGB; occlusion area grows; noise repeats with fixed seed", "Pass"],
            ["Instrument unit tests", "SUS reference scores 0/100; four correct concept answers score 4", "Pass"],
            ["API prediction workflow", "Create session, run real brightness inference, persist history, export filtered CSV", "Pass"],
            ["Ethics guard", "Approved-participant session rejected without explicit environment flag", "Pass"],
            ["Input validation", "Unknown transformation rejected with HTTP 400", "Pass"],
        ], [2050, 5574, 1450], "Automated test results (eight tests total)")
        b.add_para("All eight automated tests passed after the final database connection lifecycle was corrected to commit or roll back and close in a context manager. The real-model API test verifies three Top results, a returned transformed image, persisted transformation type and CSV fields. Separate manual endpoint checks generated paired Grad-CAM data URLs. The complete commands and cases appear in Appendix D.")

        b.add_section("Browser and responsive verification")
        b.add_para("A full browser workflow started a self-test, selected the correct concept answers, opened the laboratory, chose Gaussian blur at maximum severity, ran inference, generated Grad-CAM and inspected Session results. The cat baseline tiger cat at 49.3% changed to red fox at 20.6%; clean-class confidence fell 48.9 points and the history table added the blur attempt. No browser console errors were recorded.")
        b.add_para("At 1440px the original and transformed images rendered at equal 521 x 390 CSS-pixel boxes. At 390px the document client and scroll widths were both 375px, indicating no page-level overflow after the browser scrollbar. All visible transformation buttons had equal stable widths; command text fit its full-width controls. The navigation strip intentionally scrolled horizontally on mobile and no interface text overlapped image content.")

        b.add_section("Requirements satisfaction")
        b.add_para("All ten functional requirements and the principal non-functional criteria have implementation evidence. F1-F5 are demonstrated by the laboratory and model endpoints; F6-F8 by database and feedback endpoints; F9 by the technical-study tab; and F10 by the negative API test. Reproducibility is supported by named inputs and generated trial files. Responsive layout and traceability pass the defined checks. Accessibility support is implemented semantically but remains only partially evaluated because no assistive-technology or participant study was conducted.")
        b.add_callout("Evaluation boundary", "The technical benchmark, tests and browser checks support conclusions about the artefact and this fixed model/image configuration. They do not establish learning gain, population usability, classifier accuracy or general robustness.")

    def chapter_six():
        b.add_chapter("Discussion")
        b.add_section("RQ1: transformation and severity effects")
        b.add_para("RQ1 asks how the six transformations affect clean-prediction stability and confidence. The answer is that effects are transformation-specific, usually severity-dependent and strongly conditional on the image. Blur is most disruptive on this benchmark, changing 60.0% of outputs and producing the steepest confidence decline. Brightness is least disruptive by aggregate flip rate. Occlusion, rotation and noise occupy a middle range, while contrast exhibits the clearest non-monotonic flip trajectory. Therefore a single attack-success number would conceal both severity and input effects.")
        b.add_para("The result broadly aligns with the common-corruption motivation of Hendrycks and Dietterich (2019): corruption types and severities need separate evaluation. However, the present metric is stability rather than error, and the tiny heterogeneous set explains why no comparison with published ImageNet-C numbers is appropriate. The educational value lies in seeing that semantic continuity for a person does not guarantee output continuity and that confidence can rise under a mild change.")

        b.add_section("RQ2: low-severity and high-confidence changes")
        b.add_para("RQ2 concerns which transformations flip earliest and whether changed outputs can remain confident. Among images that eventually flip, the median minimum severity is lowest for noise (0.30), followed by brightness (0.40), contrast (0.50), occlusion (0.60), blur (0.70) and rotation (0.80). This statistic needs careful interpretation. Brightness has a low median among only three affected images, while blur affects all eight but often at higher levels. Minimum severity and coverage answer different questions and should be presented together.")
        b.add_para("High-confidence changed predictions occur in 2.08% of all trials. Their presence supports the conceptual distinction described by Guo et al. (2017), but the benchmark is not a calibration study. Image variability is the dominant warning: the clock flips in 83.3% of its trials while the camera flips in 3.3%. A learner should therefore ask both what transformation was applied and what evidence the particular image offered.")

        b.add_section("RQ3: system feasibility and requirement satisfaction")
        b.add_para("RQ3 is answered positively within the defined technical scope. The local system makes real model behaviour manipulable, supports all six transformation families, preserves the exact transformed pixels, provides paired attribution, logs attempts and embeds benchmark results. Automated and browser tests verify the main paths, the responsive layout supports desktop and mobile widths, and the source package can recreate the numerical outputs. The system is sufficiently complete to support a supervised classroom demonstration or, after ethical preparation, a formal study.")
        b.add_para("The strongest design improvement over v2 is not simply more features. It is alignment between requirements, interface questions, stored evidence and claims. A requirement about image comparison has a visual acceptance check and a distinct rating; a requirement about traceability has schema, history and export evidence; a requirement about research integrity has record categories and a negative guard test. This traceability makes the iterative evaluation more defensible than a general statement that users liked the prototype.")

        b.add_section("Educational implications")
        b.add_para("The artefact supports three forms of reasoning. Comparative reasoning comes from aligned original and transformed inputs. Parametric reasoning comes from changing severity while holding image and transform fixed. Explanatory reasoning comes from comparing clean-class attribution and confidence. History enables learners to revisit sequences rather than remember isolated outcomes. The technical-study tab then connects individual observations to aggregate evidence.")
        b.add_para("Important misconceptions are designed against explicitly. A prediction change is not labelled successful deception unless the learner understands the baseline-relative definition. Confidence is shown as a model value, not correctness. Grad-CAM carries a limitation note. Normalised severity is accompanied by transform-specific meaning. These wording choices are part of the educational contribution even though their effect on learning has not yet been measured.")

        b.add_section("Comparison with adversarial and explanation literature")
        b.add_para("Unlike FGSM or a learned adversarial patch, the six transformations are not selected to maximise loss or target a class. The system therefore sacrifices attack efficiency for interpretability and direct control. This is appropriate for the student audience and RQ1 but limits security conclusions. Occlusion overlaps with model-inspection traditions, while the broader transformation set overlaps with corruption benchmarking. Grad-CAM adds a model-evidence view but does not validate why a flip occurred.")
        b.add_para("A future extension could add a clearly separated gradient-based mode and compare it with visible transformations at matched perceptual distance. It should not collapse them under one severity slider because optimisation assumptions differ. A second explanation method, such as systematic occlusion sensitivity, could test whether Grad-CAM's highlighted regions predict where an occlusion is effective.")

        b.add_section("Threats to validity")
        b.add_para("The main external-validity limitation is scale. Eight demonstration images are not a sample of ImageNet or student-selected imagery. Several clean labels are wrong or ambiguous, and the class vocabulary may not contain the colloquial object. Only one compact CNN and one weight recipe are used. A transformer or larger CNN may respond differently. Fixed central occlusion understates positional search, while a single deterministic noise draw understates stochastic variation.")
        b.add_para("Construct validity is limited by using normalised severity across physically different transformations. The values support within-transform trajectories but do not establish equal perceptual magnitude. Flip rate is sensitive to rank changes among near-tied classes and does not measure semantic distance between labels. Mean confidence drop can be dominated by high-confidence images. Reporting trial data, clean confidence, image effects and metric definitions mitigates but does not remove these limitations.")
        b.add_para("Implementation validity depends on the documented package stack and weight cache. Small floating-point differences can occur across PyTorch builds or hardware, although discrete outcomes reproduced on the tested Windows stack. The OpenMP duplicate-runtime workaround is confined to chart generation. Grad-CAM hooks target the final feature layer as implemented in torchvision; changes to architecture internals would require a test update.")
        b.add_para("Human validity remains untested. Self-test data cannot estimate usability or learning. SUS is not meaningful as a population result when completed by the developer or simulated personas. The planned four-item concept measure is short and may have ceiling effects. A future study should pilot question clarity with approval, preregister exclusions and analysis, and report individual paired changes alongside SUS and qualitative themes.")

        b.add_section("Ethical and professional reflection")
        b.add_para("The project illustrates why data provenance is a software requirement. Once a database contains realistic synthetic feedback, a later analyst can accidentally aggregate it with participants unless provenance is structural. The v3 record constraint and filtered exports reduce that risk. Likewise, an interface that writes 'attack successful' can invite an unsupported inference of ground-truth failure. Revised language makes the reference class explicit.")
        b.add_para("The application is educational and low risk, but recruitment, consent, storage and withdrawal remain governance issues. The School procedure places responsibility on student and supervisor and prohibits starting an approval-requiring evaluation before approval. The software guard, draft scripts and data minimisation support that process but cannot replace signatures or review. Transparent AI and third-party disclosures are also necessary because substantial development and document assistance was used.")

    def chapter_seven():
        b.add_chapter("Conclusion and Future Work")
        b.add_section("Conclusion")
        b.add_para("Break the Classifier was developed to make classifier robustness concrete for students. The final artefact connects a responsive local laboratory to a pinned MobileNetV3-Small model, six visible transformations, paired Grad-CAM, anonymous traceable records and an embedded technical study. It resolves the original occlusion-only concept into a broader but still controlled project and closes the loop from requirements through implementation to evidence.")
        b.add_para("The 240-trial benchmark shows that blur was the most disruptive selected transformation, brightness the least by flip rate, and no transformation behaved identically across images or severities. Clean-class confidence sometimes increased under mild change, and a small number of changed outputs retained at least 70% confidence. These findings answer RQ1 and RQ2 for the fixed configuration and motivate the interface's distinctions between confidence, stability and correctness. Tests and browser evaluation answer RQ3 by demonstrating a functional, reproducible and traceable system.")
        b.add_para("The project does not claim a new attack, a robust model, an accuracy estimate or improved student learning. Its contribution is an inspectable educational and experimental artefact with an honest evidence boundary. That boundary strengthens rather than weakens the dissertation: technical claims are reproducible, participant claims are deferred, and future evaluation has a prepared protocol.")

        b.add_section("Future work")
        b.add_bullets([
            "Complete the School ethics checklist with the supervisor and, only after the required approval, run the proposed paired concept/SUS study with genuine adult students.",
            "Replace the demonstration set with a larger, licensed and ground-truth-labelled subset stratified by class and clean confidence; report accuracy, calibration and uncertainty intervals.",
            "Compare MobileNetV3-Small with a larger CNN and a vision transformer under identical preprocessing and transformations.",
            "Add position-grid occlusion sensitivity and compare it quantitatively with Grad-CAM overlap and learner predictions.",
            "Introduce a separately explained FGSM mode with an explicit threat model and perceptual-distance measure, without presenting it as equivalent to common corruption.",
            "Add undoable experiment playlists, keyboard patch positioning, screen-reader testing and a tutor-facing session dashboard.",
            "Containerise the model and cache weights or provide an offline weight bundle where licence and submission-size constraints permit."
        ])

    chapters.extend([chapter_one, chapter_two, chapter_three, chapter_four, chapter_five, chapter_six, chapter_seven])

    # Pre-register all chapter/section labels by building content after the TOC.
    # A first pass without page mapping is later used to derive physical pages.
    for fn in chapters:
        fn()

    # References
    b.add_unnumbered_heading("References")
    references = [
        "Brooke, J. (1996) 'SUS: A quick and dirty usability scale', in Jordan, P.W. et al. (eds.) Usability Evaluation in Industry. London: Taylor & Francis, pp. 189-194.",
        "Brown, T.B., Mane, D., Roy, A., Abadi, M. and Gilmer, J. (2017) 'Adversarial Patch'. arXiv:1712.09665. Available at: https://arxiv.org/abs/1712.09665.",
        "Goodfellow, I.J., Shlens, J. and Szegedy, C. (2015) 'Explaining and Harnessing Adversarial Examples', International Conference on Learning Representations. Available at: https://arxiv.org/abs/1412.6572.",
        "Guo, C., Pleiss, G., Sun, Y. and Weinberger, K.Q. (2017) 'On Calibration of Modern Neural Networks', Proceedings of Machine Learning Research, 70, pp. 1321-1330. Available at: https://proceedings.mlr.press/v70/guo17a.html.",
        "Hendrycks, D. and Dietterich, T. (2019) 'Benchmarking Neural Network Robustness to Common Corruptions and Perturbations', International Conference on Learning Representations. Available at: https://openreview.net/forum?id=HJz6tiCqYm.",
        "Howard, A. et al. (2019) 'Searching for MobileNetV3', Proceedings of the IEEE/CVF International Conference on Computer Vision, pp. 1314-1324. Available at: https://openaccess.thecvf.com/content_ICCV_2019/html/Howard_Searching_for_MobileNetV3_ICCV_2019_paper.html.",
        "PyTorch (2026) 'mobilenet_v3_small - Torchvision documentation'. Available at: https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html (Accessed: 10 August 2026).",
        "Selvaraju, R.R. et al. (2017) 'Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization', Proceedings of the IEEE International Conference on Computer Vision, pp. 618-626. Available at: https://openaccess.thecvf.com/content_iccv_2017/html/Selvaraju_Grad-CAM_Visual_Explanations_ICCV_2017_paper.html.",
        "University of Glasgow (2026a) 'COMPSCI5086P MSc Project for Computing Science+: Course Catalogue, Academic Session 2025-26'. Available at: https://www.gla.ac.uk/coursecatalogue/course/?code=COMPSCI5086P (Accessed: 10 August 2026).",
        "University of Glasgow (2026b) 'School of Computing Science: Information for Students - Ethics Procedures'. Available at: https://www.gla.ac.uk/schools/computing/informationforstudents/ (Accessed: 10 August 2026).",
        "Zeiler, M.D. and Fergus, R. (2014) 'Visualizing and Understanding Convolutional Networks', European Conference on Computer Vision, pp. 818-833. Available at: https://arxiv.org/abs/1311.2901.",
    ]
    for ref in references:
        p = b.add_para(ref)
        p.paragraph_format.left_indent = Cm(0.65); p.paragraph_format.first_line_indent = Cm(-0.65)

    # Appendices
    b.add_unnumbered_heading("Appendix A: Requirements Traceability", toc=True)
    b.add_table(["Req.", "Implemented evidence", "Evaluation evidence", "Status"], [
        ["F1", "Pinned model and challenge endpoint", "Clean prediction API test", "Met"], ["F2", "Six shared core transforms", "Unit tests + UI inspection", "Met"],
        ["F3", "Aligned image comparison", "1440px and 390px browser QA", "Met"], ["F4", "Four-part result band + Top-3", "Real blur workflow", "Met"],
        ["F5", "Baseline-target paired Grad-CAM", "Endpoint and visible maps", "Met"], ["F6", "Sessions/attempts/history", "History row after run", "Met"],
        ["F7", "Record/session-filtered CSV", "API export assertion", "Met"], ["F8", "Concept, SUS, requirement, open fields", "Scoring unit tests", "Met"],
        ["F9", "Technical-study tab and charts", "Browser inspection", "Met"], ["F10", "Environment-gated participant type", "HTTP 403 negative test", "Met"],
        ["N1", "Fixed inputs, weights and seed", "240-trial rerun", "Met"], ["N2", "Two responsive breakpoints", "No page overflow", "Met"],
        ["N3", "Semantic HTML and alt text", "Structural inspection", "Partially met"], ["N4", "Anonymous local records/delete endpoint", "Schema inspection", "Met"],
        ["N5", "Constrained provenance types", "Ethics guard test", "Met"], ["N6", "Local HTTP and cached weights", "Successful local workflow", "Met"],
        ["N7", "Shared core, typed API, tests", "Eight tests pass", "Met"],
    ], [700, 3400, 3374, 1600], "Complete requirement traceability")

    b.add_unnumbered_heading("Appendix B: Data and Transformation Specification", toc=True)
    b.add_para("The submission package includes benchmark-trials.csv with one row per transformed inference and benchmark-summary.csv/json with aggregate measures. The live v3 SQLite file is excluded from the source ZIP. The schema fields are listed below so the evaluation can be audited without opening the application.")
    b.add_table(["Entity", "Key fields", "Purpose"], [
        ["Session", "UUID, anonymous code, record type, acknowledgement, timestamps, pre answers/score, app version", "Separates provenance and groups attempts"],
        ["Attempt", "image, transform, severity, parameter JSON, optional area, clean/current labels/confidence, clean-class confidence, flip flags, elapsed time", "Reconstructs every interaction"],
        ["Feedback", "SUS values/score, post concepts/score, requirement ratings, useful/confusing/suggestion text", "Stores distinct evaluation constructs"],
        ["Benchmark trial", "fixed image, clean output, transform, severity index/value, current output, metrics", "Supports complete technical reanalysis"],
    ], [1500, 5000, 2574], "Data dictionary summary")

    b.add_unnumbered_heading("Appendix C: Evaluation Instruments", toc=True)
    b.add_section = lambda *args, **kwargs: None  # appendices use unnumbered subheads below
    for title, text in [
        ("C.1 Matched concept questions", "Q1 Does high confidence guarantee correctness? Correct: no. Q2 Must confidence change linearly with severity? Correct: no. Q3 Is Grad-CAM causal proof? Correct: no. Q4 Is one transform equally harmful to all images? Correct: no."),
        ("C.2 Requirement-specific statements", "R1 Images were easy to compare. R2 Controls made severity understandable. R3 The result clearly separated confidence from correctness. R4 The explanation helped inspect model evidence. R5 The session log made experiments traceable. Response scale: 1 strongly disagree to 5 strongly agree."),
        ("C.3 System Usability Scale", "The standard ten SUS statements are shown with a five-point strongly-disagree to strongly-agree scale. Odd items contribute response minus 1, even items contribute 5 minus response, and the sum is multiplied by 2.5. SUS is analysed only for approved genuine participants."),
        ("C.4 Open questions", "What was most useful? What was most confusing? What single improvement would you suggest?"),
    ]:
        p = b.doc.add_paragraph(title, style="Heading 2")
        b.add_para(text)

    b.add_unnumbered_heading("Appendix D: Verification Cases", toc=True)
    b.add_table(["Case", "Action", "Expected evidence"], [
        ["D1", "Apply every transform to a 160 x 120 RGB image", "Output dimensions and mode unchanged"],
        ["D2", "Compare low/high occlusion severity", "Affected area increases"], ["D3", "Run noise twice with seed 42", "Pixel bytes identical"],
        ["D4", "Score ideal positive/negative SUS patterns", "100.0 and 0.0"], ["D5", "Submit four correct concept answers", "Score 4"],
        ["D6", "Create self-test, predict brightness, read history/export", "One attempt and required CSV fields"],
        ["D7", "Create approved participant without flag", "HTTP 403"], ["D8", "Submit unknown transformation", "HTTP 400"],
        ["D9", "Desktop/mobile browser workflow", "No console error or page overflow; history increments"],
    ], [850, 4024, 4200], "Verification cases")

    b.add_unnumbered_heading("Appendix E: Proposed Participant Study (Not Approved)", toc=True)
    b.add_callout("Do not recruit yet", "This is a draft protocol. The student and supervisor must complete the School procedure and any required approval before collecting participant data.", RED)
    b.add_para("Proposed question: Does a 15-20 minute guided interaction improve adult students' conceptual understanding of classifier robustness and confidence, and is the interface usable? Proposed sample: 12-20 adult students with no demographic fields required. Procedure: approved information and consent; anonymous code; four baseline questions; one guided occlusion and two free transformations; one paired Grad-CAM; matched post questions; SUS; requirement ratings; open comments; approved debrief and withdrawal instructions.")
    b.add_para("Data minimisation: anonymous codes, interaction events and questionnaire responses only. No IP addresses or device fingerprint. Approved retention, encrypted University storage, access, withdrawal date and deletion must be specified in the final information sheet. Participants must be volunteers and not subject to academic pressure from the researcher.")
    b.add_para("Draft introduction: This study examines how an interactive tool communicates the behaviour of an image classifier under visible changes. It does not test your academic ability. Participation is voluntary and you may stop without giving a reason. Please read the approved information sheet and ask questions before consenting.")
    b.add_para("Draft debrief: The system compared a fixed classifier's output before and after transformations. A changed prediction does not prove that either label is correct or incorrect. Grad-CAM is an attribution visualisation, not a causal explanation. Use the approved contact and withdrawal process if you wish to remove your anonymous record.")

    b.add_unnumbered_heading("Appendix F: AI and Third-Party Disclosure", toc=True)
    b.add_para("Generative AI: OpenAI Codex assisted requirements analysis, implementation, tests, debugging, source discovery, technical writing, figure and document generation, and quality assurance. The student must review and understand all outputs and adapt the declaration to University policy. AI did not supply participant data, approval, signatures or personal identity.")
    b.add_para("Third-party software: PyTorch and torchvision; FastAPI, Starlette and Uvicorn; Pillow; NumPy; Matplotlib; python-docx; and SQLite. Model weights and ImageNet category metadata are torchvision assets. Eight demonstration images come from the installed scikit-image example-data collection. Their licence metadata must be retained if the project is redistributed publicly. The two supervisor-supplied dissertations informed project structure only; no code or text was copied.")

    b.add_unnumbered_heading("Appendix G: Progress and Reproduction", toc=True)
    b.add_table(["Iteration", "Implemented", "Evaluation-driven decision"], [
        ["Low fidelity", "Image, patch, controls, result and reflection wireframe", "Validate the inspect-manipulate-reflect workflow"],
        ["v1", "Movable occlusion interaction with mock output", "Real evidence required before research claims"],
        ["v2", "Four images, real inference, patch materials, sessions, survey and export", "Broaden attacks; separate synthetic provenance; strengthen traceability"],
        ["v3", "Eight images, six transforms, Grad-CAM, generic log, ethics guard, benchmark and study tab", "Freeze reproducible technical evaluation and defer human claims"],
    ], [1300, 4300, 3474], "Iteration summary")
    b.add_para("Reproduction commands: python -m unittest discover -s tests -v; then python scripts/run_benchmark.py. Run the application with python -m uvicorn app:app --host 127.0.0.1 --port 8770. The README contains virtual-environment and proxy troubleshooting. The source ZIP excludes .venv, caches, local databases, temporary server logs and document QA renders.")
    b.add_para("Authentic meeting dates, supervisor comments and student decisions should be added from the student's own project diary before submission. They have not been invented in this draft.")

    # Generate the complete contents block after all headings are known, then
    # relocate it from the end of the body to immediately before Chapter 1.
    body = b.doc._element.body
    existing_nodes = set(body)
    b.contents()
    new_nodes = [node for node in body if node not in existing_nodes and node.tag != qn("w:sectPr")]
    chapter_one_node = next(node for node in body if node.tag == qn("w:p") and "Introduction" in "".join(node.itertext()))
    for node in new_nodes:
        body.remove(node)
        chapter_one_node.addprevious(node)

    b.save()
    (REPORT / "toc-entries.json").write_text(json.dumps(b.toc_entries, indent=2), encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    build()
