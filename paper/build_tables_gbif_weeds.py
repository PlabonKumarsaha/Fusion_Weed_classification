"""
Results tables for the final datasets, in the same layout as paper/Results_Tables.docx:
  1. base CNN models: test accuracy (%) and macro-F1 on GBIF-Weeds and DeepWeeds-9;
  2. backbone x 12 classifiers, test accuracy (%) on GBIF-Weeds;
  3. the same for DeepWeeds-9.
GBIF-Weeds = 26 weed species, at most 3,000 images per species, class-weighted (results_hd_gbif_weeds3k).
DeepWeeds-9 = all nine classes, the existing run with the unweighted loss (results_hd_dw9); the user decided on
15 Nov 2026 to keep these results and not to retrain DeepWeeds-9 with class weights.
Backbones or classifiers that are still running are shown as "–"; rerun this script when training has finished.

    paper/.docenv/bin/python paper/build_tables_gbif_weeds.py   ->  paper/Results_Tables_GBIF_Weeds.docx
"""
import os, json
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = [("GBIF", "results_hd_gbif_weeds3k"), ("DeepWeeds", "results_hd_dw9")]
BB = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
      "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}


def load(folder, kind, b):
    p = os.path.join(ROOT, folder, kind, f"{b}.json")
    return json.load(open(p)) if os.path.exists(p) else None


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)               # A4 portrait
sec.left_margin = sec.right_margin = Cm(2.0)
FONT = "Times New Roman"
st = doc.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)


def landscape():
    """Start a new A4 landscape page, so that the 14-column matrix fits without wrapping the numbers."""
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = Cm(29.7), Cm(21.0)
    s.left_margin = s.right_margin = Cm(1.5)


def table(title, header, rows, bold, widths, size, row_h):
    """Plain black title above a grid table: bold header row, numbers centred, rows of fixed minimum height."""
    tp = doc.add_paragraph(); tr = tp.add_run(title); tr.font.size = Pt(16); tr.font.name = FONT
    tp.paragraph_format.space_after = Pt(14)
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.autofit = False
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; r = cells[j].paragraphs[0].add_run(v); r.bold = (i, j) in bold
            if j: cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for k, row in enumerate(t.rows):
        row.height = Cm(row_h * (1.3 if k == 0 else 1)); row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for j, c in enumerate(row.cells):
            c.width = Cm(widths[j]); c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs: r.font.size = Pt(size); r.font.name = FONT
    for j, col in enumerate(t.columns): col.width = Cm(widths[j])
    doc.add_paragraph()


# Table 1: base CNN models (end-to-end prediction)
rows = []
for b, name in BB.items():
    row = [name]
    for _, folder in DATA:
        e = load(folder, "e2e", b)
        row += [f"{e['in_domain']['acc'] * 100:.2f}", f"{e['in_domain']['macro_f1']:.3f}"] if e else ["–", "–"]
    rows.append(row)
table("Base CNN Models", ["Model", "GBIF", "GBIF macro-F1", "DeepWeeds", "DeepWeeds macro-F1"], rows, set(),
      [3.6, 3.3, 3.3, 3.3, 3.3], 12, 1.0)

# Tables 2 and 3: backbone x classifier test accuracy; bold = best result of the row (only when all 12 are done)
for label, folder in DATA:
    landscape()
    rows, bold = [], set()
    for i, (b, name) in enumerate(BB.items()):
        e, h = load(folder, "e2e", b), load(folder, "heads", b)
        vals = [e["in_domain"]["acc"] * 100 if e else None] + [h[c]["in_domain"]["acc"] * 100 if h else None for c in H12]
        if h:
            best = max(v for v in vals if v is not None)
            bold |= {(i, j + 1) for j, v in enumerate(vals) if v is not None and f"{v:.2f}" == f"{best:.2f}"}
        rows.append([name] + [f"{v:.2f}" if v is not None else "–" for v in vals])
    table(f"Base model + classifier for {label}", ["Model", "E2E"] + [SHORT.get(c, c) for c in H12], rows, bold,
          [3.6] + [1.7] * 13, 11, 1.0)

p = doc.add_paragraph("GBIF = GBIF-Weeds (26 weed species, field photographs, at most 3,000 images per species, 65,962 "
                  "images). DeepWeeds = all nine classes (17,509 images). Both use a stratified 60/20/20 split (seed "
                  "42); GBIF-Weeds is trained with class weights, DeepWeeds without. Values are test accuracy (%), "
                  "except macro-F1. E2E = the fine-tuned "
                  "CNN predicting on its own. Bold = best result for that backbone. – = still running.")
p.runs[0].font.size = Pt(9)
out = os.path.join(ROOT, "paper", "Results_Tables_GBIF_Weeds.docx")
doc.save(out); print("saved", out)
