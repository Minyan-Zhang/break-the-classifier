from __future__ import annotations

import html
import json
import re
from io import BytesIO
from pathlib import Path
import os

from PIL import Image as PILImage
from docx import Document
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, PageBreak, PageTemplate, Paragraph,
    Spacer, Table, TableStyle, KeepTogether
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
DOCX_PATH = Path(os.environ.get("DISSERTATION_DOCX", REPORT / "MSc_project_SUBMISSION_DRAFT.docx"))
PDF_PATH = Path(os.environ.get("DISSERTATION_PDF", REPORT / "MSc_project_SUBMISSION_DRAFT.pdf"))
TOC_MAP_PATH = REPORT / "toc-pages.json"

NAVY = colors.HexColor("#173F5F")
TEAL = colors.HexColor("#147D74")
INK = colors.HexColor("#20262B")
MUTED = colors.HexColor("#66727D")
LIGHT = colors.HexColor("#F3F5F6")
LINE = colors.HexColor("#C9D1D6")
RED = colors.HexColor("#A83232")


def register_fonts() -> tuple[str, str]:
    candidates = [
        ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf"),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ]
    for regular, bold in candidates:
        if Path(regular).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("ThesisRegular", regular))
            pdfmetrics.registerFont(TTFont("ThesisBold", bold))
            return "ThesisRegular", "ThesisBold"
    return "Helvetica", "Helvetica-Bold"


REGULAR, BOLD = register_fonts()


def clean_text(text: str) -> str:
    text = html.escape(text)
    text = re.sub(
        r"(https?://[^\s<]+)",
        lambda match: f'<link href="{match.group(1).rstrip(".")}" color="#173F5F">{match.group(1).rstrip(".")}</link>' + ("." if match.group(1).endswith(".") else ""),
        text,
    )
    text = re.sub(r"(\[[A-Z][A-Z ]+\])", r'<font backColor="#FFF2CC">\1</font>', text)
    return text


def paragraph_bookmark(paragraph) -> str | None:
    node = paragraph._p.find(qn("w:bookmarkStart"))
    return node.get(qn("w:name")) if node is not None else None


def heading_level(paragraph) -> int | None:
    name = paragraph.style.name if paragraph.style is not None else ""
    match = re.match(r"Heading (\d+)", name)
    return int(match.group(1)) if match else None


def has_numbering(paragraph) -> bool:
    p_pr = paragraph._p.pPr
    return p_pr is not None and p_pr.numPr is not None


def has_page_break(paragraph) -> bool:
    return bool(paragraph._p.xpath('.//w:br[@w:type="page"]'))


def paragraph_image_blobs(paragraph, document: Document) -> list[bytes]:
    blobs = []
    for blip in paragraph._p.xpath(".//a:blip"):
        rel_id = blip.get(qn("r:embed"))
        if rel_id and rel_id in document.part.related_parts:
            blobs.append(document.part.related_parts[rel_id].blob)
    return blobs


def iter_block_items(document: Document):
    from docx.table import Table as DocxTable
    from docx.text.paragraph import Paragraph as DocxParagraph

    for child in document.element.body.iterchildren():
        if child.tag == qn("w:p"):
            yield DocxParagraph(child, document)
        elif child.tag == qn("w:tbl"):
            yield DocxTable(child, document)


def make_styles():
    styles = getSampleStyleSheet()
    return {
        "body": ParagraphStyle("Body", fontName=REGULAR, fontSize=9.5, leading=11.4, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5.5, allowWidows=0, allowOrphans=0),
        "h1": ParagraphStyle("H1", fontName=BOLD, fontSize=16, leading=19, textColor=NAVY, spaceBefore=0, spaceAfter=9, keepWithNext=1),
        "h2": ParagraphStyle("H2", fontName=BOLD, fontSize=12.5, leading=15, textColor=NAVY, spaceBefore=10, spaceAfter=5, keepWithNext=1),
        "h3": ParagraphStyle("H3", fontName=BOLD, fontSize=10.5, leading=13, textColor=TEAL, spaceBefore=7, spaceAfter=4, keepWithNext=1),
        "caption": ParagraphStyle("Caption", fontName=REGULAR, fontSize=8.2, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=7),
        "table_caption": ParagraphStyle("TableCaption", fontName=REGULAR, fontSize=8.2, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=5, keepWithNext=1),
        "source": ParagraphStyle("Source", fontName=REGULAR, fontSize=7.8, leading=9.2, textColor=MUTED, spaceBefore=3, spaceAfter=4),
        "table": ParagraphStyle("Table", fontName=REGULAR, fontSize=7.5, leading=9, textColor=INK),
        "table_head": ParagraphStyle("TableHead", fontName=BOLD, fontSize=7.5, leading=9, textColor=colors.white, alignment=TA_CENTER),
        "toc1": ParagraphStyle("TOC1", fontName=BOLD, fontSize=9.5, leading=12, leftIndent=0, firstLineIndent=0, textColor=NAVY, spaceBefore=2),
        "toc2": ParagraphStyle("TOC2", fontName=REGULAR, fontSize=8.7, leading=10.5, leftIndent=12, firstLineIndent=0, textColor=INK),
        "toc3": ParagraphStyle("TOC3", fontName=REGULAR, fontSize=8.2, leading=10, leftIndent=24, firstLineIndent=0, textColor=MUTED),
        "bullet": ParagraphStyle("Bullet", fontName=REGULAR, fontSize=9.5, leading=11.4, leftIndent=13, firstLineIndent=-7, spaceAfter=4, textColor=INK),
        "center": ParagraphStyle("Center", fontName=REGULAR, fontSize=10, leading=13, alignment=TA_CENTER, textColor=INK, spaceAfter=4),
    }


class ThesisDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        frame = Frame(25 * mm, 22.5 * mm, A4[0] - 50 * mm, A4[1] - 45 * mm, id="normal")
        self.addPageTemplates(PageTemplate(id="all", frames=frame, onPage=self.draw_page))
        self.heading_pages: dict[str, int] = {}

    def draw_page(self, canvas, doc):
        if doc.page == 1:
            return
        canvas.saveState()
        canvas.setStrokeColor(LINE); canvas.setLineWidth(.45)
        canvas.line(25 * mm, A4[1] - 15.5 * mm, A4[0] - 25 * mm, A4[1] - 15.5 * mm)
        canvas.setFont(BOLD, 7.8); canvas.setFillColor(MUTED)
        canvas.drawString(25 * mm, A4[1] - 13 * mm, "BREAK THE CLASSIFIER  |  COMPSCI5086P MSc Project")
        canvas.setFont(REGULAR, 8)
        canvas.drawRightString(A4[0] - 25 * mm, 13 * mm, f"Page {doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if hasattr(flowable, "toc_level"):
            level = flowable.toc_level
            text = flowable.toc_text
            key = flowable.bookmark_name
            page = self.page
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=False)
            self.notify("TOCEntry", (level, text, page, key))
            self.heading_pages[key] = page


def numbered_label(text: str, level: int, counters: list[int], numbered: bool) -> str:
    if not numbered:
        return text
    index = level - 1
    counters[index] += 1
    for reset in range(index + 1, len(counters)):
        counters[reset] = 0
    prefix = ".".join(str(value) for value in counters[: index + 1])
    return f"{prefix}  {text}"


def make_image(blob: bytes, max_width=160 * mm, max_height=150 * mm):
    with PILImage.open(BytesIO(blob)) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height)
    return Image(BytesIO(blob), width=width * scale, height=height * scale)


def make_table(docx_table, styles):
    rows = []
    for row_index, row in enumerate(docx_table.rows):
        values = []
        for cell in row.cells:
            text = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
            values.append(Paragraph(clean_text(text), styles["table_head"] if row_index == 0 else styles["table"]))
        rows.append(values)
    if not rows:
        return Spacer(1, 1)
    grid_cols = docx_table._tbl.tblGrid.findall(qn("w:gridCol"))
    raw = [int(col.get(qn("w:w"), "1")) for col in grid_cols]
    if len(raw) != len(rows[0]) or not sum(raw):
        raw = [1] * len(rows[0])
    available = 160 * mm
    widths = [available * value / sum(raw) for value in raw]
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT", splitByRow=1)
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), .35, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5), ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for row_index in range(2, len(rows), 2):
        commands.append(("BACKGROUND", (0, row_index), (-1, row_index), colors.HexColor("#F5F7F8")))
    table.setStyle(TableStyle(commands))
    return table


