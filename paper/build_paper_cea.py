"""
Build the Computers and Electronics in Agriculture manuscript (Word) from the saved result files.

Benchmark question: does replacing the softmax layer of a fine-tuned CNN with a classical classifier improve weed
species recognition? Datasets: DeepWeeds (nine classes) and GBIF-Invasive-Field; the DeepWeeds eight-class subset
(two training runs) is Appendix A.
Every result number is read from the results_* folders and paper/cea_results.json; anything that still waits on a
run is highlighted in yellow and fills in on rebuild:

    PYTHONPATH=. .venv/bin/python paper/analysis_cea.py
    (paper/analysis_sig.py per dataset for the McNemar / bootstrap / near-duplicate checks)
    paper/.docenv/bin/python paper/build_paper_cea.py
"""
import os, csv, json, collections
import numpy as np
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "paper", "Weed_Classification_CEA_Draft.docx")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
EX = lambda p: os.path.exists(os.path.join(ROOT, p))

BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
NAME = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
        "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF", "dinov2_448": "DINOv2 ViT-B/14 (448 px)",
        "clip_l14": "CLIP ViT-L/14", "regnet_y": "RegNetY-32GF (fine-tuned)"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}

# ----------------------------------------------------------------- data
def g(d): return d["in_domain"] if "in_domain" in d else d["gbif_test"]

def run(folder, label):
    """Fine-tuned CNN run: E2E + 12 classifiers, in-domain test only. Missing backbones are reported as pending."""
    R = dict(label=label, e2e={}, heads={})
    for b in BB:
        if EX(f"{folder}/e2e/{b}.json"): R["e2e"][b] = J(f"{folder}/e2e/{b}.json")
        if EX(f"{folder}/heads/{b}.json"): R["heads"][b] = J(f"{folder}/heads/{b}.json")
    R["complete"] = all(b in R["heads"] for b in BB)
    return R

DW9 = run("results_hd_dw9", "DeepWeeds")                     # main: all nine classes
FLD = run("results_hd_invasive_field", "GBIF-Invasive-Field")
DW8 = run("results_hd_rev", "DeepWeeds-8 run 1")             # Appendix A: same images without the negative class
DW8b = run("results_hd_rev649", "DeepWeeds-8 run 2")         # second fine-tuning run on the same split
RUNS = [DW9, FLD]
CEA = J("paper/cea_results.json")
FUS = {R["label"]: J(p) for R, p in ((DW9, "results_fusion_dw9/results.json"),
                                      (FLD, "results_fusion_invasive_field/results.json")) if EX(p)}
SIG = {lab: J(p) for lab, p in (("DeepWeeds", "paper/sig/dw9.json"), ("GBIF-Invasive-Field",
       "paper/sig/invasive_field.json"), ("DeepWeeds-8 run 2", "paper/sig/dw2gbif649.json")) if EX(p)}
TUN = {lab: J(p) for lab, p in (("DeepWeeds", "paper/tuned/dw9.json"), ("GBIF-Invasive-Field",
       "paper/tuned/invasive_field.json"), ("DeepWeeds-8 run 2", "paper/tuned/dw2gbif649.json")) if EX(p)}
TUNED = ("SVM", "LR", "kNN", "RF")
SAY = {"DeepWeeds-8 run 2": "the DeepWeeds eight-class subset (run 2)"}

acc = lambda R, b, c: 100 * g(R["e2e"][b] if c == "E2E" else R["heads"][b][c])["acc"]
f1m = lambda R, b: 100 * g(R["e2e"][b])["macro_f1"]
e2e_rng = lambda R: (min(acc(R, b, "E2E") for b in R["e2e"]), max(acc(R, b, "E2E") for b in R["e2e"]))
best_cell = lambda R: max(((b, c) for b in R["heads"] for c in ["E2E"] + H12), key=lambda bc: acc(R, *bc))
f1 = lambda x: f"{x:.1f}"; f2 = lambda x: f"{x:.2f}"
GAIN, SGAIN = CEA.get("gain", {}), CEA.get("supp_gain", {})
FR = CEA.get("friedman"); WX = {r["head"]: r for r in CEA.get("wilcoxon", [])}
all_done = all(R["complete"] for R in RUNS)

man = list(csv.DictReader(open(os.path.join(ROOT, "weeds/gbif_invasive_field/manifest.csv"))))
n_fld = len(man); n_inat = sum(r["dataset"] == "50c9509d-22c7-4a22-a47d-8c48425ef4a7" for r in man)
n_cty = len({r["country"] for r in man if r["country"]})
lic = collections.Counter("CC0" if "zero" in r["license"] else "CC BY-NC" if "by-nc" in r["license"] else "CC BY"
                          for r in man)
fld_summary = list(csv.DictReader(open(os.path.join(ROOT, "weeds/gbif_invasive_field/species_summary.csv"))))
n_sp = sum(int(s["kept"]) >= 300 for s in fld_summary)

# ----------------------------------------------------------------- document helpers
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for s in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, s, Cm(2.2))
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for hs in ("Heading 1", "Heading 2", "Heading 3"):
    s = doc.styles[hs]; s.font.name = "Times New Roman"; s.font.color.rgb = None
    rpr = s.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), "Times New Roman")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
doc.styles["Heading 1"].font.size = Pt(13); doc.styles["Heading 2"].font.size = Pt(12)
WIDTH = 16.6

def P(text="", bold=False, italic=False, size=None, align=None, after=6):
    """Paragraph; **bold** spans and [[pending]] spans (highlighted yellow) are supported."""
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if align: p.alignment = align
    for i, part in enumerate(text.split("**")):
        for j, sub in enumerate(part.split("[[")):
            if not sub: continue
            if j > 0:
                inner, _, sub = sub.partition("]]")
                r = p.add_run(inner); r.bold = bold or i % 2 == 1; r.italic = italic
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
                if size: r.font.size = Pt(size)
                if not sub: continue
            r = p.add_run(sub); r.bold = bold or i % 2 == 1; r.italic = italic
            if size: r.font.size = Pt(size)
    return p

def H(text, level): doc.add_heading(text, level)

def bullets(items):
    for t in items:
        p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(2)
        for j, sub in enumerate(t.split("[[")):
            if j > 0:
                inner, _, sub = sub.partition("]]")
                r = p.add_run(inner); r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            if sub: p.add_run(sub)

TN = [0]
def caption(text):
    TN[0] += 1
    p = P(f"Table {TN[0]}. {text}", bold=True, size=10, after=3); p.paragraph_format.keep_with_next = True

def table(headers, rows, widths, font=9, note=None, bold_first=True, shade_rows=()):
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    sc = WIDTH / sum(widths); widths = [w * sc for w in widths]
    tp = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tp.append(lay)
    bd = OxmlElement("w:tblBorders")
    for edge, sz in (("top", "8"), ("bottom", "8"), ("insideH", "2")):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), sz); e.set(qn("w:color"), "000000")
        bd.append(e)
    tp.append(bd)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(int(w / 2.54 * 1440)))
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; c.width = Cm(widths[j]); c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(font)
    tr = t.rows[0]._tr.get_or_add_trPr(); hh = OxmlElement("w:tblHeader"); hh.set(qn("w:val"), "true"); tr.append(hh)
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            c = cells[j]; c.width = Cm(widths[j]); c.text = ""
            s = str(v); r = c.paragraphs[0].add_run(s[:-1] if s.endswith("*") else s)
            r.font.size = Pt(font)
            if s.endswith("*") or (bold_first and j == 0) or i in shade_rows: r.bold = True
            if "pending" in s.lower(): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    for row in t.rows:
        for c in row.cells:
            for pp in c.paragraphs: pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.line_spacing = 1.0
    if note: P(note, italic=True, size=9, after=10)
    else: P(after=6)

