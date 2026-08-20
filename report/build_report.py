from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "iterative-design-and-evaluation.docx"
SCREENSHOT = ROOT / "ui-screenshot.png"

BLUE = "2E74B5"
DARK_BLUE = "0B2545"
MID_BLUE = "1F4D78"
MUTED = "5E6B78"
LIGHT_FILL = "F2F4F7"
CALLOUT_FILL = "FFF8E8"
CALLOUT_BORDER = "D8B56A"
TABLE_BORDER = "CDD4DC"
WHITE = "FFFFFF"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def set_run_font(run, size=11, color=DARK_BLUE, bold=False, italic=False):
    run.font.name = "Calibri"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Calibri")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Calibri")
    run.font.size = Pt(size)
    run.font.color.rgb = rgb(color)
    run.bold = bold
    run.italic = italic


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = tc_pr.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        tc_pr.append(shading)
    shading.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        element = tc_mar.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            tc_mar.append(element)
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")


def set_table_borders(table, color=TABLE_BORDER, size=6):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = borders.find(qn(f"w:{edge}"))
        if border is None:
            border = OxmlElement(f"w:{edge}")
            borders.append(border)
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), str(size))
        border.set(qn("w:color"), color)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_table_geometry(table, widths_dxa):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl = table._tbl
    tbl_pr = tbl.tblPr

    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths_dxa)))
    tbl_w.set(qn("w:type"), "dxa")

    tbl_ind = tbl_pr.first_child_found_in("w:tblInd")
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")

    grid = tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for index, cell in enumerate(row.cells):
            width = widths_dxa[index]
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.first_child_found_in("w:tcW")
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            cell.width = Inches(width / 1440)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)


def set_paragraph_keep_with_next(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    keep_next = OxmlElement("w:keepNext")
    p_pr.append(keep_next)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Page ")
    set_run_font(run, size=9, color=MUTED)
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run._r.append(field_begin)
    run._r.append(instruction)
    run._r.append(field_end)


def add_body(doc, text, bold_lead=None):
    paragraph = doc.add_paragraph(style="Normal")
    if bold_lead and text.startswith(bold_lead):
        lead = paragraph.add_run(bold_lead)
        set_run_font(lead, bold=True)
        rest = paragraph.add_run(text[len(bold_lead):])
        set_run_font(rest)
    else:
        run = paragraph.add_run(text)
        set_run_font(run)
    return paragraph


def add_heading(doc, text, level=1):
    paragraph = doc.add_paragraph(text, style=f"Heading {level}")
    set_paragraph_keep_with_next(paragraph)
    return paragraph


def add_callout(doc, title, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.08)
    paragraph.paragraph_format.right_indent = Inches(0.08)
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(10)
    paragraph.paragraph_format.line_spacing = 1.15
    p_pr = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), CALLOUT_FILL)
    p_pr.append(shading)
    borders = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "8")
        border.set(qn("w:color"), CALLOUT_BORDER)
        border.set(qn("w:space"), "6")
        borders.append(border)
    p_pr.append(borders)
    run = paragraph.add_run(f"{title}: ")
    set_run_font(run, size=10.5, color="6B4D0D", bold=True)
    run = paragraph.add_run(text)
    set_run_font(run, size=10.5, color="5A4A26")


def add_table(doc, headers, rows, widths_dxa, font_size=9):
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_geometry(table, widths_dxa)
    set_table_borders(table)
    set_repeat_table_header(table.rows[0])
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        set_cell_shading(cell, LIGHT_FILL)
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(header)
        set_run_font(run, size=font_size, color=DARK_BLUE, bold=True)
    for row_data in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row_data):
            paragraph = cells[index].paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(str(value))
            set_run_font(run, size=font_size, color="263442")
    set_table_geometry(table, widths_dxa)
    return table