def build_story(document: Document, styles):
    story = []
    counters = [0, 0, 0]
    skipping_static_toc = False
    list_number = 0
    first_content = True
    pending_images = []

    for block in iter_block_items(document):
        if block.__class__.__name__ == "Table":
            if not skipping_static_toc:
                if pending_images:
                    story.extend(pending_images); pending_images = []
                story.extend([make_table(block, styles), Spacer(1, 5)])
            continue

        paragraph = block
        text = paragraph.text.strip()
        level = heading_level(paragraph)
        numbered = has_numbering(paragraph)

        if level == 1 and text == "Contents":
            if pending_images:
                story.extend(pending_images); pending_images = []
            if story and not isinstance(story[-1], PageBreak):
                story.append(PageBreak())
            heading = Paragraph("Contents", styles["h1"])
            story.append(heading)
            toc = TableOfContents()
            toc.levelStyles = [styles["toc1"], styles["toc2"], styles["toc3"]]
            toc.dotsMinLevel = 0
            story.extend([toc, PageBreak()])
            skipping_static_toc = True
            continue
        if skipping_static_toc:
            if level == 1 and numbered and text == "Introduction":
                skipping_static_toc = False
            else:
                continue

        if has_page_break(paragraph):
            if pending_images:
                story.extend(pending_images); pending_images = []
            if story and not isinstance(story[-1], PageBreak):
                story.append(PageBreak())
            continue

        image_blobs = paragraph_image_blobs(paragraph, document)
        if image_blobs:
            for blob in image_blobs:
                pending_images.append(make_image(blob))
            continue

        if level:
            if pending_images:
                story.extend(pending_images); pending_images = []
            if level == 1 and story and not isinstance(story[-1], PageBreak):
                story.append(PageBreak())
            label = numbered_label(text, level, counters, numbered)
            key = paragraph_bookmark(paragraph) or "heading-" + re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
            heading = Paragraph(clean_text(label), styles[f"h{min(level, 3)}"])
            heading.toc_level = min(level - 1, 2)
            heading.toc_text = label
            heading.bookmark_name = key
            story.append(heading)
            first_content = False
            continue

        if not text:
            if first_content:
                story.append(Spacer(1, 12))
            continue

        style_name = paragraph.style.name if paragraph.style else "Normal"
        if style_name == "Caption":
            caption_style = styles["table_caption"] if text.startswith("Table ") else styles["caption"]
            caption = Paragraph(clean_text(text), caption_style)
            if pending_images and text.startswith("Figure "):
                story.append(KeepTogether(pending_images + [caption])); pending_images = []
            else:
                if pending_images:
                    story.extend(pending_images); pending_images = []
                story.append(caption)
        elif style_name == "Source Note":
            if pending_images:
                story.extend(pending_images); pending_images = []
            story.append(Paragraph(clean_text(text), styles["source"]))
        elif style_name == "List Bullet":
            if pending_images:
                story.extend(pending_images); pending_images = []
            story.append(Paragraph(clean_text(text), styles["bullet"], bulletText="-"))
            list_number = 0
        elif style_name == "List Number":
            if pending_images:
                story.extend(pending_images); pending_images = []
            list_number += 1
            story.append(Paragraph(clean_text(text), styles["bullet"], bulletText=f"{list_number}."))
        else:
            if pending_images:
                story.extend(pending_images); pending_images = []
            list_number = 0
            alignment = paragraph.alignment
            style = styles["center"] if alignment == 1 else styles["body"]
            markup = clean_text(text)
            if text == "SUBMISSION DRAFT - STUDENT DETAILS AND DECLARATIONS REQUIRE CONFIRMATION":
                markup = f'<font color="#A83232" backColor="#FFF2CC"><b>{html.escape(text)}</b></font>'
            if text == "Break the Classifier" and alignment == 1:
                style = ParagraphStyle("CoverTitle", parent=styles["center"], fontName=BOLD, fontSize=28, leading=34, textColor=NAVY, spaceAfter=8)
            elif text.startswith("An Interactive Educational System") and alignment == 1:
                style = ParagraphStyle("CoverSubtitle", parent=styles["center"], fontSize=14, leading=18, textColor=MUTED, spaceAfter=20)
            story.append(Paragraph(markup, style))
        first_content = False
    if pending_images:
        story.extend(pending_images)
    return story


def render() -> dict[str, int]:
    document = Document(DOCX_PATH)
    styles = make_styles()
    story = build_story(document, styles)
    template = ThesisDocTemplate(
        str(PDF_PATH), pagesize=A4, leftMargin=25 * mm, rightMargin=25 * mm,
        topMargin=22.5 * mm, bottomMargin=22.5 * mm,
        title="Break the Classifier", author="Student - details to be completed",
        subject="COMPSCI5086P MSc Project dissertation submission draft",
    )
    template.multiBuild(story)
    TOC_MAP_PATH.write_text(json.dumps(template.heading_pages, indent=2), encoding="utf-8")
    print(PDF_PATH)
    print(json.dumps(template.heading_pages, indent=2))
    return template.heading_pages


if __name__ == "__main__":
    render()
