"""
Tables of the statistical and sensitivity analysis (paper/analysis_stats.py -> paper/stats/stats.json).

    paper/.docenv/bin/python paper/build_stats_tables.py   ->  paper/Statistical_Analysis.docx
"""
import os, json
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(f"{ROOT}/paper/stats/stats.json"))
BB = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
      "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}
DS = [("dw9", "DeepWeeds"), ("invasive_field", "GBIF-Invasive-Field")]
CAT = {"improvement": "↑ improvement", "decrease": "↓ decrease", "no effect": "– no effect"}

doc = Document()
sec = doc.sections[0]; sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = sec.page_height, sec.page_width
sec.left_margin = sec.right_margin = Cm(1.5)
doc.styles["Normal"].font.name = "Arial"; doc.styles["Normal"].font.size = Pt(10)

pc = lambda x: f"{100 * x:.2f}"
sd = lambda x: f"{100 * x:+.2f}"
rng = lambda c, f=sd: f"[{f(c[0])}, {f(c[1])}]"


def table(title, header, rows, bold=(), note=None, size=8.5):
    doc.add_heading(title, 2)
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; r = cells[j].paragraphs[0].add_run(v); r.bold = (i, j) in bold
            if j: cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs: r.font.size = Pt(size)
    if note: doc.add_paragraph(note).runs[0].font.size = Pt(8)
    else: doc.add_paragraph()


doc.add_heading("Statistical and sensitivity analysis", 0)
doc.add_paragraph("Test-set results with 95% bootstrap confidence intervals (2,000 resamples of the test images, paired "
                  "across all models of a dataset). Accuracy in %, differences in percentage points (pp). Computed from "
                  "saved predictions, features and weights; no model was retrained (paper/analysis_stats.py).")

# 1. base networks
rows = []
for b, name in BB.items():
    row = [name]
    for d, _ in DS:
        R = S[d]; e = R["models"][b]["E2E"]; v = R["backbone_vs_best"][b]
        row += [f"{pc(e['acc'])} {rng(e['acc_ci'], pc)}", f"{e['f1']:.3f}",
                "best" if b == R["best_backbone"] else f"{sd(v['diff'])} {rng(v['ci'])}", pc(R["e2e_train_acc"][b])]
    rows.append(row)
table("Table 1. CNN alone (E2E): test accuracy with 95% CI, difference from the most accurate backbone, and "
      "training-set accuracy",
      ["Model", "DeepWeeds acc.", "Macro-F1", "vs best (pp)", "Train acc.", "GBIF acc.", "Macro-F1", "vs best (pp)",
       "Train acc."], rows,
      note="'vs best': paired bootstrap CI of the accuracy difference from the most accurate backbone (RegNetY-32GF on "
           "both datasets); an interval excluding zero means the backbone is reliably less accurate. Train acc.: the "
           "fine-tuned network's own output layer applied to the training images.")

# 2. classifier mean gains
rows = []
for h in H12:
    row = [h]
    for d, _ in DS:
        c = S[d]["classifier_mean_delta"][h]
        row += [f"{sd(c['d_acc'])} {rng(c['d_acc_ci'])}", CAT[c["category"]], f"{c['d_f1'] * 100:+.2f}",
                f"{c['sig_better']} / {c['sig_worse']}"]
    row.append("Yes" if S["rq3"]["direction_agreement"][h] else "No")
    rows.append(row)
table("Table 2. Effect of each classifier: mean gain over the CNN alone, averaged over the six backbones (RQ2)",
      ["Classifier", "DeepWeeds mean Δ acc. [95% CI]", "Direction", "Δ macro-F1 (×100)", "Holm-sig. better / worse",
       "GBIF mean Δ acc. [95% CI]", "Direction", "Δ macro-F1 (×100)", "Holm-sig. better / worse", "Same direction"],
      rows, note="Direction: ↑ if the paired 95% CI of the mean gain lies above zero, ↓ if below, – if it includes zero. "
                 "Holm-sig.: number of the six backbones on which the exact McNemar test of hybrid vs CNN alone is "
                 "significant after Holm correction over all 72 comparisons of the dataset (α = 0.05).")