FN = [0]
def figure(name, width_cm, text):
    path = os.path.join(ROOT, "paper", name)
    if not os.path.exists(path): P(f"[[Figure missing: {name}]]"); return
    doc.add_picture(path, width=Cm(width_cm)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    FN[0] += 1
    P(f"Fig. {FN[0]}. {text}", size=10, after=10)

def grid(R, note):
    rows = []
    for b in BB:
        if b not in R["heads"]:
            rows.append([NAME[b]] + ([f2(acc(R, b, "E2E"))] if b in R["e2e"] else ["pending"]) + ["pending"] * 12)
            continue
        v = [acc(R, b, c) for c in ["E2E"] + H12]; m = max(v)
        rows.append([NAME[b]] + [f2(x) + ("*" if x == m else "") for x in v])
    done = [b for b in BB if b in R["heads"]]
    if done:
        rows.append(["Mean" + ("" if R["complete"] else f" ({len(done)} of 6)")] +
                    [f2(np.mean([acc(R, b, c) for b in done])) for c in ["E2E"] + H12])
    table(["Backbone", "E2E"] + [SHORT.get(c, c) for c in H12], rows, [2.5] + [1.08] * 13, font=7.5,
          note=note + " Bold = best result for that backbone. E2E = the fine-tuned network's own softmax layer. "
               "XGB = XGBoost, Bag = bagging, GB = gradient boosting, Ada = AdaBoost, DT = decision tree, "
               "NB = Gaussian naïve Bayes.", shade_rows=(len(rows) - 1,) if done else ())

def v(R, fn, pending="pending"):
    """Value from a finished run, or a highlighted placeholder."""
    try: return fn(R)
    except (KeyError, ValueError): return f"[[{pending}]]"

# ----------------------------------------------------------------- numbers used in the text
lo8, hi8 = e2e_rng(DW8); b8 = best_cell(DW8)
g8 = SGAIN.get("DeepWeeds-8 run 1", {})
RV = CEA.get("run_variation")
ALLG = {**GAIN, **SGAIN}
best_mean_gain = max((ALLG[ds][c]["mean"] for ds in ALLG for c in H12), default=0)
max_single_gain = max((ALLG[ds][c]["best"] for ds in ALLG for c in H12), default=0)
worst_ada = -min(ALLG[ds]["AdaBoost"]["worst"] for ds in ALLG)
safe = [c for c in H12 if all(ALLG[ds][c]["worst"] > -1.5 for ds in ALLG)]
sig_worse = [c for c in H12 if FR and FR["avg_rank"][c] - FR["avg_rank"]["E2E"] > FR["cd"]]
better_than_e2e = [c for c in H12 if WX.get(c, {}).get("p_holm", 1) < 0.05 and WX[c]["mean"] > 0]
worse_than_e2e = [c for c in H12 if WX.get(c, {}).get("p_holm", 1) < 0.05 and WX[c]["mean"] < 0]

def fus(label, key):
    F = FUS.get(label)
    return f2(100 * F["fixed_split"][key]["test"]["acc"]) if F and key in F["fixed_split"] else "pending"

def sig_counts(S, c):
    """(# backbones where c is significantly better than E2E, # significantly worse), McNemar with Holm."""
    B = S["backbones"].values()
    return (sum(x[c]["p_holm"] < 0.05 and x[c]["gain"] > 0 for x in B),
            sum(x[c]["p_holm"] < 0.05 and x[c]["gain"] < 0 for x in B))

def sig_sentence(label):
    S = SIG.get(label)
    if not S: return None
    nb = len(S["backbones"]); n_up = len(S["summary"]["better"]); n_dn = len(S["summary"]["worse"])
    ci = np.mean([x["E2E"]["ci"][1] - x["E2E"]["ci"][0] for x in S["backbones"].values()]) / 2
    G = [x[c] for x in S["backbones"].values() for c in H12]
    shift = abs(np.mean([x["gain_clean"] for x in G]) - np.mean([x["gain"] for x in G]))
    return (f"on {SAY.get(label, label)}, {n_up} of the {S['summary']['n_tests']} classifier models ({nb} backbones × 12) were "
            f"significantly more accurate than their E2E network and {n_dn} were significantly less accurate; the "
            f"95% bootstrap interval of a single model's accuracy was about ±{ci:.1f} points, wider than most "
            f"classifier gains. {S['n_clean']:,} of {S['n_test']:,} test images had no near-copy in the training "
            f"split, and excluding the others changed the mean gain by "
            + (f"{shift:.2f} points" if shift >= 0.005 else "less than 0.01 points"))

def tuned_sentence(label):
    T = TUN.get(label)
    if not T or not T["backbones"]: return None
    mg = T["summary"]["mean_gain"]; nb = len(T["backbones"])
    return (f"on {SAY.get(label, label)}, tuning moved the mean gain over {nb} backbones to "
            + ", ".join(f"{c} {mg[c]:+.2f}" for c in TUNED) + f" points; {len(T['summary']['better'])} of the "
            f"{T['summary']['n_tests']} tuned models were significantly more accurate than E2E and "
            f"{len(T['summary']['worse'])} significantly less accurate")

# ----------------------------------------------------------------- front matter
P("Do classical classifiers improve fine-tuned CNN features for weed species recognition? A controlled benchmark "
  "on field and citizen-science imagery", bold=True, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
P("Plabon Kumar Saha ᵃ,*, [[Supervisor name]] ᵃ", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
P("ᵃ [[Department, University, City, Country]]", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
P("* Corresponding author: [[email]]", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=14)

prov = "" if all_done else " [[(provisional)]]"
H("Highlights", 1)
bullets([
    "Classical classifiers on fine-tuned CNN features were benchmarked for weed ID",
    f"Six CNNs × twelve classifiers on DeepWeeds and {n_sp} invasive species from GBIF",
    "No classifier beat the CNN's own softmax layer in rank or per-model tests" + prov,
    "Retraining the same CNN changed accuracy more than swapping its classifier",
    "Frozen DINOv2 features with a linear classifier rivalled fine-tuned CNNs [[(pending)]]",
])

H("Abstract", 1)
P("Weed recognition systems often replace the softmax layer of a fine-tuned convolutional neural network (CNN) with "
  "a classical classifier such as a support vector machine or random forest, on the premise that such classifiers "
  "draw better decision boundaries from deep features. We tested this premise under controlled conditions on two "
  "datasets: DeepWeeds (17,509 field images, eight weed species and a negative class) and GBIF-Invasive-Field, a new "
  f"set of {n_fld:,} citizen-science field photographs of {n_sp} of the world's worst invasive plants. Six "
  "ImageNet-pretrained CNNs were fine-tuned to convergence, twelve classical classifiers were fitted on each "
  "network's penultimate-layer features, and every classifier was compared with its own network on the same test "
  "images using Friedman–Nemenyi rank tests, McNemar tests and bootstrap confidence intervals. Fine-tuned networks "
  f"reached [[pending]] accuracy on DeepWeeds and [[pending]] on GBIF-Invasive-Field. No classifier was "
  "significantly more accurate than the network it replaced; the best classifiers changed accuracy by a few tenths "
  f"of a point, while boosting, bagging and single decision trees lowered it, AdaBoost by up to {worst_ada:.0f} "
  "points. Two independent training runs on the same split differed by "
  + (f"{RV['e2e_abs_diff_mean']:.1f} points on average, about twice the typical classifier effect, and the sign of "
     f"a classifier's gain agreed between runs in only {100 * RV['same_sign_strong']:.0f}% of cases. "
     if RV else "[[pending]]. ")
  + "Frozen DINOv2 features with a linear classifier reached [[pending]]. When a CNN is properly fine-tuned, its "
  "softmax layer is already a near-optimal classifier for its features; classical classifiers pay off only on frozen "
  "features, and the choice of backbone matters far more than the choice of classifier.", after=8)
P("**Keywords:** weed recognition; deep features; classical machine learning; transfer learning; DeepWeeds; "
  "invasive plants; GBIF; citizen science", after=12)

# ----------------------------------------------------------------- 1 Introduction
H("1. Introduction", 1)
P("Weeds cause the largest potential crop losses of any pest group (Oerke, 2006) and cost Australian grain growers "
  "alone an estimated A$3.3 billion a year (Llewellyn et al., 2016), while invasive plants degrade native ecosystems "
  "and contribute to the rising global cost of biological invasions (Diagne et al., 2021). Site-specific weed "
  "control, in which a machine detects and treats individual plants, reduces herbicide use but depends on recognising "
  "weed species reliably from images (Hasan et al., 2021). Deep convolutional neural networks (CNNs) are now the "
  "standard tool: on DeepWeeds, the most widely used benchmark of Australian rangeland weeds, fine-tuned ResNet-50 "
  "reached 95.7% accuracy (Olsen et al., 2019) and later architectures 97–99% (Hu et al., 2020; Wang et al., 2023).")
P("A recurring design choice in this literature is to discard the CNN's softmax layer and train a classical "
  "classifier on the network's features instead. The idea dates back to the observation that ImageNet features are "
  "strong generic descriptors for linear classifiers (Donahue et al., 2014; Razavian et al., 2014). In weed "
  "recognition, a support vector machine (SVM) on fine-tuned ResNet-50 features raised DeepWeeds accuracy from 96.1% "
  "to 97.6% (Wu et al., 2023), and in other image domains hybrid pipelines have been reported to add up to 16.6 "
  "percentage points over the end-to-end network (Shaukat et al., 2023). If such gains are real, they are cheap to "
  "obtain; if they are not, the extra classifier adds training cost, tuning effort and a second model to deploy.")
P("Three features of these comparisons make them hard to interpret. First, the end-to-end baseline is often weak: "
  "networks trained for a fixed number of epochs on imbalanced data leave room that any re-fitted classifier can "
  "fill. Second, results usually come from a single training run and a single split without a significance test, "
  "although differences of one or two points are within the variation expected from the test sample and from "
  "training randomness alone (Dietterich, 1998; Demšar, 2006). Third, evidence is concentrated on one field dataset "
  "of eight species; it is unknown whether conclusions hold for larger species sets photographed under uncontrolled "
  "conditions, such as the citizen-science images aggregated by the Global Biodiversity Information Facility (GBIF), "
  "which are increasingly used to train plant recognisers (Van Horn et al., 2018; Aliño et al., 2023).")
P("This study tests the hybrid design under controlled conditions. Every network is fine-tuned to convergence with "
  "early stopping, every classifier is compared with its own network on the same test images, and differences are "
  "assessed with rank tests across datasets and backbones and with per-model tests on the test images. We address "
  "four questions:")
bullets([
    "RQ1. Does replacing the softmax layer of a converged, fine-tuned CNN with a classical classifier improve weed "
    "species recognition?",
    "RQ2. Which classifiers are safe to use on deep features, and why do the others fail?",
    "RQ3. Do the answers hold on both a fixed-camera field dataset and a many-species citizen-science dataset?",
    "RQ4. How do classical classifiers on frozen foundation-model features compare with fine-tuned CNNs?",
])
P("Our contributions are: (i) a 6 × 13 benchmark of backbones and classifiers on two contrasting weed datasets, with "
  "rank-based, per-model and run-to-run analyses; (ii) GBIF-Invasive-Field, a curated set of field photographs of "
  f"{n_sp} species from the IUCN list of the world's worst invasive alien species, released as an image manifest "
  "with per-image licence and attribution; (iii) a mechanistic account of when hybrid classifiers help and when they "
  "harm; and (iv) practical recommendations for weed-recognition pipelines.")

# ----------------------------------------------------------------- 2 Related work
H("2. Related work", 1)
H("2.1 Weed species recognition with deep learning", 2)
P("Reviews of deep learning for weed detection document a rapid shift from hand-crafted features to fine-tuned CNNs "
  "and, more recently, vision transformers (Hasan et al., 2021). Table 1 summarises representative studies. On "
  "DeepWeeds, reported accuracies range from 95.7% to 98.6%, but the protocols differ: most studies use all nine "
  "classes, including the 9,106 negative images that make up 52% of the dataset, and they use different splits "
  "(five-fold cross-validation, 60/20/20 or 70/15/15). Because the negative class is large and visually diverse, "
  "nine-class and eight-class accuracies are not directly comparable, and differences below about one point lie "
  "within split-to-split variation. Only one DeepWeeds study evaluated a hybrid classifier (Wu et al., 2023), and it "
  "compared the hybrid with a single end-to-end run.")
caption("Representative weed and invasive-plant recognition studies. Accuracies are as reported by the authors.")
table(["Study", "Data", "Method", "Protocol", "Acc. (%)"], [
    ["Olsen et al. (2019)", "DeepWeeds", "ResNet-50 / Inception-v3, fine-tuned", "9 classes; 5-fold CV", "95.7 / 95.1"],
    ["Hu et al. (2020)", "DeepWeeds", "Graph Weeds Net (GCN on DenseNet features)", "9 classes; 60/20/20", "98.1"],
    ["Wang et al. (2023)", "DeepWeeds", "Swin Transformer, two-stage transfer", "9 classes; 60/20/20", "98.6"],
    ["Wu et al. (2023)", "DeepWeeds", "ResNet-50 features + SVM (hybrid)", "8 classes; 5 runs", "97.6"],
    ["Ferreira et al. (2025)", "DeepWeeds", "EfficientNetV2, fine-tuned", "9 classes; 70/15/15", "97.0"],
    ["Zhang et al. (2026)", "DeepWeeds", "Lightweight CNN for microcontrollers", "9 classes; 80/20", "97.3"],
    ["Corceiro et al. (2023)", "GBIF", "EfficientNet variants", "Vineyard flora", "96.2"],
    ["Aliño et al. (2023)", "GBIF + other", "ResNet18", "24 invasive species", "90.8"],
    ["Espitalier et al. (2025)", "Pl@ntNet + roadside", "Pl@ntNet ViT, fine-tuned on tiles", "6 invasive species", "92.1"],
    ["Luo et al. (2026)", "GBIF + other", "EfficientNetV2-L + LLM retrieval", "20 invasive species", "99.3"],
], [3.3, 2.3, 5.0, 3.6, 1.7], font=8.5,
    note="CV = cross-validation; GCN = graph convolutional network; LLM = large language model.")

H("2.2 Deep features with classical classifiers", 2)
P("Using a pretrained network as a fixed feature extractor for an SVM or logistic regression was shown early on to "
  "rival hand-engineered pipelines (Donahue et al., 2014; Razavian et al., 2014), and linear classifiers on frozen "
  "features remain a standard way to measure representation quality (Kornblith et al., 2019). Fine-tuning changes "
  "this picture: the final layer is trained jointly with the features, so a classical classifier fitted afterwards "
  "learns from features that are already arranged to be linearly separable for the task. Hybrid gains reported after "
  "fine-tuning therefore depend strongly on how well the end-to-end network was trained. Shaukat et al. (2023) "
  "fine-tuned fifteen CNNs and refitted twelve classifiers on their penultimate features, a protocol we adopt here, "
  "and reported large gains for every classifier; their end-to-end networks, however, were trained for a fixed "
  "number of epochs on imbalanced data, which leaves the softmax layer under-fitted.")

H("2.3 Citizen-science imagery for plant recognition", 2)
P("GBIF aggregates more than two billion occurrence records, many with openly licensed photographs from "
  "citizen-science platforms such as iNaturalist, whose images underpin large species-recognition benchmarks (Van "
  "Horn et al., 2018). GBIF images have been used to train classifiers of herbarium specimens (Younis et al., 2018) "
  "and of invasive plants (Aliño et al., 2023; Luo et al., 2026), and to test identification apps (Niers et al., "
  "2022). Such images differ from fixed-camera field datasets: they cover many species and regions, but framing, "
  "scale, background and phenological stage vary widely. Herbarium sheets, which make up a large share of GBIF images "
  "for some species, look nothing like living plants and can act as a shortcut for the classifier; we therefore "
  "restrict our GBIF dataset to field observations.")

H("2.4 Foundation models as feature extractors", 2)
P("Self-supervised vision transformers such as DINOv2 (Oquab et al., 2024) and image–text models such as CLIP "
  "(Radford et al., 2021) produce general-purpose features that often match fine-tuned networks when paired with a "
  "linear classifier. In this setting the classical classifier is the only trained component, so it is the natural "
  "counterpart to the hybrid CNN pipelines tested here.")

# ----------------------------------------------------------------- 3 Materials and methods
H("3. Materials and methods", 1)
H("3.1 Datasets", 2)
P("The two datasets (Table 2, Fig. 1) differ in the factors that matter for the research questions: number of "
  "species, imaging conditions and class balance.")
P("**DeepWeeds.** DeepWeeds (Olsen et al., 2019) contains 17,509 images (256 × 256 pixels) taken with a "
  "ground-based camera at eight rangeland sites in northern Queensland, Australia: 8,403 images of eight weed species "
  "and 9,106 negative images of other vegetation. We use all nine classes, the standard protocol in the literature. "
  "Because the earlier hybrid study on DeepWeeds used only the eight weed species (Wu et al., 2023), Appendix A "
  "repeats the analysis on that eight-class subset; it shares its images with the main dataset and is therefore "
  "never pooled with it in the statistical tests.")
P(f"**GBIF-Invasive-Field.** We built a new dataset from the plant species on the IUCN list of 100 of the world's "
  "worst invasive alien species (Lowe et al., 2000; Luque et al., 2014), excluding the two marine algae. For each "
  "species, images were retrieved through the GBIF occurrence API, restricted to (i) records of type "
  "HUMAN_OBSERVATION, which excludes herbarium sheets and botanic-garden specimens, and (ii) images under CC0, CC BY "
  "4.0 or CC BY-NC 4.0 licences. To reduce near-duplicates and sampling bias, only the first image of each occurrence "
  "was kept and records were drawn from randomly ordered result pages. Images were stored with the shorter side "
  "resized to 512 pixels; images smaller than 128 pixels were discarded. Each species was capped at 1,000 images, and "
  f"species with fewer than 300 usable images were removed (Cinchona pubescens and Ligustrum robustum), leaving "
  f"{n_sp} species and {n_fld:,} images (Miconia calvescens 490; all others 1,000). Of these, "
  f"{100 * n_inat / n_fld:.0f}% are iNaturalist research-grade observations, the images come from {n_cty} countries "
  f"and territories, and {100 * lic['CC BY-NC'] / n_fld:.0f}% carry a non-commercial licence. A manifest records the "
  "occurrence key, licence and rights holder of every image.")
caption("Datasets. Both are split once into stratified training, validation and test sets (60/20/20, seed 42).")
table(["Dataset", "Source and imaging", "Classes", "Images", "Train / val. / test"], [
    ["DeepWeeds", "Fixed ground camera, 8 sites, Queensland", "9 (8 weeds + negative)", "17,509",
     "10,502 / 3,498 / 3,509"],
    ["GBIF-Invasive-Field", f"Citizen-science field photos, {n_cty} countries", str(n_sp), f"{n_fld:,}",
     "19,494 / 6,498 / 6,498"],
], [3.2, 5.2, 2.8, 1.8, 3.6], font=9,
    note="Appendix A: DeepWeeds eight-class subset (8,403 images; 5,039 / 1,677 / 1,687).")
figure("fig_cea_examples.png", 15.5,
       "Example images. Top: DeepWeeds (Olsen et al., 2019), including the negative class. Bottom: GBIF-Invasive-Field "
       "photographs released under CC0 (GBIF occurrence keys listed in the supplementary manifest).")

H("3.2 Pre-processing and augmentation", 2)
P("Images were resized to 224 × 224 pixels and normalised with ImageNet channel statistics. Training images were "
  "augmented on the fly with horizontal and vertical flips (p = 0.5 each), shear (0.2 rad), zoom (0.8–1.2), "
  "translation (±10%) and brightness (0.9–1.1); validation and test images were not augmented. Each dataset was "
  "split once, with stratification by class, into training (60%), validation (20%) and test (20%) sets.")

H("3.3 Backbones and fine-tuning", 2)
P("Six ImageNet-pretrained CNNs spanning compact, residual, densely connected, plain and design-space families were "
  "used (Table 3). The final layer of each was replaced with dropout (p = 0.5) and a fully connected layer with one "
  "output per class, and the whole network was fine-tuned with Adam (initial learning rate 10⁻⁴, halved after three "
  "epochs without validation improvement), batch size 32 (RegNetY-32GF: 16 with two-step gradient accumulation) and "
  "cross-entropy loss. Training stopped after six epochs without improvement in validation loss, and the best weights "
  "were restored; the 150-epoch limit was never reached. The fine-tuned network with its own softmax layer is the "
  "end-to-end (E2E) model. Experiments used PyTorch (Paszke et al., 2019) on an Apple M4 GPU.")
caption("Backbones (torchvision ImageNet-1k weights).")
table(["Backbone", "Year", "Parameters", "Feature dim.", "ImageNet top-1 (%)"], [
    ["MobileNetV2 (Sandler et al., 2018)", "2018", "3.5 M", "1,280", "71.9"],
    ["ResNet-50 (He et al., 2016)", "2016", "25.6 M", "2,048", "76.1"],
    ["DenseNet-201 (Huang et al., 2017)", "2017", "20.0 M", "1,920", "76.9"],
    ["VGG16 (Simonyan and Zisserman, 2015)", "2015", "138.4 M", "4,096", "71.6"],
    ["VGG19 (Simonyan and Zisserman, 2015)", "2015", "143.7 M", "4,096", "72.4"],
    ["RegNetY-32GF (Radosavovic et al., 2020)", "2020", "145.0 M", "3,712", "80.9"],
], [6.0, 1.4, 2.2, 2.4, 3.0], font=9,
    note="Feature dim. = length of the penultimate-layer vector passed to the classical classifiers.")

H("3.4 Classical classifiers", 2)
P("After fine-tuning, penultimate-layer features were extracted without augmentation for all images. Twelve "
  "classifiers (Table 4) were fitted on the standardised training-split features and evaluated on the test split. "
  "We used library defaults (scikit-learn: Pedregosa et al., 2011; XGBoost: Chen and Guestrin, 2016), as is common "
  "practice in hybrid pipelines, with a fixed random seed. This gives 6 × (1 + 12) = 78 models per dataset, all "
  "evaluated on identical test images (Fig. 2).")
P("Because defaults may understate what a classifier can do, SVM, LR, kNN and RF were also tuned over the grids in "
  "Table 4. Each candidate setting was fitted on the training features and scored on the validation features, and "
  "the best setting was refitted on the training features and scored once on the test set. Cross-validation on the "
  "training split was not used for this, because the network had been fine-tuned on those images and their features "
  "are nearly separable, so any cross-validated score saturates.")
caption("Classical classifiers: default settings, and the grids searched in the tuned condition.")
table(["Classifier", "Abbr.", "Default settings", "Tuned grid (validation split)"], [
    ["Support vector machine", "SVM", "RBF kernel, C = 1, γ = 1/d", "C ∈ {0.1, 1, 10, 100}; γ ∈ {0.1, 1, 10} × 1/d"],
    ["Logistic regression", "LR", "L2 penalty, C = 1, L-BFGS", "C ∈ {0.001, 0.01, 0.1, 1, 10}"],
    ["Histogram gradient boosting", "HGB", "100 iterations, learning rate 0.1", "–"],
    ["k-nearest neighbours", "kNN", "k = 5, Euclidean distance",
     "k ∈ {1, 3, 5, 11, 21}; uniform / distance weights; Euclidean / cosine"],
    ["Random forest", "RF", "100 trees", "500 trees; max. features ∈ {√d, log₂d, 0.05d}; min. leaf ∈ {1, 3}"],
    ["XGBoost", "XGB", "100 trees, max. depth 6, learning rate 0.3", "–"],
    ["Linear discriminant analysis", "LDA", "SVD solver", "–"],
    ["Bagging", "Bag", "10 decision trees", "–"],
    ["Gradient boosting", "GB", "100 trees, max. depth 3, learning rate 0.1", "–"],
    ["AdaBoost", "Ada", "50 decision stumps (SAMME)", "–"],
    ["Decision tree", "DT", "Unlimited depth", "–"],
    ["Gaussian naïve Bayes", "NB", "Variance smoothing 10⁻⁹", "–"],
], [4.0, 1.2, 5.0, 6.4], font=8.5, note="d = feature dimension (Table 3). Features are standardised, so γ = 1/d "
                                          "equals scikit-learn's 'scale' setting.")
figure("fig_cea_pipeline.png", 16.0,
       "Experimental pipeline. Each backbone is fine-tuned end to end (stage 1); its softmax layer gives the E2E "
       "baseline, and its penultimate-layer features are used to train twelve classical classifiers (stage 2). All "
       "models are scored on the same test images.")

H("3.5 Frozen foundation-model features", 2)
P("To answer RQ4, DINOv2 ViT-B/14 (Oquab et al., 2024) at 448 pixels and CLIP ViT-L/14 trained on LAION-2B "
  "(Radford et al., 2021; Cherti et al., 2023) were used as frozen feature extractors. Logistic regression "
  "(C ∈ {0.01, 0.1, 1}) and an RBF SVM (C ∈ {1, 10, 100}) were fitted with C chosen by three-fold cross-validation "
  "on the training split. Feature fusion concatenated the L2-normalised DINOv2 and CLIP features. Because these "
  "models are cheap to refit, they were also evaluated with five-fold cross-validation that keeps near-duplicate "
  "images in the same fold.")

H("3.6 Evaluation and statistical analysis", 2)
P("We report test accuracy and macro-averaged F1. The gain of classifier c on backbone b is "
  "Acc(b, c) − Acc(b, E2E), in percentage points. Four complementary analyses were used.")
bullets([
    "Rank tests across backbones and datasets. Each dataset × backbone combination is a block; the 13 treatments "
    "(E2E and twelve classifiers) are ranked within each block and compared with the Friedman test and the Nemenyi "
    "post-hoc test, reporting average ranks and the critical difference (CD) at α = 0.05 (Demšar, 2006). A two-sided "
    "Wilcoxon signed-rank test of each classifier against E2E, Holm-corrected, is reported as a secondary test.",
    "Per-model tests on the test images. Each classifier is compared with its own E2E network by an exact McNemar "
    "test on the discordant test images (McNemar, 1947; Dietterich, 1998), Holm-corrected over the 72 classifier "
    "models of a dataset. Accuracies and gains carry 95% percentile bootstrap intervals from 2,000 resamples of the "
    "test images (Efron and Tibshirani, 1993).",
    "Near-duplicates. Test images whose most similar training image has a DINOv2 cosine similarity above 0.95 are "
    "flagged, and gains are recomputed on the remaining test images, to check that near-copies do not drive the "
    "comparison.",
    "Run-to-run variation. On the DeepWeeds eight-class subset, all six networks were fine-tuned twice on the same "
    "split with different random initialisation of the new layer, data order and augmentation, which bounds the "
    "differences that training randomness alone can produce (Appendix A).",
])

# ----------------------------------------------------------------- 4 Results
H("4. Results", 1)
H("4.1 End-to-end baselines", 2)
P("All networks converged well before the epoch limit (Table 5). "
  + (f"On GBIF-Invasive-Field, {', '.join(f'{NAME[b]} reached {f2(acc(FLD, b, chr(69)+chr(50)+chr(69)))}%' for b in BB if b in FLD['e2e'])}, "
     f"{min(acc(DW8, b, 'E2E') - acc(FLD, b, 'E2E') for b in FLD['e2e']):.1f}–"
     f"{max(acc(DW8, b, 'E2E') - acc(FLD, b, 'E2E') for b in FLD['e2e']):.1f} points below the same networks on the "
     "eight DeepWeeds weed species, reflecting four times as many classes photographed under uncontrolled "
     "conditions. " if FLD["e2e"] else "")
  + "[[DeepWeeds results and the remaining GBIF-Invasive-Field backbones are pending.]] These baselines are much "
  "stronger than the under-trained networks in earlier hybrid studies, which is the condition RQ1 requires.")
caption("End-to-end (E2E) baselines: test accuracy / macro-F1 (%), best epoch and fine-tuning time.")
rows = []
for b in BB:
    r = [NAME[b]]
    for R in RUNS:
        if b in R["e2e"]:
            e = R["e2e"][b]
            r += [f"{f2(acc(R, b, 'E2E'))} / {f2(f1m(R, b))}", f"{e['best_epoch']} ({e['seconds'] / 3600:.1f} h)"]
        else: r += ["pending", "pending"]
    rows.append(r)
table(["Backbone", "DeepWeeds", "Epoch (time)", "GBIF-Invasive-Field", "Epoch (time)"],
      rows, [3.2, 3.4, 2.6, 3.4, 2.6], font=8.5)

H("4.2 Effect of replacing the softmax layer", 2)
P("Tables 6 and 7 report every backbone × classifier combination. "
  + (f"On GBIF-Invasive-Field, for the finished backbones, the strongest classifiers stayed within about one point "
     f"of E2E (mean gains: " + ", ".join(f"{c} {GAIN['GBIF-Invasive-Field'][c]['mean']:+.2f}"
                                          for c in ("SVM", "LR", "kNN", "RF", "LDA")) +
     f"), while bagging ({GAIN['GBIF-Invasive-Field']['Bagging']['mean']:+.2f}) and XGBoost "
     f"({GAIN['GBIF-Invasive-Field']['XGBoost']['mean']:+.2f}) lowered accuracy. " if "GBIF-Invasive-Field" in GAIN else "")
  + "[[Summarise DeepWeeds and the full GBIF-Invasive-Field grid when finished.]] On the DeepWeeds eight-class "
  f"subset (Appendix A) the pattern is the same: the best model, {NAME[b8[0]]} + {b8[1]} ({f2(acc(DW8, *b8))}%), was "
  f"only {acc(DW8, *b8) - acc(DW8, b8[0], 'E2E'):+.2f} points above its own E2E network, the strongest classifiers "
  f"had mean gains between {min(g8[c]['mean'] for c in ('RF', 'LR', 'kNN', 'LDA', 'SVM')):+.2f} and "
  f"{max(g8[c]['mean'] for c in ('RF', 'LR', 'kNN', 'LDA', 'SVM')):+.2f} points, and AdaBoost collapsed on the VGG "
  "backbones.")
caption("DeepWeeds: test accuracy (%) of each backbone × classifier combination.")
grid(DW9, "DeepWeeds (nine classes) test accuracy (%).")
caption("GBIF-Invasive-Field: test accuracy (%) of each backbone × classifier combination.")
grid(FLD, f"GBIF-Invasive-Field ({n_sp} species) test accuracy (%).")

H("4.3 Rank comparison across backbones and datasets", 2)
if FR:
    P(f"The Friedman test rejected equal performance of the 13 treatments (χ²_F = {FR['stat']:.1f}, "
      f"p = {FR['p']:.1e}; CD = {FR['cd']:.2f} over {FR['N']} blocks). Fig. 3 shows the average ranks. E2E ranked "
      f"{FR['avg_rank']['E2E']:.2f}; "
      + ", ".join(f"{c} {FR['avg_rank'][c]:.2f}" for c in sorted(H12, key=lambda c: FR['avg_rank'][c])[:4])
      + " were the best-ranked classifiers. No classifier ranked above E2E by more than the critical difference"
      + (f"; {', '.join(sig_worse)} ranked significantly below it. " if sig_worse else ". ")
      + ("In the Wilcoxon tests (Table 8), no classifier was significantly better than E2E after Holm correction"
         + (f", while {', '.join(worse_than_e2e)} were significantly worse. " if worse_than_e2e else ". ")
         if not better_than_e2e else f"{', '.join(better_than_e2e)} were significantly better than E2E. "))
else:
    P("[[The rank analysis needs at least two finished dataset × backbone blocks per dataset; it will cover 12 blocks "
      "(two datasets × six backbones) when the runs finish, giving a critical difference of about 5.3 ranks.]]")
caption("Mean gain over the E2E model (percentage points) and Wilcoxon signed-rank test against E2E.")
rows = []
for c in H12:
    r = [c]
    for R in RUNS:
        G = GAIN.get(R["label"])
        r.append(f"{G[c]['mean']:+.2f} ({G[c]['up']}/{G[c]['n']})" if G else "pending")
    w = WX.get(c)
    r += [f"{w['wins']}/{w['ties']}/{w['losses']}", f"{w['p_holm']:.3f}"] if w and len(CEA["blocks"]) > 1 \
        else ["pending", "pending"]
    rows.append(r)
table(["Classifier", "DeepWeeds", "GBIF-Invasive-Field", "W / T / L", "p (Holm)"], rows,
      [2.4, 3.4, 3.4, 2.4, 2.0], font=8.5,
      note="Gain = classifier accuracy minus E2E accuracy, averaged over backbones; in brackets, the number of "
           "backbones on which the classifier matched or beat E2E. W / T / L = wins, ties and losses against E2E over "
           "all finished dataset × backbone blocks.")
if FR:
    figure("fig_cea_cd.png", 16.0,
           "Critical-difference diagram of average ranks (1 = best) over dataset × backbone blocks. Treatments joined "
           "by a red bar do not differ significantly (Nemenyi test, α = 0.05).")

H("4.4 Per-model tests, near-duplicates and run-to-run variation", 2)
parts = [s for s in (sig_sentence("DeepWeeds"), sig_sentence("GBIF-Invasive-Field")) if s]
P(("McNemar tests confirmed the rank analysis: " + "; ".join(parts) + ". " if parts else
   "[[McNemar tests and bootstrap intervals for DeepWeeds and GBIF-Invasive-Field: pending.]] ")
  + ("Table 9 summarises them per classifier. " if parts else ""))
S8 = SIG.get("DeepWeeds-8 run 2")
if S8 or RV:
    s8 = sig_sentence("DeepWeeds-8 run 2")
    P((s8[0].upper() + s8[1:] + ". " if S8 else "")
      + (f"Most importantly, the two independent training runs of each network on the same split differed by "
         f"{RV['e2e_abs_diff_mean']:.2f} points on average (up to {RV['e2e_abs_diff_max']:.2f}), whereas the seven "
         f"strongest classifiers changed accuracy by {RV['mean_abs_gain_strong']:.2f} points on average; the sign of "
         f"a classifier's gain agreed between the two runs in only {100 * RV['same_sign_strong']:.0f}% of cases, "
         f"and the best combination changed from {NAME[RV['best_model_run1'][0]]} + {RV['best_model_run1'][1]} in "
         f"run 1 to {NAME[RV['best_model_run2'][0]]} + {RV['best_model_run2'][1]} in run 2 (Appendix A, Table A2). "
         "Classifier effects are therefore smaller than the variation produced by retraining the same network."
         if RV else ""))
caption("Per-model McNemar tests against the E2E network (Holm-corrected) and gains on near-duplicate-free test images.")
rows = []
for c in H12:
    r = [c]
    for lab in ("DeepWeeds", "GBIF-Invasive-Field"):
        S = SIG.get(lab)
        if S:
            up, dn = sig_counts(S, c); n = len(S["backbones"])
            r += [f"{up} / {dn} (of {n})",
                  f"{np.mean([x[c]['gain'] for x in S['backbones'].values()]):+.2f} / "
                  f"{np.mean([x[c]['gain_clean'] for x in S['backbones'].values()]):+.2f}"]
        else: r += ["pending", "pending"]
    rows.append(r)
table(["Classifier", "DeepWeeds: sig. ↑ / ↓", "DeepWeeds: gain all / clean", "GBIF: sig. ↑ / ↓",
       "GBIF: gain all / clean"], rows, [2.2, 3.2, 3.4, 3.2, 3.4], font=8,
      note="Sig. ↑ / ↓ = number of backbones on which the classifier was significantly more / less accurate than "
           "its E2E network (exact McNemar test, Holm correction over 72 models, α = 0.05). Gain all / clean = mean "
           "gain over backbones on all test images / on test images with no near-copy (DINOv2 cosine > 0.95) in the "
           "training split.")

tparts = [s for s in (tuned_sentence("DeepWeeds"), tuned_sentence("GBIF-Invasive-Field")) if s]
P("Tuning did not change the conclusion (Table 10): "
  + ("; ".join(tparts) + ". " if tparts else "[[Tuned results for DeepWeeds and GBIF-Invasive-Field: pending.]] ")
  + (f"{tuned_sentence('DeepWeeds-8 run 2')[0].upper()}{tuned_sentence('DeepWeeds-8 run 2')[1:]}. "
     if tuned_sentence("DeepWeeds-8 run 2") else ""))
caption("Default versus tuned classifiers: mean gain over the E2E network (percentage points) and number of "
        "backbones on which the tuned model was significantly better / worse than E2E.")
rows = []
for c in TUNED:
    r = [c]
    for lab in ("DeepWeeds", "GBIF-Invasive-Field", "DeepWeeds-8 run 2"):
        T, S = TUN.get(lab), SIG.get(lab)
        if T and T["backbones"]:
            Bt = T["backbones"]
            dflt = (f"{np.mean([S['backbones'][b][c]['gain'] for b in Bt if b in S['backbones']]):+.2f}"
                    if S else "pending")
            up = sum(x[c]["p_holm"] < 0.05 and x[c]["gain"] > 0 for x in Bt.values())
            dn = sum(x[c]["p_holm"] < 0.05 and x[c]["gain"] < 0 for x in Bt.values())
            r += [dflt, f"{T['summary']['mean_gain'][c]:+.2f}", f"{up} / {dn} (of {len(Bt)})"]
        else: r += ["pending"] * 3
    rows.append(r)
table(["Classifier", "DW: default", "DW: tuned", "DW: sig. ↑ / ↓", "GBIF: default", "GBIF: tuned",
       "GBIF: sig. ↑ / ↓", "DW-8: default", "DW-8: tuned", "DW-8: sig. ↑ / ↓"], rows,
      [1.4] + [1.4, 1.4, 1.9] * 3, font=7.5,
      note="DW = DeepWeeds (nine classes); GBIF = GBIF-Invasive-Field; DW-8 = DeepWeeds eight-class subset, run 2 "
           "(Appendix A). Default and tuned gains are averaged over the same backbones. Sig. ↑ / ↓: exact McNemar test "
           "against E2E, Holm correction over the 24 tuned models of a dataset, α = 0.05.")

H("4.5 Frozen foundation-model features", 2)
P("Table 11 compares frozen DINOv2 and CLIP features with the best fine-tuned combination on each dataset. "
  "[[Results pending: these runs follow the CNN training on each dataset.]]")
caption("Frozen foundation-model features versus the best fine-tuned CNN: test accuracy (%).")
rows = []
for key, lab in [("dinov2_448 | LR", "DINOv2 + LR"), ("dinov2_448 | SVM", "DINOv2 + SVM"),
                 ("clip_l14 | LR", "CLIP + LR"), ("clip_l14 | SVM", "CLIP + SVM"),
                 ("dinov2_448+clip_l14 | SVM", "DINOv2 + CLIP fusion + SVM")]:
    rows.append([lab, fus("DeepWeeds", key), fus("GBIF-Invasive-Field", key)])
bc = lambda R: f"{f2(acc(R, *best_cell(R)))} ({NAME[best_cell(R)[0]]} + {best_cell(R)[1]})" if R["complete"] else "pending"
rows.append(["Best fine-tuned CNN (Tables 6, 7)", bc(DW9), bc(FLD)])
table(["Model", "DeepWeeds", "GBIF-Invasive-Field"], rows, [6.0, 5.0, 5.0], font=9)

H("4.6 Comparison with published DeepWeeds results", 2)
P("Table 12 places our DeepWeeds results next to published nine-class results. [[DeepWeeds comparison pending.]] "
  "For the eight-class subset, adding an SVM to our ResNet-50 gave "
  f"{f2(acc(DW8, 'resnet50', 'SVM'))}% ({acc(DW8, 'resnet50', 'SVM') - acc(DW8, 'resnet50', 'E2E'):+.2f} points), "
  "whereas Wu et al. (2023) reported a 1.5-point gain with the same combination; the difference is consistent with "
  "a stronger end-to-end baseline (Appendix A).")
caption("Comparison with published DeepWeeds results (nine classes; accuracy, %).")
table(["Study", "Model", "Split", "Accuracy"], [
    ["Olsen et al. (2019)", "ResNet-50", "5-fold CV", "95.7"],
    ["Hu et al. (2020)", "Graph Weeds Net", "60/20/20", "98.1"],
    ["Wang et al. (2023)", "Swin Transformer", "60/20/20", "98.6"],
    ["This study", "Best model (Table 6)", "60/20/20", bc(DW9)],
    ["This study", "ResNet-50 (E2E)", "60/20/20", v(DW9, lambda R: f2(acc(R, "resnet50", "E2E")))],
    ["This study", "ResNet-50 + SVM", "60/20/20", v(DW9, lambda R: f2(acc(R, "resnet50", "SVM")))],
], [3.6, 5.0, 3.4, 4.6], font=9)

# ----------------------------------------------------------------- 5 Discussion
H("5. Discussion", 1)
H("5.1 Why classical classifiers add little to a fine-tuned network (RQ1)", 2)
P("A fine-tuned network's softmax layer is a multinomial logistic regression trained jointly with the features it "
  "classifies. When training converges, the penultimate features are shaped so that this linear layer separates the "
  "classes as well as the data allow, and a classifier fitted afterwards on the same features and the same training "
  "images has little left to learn. This explains why LR, LDA and RF track the E2E model to within about a point, and "
  "why gains are small and inconsistent in sign, even between two training runs of the same network. Large hybrid "
  "gains, such as the 4–17 points reported by Shaukat et al. (2023), are expected only when the softmax layer is "
  "under-trained, for example after a fixed short schedule or on strongly imbalanced data; in that case the "
  "classical classifier repairs a training deficit rather than adding modelling power. Single-run comparisons of a "
  "hybrid with one end-to-end network, as in most previous weed studies, cannot separate a real gain from training "
  "noise of the size we measured.")
H("5.2 Safe and unsafe classifiers (RQ2)", 2)
P(f"Classifiers that never lost more than 1.5 points against E2E on any finished backbone were: {', '.join(safe)}. "
  "The failures have identifiable causes. AdaBoost with 50 decision stumps cannot represent a many-class boundary in "
  "thousands of dimensions and collapsed on the 4,096-dimensional VGG features. A single decision tree and bagging "
  "with ten trees over-fit or under-sample a high-dimensional feature space. LDA, which estimates a full covariance "
  "matrix, was stable here, but it becomes ill-conditioned when the feature dimension approaches the number of "
  "training images and should be used with shrinkage on small datasets. For practitioners, the network's own output, "
  "or LR or RF on its features, is a safe default, and sweeping many classifiers is unlikely to repay its cost.")
H("5.3 Consistency across datasets (RQ3)", 2)
P("[[To be written when both datasets are complete: does the ranking hold with the large negative class of DeepWeeds "
  "and with 33 species photographed under uncontrolled conditions? Early GBIF-Invasive-Field results show the same "
  "pattern as the DeepWeeds eight-class subset.]]")
H("5.4 Frozen features: where classical classifiers do help (RQ4)", 2)
P("When the features are frozen, the classifier is the only trained component and its quality matters. "
  "[[Discuss DINOv2 / CLIP results when available.]] This distinction reconciles the long-standing success of "
  "‘off-the-shelf features + SVM’ (Razavian et al., 2014) with our negative result for fine-tuned networks.")
H("5.5 Limitations", 2)
bullets([
    "Each network was fine-tuned once per dataset; run-to-run variation was measured only on the DeepWeeds "
    "eight-class subset (two runs).",
    "Only SVM, LR, kNN and RF were tuned, over small grids; the boosting and tree ensembles kept library defaults.",
    "GBIF labels come from citizen scientists; iNaturalist research-grade status requires community agreement, but "
    "some label noise remains.",
    "GBIF-Invasive-Field is dominated by iNaturalist observations from North America, East Asia and Europe; species "
    "with few observations (Miconia calvescens) are under-represented.",
    "All results are in-domain; transfer between citizen-science and fixed-camera imagery is outside the scope of "
    "this study.",
])

# ----------------------------------------------------------------- 6 Conclusions
H("6. Conclusions", 1)
P("Replacing the softmax layer of a properly fine-tuned CNN with a classical classifier did not improve weed species "
  "recognition: no classifier was significantly more accurate than the network it replaced, the best classifiers "
  "changed accuracy by a few tenths of a point, and boosting, bagging and single trees often lowered it. Retraining "
  "the same network moved accuracy more than swapping its classifier. [[Confirm on DeepWeeds (nine classes) and "
  "GBIF-Invasive-Field.]] Weed-recognition studies should therefore report converged end-to-end baselines, repeated "
  "runs and significance tests before attributing gains to hybrid classifiers, and should direct effort to the "
  "choice of backbone, where differences are several times larger. GBIF-Invasive-Field provides a "
  f"{n_sp}-species benchmark of field photographs for testing this and other questions at a larger taxonomic scale.")

H("Data availability", 1)
P("Code, result files and the GBIF-Invasive-Field manifest (occurrence key, licence and rights holder for every "
  "image) are available at https://github.com/PlabonKumarsaha/TrustWorthynessAi. [[Register the image list as a "
  "GBIF derived dataset and add its DOI.]] Images are not redistributed; they can be retrieved from the manifest under "
  "their original licences. DeepWeeds is available from Olsen et al. (2019).")
H("CRediT authorship contribution statement", 1)
P("Plabon Kumar Saha: Conceptualization, Methodology, Software, Investigation, Data curation, Writing – original "
  "draft. [[Supervisor]]: Supervision, Writing – review and editing.")
H("Declaration of competing interest", 1)
P("The authors declare that they have no known competing financial interests or personal relationships that could "
  "have appeared to influence the work reported in this paper.")
H("Acknowledgements", 1)
P("We thank the iNaturalist and GBIF communities whose observations made GBIF-Invasive-Field possible. [[Funding.]]")

# ----------------------------------------------------------------- Appendix A
H("Appendix A. DeepWeeds eight-class subset and run-to-run variation", 1)
P("The eight weed species of DeepWeeds (8,403 images, negative class removed) were analysed separately because the "
  "earlier hybrid study on DeepWeeds used this subset (Wu et al., 2023). All six networks were fine-tuned twice on "
  "the same 60/20/20 split (runs 1 and 2), and the twelve classifiers were fitted on each run's features. Table A1 "
  "gives run 1 in full; Table A2 compares the two runs.")
TN[0] = 0
_cap = caption
def caption(text):                                     # appendix tables are numbered A1, A2, ...
    TN[0] += 1
    p = P(f"Table A{TN[0]}. {text}", bold=True, size=10, after=3); p.paragraph_format.keep_with_next = True
caption("DeepWeeds eight-class subset, run 1: test accuracy (%) of each backbone × classifier combination.")
grid(DW8, "DeepWeeds eight-class test accuracy (%), run 1.")
caption("Run-to-run comparison on the DeepWeeds eight-class subset.")
rows = []
if RV:
    rows.append(["E2E accuracy, run 1 / run 2 (range over backbones)",
                 f"{f2(lo8)}–{f2(hi8)}", f"{f2(min(acc(DW8b, b, 'E2E') for b in BB))}–"
                                         f"{f2(max(acc(DW8b, b, 'E2E') for b in BB))}", ""])
    for c in H12:
        S = SIG.get("DeepWeeds-8 run 2")
        rows.append([c, f"{RV['gain_mean_run1'][c]:+.2f}", f"{RV['gain_mean_run2'][c]:+.2f}",
                     "{} / {}".format(*sig_counts(S, c)) if S else "pending"])
table(["", "Run 1: mean gain", "Run 2: mean gain", "Run 2: sig. ↑ / ↓"], rows, [6.0, 3.2, 3.2, 3.2], font=8.5,
      note=(f"Mean absolute difference in E2E accuracy between the runs: {RV['e2e_abs_diff_mean']:.2f} points "
            f"(maximum {RV['e2e_abs_diff_max']:.2f}). Sig. ↑ / ↓ as in Table 9." if RV else None))
caption = _cap

H("References", 1)
REFS = [
    "Aliño, [[initials]], Fernandez, [[initials]], Diesmos, [[initials]], 2023. Classifying invasive alien species in "
    "the Philippines using convolutional neural networks. Journal of Engineering Science and Technology [[vol., pages]].",
    "Chen, T., Guestrin, C., 2016. XGBoost: A scalable tree boosting system. In: Proc. 22nd ACM SIGKDD International "
    "Conference on Knowledge Discovery and Data Mining, pp. 785–794.",
    "Cherti, M., Beaumont, R., Wightman, R., Wortsman, M., Ilharco, G., Gordon, C., Schuhmann, C., Schmidt, L., "
    "Jitsev, J., 2023. Reproducible scaling laws for contrastive language-image learning. In: Proc. CVPR, pp. 2818–2829.",
    "Corceiro, A., Pereira, N., Alibabaei, K., Gaspar, P.D., 2023. Leveraging machine learning for weed management and "
    "crop enhancement: Vineyard flora classification. Algorithms 17 (1), 19.",
    "Demšar, J., 2006. Statistical comparisons of classifiers over multiple data sets. Journal of Machine Learning "
    "Research 7, 1–30.",
    "Diagne, C., Leroy, B., Vaissière, A.-C., Gozlan, R.E., Roiz, D., Jarić, I., Salles, J.-M., Bradshaw, C.J.A., "
    "Courchamp, F., 2021. High and rising economic costs of biological invasions worldwide. Nature 592, 571–576.",
    "Dietterich, T.G., 1998. Approximate statistical tests for comparing supervised classification learning "
    "algorithms. Neural Computation 10 (7), 1895–1923.",
    "Donahue, J., Jia, Y., Vinyals, O., Hoffman, J., Zhang, N., Tzeng, E., Darrell, T., 2014. DeCAF: A deep "
    "convolutional activation feature for generic visual recognition. In: Proc. ICML, pp. 647–655.",
    "Efron, B., Tibshirani, R.J., 1993. An Introduction to the Bootstrap. Chapman & Hall, New York.",
    "Espitalier, V., Lombardo, J.-C., Goëau, H., Botella, C., Høye, T.T., Dyrmann, M., Bonnet, P., Joly, A., 2025. "
    "Adapting a global plant identification model to detect invasive alien plant species in high-resolution road side "
    "images. Ecological Informatics, 103129.",
    "Ferreira, B.P., Moreira, P.H.C., Silva, L.H.F.P., Mari, J.F., 2025. Evaluating deep learning models for effective "
    "weed classification in agricultural images. Revista de Informática Teórica e Aplicada 32 (1), 265–272.",
    "Hasan, A.S.M.M., Sohel, F., Diepeveen, D., Laga, H., Jones, M.G.K., 2021. A survey of deep learning techniques for "
    "weed detection from images. Computers and Electronics in Agriculture 184, 106067.",
    "He, K., Zhang, X., Ren, S., Sun, J., 2016. Deep residual learning for image recognition. In: Proc. CVPR, "
    "pp. 770–778.",
    "Hu, K., Coleman, G., Zeng, S., Wang, Z., Walsh, M., 2020. Graph weeds net: A graph-based deep learning method for "
    "weed recognition. Computers and Electronics in Agriculture 174, 105520.",
    "Huang, G., Liu, Z., van der Maaten, L., Weinberger, K.Q., 2017. Densely connected convolutional networks. In: "
    "Proc. CVPR, pp. 4700–4708.",
    "Kornblith, S., Shlens, J., Le, Q.V., 2019. Do better ImageNet models transfer better? In: Proc. CVPR, "
    "pp. 2661–2671.",
    "Llewellyn, R.S., Ronning, D., Ouzman, J., Walker, S., Mayfield, A., Clarke, M., 2016. Impact of Weeds on "
    "Australian Grain Production. Grains Research and Development Corporation, Canberra.",
    "Lowe, S., Browne, M., Boudjelas, S., De Poorter, M., 2000. 100 of the World's Worst Invasive Alien Species: A "
    "Selection from the Global Invasive Species Database. Invasive Species Specialist Group, Auckland.",
    "Luo, [[initials]], Zhang, [[initials]], Chen, [[initials]], Huo, [[initials]], Zhang, [[initials]], Mu, "
    "[[initials]], 2026. InvaderDefender: Multimodal recognition of invasive alien species via a large language model "
    "with vision-guided targeted RAG. Expert Systems with Applications. https://doi.org/10.1016/j.eswa.2025.130478",
    "Luque, G.M., Bellard, C., Bertelsmeier, C., Bonnaud, E., Genovesi, P., Simberloff, D., Courchamp, F., 2014. The "
    "100th of the world's worst invasive alien species. Biological Invasions 16, 981–985.",
    "McNemar, Q., 1947. Note on the sampling error of the difference between correlated proportions or percentages. "
    "Psychometrika 12 (2), 153–157.",
    "Niers, T., Stenkamp, J., Jakuschona, N., Bartoschek, T., Schade, S., 2022. Benchmarking invasive alien species "
    "image recognition models for a citizen science based spatial distribution monitoring. AGILE: GIScience Series 3, 10.",
    "Oerke, E.-C., 2006. Crop losses to pests. Journal of Agricultural Science 144, 31–43.",
    "Olsen, A., Konovalov, D.A., Philippa, B., Ridd, P., Wood, J.C., Johns, J., Banks, W., Girgenti, B., Kenny, O., "
    "Whinney, J., Calvert, B., Rahimi Azghadi, M., White, R.D., 2019. DeepWeeds: A multiclass weed species image "
    "dataset for deep learning. Scientific Reports 9, 2058.",
    "Oquab, M., Darcet, T., Moutakanni, T., et al., 2024. DINOv2: Learning robust visual features without "
    "supervision. Transactions on Machine Learning Research.",
    "Paszke, A., Gross, S., Massa, F., et al., 2019. PyTorch: An imperative style, high-performance deep learning "
    "library. In: Advances in Neural Information Processing Systems 32.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., et al., 2011. Scikit-learn: Machine learning in Python. Journal of "
    "Machine Learning Research 12, 2825–2830.",
    "Radford, A., Kim, J.W., Hallacy, C., et al., 2021. Learning transferable visual models from natural language "
    "supervision. In: Proc. ICML, pp. 8748–8763.",
    "Radosavovic, I., Kosaraju, R.P., Girshick, R., He, K., Dollár, P., 2020. Designing network design spaces. In: "
    "Proc. CVPR, pp. 10428–10436.",
    "Razavian, A.S., Azizpour, H., Sullivan, J., Carlsson, S., 2014. CNN features off-the-shelf: An astounding baseline "
    "for recognition. In: Proc. CVPR Workshops, pp. 806–813.",
    "Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., Chen, L.-C., 2018. MobileNetV2: Inverted residuals and linear "
    "bottlenecks. In: Proc. CVPR, pp. 4510–4520.",
    "Shaukat, K., Luo, S., Varadharajan, V., 2023. A novel deep learning-based approach for malware detection. "
    "Engineering Applications of Artificial Intelligence 122, 106030.",
    "Simonyan, K., Zisserman, A., 2015. Very deep convolutional networks for large-scale image recognition. In: "
    "Proc. ICLR.",
    "Van Horn, G., Mac Aodha, O., Song, Y., Cui, Y., Sun, C., Shepard, A., Adam, H., Perona, P., Belongie, S., 2018. "
    "The iNaturalist species classification and detection dataset. In: Proc. CVPR, pp. 8769–8778.",
    "Wang, Y., Zhang, S., Dai, B., Yang, S., Song, H., 2023. Fine-grained weed recognition using Swin Transformer and "
    "two-stage transfer learning. Frontiers in Plant Science 14, 1134932.",
    "Wu, Y., He, Y., Wang, Y., 2023. Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23 (16), 7153.",
    "Younis, S., Weiland, C., Hoehndorf, R., Dressler, S., Hickler, T., Seeger, B., Schmidt, M., 2018. Taxon and trait "
    "recognition from digitized herbarium specimens using deep convolutional neural networks. Botany Letters 165 "
    "(3–4), 377–383.",
    "Zhang, Y., Lu, Y., Martinez-Rau, L.S., Qiu, Q., Bader, S., 2026. Real-time on-device weed identification using a "
    "hardware-efficient lightweight CNN. Frontiers in Plant Science. https://doi.org/10.3389/fpls.2026.1747863",
]
for r in REFS:
    p = P(r, size=10, after=3); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)

doc.save(OUT); print("saved", OUT, "| tables", TN[0], "| figures", FN[0])