def configure_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = rgb(DARK_BLUE)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    tokens = {
        "Heading 1": (16, BLUE, 16, 8),
        "Heading 2": (13, BLUE, 12, 6),
        "Heading 3": (12, MID_BLUE, 8, 4),
    }
    for name, (size, color, before, after) in tokens.items():
        style = styles[name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = rgb(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    caption = styles["Caption"]
    caption.font.name = "Calibri"
    caption._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    caption._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    caption.font.size = Pt(9)
    caption.font.italic = True
    caption.font.color.rgb = rgb(MUTED)
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(8)


def configure_page(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.right_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    header = section.header
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run("BREAK THE CLASSIFIER  |  ITERATION 2 RESEARCH SUMMARY")
    set_run_font(run, size=8.5, color=MUTED, bold=True)

    footer = section.footer
    add_page_number(footer.paragraphs[0])


def add_title_block(doc):
    kicker = doc.add_paragraph()
    kicker.paragraph_format.space_after = Pt(4)
    run = kicker.add_run("ITERATION 2  |  FORMATIVE EVALUATION")
    set_run_font(run, size=10, color=BLUE, bold=True)

    title = doc.add_paragraph()
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(6)
    run = title.add_run("Iterative Design and Evaluation\nof Break the Classifier")
    set_run_font(run, size=25, color=DARK_BLUE, bold=True)

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(14)
    run = subtitle.add_run("Near-complete occlusion attack learning prototype for students")
    set_run_font(run, size=12.5, color=MUTED)

    metadata = add_table(
        doc,
        ["Document", "Prepared for", "Status"],
        [["MSc project report section", "Supervisor meeting | 3 August 2026", "Prototype v2 + synthetic pipeline pilot"]],
        [2400, 3360, 3600],
        font_size=9.5,
    )
    for cell in metadata.rows[1].cells:
        set_cell_shading(cell, WHITE)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_figure(doc):
    if not SCREENSHOT.exists():
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    inline_shape = run.add_picture(str(SCREENSHOT), width=Inches(6.5))
    doc_pr = inline_shape._inline.docPr
    doc_pr.set("descr", "Break the Classifier challenge view showing a cat image, occlusion patch, controls, and model result panel")
    caption = doc.add_paragraph("Figure 1. Iteration 2 challenge view after a real occlusion inference.", style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER


def build():
    doc = Document()
    configure_styles(doc)
    configure_page(doc)
    add_title_block(doc)

    add_heading(doc, "Executive summary", 1)
    add_body(doc, "The second iteration turns the initial low-fidelity occlusion game into a near-complete research prototype for students. The system now runs a pretrained MobileNetV3-Small model locally, supports four image challenges and three occlusion types, records anonymous interactions in SQLite, and evaluates learning, usability, interpretability and data transparency through separate measures.")
    add_callout(doc, "Evidence status", "A scripted six-persona walkthrough was used to test the pipeline before involving students. It is explicitly synthetic and is not presented as human-subject evidence.")

    add_heading(doc, "1. Iteration context and objectives", 1)
    add_body(doc, "The project follows an iterative software-design cycle: identify an adversarial attack and target dataset, derive requirements, implement a prototype, evaluate it with users, revise the requirements, and repeat. Iteration 1 established the core concept: students move an occluding patch over an image and try to change a classifier prediction while covering less than 10% of the image. It was useful for communicating the idea but used a limited interaction flow and did not provide a defensible evaluation record.")
    add_body(doc, "Iteration 2 therefore had four objectives: replace demonstration logic with real model inference; broaden the activity across images, positions, sizes and patch types; record anonymous behavioural evidence; and connect the activity to measurable learning and usability outcomes without overstating what an occlusion result proves.")

    add_heading(doc, "2. Implemented system", 1)
    add_heading(doc, "2.1 Real model and challenge design", 2)
    add_body(doc, "The prototype uses the pretrained MobileNetV3-Small model exposed by Torchvision. Four local images provide different reasoning tasks: a cat emphasises facial features, coffee combines object and context, a rocket tests structural cues, and an astronaut tests the relative influence of a person and the surrounding scene. Every challenge displays the model's unmodified Top-1 and Top-3 predictions before the first attack.")
    add_body(doc, "Students drag a square patch, change its side length from 8% to 31% of image width, and select a black, grey or blurred occlusion. Pressing Test attack sends normalised patch parameters to the FastAPI backend. The backend applies the patch to the same 224 by 224 centre crop used for inference, runs the model, and returns current Top-3 probabilities. An attack is successful only when Top-1 changes and the patch covers less than 10% of the image.")
    add_heading(doc, "2.2 Feedback and interpretation", 2)
    add_body(doc, "The result panel reports the original and current labels, current confidence, confidence change for the original class, patch area, patch centre and attempt number. Its wording is deliberately cautious: covering a region changed or reduced evidence in that attempt, but does not prove that the region is the model's sole causal feature.")
    add_figure(doc)

    add_heading(doc, "3. Usage recording and data management", 1)
    add_body(doc, "The prototype begins with an anonymous participant code, a consent checkbox and a four-question pre-test. A session identifier is generated only after consent. Three related SQLite tables then store the study record: sessions contain participant type, timestamps, consent and pre-test answers; attempts contain patch parameters, predictions, confidence change, success and elapsed time; and feedback contains SUS, post-test learning gain, requirement ratings and an optional comment.")
    add_body(doc, "The Session log immediately displays recorded attempts. Separate CSV exports are available for sessions, attempts and feedback. Each session is labelled real or synthetic so the scripted pilot can be filtered out of future student analysis. The system records no names, email addresses or other direct identifiers.")

    add_heading(doc, "4. Requirements-based evaluation design", 1)
    add_body(doc, "SUS is retained as a recognised overall usability measure, but it cannot determine whether the learning goal, explanatory feedback or data notice succeeds. Each requirement therefore has its own behavioural evidence and question. The pre-test and post-test use different wording for the same four concepts: confidence is not a correctness guarantee; position and size both affect occlusion; a recognisable image can still fool a model; and class-defining features are a reasoned first place to test.")
    add_heading(doc, "4.1 Requirement-question traceability", 2)
    requirement_rows = [
        ["R1", "Functional workflow", "Completion/error log + functionality question", "No blocker; >=4/5"],
        ["R2", "Learnable and efficient", "Time/help + SUS items + learnability question", "First result <=2 min; >=4/5"],
        ["R3", "Conceptual learning", "Matched pre/post test + explanation", "Positive median gain; >=75% correct"],
        ["R4", "Interpretable feedback", "Result explanation + interpretability question", ">=4/5 and correct interpretation"],
        ["R5", "Transparent recording", "Consent/export + data-clarity question", "Consent first; no identifiers; >=4/5"],
        ["R6", "Clear challenge rule", "Ask what counts as success", ">=80% state label change + area limit"],
    ]
    add_table(doc, ["ID", "Requirement", "Evidence and question", "Provisional criterion"], requirement_rows, [620, 2050, 3800, 2890], font_size=8.6)
    caption = doc.add_paragraph("Table 1. Each requirement is paired with evidence that is specific to its purpose.", style="Caption")
    add_body(doc, "The criteria are provisional formative targets, not claims that the current system has passed. Observed task completion and participant explanations will be considered alongside ratings so that self-report is not the only evidence.")

    add_heading(doc, "5. Synthetic formative pilot", 1)
    add_heading(doc, "5.1 Purpose and method", 2)
    add_body(doc, "Before recruiting students, six scripted personas were used to exercise the complete workflow. The scenarios represented different levels of machine-learning knowledge, interaction style and accessibility awareness. Each completed the pre-test, three or four attacks, the post-test, ten SUS statements, four requirement questions and an open comment. Attack outputs came from the real model endpoint; behaviours, ratings and comments were authored scenarios.")
    add_callout(doc, "Interpretation limit", "This pilot validates technical completeness, data separation and the sensitivity of the evaluation design. It does not estimate student attitudes or usability and must not be described as a study with six participants.")
    add_heading(doc, "5.2 Pipeline results", 2)
    result_rows = [
        ["Completed synthetic sessions", "6 of 6"],
        ["Logged real-model attacks", "19"],
        ["Successful attacks under 10% area", "10.5%"],
        ["Mean patch area", "6.18%"],
        ["Mean scripted attempt time", "62.9 seconds"],
        ["Mean scenario SUS score", "82.1 / 100"],
        ["Mean knowledge gain", "+2.17 / 4"],
    ]
    add_table(doc, ["Measure", "Synthetic pipeline result"], result_rows, [6100, 3260], font_size=9.5)
    caption = doc.add_paragraph("Table 2. Reproducible synthetic results generated through the same API and database used by the interface.", style="Caption")
    add_body(doc, "All six synthetic sessions reached feedback submission and all 19 attempts were recorded, demonstrating that the logging pipeline operates end to end. The low attack success rate is useful for design reflection: a challenge should require exploration, but real students may become frustrated if effective regions are hard to discover. A real study should examine success distribution and stopping behaviour rather than relying on a mean.")
    add_heading(doc, "5.3 Requirement signals and indicated revisions", 2)
    rating_rows = [
        ["Functionality", "4.50", "Preserve direct manipulation; observe real errors"],
        ["Learnability", "4.33", "Retain matched pre/post concepts and think-aloud"],
        ["Interpretability", "4.17", "Add attempt comparison and contextual definitions"],
        ["Data clarity", "4.17", "Repeat recording notice before submission"],
    ]
    add_table(doc, ["Requirement", "Synthetic mean / 5", "Next evaluation or revision"], rating_rows, [2200, 1900, 5260], font_size=9.3)
    caption = doc.add_paragraph("Table 3. Authored scenario ratings test the analysis structure; they are not population estimates.", style="Caption")
    add_body(doc, "The walkthrough also indicated keyboard or numeric patch-position controls for accessibility, filters for larger attempt logs, and monitoring of questionnaire fatigue during real sessions.")

    add_heading(doc, "6. Evaluation improvement across iterations", 1)
    add_body(doc, "Iteration 1 evaluated whether the basic game idea could be understood. Iteration 2 evaluates the system at four connected levels. Technical telemetry answers whether the workflow operated. Behavioural measures answer how efficiently it was used. Matched pre/post questions answer whether target concepts changed. SUS, requirement ratings and open comments answer how users perceived the experience. These sources can be triangulated instead of using one general questionnaire for every requirement.")
    add_body(doc, "The next iteration should recruit five to eight real student participants for a small formative study. Each participant should complete a short think-aloud task, use at least two images, explain one attack result and complete the questionnaire. Analysis should report individual completion, median time, error patterns, pre/post differences, SUS distribution, requirement ratings and qualitative themes. Synthetic records must be excluded using the participant-type field.")

    add_heading(doc, "7. Current status and next decision", 1)
    add_body(doc, "The prototype is functionally near complete for formative testing: real inference, multiple challenges, responsive interaction, persistent logging, CSV export and the full evaluation instrument are implemented. Desktop and 390-pixel mobile checks showed no horizontal overflow or browser-console errors.")
    add_callout(doc, "Decision for supervision", "Are the requirements and evaluation questions sufficiently aligned to begin a small real-student study, or should attempt comparison and precise keyboard placement be implemented first?")

    add_heading(doc, "References", 1)
    add_body(doc, "Brooke, J. (1996). SUS: A 'quick and dirty' usability scale. In P. W. Jordan et al. (Eds.), Usability Evaluation in Industry. Taylor & Francis.")
    add_body(doc, "Howard, A. et al. (2019). Searching for MobileNetV3. Proceedings of the IEEE/CVF International Conference on Computer Vision.")
    add_body(doc, "Torchvision. MobileNet V3 model implementation and pretrained weights, accessed through the installed PyTorch environment.")

    core = doc.core_properties
    core.title = "Iterative Design and Evaluation of Break the Classifier"
    core.subject = "MSc project report section"
    core.author = "MSc Project Student"
    core.keywords = "occlusion attack, adversarial machine learning, usability, SUS, iterative design"
    core.comments = "Synthetic pilot evidence is explicitly separated from future human-participant data."
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