# 3-4. per-model gain matrices
for d, label in DS:
    rows, bold = [], set()
    for i, (b, name) in enumerate(BB.items()):
        M = S[d]["models"][b]; row = [name, pc(M["E2E"]["acc"])]
        for j, h in enumerate(H12):
            m = M[h]; row.append(f"{sd(m['d_acc'])}{'*' if m['p_holm'] < 0.05 else ''}")
            if m["p_holm"] < 0.05: bold.add((i, j + 2))
        rows.append(row)
    table(f"Table {3 if d == 'dw9' else 4}. {label}: gain of each hybrid over its CNN alone (pp)",
          ["Model", "E2E acc."] + [SHORT.get(h, h) for h in H12], rows, bold,
          note="* and bold: exact McNemar test significant after Holm correction over the 72 comparisons (α = 0.05).")

# 5. RQ3
Q = S["rq3"]
table("Table 5. Consistency between DeepWeeds and GBIF-Invasive-Field (RQ3)",
      ["Criterion", "Rule", "Result", "Met?"], [
    ["(i) Backbone ranking", "Spearman's ρ of the six E2E accuracies > 0.83 (P < 0.05, n = 6)",
     f"ρ = {Q['spearman_rho']:.3f} (95% CI {Q['rho_ci'][0]:.2f} to {Q['rho_ci'][1]:.2f}); best backbone: "
     f"{BB[Q['best_backbone']['dw9']]} on both", "Yes" if Q["criterion_i"] else "No"],
    ["(ii) Direction of classifier effects", "Same direction (↑ / ↓ / –) of the mean gain on both datasets",
     f"{Q['criterion_ii_n']} of 12 classifiers: " + ", ".join(h for h in H12 if Q["direction_agreement"][h]),
     f"{Q['criterion_ii_n']}/12"],
    ["(iii) Best classifier", "Largest mean gain is the same classifier",
     f"DeepWeeds: {Q['best_classifier']['dw9']}; GBIF: {Q['best_classifier']['invasive_field']}",
     "Yes" if Q["criterion_iii"] else "No"],
], note="ρ = 0.886 (Σd² = 4) is the smallest value significant at α = 0.05 for n = 6: the two rankings differ by two "
        "swaps of adjacent backbones. The bootstrap interval is wide because only six backbones are ranked.")

# 6. sensitivity
rows = []
for h in H12:
    row = [h]
    for d, _ in DS:
        full = S[d]["classifier_mean_delta"][h]; s = S[d].get("sensitivity", {}).get("classifier_mean_delta", {}).get(h)
        row += [sd(full["d_acc"]), f"{sd(s['d_acc'])} {CAT[s['category']][0]}" if s else "running",
                ("Yes" if s["category"] == full["category"] else "No") if s else "–"]
    rows.append(row)
ex = {d: S[d].get("sensitivity", {}).get("excluded") for d, _ in DS}
table("Table 6. Sensitivity analysis: mean gain after removing flagged test images",
      ["Classifier", "DeepWeeds: all", f"DeepWeeds: without {ex['dw9']} flagged" if ex["dw9"] else "DeepWeeds: screened",
       "Same direction", "GBIF: all", f"GBIF: without {ex['invasive_field']} flagged", "Same direction"], rows,
      note="Flagged: test images with a near-copy (DINOv2, cosine > 0.95) in the training or validation set; for GBIF "
           "also the survey-site images of the USFWS dataset.")
rows = []
for b, name in BB.items():
    row = [name]
    for d, _ in DS:
        s = S[d].get("sensitivity")
        row += [pc(S[d]["models"][b]["E2E"]["acc"]), pc(s["models"][b]["E2E"]["acc"]) if s else "running"]
    rows.append(row)
table("Table 7. Sensitivity analysis: CNN-alone accuracy before and after removing flagged test images",
      ["Model", "DeepWeeds: all", "DeepWeeds: without flagged", "GBIF: all", "GBIF: without flagged"], rows)

out = f"{ROOT}/paper/Statistical_Analysis.docx"
doc.save(out); print("saved", out)
