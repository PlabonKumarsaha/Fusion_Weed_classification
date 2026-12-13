"""
Update of the user's document "Methologology and Results (1).docx" (in ~/Downloads, only read): the GBIF values of the
results tables are replaced by the final GBIF-Weeds results (results_hd_gbif_weeds3k: 26 weed species, at most 3,000
images per species, six networks). The DeepWeeds values are kept unchanged, as the user asked; the script checks that
they equal the stored DeepWeeds-9 results (results_hd_dw9). Nothing else in the document is changed.

Tables changed:
  "Base CNN Models"                  columns GBIF and GBIF macro-F1
  "Base model + classifier for GBIF" all values; bold = most accurate classifier of each network (as in the original)

    .venv/bin/python paper/results_stats_final.py          (already run; writes paper/stats/results_final.json)
    paper/.docenv/bin/python paper/build_methods_results_gbif_update.py
        ->  paper/Methodology_and_Results_GBIF_Weeds.docx
"""
import os, json, copy
from docx import Document

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser("~/Downloads/Methologology and Results (1).docx")
OUT = f"{ROOT}/paper/Methodology_and_Results_GBIF_Weeds.docx"
S = json.load(open(f"{ROOT}/paper/stats/results_final.json"))
GW, DW = S["gbif_weeds"]["backbones"], S["deepweeds"]["backbones"]
ROWS = {"MobileNetV2": "mobilenet_v2", "ResNet-50": "resnet50", "DenseNet-201": "densenet201", "VGG16": "vgg16",
        "VGG19": "vgg19", "RegNetY-32GF": "regnet_y_32gf"}
COLS = {"SVM": "SVM", "LR": "LR", "HGB": "HGB", "kNN": "kNN", "RF": "RF", "XGB": "XGBoost", "LDA": "LDA",
        "Bag": "Bagging", "GB": "GradBoost", "Ada": "AdaBoost", "DT": "DT", "NB": "NB"}
assert len(GW) == 6 and len(DW) == 6
pc = lambda x: f"{100 * x:.2f}"

doc = Document(SRC)


def header(t): return [c.text.strip() for c in t.rows[0].cells]


def find(head):
    hits = [t for t in doc.tables if header(t) == head]
    assert len(hits) == 1, (head, len(hits))
    return hits[0]


def put(cell, text, bold=None):
    """Replace the text of a cell, keeping the formatting of its first run."""
    runs = [r for p in cell.paragraphs for r in p.runs]
    assert runs, cell.text
    runs[0].text = text
    for r in runs[1:]: r._r.getparent().remove(r._r)
    if bold is not None: runs[0].bold = bold


# ---------------------------------------------------------------- Base CNN Models
t = find(["Model", "GBIF", "GBIF macro-F1", "DeepWeeds", "DeepWeeds macro-F1"])
for row in t.rows[1:]:
    b = ROWS[row.cells[0].text.strip()]
    assert row.cells[3].text.strip() == pc(DW[b]["E2E"]["acc"]), (b, row.cells[3].text)          # DeepWeeds unchanged
    assert row.cells[4].text.strip() == f"{DW[b]['E2E']['macro_f1']:.3f}", (b, row.cells[4].text)
    put(row.cells[1], pc(GW[b]["E2E"]["acc"])); put(row.cells[2], f"{GW[b]['E2E']['macro_f1']:.3f}")

# ---------------------------------------------------------------- classifier tables
HEAD = ["Model", "E2E"] + list(COLS)
mats = [t for t in doc.tables if header(t) == HEAD]
assert len(mats) == 2, len(mats)
tg = [t for t in mats if t.rows[1].cells[1].text.strip() != pc(DW["mobilenet_v2"]["E2E"]["acc"])]
td = [t for t in mats if t.rows[1].cells[1].text.strip() == pc(DW["mobilenet_v2"]["E2E"]["acc"])]
assert len(tg) == 1 and len(td) == 1
for row in td[0].rows[1:]:                                                    # DeepWeeds: check only
    b = ROWS[row.cells[0].text.strip()]
    vals = [pc(DW[b]["E2E"]["acc"])] + [pc(DW[b][c]["acc"]) for c in COLS.values()]
    assert [c.text.strip() for c in row.cells[1:]] == vals, b
for row in tg[0].rows[1:]:                                                    # GBIF: replace
    b = ROWS[row.cells[0].text.strip()]
    acc = [pc(GW[b][c]["acc"]) for c in COLS.values()]
    best = max(acc, key=float)
    put(row.cells[1], pc(GW[b]["E2E"]["acc"]), bold=False)
    for j, v in enumerate(acc): put(row.cells[2 + j], v, bold=(v == best))

doc.save(OUT)
print("saved", OUT)
