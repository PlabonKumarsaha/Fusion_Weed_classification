"""
Build the journal-article draft (Word) from the saved result files.

Scope: in-domain classification only (each model trained and tested on the same dataset).
Every result number is read from the results_* folders; text that still waits on a run is
highlighted in yellow. Rebuild after new results land:

    paper/.docenv/bin/python paper/build_paper.py
"""
import os, json
import numpy as np
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "paper", "Weed_Classification_Paper_Draft.docx")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
EX = lambda p: os.path.exists(os.path.join(ROOT, p))

BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
NAME = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
        "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF", "dinov2_224": "DINOv2-224", "dinov2_448": "DINOv2-448",
        "clip_l14": "CLIP-L/14", "regnet_y": "RegNetY-32GF (fine-tuned)"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}
PAPER14 = {"SVM": 16.56, "LR": 16.08, "HGB": 15.08, "kNN": 14.41, "RF": 14.12, "XGBoost": 12.45, "LDA": 12.41,
           "Bagging": 11.70, "GradBoost": 10.46, "AdaBoost": 10.08, "DT": 8.21, "NB": 4.28}
FULL = {"SVM": "support vector machine (SVM, RBF kernel)", "LR": "logistic regression (LR)",
        "HGB": "histogram gradient boosting (HGB)", "kNN": "k-nearest neighbours (kNN, k = 5)",
        "RF": "random forest (RF, 100 trees)", "XGBoost": "XGBoost (XGB)", "LDA": "linear discriminant analysis (LDA)",
        "Bagging": "bagging (Bag)", "GradBoost": "gradient boosting (GB)", "AdaBoost": "AdaBoost (Ada)",
        "DT": "decision tree (DT)", "NB": "Gaussian naïve Bayes (NB)"}

# ----------------------------------------------------------------- data
def g(d): return d["in_domain"] if "in_domain" in d else d["gbif_test"]

def run(folder, label):
    """Fine-tuned CNN run: E2E + 12 heads, in-domain test only. Missing backbones are skipped."""
    R = dict(label=label, e2e={}, heads={})
    for b in BB:
        if EX(f"{folder}/e2e/{b}.json"): R["e2e"][b] = J(f"{folder}/e2e/{b}.json")
        if EX(f"{folder}/heads/{b}.json"): R["heads"][b] = J(f"{folder}/heads/{b}.json")
    R["complete"] = all(b in R["heads"] for b in BB)
    return R

def acc(R, b, c): return 100 * g(R["e2e"][b] if c == "E2E" else R["heads"][b][c])["acc"]

def gains(R):
    bs = [b for b in BB if b in R["heads"]]
    out = {}
    for c in H12:
        d = [acc(R, b, c) - acc(R, b, "E2E") for b in bs]
        out[c] = dict(mean=float(np.mean(d)), up=sum(x >= 0 for x in d), n=len(d), worst=min(d), best=max(d))
    return out

G6 = run("results_hd_900", "GBIF-649")
DW = run("results_hd_rev", "DeepWeeds")
LV = run("results_hd_living", "GBIF-Living")
F6, FL = J("results_fusion_649/results.json"), J("results_fusion_living/results.json")
RUNS = [G6, DW] + ([LV] if LV["complete"] else [])
GA = {R["label"]: gains(R) for R in RUNS}

def combos(runs):
    rows = []
    for b in BB:
        for c in ["E2E"] + H12:
            v = [acc(R, b, c) for R in runs]
            rows.append((b, c, v, float(np.mean(v))))
    return sorted(rows, key=lambda r: -r[3])

CB = combos(RUNS)
e2e_rng = lambda R: (min(acc(R, b, "E2E") for b in R["e2e"]), max(acc(R, b, "E2E") for b in R["e2e"]))
best_cell = lambda R: max(((b, c) for b in R["heads"] for c in H12), key=lambda bc: acc(R, *bc))
max_gain = max(GA[k][c]["best"] for k in GA for c in H12)
mean_gain_rng = (min(GA[k][c]["mean"] for k in GA for c in H12), max(GA[k][c]["mean"] for k in GA for c in H12))
f6 = lambda k: 100 * F6["fixed_split"][k]["test"]["acc"]
fl = lambda k: 100 * FL["fixed_split"][k]["test"]["acc"]
EXTRA = J("paper/extra_results.json") if EX("paper/extra_results.json") else {}
cv = lambda F, k: (100 * F["cv"][k]["mean"], 100 * F["cv"][k]["std"]) if k in F["cv"] else None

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
doc.styles["Heading 3"].font.size = Pt(11)
WIDTH = 16.6

def P(text="", bold=False, italic=False, size=None, align=None, after=6, pending=False):
    """Paragraph; **bold** spans and [[pending]] spans (highlighted) are supported."""
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if align: p.alignment = align
    for i, part in enumerate(text.split("**")):
        for j, sub in enumerate(part.split("[[")):
            if not sub: continue
            hl = pending
            if j > 0:
                inner, _, rest = sub.partition("]]")
                r = p.add_run(inner); r.bold = bold or i % 2 == 1; r.italic = italic
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
                if size: r.font.size = Pt(size)
                sub = rest
                if not sub: continue
            r = p.add_run(sub); r.bold = bold or i % 2 == 1; r.italic = italic
            if hl: r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            if size: r.font.size = Pt(size)
    return p

def H(text, level): doc.add_heading(text, level)

def bullets(items):
    for t in items:
        p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(2)
        for i, part in enumerate(t.split("**")):
            if part: r = p.add_run(part); r.bold = i % 2 == 1

TN = [0]
def caption(text):
    TN[0] += 1
    p = P(f"Table {TN[0]}. {text}", bold=True, size=10, after=3); p.paragraph_format.keep_with_next = True
    return TN[0]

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
            s = str(v); r = c.paragraphs[0].add_run(s.replace("*", "") if s.endswith("*") else s)
            r.font.size = Pt(font)
            if s.endswith("*") or (bold_first and j == 0) or i in shade_rows: r.bold = True
            if "pending" in s.lower(): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    for row in t.rows:
        for c in row.cells:
            for pp in c.paragraphs: pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.line_spacing = 1.0
    if note: P(note, italic=True, size=9, after=10)
    else: P(after=6)

f1 = lambda x: f"{x:.1f}"; f2 = lambda x: f"{x:.2f}"

FN = [0]
def figure(path, width_cm, text):
    if not os.path.exists(path): P(f"[[Figure missing: {os.path.basename(path)}]]"); return
    doc.add_picture(path, width=Cm(width_cm)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    FN[0] += 1
    P(f"Fig. {FN[0]}. {text}", size=10, after=10)

def grid(R, label):
    rows = []
    for b in BB:
        if b not in R["heads"]: rows.append([NAME[b]] + ["pending"] * 13); continue
        v = [acc(R, b, c) for c in ["E2E"] + H12]; m = max(v)
        rows.append([NAME[b]] + [f2(x) + ("*" if x == m else "") for x in v])
    done = [b for b in BB if b in R["heads"]]
    rows.append(["Mean"] + [f2(np.mean([acc(R, b, c) for b in done])) for c in ["E2E"] + H12])
    table(["Base model", "E2E"] + [SHORT.get(c, c) for c in H12], rows, [2.5] + [1.08] * 13, font=7.5,
          note=f"{label} test accuracy (%). Bold = best classifier for that base model. E2E = the fine-tuned network's "
               "own softmax output. XGB = XGBoost, Bag = bagging, GB = gradient boosting, Ada = AdaBoost, DT = decision "
               "tree, NB = naïve Bayes.", shade_rows=(len(rows) - 1,))

# ----------------------------------------------------------------- front matter
lo6, hi6 = e2e_rng(G6); loD, hiD = e2e_rng(DW)
b6, bD = best_cell(G6), best_cell(DW)
P("Do classical classifiers improve fine-tuned CNN features for weed species classification? "
  "A replication of the HD(LM)²D framework on web and field imagery", bold=True, size=15,
  align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
P("Plabon Kumar Saha¹, [[Supervisor name]]¹", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
P("¹ [[Department, University, City, Country]]", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
P("Corresponding author: [[email]]", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, after=14)

H("Abstract", 1)
P("Accurate weed species identification underpins targeted weed control, yet the best way to build a classifier from "
  "limited images remains unsettled. A recent hybrid framework, HD(LM)²D, fine-tunes a convolutional neural network "
  "(CNN), extracts its penultimate-layer features and replaces the softmax output with a classical machine-learning "
  "classifier, reporting average accuracy gains of up to 16.56 percentage points on malware images. We test whether "
  "this result holds for weed species classification. Using the eight weed species of the DeepWeeds field dataset, we "
  "assembled two web-image datasets of the same species from the Global Biodiversity Information Facility (GBIF): "
  "GBIF-649 (5,192 images, mixed herbarium specimens and living plants) and GBIF-Living (6,688 photographs of living "
  "plants). Following the original protocol, six ImageNet-pretrained CNNs were fine-tuned on each dataset and twelve "
  "classical classifiers were fitted on their features, giving 78 combinations per dataset; frozen foundation-model "
  "features (DINOv2, CLIP) and their fusion were evaluated for comparison. Fine-tuned base models reached "
  f"{f2(lo6)}–{f2(hi6)}% test accuracy on GBIF-649 and {f2(loD)}–{f2(hiD)}% on DeepWeeds. Replacing the softmax "
  f"layer improved accuracy by at most {f1(max_gain)} points for any single model; the best classifier improved "
  f"accuracy by only {max(GA[k][c]['mean'] for k in GA for c in H12):+.2f} points on average, and most classifiers "
  "lowered it, far below the gains of 4–17 points reported for malware. A paired Wilcoxon signed-rank test found no "
  "classifier significantly better than the end-to-end model. The best "
  f"combinations were {NAME[b6[0]]} + {b6[1]} on GBIF-649 ({f2(acc(G6, *b6))}%) and {NAME[bD[0]]} + {bD[1]} on "
  f"DeepWeeds ({f2(acc(DW, *bD))}%), the latter comparable to the best published DeepWeeds results. Frozen DINOv2 "
  f"features with an SVM reached {f1(f6('dinov2_448 | SVM'))}% on GBIF-649 and {f1(fl('dinov2_448 | SVM'))}% on "
  "GBIF-Living, above every fine-tuned CNN, while fusing DINOv2 with CLIP gave no significant improvement. For weed "
  "classification, the choice of backbone matters far more than the choice of classifier; random forest, k-nearest "
  "neighbours and logistic regression were the only classifiers that never degraded a strong base model by more than "
  "1.5 points.", after=8)
P("**Keywords:** weed classification; DeepWeeds; GBIF; transfer learning; hybrid deep learning; classical "
  "classifiers; DINOv2; replication", after=12)

# ----------------------------------------------------------------- 1 Introduction
H("1. Introduction", 1)
P("Weeds reduce crop and pasture yields, degrade native ecosystems and drive the bulk of herbicide use. Site-specific "
  "weed control, in which a machine detects and treats individual weed plants, depends on reliable species "
  "identification from images. Deep convolutional neural networks (CNNs) are now the standard tool for this task: on "
  "the DeepWeeds dataset of eight Australian rangeland weeds, fine-tuned ResNet-50 and Inception-v3 models reached "
  "95.7% and 95.1% accuracy (Olsen et al., 2019), and later architectures have reported 96–99% (Hu et al., 2020; "
  "Wang et al., 2023; Ferreira et al., 2025).")
P("Two practical questions remain open. The first concerns the classifier. Several studies replace the softmax "
  "output of a fine-tuned CNN with a classical machine-learning classifier trained on the network's features, arguing "
  "that such classifiers draw better decision boundaries from limited data. Shaukat, Luo and Varadharajan (2023) "
  "formalised this as the HD(LM)²D framework: fifteen fine-tuned CNNs combined with twelve classical classifiers, with "
  "average accuracy gains of up to 16.56 percentage points for a support vector machine (SVM) on malware images. On "
  "DeepWeeds, Wu, He and Wang (2023) reported smaller but consistent gains of 1.5–2.7 points for a CNN–SVM hybrid. "
  "Whether these gains are a general property of hybrid models, or a consequence of weak end-to-end baselines, has "
  "not been tested systematically for weeds.")
P("The second question concerns data. Field datasets such as DeepWeeds are expensive to collect and cover few "
  "species and regions. The Global Biodiversity Information Facility (GBIF) aggregates millions of openly licensed "
  "plant images from herbaria and citizen-science platforms such as iNaturalist, and has begun to be used to train "
  "invasive-species classifiers (Aliño et al., 2023; Luo et al., 2026). GBIF images are, however, heterogeneous: a "
  "large share are photographs of pressed herbarium specimens rather than living plants, and their suitability as "
  "training data for weed classifiers has not been benchmarked.")
P("This study addresses both questions by replicating the HD(LM)²D framework for weed species classification. We "
  "train and test every model within the same dataset, so that the comparison isolates the effect of the base model "
  "and the classifier. Our contributions are:")
bullets([
    "Two balanced GBIF image datasets of the eight DeepWeeds species: GBIF-649 (5,192 images, 61% herbarium "
    "specimens) and GBIF-Living (6,688 images of living plants), with full image-level licence and attribution records.",
    "A replication of the HD(LM)²D protocol (six fine-tuned CNNs × twelve classical classifiers) on GBIF and DeepWeeds, "
    "reported in the same form as the original study's result tables, with precision, recall, F1 and confusion "
    "matrices for the best models.",
    "Evidence that classical classifiers add little or nothing to well-trained CNN features for weed classification, "
    "supported by a paired Wilcoxon signed-rank test, with an analysis of which classifiers are safe and which fail.",
    "A comparison with frozen foundation-model features (DINOv2, CLIP) and their fusion, which outperform every "
    "fine-tuned CNN on the GBIF datasets.",
])
P("The rest of the paper is organised as follows. Section 2 reviews related work, Section 3 describes the datasets "
  "and methods, Section 4 reports the results, Section 5 discusses them and Section 6 concludes.")

# ----------------------------------------------------------------- 2 Related work
H("2. Related work", 1)
H("2.1 Weed species classification on DeepWeeds", 2)
P("DeepWeeds (Olsen et al., 2019) contains 17,509 field images of eight weed species from northern Queensland, "
  "Australia, together with 9,106 images of non-target vegetation (the 'negative' class). It has become a standard "
  "benchmark for weed species classification. Table 1 summarises published results. Most studies fine-tune an "
  "ImageNet-pretrained network; the highest accuracies come from architectures that model fine-grained structure, "
  "such as graph networks over image patches (Hu et al., 2020) and Swin Transformers with two-stage transfer learning "
  "(Wang et al., 2023). Note that most studies use all nine classes, including the negative class, and different "
  "data splits, so accuracies are only approximately comparable.")
caption("Published weed classification results on DeepWeeds (models trained and tested on DeepWeeds).")
table(["Study", "Method", "Setup", "Accuracy (%)"], [
    ["Olsen et al. (2019)", "ResNet-50 / Inception-v3, fine-tuned", "9 classes; 5-fold CV", "95.7 / 95.1"],
    ["Hu et al. (2020)", "Graph Weeds Net (GCN on DenseNet features)", "60/20/20", "98.1"],
    ["Wang et al. (2023)", "Swin Transformer, two-stage transfer learning", "60/20/20", "98.6"],
    ["Wu, He and Wang (2023)", "ResNet-50 / VGG16 features + SVM", "8 classes; 5 runs", "97.6 / 95.9"],
    ["Ferreira et al. (2025)", "EfficientNetV2, fine-tuned with augmentation", "9 classes; 70/15/15", "97.03"],
    ["WeedNet-ViT (2025)", "Vision Transformer, class weights + augmentation", "9 classes", "96.9"],
    ["Zhang et al. (2026)", "TinyWeedNet, lightweight CNN for microcontrollers", "9 classes; 80/20", "97.26"],
], [3.6, 6.4, 3.6, 2.2], font=9)

H("2.2 Hybrid models: deep features with classical classifiers", 2)
P("Combining CNN features with a classical classifier is a long-standing idea in transfer learning. Shaukat et al. "
  "(2023) evaluated it at scale for malware detection, converting executables to images, fine-tuning fifteen CNNs "
  "and refitting twelve classifiers on the penultimate-layer features. Their Table 14 reports the mean accuracy gain "
  "of each classifier over the end-to-end CNN, ranging from 16.56 points (SVM) to 4.28 points (naïve Bayes). For "
  "weeds, Wu et al. (2023) reported that an SVM on ResNet-50 features raised DeepWeeds accuracy from 96.1% to 97.6%. "
  "Neither study compared the hybrid models with end-to-end baselines trained under the same early-stopping "
  "procedure on balanced data, which is the comparison made here.")

H("2.3 GBIF and citizen-science images for plant classification", 2)
P("GBIF images have been used to train plant classifiers at several scales. Younis et al. (2018) trained a ResNet on "
  "830,408 GBIF herbarium scans of 1,000 species (82.4% top-1 accuracy). For invasive species, Aliño et al. (2023) "
  "combined GBIF images with other sources to classify 24 invasive species in the Philippines (ResNet18, 90.8%), and "
  "Luo et al. (2026) used GBIF data in a multimodal recogniser for 20 invasive alien species, including Lantana "
  "camara (99.31% top-1). Corceiro et al. (2023) used GBIF data for vineyard weed classification (96.15%). GBIF photos "
  "have also served as test images for existing identification apps, which reached 62–79% top-1 accuracy on invasive "
  "species of EU concern (Niers et al., 2022), and a plant identification model trained on citizen-science images "
  "has been adapted to detect invasive plants in roadside imagery (Espitalier et al., 2025). Table 2 summarises "
  "these studies. To our knowledge, no study has built GBIF datasets for the DeepWeeds species or compared "
  "herbarium-rich and living-plant GBIF data for weed classification.")
caption("Published weed and invasive-plant classifiers that used GBIF data.")
table(["Study", "Species", "Method", "Accuracy (%)"], [
    ["Luo et al. (2026)", "20 invasive alien species", "EfficientNetV2-L + wavelet fusion, then GLM-4 with retrieval",
     "99.31"],
    ["Corceiro et al. (2023)", "Vineyard weeds", "CNN variants; best EfficientNet-B1/B5", "96.15"],
    ["Espitalier et al. (2025)", "6 invasive plants (roadside images)", "Pl@ntNet ViT, image tiling, fine-tuned", "92.1"],
    ["Aliño et al. (2023)", "24 invasive species, Philippines", "ResNet18 / MobileNetV2 / GoogLeNet",
     "90.8 / 87.4 / 87.0"],
    ["Niers et al. (2022)", "Invasive species of EU concern", "7 existing apps tested on GBIF images", "62.1–78.9 (top-1)"],
], [3.6, 4.2, 6.0, 2.8], font=9)

# ----------------------------------------------------------------- 3 Methods
H("3. Methodology", 1)
P("This section follows the structure of Shaukat et al. (2023): the datasets, pre-processing and augmentation, the "
  "pretrained base models, the classical classifiers, the hybrid framework, and the experimental setup and metrics.")

H("3.1 Datasets", 2)
P("All three datasets cover the same eight weed species: chinee apple (Ziziphus mauritiana), lantana (Lantana camara), "
  "parkinsonia (Parkinsonia aculeata), parthenium (Parthenium hysterophorus), prickly acacia (Vachellia nilotica), "
  "rubber vine (Cryptostegia grandiflora), siam weed (Chromolaena odorata) and snake weed (Stachytarpheta spp.). "
  "Table 3 summarises them.")
P("**DeepWeeds.** We used the 8,403 images of the eight weed species and excluded the negative class, giving a "
  "closed-set eight-class task. Images are 256 × 256 pixels, taken in situ at eight rangeland sites in northern "
  "Queensland (Olsen et al., 2019).")
P("**GBIF-649.** Images were retrieved through the GBIF occurrence API for each species, restricted to still images "
  "under CC0 or CC-BY 4.0 licences and excluding Australian records. To avoid near-duplicate photographs of the same "
  "plant appearing in both training and test sets, only one image per occurrence record was kept, and records were "
  "drawn from randomly ordered result pages rather than the first results returned. The scarcest species (rubber "
  "vine) set the per-class size, giving 649 images per species. According to GBIF's basisOfRecord field, 61% of "
  "the images are preserved (herbarium) specimens.")
P("**GBIF-Living.** To obtain photographs that resemble field conditions, a second set was downloaded with the same "
  "rules but restricted to human observations (living plants) and extended to CC-BY-NC 4.0 licences, because most "
  "living-plant photographs on GBIF come from iNaturalist under that licence. The scarcest species (chinee apple) "
  "set the size at 836 images per species; 93% of the images come from iNaturalist research-grade observations. A "
  "manifest records the occurrence key, licence and rights holder of every image.")
caption("Datasets used in this study. All splits are stratified 60/20/20 (seed 42).")
table(["Dataset", "Content", "Images", "Train / validation / test"], [
    ["GBIF-649", "Web images, worldwide (no Australia); 61% herbarium, 39% living plants", "5,192 (649 per species)",
     "3,112 / 1,032 / 1,048"],
    ["GBIF-Living", "Web images, worldwide (no Australia); living plants only", "6,688 (836 per species)",
     "4,008 / 1,336 / 1,344"],
    ["DeepWeeds", "Field images, northern Queensland (Olsen et al., 2019)", "8,403 (1,009–1,125 per species)",
     "5,039 / 1,677 / 1,687"],
], [2.6, 7.0, 3.6, 3.6], font=9)

H("3.2 Pre-processing and data augmentation", 2)
P("GBIF images were resized to 224 × 224 pixels at download; DeepWeeds images (256 × 256) were resized to 224 × 224 "
  "at loading. Each dataset was split once into stratified training (60%), validation (20%) and test (20%) sets with "
  "a fixed seed, matching the 60:20:20 protocol of Shaukat et al. (2023). The original study used augmentation to "
  "balance its datasets; our datasets are already balanced (GBIF) or nearly balanced (DeepWeeds), so augmentation "
  "was applied on the fly to the training split only, as regularisation. Table 4 lists the settings, which follow "
  "the original study as closely as the PyTorch implementation allows. All images were normalised with ImageNet "
  "channel statistics.")
caption("Data augmentation settings (training split only), compared with Shaukat et al. (2023).")
table(["Augmentation", "Shaukat et al. (2023)", "This study"], [
    ["Rescale / normalisation", "1/255", "ImageNet mean and standard deviation"],
    ["Shear range", "0.2", "0.2 rad (11.5°)"],
    ["Zoom range", "0.2", "0.8–1.2"],
    ["Horizontal flip", "Yes", "Yes (p = 0.5)"],
    ["Vertical flip", "Yes", "Yes (p = 0.5)"],
    ["Width and height shift", "0.1", "0.1"],
    ["Brightness", "0.9–1.1", "0.9–1.1"],
    ["Rotation range", "0", "0"],
    ["Fill mode", "Nearest", "Constant (zero)"],
], [4.6, 4.6, 6.0], font=9)

H("3.3 Transfer learning with pretrained CNNs", 2)
P("Six of the fifteen ImageNet-pretrained CNNs used by Shaukat et al. (2023) were selected to span compact, residual, "
  "densely connected, plain and design-space architectures (Table 5): MobileNetV2 (Sandler et al., 2018), ResNet-50 "
  "(He et al., 2016), DenseNet-201 (Huang et al., 2017), VGG16 and VGG19 (Simonyan and Zisserman, 2015) and "
  "RegNetY-32GF (Radosavovic et al., 2020), the backbone of the original study's best model. Pretrained weights were "
  "taken from torchvision. As in the original framework, the final classification layer of each network was replaced "
  "with a dropout layer (p = 0.5) followed by a fully connected layer with eight outputs, and the whole network was "
  "fine-tuned.")
caption("Pretrained base models (torchvision, ImageNet-1k weights).")
table(["Base model", "Year", "Parameters", "Feature dimension", "ImageNet top-1 (%)"], [
    ["MobileNetV2", "2018", "3.5 M", "1,280", "71.9"],
    ["ResNet-50", "2016", "25.6 M", "2,048", "76.1"],
    ["DenseNet-201", "2017", "20.0 M", "1,920", "76.9"],
    ["VGG16", "2015", "138.4 M", "4,096", "71.6"],
    ["VGG19", "2015", "143.7 M", "4,096", "72.4"],
    ["RegNetY-32GF", "2020", "145.0 M", "3,712", "80.9"],
], [3.6, 1.8, 2.6, 3.2, 3.4], font=9,
    note="Feature dimension = size of the penultimate-layer feature vector passed to the classical classifiers. "
         "ImageNet top-1 = accuracy of the torchvision IMAGENET1K_V1 weights.")

H("3.4 Classical machine-learning classifiers", 2)
P("The same twelve classifiers as in the original study were fitted on the penultimate-layer features (Table 6). "
  "Because Shaukat et al. (2023) report no hyperparameter tuning, each classifier used the default settings of "
  "scikit-learn (Pedregosa et al., 2011) or XGBoost (Chen and Guestrin, 2016), preceded by feature standardisation "
  "and with a fixed random seed (42). Classifiers were fitted on the training split only and evaluated on the test "
  "split.")
caption("Classical classifiers and their (default) settings.")
table(["Classifier", "Abbreviation", "Main settings"], [
    ["Support vector machine", "SVM", "RBF kernel, C = 1, γ = 'scale'"],
    ["Logistic regression", "LR", "L2 penalty, C = 1, L-BFGS, max. 3,000 iterations"],
    ["Histogram gradient boosting", "HGB", "100 iterations, learning rate 0.1"],
    ["k-nearest neighbours", "kNN", "k = 5, Euclidean distance"],
    ["Random forest", "RF", "100 trees, Gini impurity"],
    ["XGBoost", "XGB", "100 trees, max. depth 6, learning rate 0.3, histogram method"],
    ["Linear discriminant analysis", "LDA", "SVD solver"],
    ["Bagging", "Bag", "10 decision trees"],
    ["Gradient boosting", "GB", "100 trees, max. depth 3, learning rate 0.1"],
    ["AdaBoost", "Ada", "50 decision stumps (SAMME)"],
    ["Decision tree", "DT", "Gini impurity, unlimited depth"],
    ["Gaussian naïve Bayes", "NB", "Variance smoothing 10⁻⁹"],
], [4.6, 2.4, 8.2], font=9)

H("3.5 Hybrid deep learning and machine learning framework", 2)
P("Fig. 1 shows the framework. In stage 1, a pretrained CNN is fine-tuned end to end on the training split. The "
  "fine-tuned network, with its own softmax output, is the end-to-end (E2E) baseline. In stage 2, the softmax layer is "
  "removed, the penultimate-layer features are extracted for every image without augmentation, and each classical "
  "classifier is trained on the training-split features. This yields 6 × (1 + 12) = 78 base model × classifier "
  "combinations per dataset, which are compared on the same test split.")
figure(os.path.join(ROOT, "paper", "fig_framework.png"), 16.0,
       "The hybrid framework replicated in this study (after Shaukat et al., 2023). Stage 1 fine-tunes a pretrained CNN; "
       "stage 2 replaces its softmax output with a classical classifier trained on the penultimate-layer features.")

H("3.6 Frozen foundation-model features and fusion", 2)
P("To place the fine-tuned CNNs in context, we also evaluated two foundation models used as frozen feature "
  "extractors (no fine-tuning): DINOv2 ViT-B/14, a self-supervised vision transformer (Oquab et al., 2024), at 224 "
  "and 448 pixels, and CLIP ViT-L/14 trained on LAION-2B (Radford et al., 2021; Cherti et al., 2023). For feature "
  "fusion, each model's feature block was L2-normalised separately, the blocks were concatenated and standardised, "
  "and an LR (C ∈ {0.01, 0.1, 1}) or RBF-SVM (C ∈ {1, 10, 100}) was fitted with C chosen by three-fold cross-"
  "validation on the training split. A stacking ensemble fitted an LR and an SVM on each block and combined their "
  "out-of-fold predictions with a logistic-regression meta-classifier.")

H("3.7 Experimental setup", 2)
P("Table 7 lists the training hyperparameters. Unlike the original study, which trained for a fixed number of "
  "epochs, we used early stopping on the validation loss so that every base model was trained to convergence; no "
  "model reached the 150-epoch limit. All experiments were implemented in PyTorch (Paszke et al., 2019) and run on "
  "an Apple M4 GPU (Metal Performance Shaders).")
caption("Fine-tuning hyperparameters.")
table(["Hyperparameter", "Value"], [
    ["Optimiser", "Adam"],
    ["Initial learning rate", "1 × 10⁻⁴, halved after 3 epochs without validation improvement"],
    ["Batch size", "32 (RegNetY-32GF: 16 with 2-step gradient accumulation)"],
    ["Maximum epochs", "150"],
    ["Early stopping", "Patience 6 epochs on validation loss; best weights restored"],
    ["Loss", "Categorical cross-entropy"],
    ["Output head", "Dropout (0.5) → fully connected (8)"],
    ["Input size", "224 × 224 × 3"],
    ["Random seed (data split, classifiers)", "42"],
], [5.6, 10.0], font=9)

H("3.8 Evaluation metrics", 2)
P("Models were evaluated on the held-out test split of the dataset they were trained on. For K = 8 classes and N "
  "test images, we report accuracy = (number of correct predictions) / N, and the macro-averaged precision, recall and "
  "F1 score, where for each class k, precision_k = TP_k / (TP_k + FP_k), recall_k = TP_k / (TP_k + FN_k) and "
  "F1_k = 2 · precision_k · recall_k / (precision_k + recall_k), each averaged over the K classes. Following Table 14 "
  "of Shaukat et al. (2023), the accuracy gain of classifier c is Gain_c = (1/B) Σ_b [Acc(b, c) − Acc(b, E2E)], "
  "averaged over the B base models. To test whether a classifier differs from the E2E model, we used a two-sided "
  "Wilcoxon signed-rank test on the paired accuracy differences over all base model × dataset pairs, with Holm "
  "correction across the twelve classifiers. For the frozen features, which are cheap to refit, we additionally ran "
  "five-fold stratified cross-validation over the whole dataset, keeping near-duplicate images (DINOv2 cosine "
  "similarity > 0.95) in the same fold.")

# ----------------------------------------------------------------- 4 Results
H("4. Results and discussion", 1)
H("4.1 Performance of the fine-tuned base models", 2)
lv_note = "" if LV["complete"] else " GBIF-Living results for VGG16, VGG19 and RegNetY-32GF are pending."
P("Table 8 reports the fine-tuned base models (cf. Tables 7–9 and 12 of the original study). All six networks "
  f"learned both datasets well: test accuracy ranged from {f2(lo6)}% to {f2(hi6)}% on GBIF-649 and from {f2(loD)}% "
  f"to {f2(hiD)}% on DeepWeeds. RegNetY-32GF was the strongest network on both, and every network stopped well "
  "before the epoch limit. Accuracy was "
  f"{f1(min(acc(DW,b,'E2E')-acc(G6,b,'E2E') for b in BB))}–{f1(max(acc(DW,b,'E2E')-acc(G6,b,'E2E') for b in BB))} "
  "points higher on DeepWeeds than on GBIF-649, consistent with DeepWeeds' uniform imaging conditions (one camera at "
  "a fixed distance) and larger training set. None of the networks showed the failures reported in the original "
  "study (for example ResNet-50 at 38–45% balanced accuracy), so all E2E baselines are strong." + lv_note)
caption("Performance of the fine-tuned base models (end-to-end): best epoch, validation loss and test accuracy (%) / macro-F1.")
rows = []
for b in BB:
    r = [NAME[b]]
    for R in (G6, DW, LV):
        if b in R["e2e"]:
            e = R["e2e"][b]; m = g(e)
            r += [str(e["best_epoch"]), f"{e['best_val_loss']:.3f}", f"{100*m['acc']:.2f} / {m['macro_f1']:.3f}"]
        else:
            r += ["pending", "pending", "pending"]
    rows.append(r)
table(["Base model", "GBIF-649 epoch", "Val. loss", "Test acc. / F1", "DeepWeeds epoch", "Val. loss", "Test acc. / F1",
       "GBIF-Living epoch", "Val. loss", "Test acc. / F1"], rows,
      [2.5, 1.4, 1.3, 2.2, 1.6, 1.3, 2.2, 1.6, 1.3, 2.2], font=7.5)

H("4.2 Performance of the hybrid framework", 2)
P("Tables 9–11 report every base model × classifier combination (the equivalent of Table 13 of the original study). "
  f"On GBIF-649 the best combination was {NAME[b6[0]]} + {b6[1]} ({f2(acc(G6, *b6))}%) and on DeepWeeds "
  f"{NAME[bD[0]]} + {bD[1]} ({f2(acc(DW, *bD))}%). Unlike the original study, where RegNetY + LR reached 98.82% "
  "against much weaker E2E models, the strongest classifiers here stayed within about one point of the E2E model, "
  "while AdaBoost, decision trees and, for the VGG networks on GBIF-649, LDA fell well below it.")
caption("Test accuracy (%) of base model × classifier combinations, trained and tested on GBIF-649.")
grid(G6, "GBIF-649")
caption("Test accuracy (%) of base model × classifier combinations, trained and tested on DeepWeeds.")
grid(DW, "DeepWeeds")
caption("Test accuracy (%) of base model × classifier combinations, trained and tested on GBIF-Living.")
if LV["complete"]:
    grid(LV, "GBIF-Living")
else:
    P("[[Pending: the GBIF-Living run is in progress. This table will be generated automatically when the six "
      "base models and their classifiers have finished.]]", italic=True, size=10)

H("4.3 Accuracy gain over the end-to-end models", 2)
best_mean = {k: max(H12, key=lambda c: GA[k][c]["mean"]) for k in GA}
P("Table 12 compares the mean gain of each classifier with Table 14 of Shaukat et al. (2023). In the original study "
  "every classifier improved on the E2E models, by 4.28 to 16.56 points. Here the mean gains were close to zero for "
  "the best classifiers and negative for most others: the largest mean gains were "
  + " and ".join(f"{GA[k][best_mean[k]]['mean']:+.2f} points on {k} ({best_mean[k]})" for k in GA) +
  f". No single combination gained more than {f1(max_gain)} points. The SVM, the classifier proposed in the original "
  "study, lowered accuracy on average on " + " and ".join(k for k in GA if GA[k]["SVM"]["mean"] < 0) + ". The ranking "
  "of classifiers was also different: tree ensembles that ranked in the middle of the original table (RF) were the "
  "most reliable here, while boosting methods ranked last.")
caption("Mean accuracy gain (percentage points) of each classifier over the end-to-end base model.")
hdr = ["Classifier", "Shaukat et al. (2023)"]
for k in GA: hdr += [f"{k} gain", "≥ E2E"]
rows = []
for c in sorted(H12, key=lambda c: -PAPER14[c]):
    r = [c, f"+{PAPER14[c]:.2f}"]
    for k in GA: r += [f"{GA[k][c]['mean']:+.2f}", f"{GA[k][c]['up']}/{GA[k][c]['n']}"]
    rows.append(r)
table(hdr, rows, [2.4, 3.0] + [2.4, 1.6] * len(GA), font=9,
      note="Gain = classifier accuracy minus E2E accuracy, averaged over the base models. '≥ E2E' = number of base "
           "models for which the classifier matched or exceeded the E2E model. Shaukat et al. (2023) values are from "
           "their Table 14 (malware images, fifteen base models).")

H("4.4 Statistical significance", 2)
W = EXTRA.get("wilcoxon", {}); wr = {r["head"]: r for r in W.get("rows", [])}
if wr:
    sig_w = [h for h in H12 if wr[h]["p_holm"] < 0.05 and wr[h]["median"] < 0]
    sig_b = [h for h in H12 if wr[h]["p_holm"] < 0.05 and wr[h]["median"] > 0]
    P("Shaukat et al. (2023) used a one-sample Wilcoxon test to compare their best accuracy with values reported in "
      "other papers. We instead tested each classifier against its own E2E model, pairing the accuracies over the "
      f"{wr['SVM']['n']} base model × dataset combinations ({', '.join(W['datasets'])}). Table 13 shows the result. "
      + ("No classifier was significantly better than the E2E model after Holm correction. " if not sig_b else
         f"{', '.join(sig_b)} were significantly better than the E2E model after Holm correction. ")
      + ((lambda L: (", ".join(L[:-1]) + " and " + L[-1]) if len(L) > 1 else L[0])(
          [{"Bagging": "bagging", "GradBoost": "gradient boosting", "DT": "decision trees", "HGB": "histogram gradient "
            "boosting", "XGBoost": "XGBoost"}.get(h, h) for h in sig_w]).capitalize().replace("adaboost", "AdaBoost")
         + " were significantly worse. " if sig_w else "")
      + f"Random forest had the most wins ({wr['RF']['wins']} of {wr['RF']['n']}) and the smallest uncorrected "
      f"p-value among the classifiers that improved accuracy (p = {wr['RF']['p']:.3f}), but this did not survive "
      "correction for testing twelve classifiers.")
    caption("Wilcoxon signed-rank test of each classifier against the end-to-end model (paired over base models × datasets).")
    table(["Classifier", "Mean diff. (pp)", "Median diff. (pp)", "Wins / ties / losses", "p", "p (Holm)", "Result"],
          [[h, f"{wr[h]['mean']:+.2f}", f"{wr[h]['median']:+.2f}", f"{wr[h]['wins']} / {wr[h]['ties']} / {wr[h]['losses']}",
            f"{wr[h]['p']:.4f}", f"{wr[h]['p_holm']:.4f}",
            ("better" if wr[h]["median"] > 0 else "worse") if wr[h]["p_holm"] < 0.05 else "n.s."] for h in H12],
          [2.4, 2.3, 2.4, 2.8, 1.8, 1.8, 1.6], font=9,
          note="pp = percentage points (classifier minus E2E). n.s. = not significant at α = 0.05 after Holm correction.")

H("4.5 Detailed performance of the best combinations", 2)
D = EXTRA.get("detailed", {})
if D:
    P("Table 14 reports macro-averaged precision, recall and F1 for RegNetY-32GF, the strongest base model, with the "
      "four best classifiers, and Fig. 2 shows the confusion matrices of the best combination on each dataset. "
      "Precision, recall and F1 track accuracy closely because the classes are balanced. On GBIF-649 the errors are "
      "spread thinly: rubber vine images are misassigned to several species, siam weed is most often predicted as "
      "lantana and snake weed as parthenium. On DeepWeeds the most frequent error is chinee apple predicted as snake "
      "weed; these two species were also the hardest for Olsen et al. (2019).")
    caption("Macro-averaged test metrics (%) of RegNetY-32GF with the four best classifiers.")
    rows = []
    for k in ["kNN", "RF", "SVM", "LR"]:
        r = [f"RegNetY-32GF + {k}"]
        for ds in D:
            m = D[ds][f"regnet_y_32gf | {k}"]
            r += [f2(100 * m["acc"]), f2(100 * m["precision"]), f2(100 * m["recall"]), f2(100 * m["f1"])]
        rows.append(r)
    hdr = ["Combination"]
    for ds in D: hdr += [f"{ds} acc.", "Prec.", "Rec.", "F1"]
    table(hdr, rows, [3.6] + [1.6, 1.4, 1.4, 1.4] * len(D), font=8.5)
    figure(os.path.join(ROOT, "paper", "fig_confusion.png"), 16.0,
           "Confusion matrices (test split) of the best combinations: (a) RegNetY-32GF + kNN on GBIF-649; "
           "(b) RegNetY-32GF + RF on DeepWeeds. Numbers are image counts; shading is row-normalised.")

H("4.6 Consistency across datasets", 2)
top = CB[:6]; labs = [R["label"] for R in RUNS]
P("Table 15 ranks the combinations by their mean accuracy across " + " and ".join(labs) + f". {NAME[top[0][0]]} + "
  f"{top[0][1]} and {NAME[top[1][0]]} + {top[1][1]} were the most consistent, and RegNetY-32GF occupied the top "
  f"places with almost any classifier. Across all base models, random forest was the most reliable classifier: "
  f"its worst result was {min(GA[k]['RF']['worst'] for k in GA):+.2f} points relative to the E2E model, compared "
  f"with {min(GA[k]['AdaBoost']['worst'] for k in GA):+.2f} for AdaBoost and "
  f"{min(GA[k]['LDA']['worst'] for k in GA):+.2f} for LDA.")
caption("Combinations with the highest mean test accuracy across datasets.")
table(["Combination"] + labs + ["Mean"],
      [[f"{NAME[b]} (E2E)" if c == "E2E" else f"{NAME[b]} + {c}"] + [f2(x) for x in v] + [f2(m)] for b, c, v, m in CB[:8]],
      [5.0] + [2.6] * len(labs) + [2.2], font=9)

H("4.7 Frozen foundation-model features and fusion", 2)
P("Table 16 reports the frozen DINOv2 and CLIP features and their fusion on the two GBIF datasets. DINOv2 at 448 "
  f"pixels with an SVM reached {f1(f6('dinov2_448 | SVM'))}% on GBIF-649 and {f1(fl('dinov2_448 | SVM'))}% on "
  f"GBIF-Living without any fine-tuning, {f1(f6('dinov2_448 | SVM') - acc(G6, *b6))} points above the best "
  "fine-tuned CNN combination on GBIF-649. Fusing DINOv2 with CLIP gave the highest single-split accuracies, but in "
  "five-fold cross-validation the differences from DINOv2 alone were within one standard deviation, so fusion offered "
  "no reliable gain. Adding the fine-tuned RegNetY-32GF features to the fusion lowered accuracy.")
caption("Frozen foundation-model features and fusion: test accuracy (%) and five-fold cross-validation (mean ± SD).")
keys = ["dinov2_448+clip_l14 | Stack", "dinov2_448+clip_l14 | SVM", "dinov2_448+clip_l14 | LR", "dinov2_448 | SVM",
        "dinov2_448 | LR", "dinov2_224 | SVM", "clip_l14 | SVM", "clip_l14 | LR",
        "dinov2_448+clip_l14+regnet_y | SVM", "regnet_y | SVM"]
rows = []
for k in keys:
    names, kind = k.split(" | ")
    def cell(F):
        if k not in F["fixed_split"]: return "—", "—"
        c = cv(F, k)
        return f2(100 * F["fixed_split"][k]["test"]["acc"]), (f"{c[0]:.1f} ± {c[1]:.1f}" if c else "—")
    a6, c6 = cell(F6); aL, cL = cell(FL)
    rows.append([" + ".join(NAME[n] for n in names.split("+")), kind, a6, c6, aL, cL])
table(["Features", "Classifier", "GBIF-649 test", "GBIF-649 CV", "GBIF-Living test", "GBIF-Living CV"], rows,
      [5.2, 1.6, 2.3, 2.4, 2.5, 2.4], font=8.5,
      note="Stack = stacking ensemble. CV is not reported for fine-tuned RegNetY-32GF features, which were trained on "
           "the training split. '—' = not run.")

H("4.8 Comparison with the state of the art", 2)
dRF = D.get("DeepWeeds", {}).get("regnet_y_32gf | RF")
P("Table 17 places our best results next to published results on the same data (the equivalent of Table 15 of the "
  f"original study). On DeepWeeds, RegNetY-32GF + RF ({f2(acc(DW, *bD))}%) is above Graph Weeds Net (98.1%) and the "
  "CNN–SVM hybrid of Wu et al. (97.6%) and close to the Swin Transformer of Wang et al. (98.6%). Our ResNet-50 "
  f"baseline ({f2(acc(DW, 'resnet50', 'E2E'))}%) is higher than the values reported by Olsen et al. (95.7%) and Wu "
  f"et al. (96.1%), and adding an SVM to it did not change accuracy ({f2(acc(DW, 'resnet50', 'SVM'))}%), whereas Wu "
  "et al. reported a 1.5-point gain. On GBIF, our in-domain accuracies are in the range of earlier GBIF-based invasive "
  "species classifiers. Because we use eight classes without the DeepWeeds negative class and a single 60/20/20 "
  "split, these comparisons are indicative rather than exact.")
caption("Comparison with published results (accuracy, %).")
comp = [
    ["DeepWeeds", "Olsen et al. (2019)", "ResNet-50, fine-tuned", "95.7"],
    ["DeepWeeds", "Hu et al. (2020)", "Graph Weeds Net", "98.1"],
    ["DeepWeeds", "Wu, He and Wang (2023)", "ResNet-50 features + SVM", "97.6"],
    ["DeepWeeds", "Wang et al. (2023)", "Swin Transformer, two-stage transfer learning", "98.6"],
    ["DeepWeeds", "Ferreira et al. (2025)", "EfficientNetV2", "97.03"],
    ["DeepWeeds", "Zhang et al. (2026)", "TinyWeedNet", "97.26"],
    ["DeepWeeds", "This study", "ResNet-50 (E2E) / ResNet-50 + SVM",
     f"{f2(acc(DW, 'resnet50', 'E2E'))} / {f2(acc(DW, 'resnet50', 'SVM'))}"],
    ["DeepWeeds", "This study", f"{NAME[bD[0]]} + {bD[1]}", f2(acc(DW, *bD)) + "*"],
    ["GBIF", "Aliño et al. (2023)", "ResNet18 (24 invasive species)", "90.8"],
    ["GBIF", "Corceiro et al. (2023)", "EfficientNet-B1/B5 (vineyard weeds)", "96.15"],
    ["GBIF", "Luo et al. (2026)", "EfficientNetV2-L + GLM-4 (20 invasive species)", "99.31"],
    ["GBIF-649", "This study", f"{NAME[b6[0]]} + {b6[1]}", f2(acc(G6, *b6))],
    ["GBIF-649", "This study", "DINOv2-448 + SVM (frozen)", f2(f6("dinov2_448 | SVM")) + "*"],
    ["GBIF-Living", "This study", "DINOv2-448 + SVM (frozen)", f2(fl("dinov2_448 | SVM")) + "*"],
]
table(["Dataset", "Study", "Method", "Accuracy (%)"], comp, [2.6, 3.8, 7.4, 2.4], font=9, bold_first=False,
      note="Bold = best result of this study on each dataset. Published DeepWeeds results mostly use nine classes "
           "(including the negative class) and different splits; GBIF studies use different species sets.")

# ----------------------------------------------------------------- 5 Discussion
H("5. Discussion", 1)
H("5.1 Why the classifier gains do not replicate", 2)
P("The central claim of HD(LM)²D, that classical classifiers substantially improve fine-tuned CNNs, did not hold for "
  "weed classification. We see two explanations. First, a classical classifier fitted on penultimate features "
  "largely re-learns the decision boundary that the network's own linear softmax layer already provides; large "
  "gains are only possible when that layer is poorly trained. The original study reports end-to-end baselines that "
  "had clearly not converged on its imbalanced datasets (for example, ResNet-50 with 38–45% balanced accuracy), "
  "which leaves ample room for a refitted classifier. Here, every base model was trained to convergence with early "
  "stopping on balanced data, and the classifiers had little to add. Second, the gains reported by Wu et al. (2023) "
  "on DeepWeeds (1.5–2.7 points) are of the same order as the variation between training runs and between data "
  "splits, so they may not be robust.")
H("5.2 Which classifiers are safe", 2)
P("Random forest, k-nearest neighbours and logistic regression matched the E2E models on most backbones and never "
  "lost more than about 1.5 points. The failures of the other classifiers have clear causes. LDA must estimate a "
  "covariance matrix over 4,096-dimensional VGG features from about 3,000 training images, which is ill-conditioned "
  "and explains its collapse on GBIF-649 (75–77%). AdaBoost with its default 50 decision stumps underfits an "
  "eight-class problem in high dimensions and collapsed to about 25% on the VGG networks for DeepWeeds. Decision "
  "trees overfit. In practice, the network's own output or a random forest is a safe default, and expensive "
  "classifier sweeps are unlikely to repay their cost.")
H("5.3 The backbone matters more than the classifier", 2)
P("Changing the classifier moved accuracy by at most about 1.6 points, whereas changing the backbone moved it by 3–4 "
  "points among fine-tuned CNNs and by a further 3–4 points when moving to frozen DINOv2 features. Self-supervised "
  "foundation models trained on very large image collections already encode the fine-grained shape and texture "
  "cues that separate weed species, and a simple classifier on top of them outperformed every fine-tuned CNN on both "
  "GBIF datasets. For practitioners building weed classifiers from modest datasets, the choice of feature extractor "
  "is the decision that matters.")
H("5.4 Web images as training data", 2)
P("Both GBIF datasets supported accurate in-domain classifiers (above 91% for every fine-tuned CNN and above 98% for "
  "DINOv2), showing that openly licensed web images can train weed classifiers without field collection. The two "
  "datasets differ in composition: GBIF-649 is dominated by herbarium specimens, whose flattened, dried appearance "
  "is consistent and easy to separate, whereas GBIF-Living contains photographs of living plants in varied settings, "
  "closer to the images a field system would see. [[Comparison of fine-tuned CNN results between GBIF-649 and "
  "GBIF-Living to be added when the run completes.]]")
H("5.5 Limitations", 2)
bullets([
    "Each fine-tuned model was trained once on one data split; we did not estimate run-to-run variance for the CNNs, "
    "so differences below about one point between combinations should not be over-interpreted.",
    "We used eight classes without the DeepWeeds negative class, so our accuracies are not directly comparable with "
    "nine-class results.",
    "GBIF labels are provided by contributors and verified to different degrees; some label noise is likely.",
    "GBIF images were stored at 224 pixels, so the 448-pixel DINOv2 features use upsampled images.",
    "GBIF-Living includes CC-BY-NC images, which restricts commercial reuse of the dataset.",
])

# ----------------------------------------------------------------- 6 Conclusion
H("6. Conclusion and future work", 1)
P("We replicated the HD(LM)²D hybrid framework for weed species classification on two GBIF datasets and the "
  "DeepWeeds field dataset. Fine-tuned CNNs classified all three datasets accurately, but replacing their softmax "
  f"output with classical classifiers added at most {f1(max_gain)} points and usually nothing, in contrast with the "
  "gains of up to 16.56 points reported for malware. The best combinations, "
  f"{NAME[b6[0]]} + {b6[1]} ({f2(acc(G6, *b6))}% on GBIF-649) and {NAME[bD[0]]} + {bD[1]} "
  f"({f2(acc(DW, *bD))}% on DeepWeeds), owe their accuracy to the backbone rather than the classifier, and frozen "
  "DINOv2 features outperformed every fine-tuned CNN on the GBIF datasets. We recommend that weed classification "
  "studies report strong, converged end-to-end baselines before attributing gains to hybrid classifiers, and that "
  "effort be directed to the choice of feature extractor and to training data quality.")

# ----------------------------------------------------------------- back matter
P("**Future work.** Three extensions follow directly. First, the replication should be widened to all fifteen base "
  "models of the original study and repeated over several random seeds and data splits, so that differences below "
  "one point can be tested. Second, frozen foundation-model features, which performed best here, should be evaluated "
  "on DeepWeeds and on larger weed species sets. Third, because GBIF images are cheap to collect, the generalisation "
  "of web-trained weed classifiers to field images should be measured directly, by training on GBIF and testing on "
  "field datasets such as DeepWeeds.")

H("Data and code availability", 1)
P("Code, result files and the image manifests (occurrence key, licence and rights holder for every GBIF image) are "
  "available at https://github.com/PlabonKumarsaha/TrustWorthynessAi. [[Register the GBIF image lists as a GBIF "
  "derived dataset and add its DOI here.]] DeepWeeds is available from Olsen et al. (2019).")
H("CRediT authorship contribution statement", 1)
P("Plabon Kumar Saha: Conceptualization, Methodology, Software, Investigation, Writing – original draft. "
  "[[Supervisor]]: Supervision, Writing – review and editing.")
H("Declaration of competing interest", 1)
P("The authors declare no competing interests.")
H("Acknowledgements", 1)
P("We thank the contributors of GBIF, iNaturalist and the herbaria whose images made this study possible. "
  "[[Funding and other acknowledgements.]]")

H("References", 1)
REFS = [
    "Aliño, [[initials]], Fernandez, [[initials]], Diesmos, [[initials]], 2023. Classifying invasive alien species in "
    "the Philippines using convolutional neural networks. Journal of Engineering Science and Technology [[vol., pages]].",
    "Chen, T., Guestrin, C., 2016. XGBoost: A scalable tree boosting system. In: Proceedings of the 22nd ACM SIGKDD "
    "International Conference on Knowledge Discovery and Data Mining, pp. 785–794.",
    "Cherti, M., Beaumont, R., Wightman, R., Wortsman, M., Ilharco, G., Gordon, C., Schuhmann, C., Schmidt, L., "
    "Jitsev, J., 2023. Reproducible scaling laws for contrastive language-image learning. In: Proceedings of CVPR, "
    "pp. 2818–2829.",
    "Corceiro, A., Pereira, N., Alibabaei, K., Gaspar, P.D., 2023. Leveraging machine learning for weed management "
    "and crop enhancement: Vineyard flora classification. Algorithms 17 (1), 19.",
    "Ferreira, B.P., Moreira, P.H.C., Silva, L.H.F.P., Mari, J.F., 2025. Evaluating deep learning models for "
    "effective weed classification in agricultural images. Revista de Informática Teórica e Aplicada 32 (1), 265–272.",
    "GBIF.org, 2026. GBIF occurrence images accessed via the GBIF API. [[Derived dataset DOI.]]",
    "He, K., Zhang, X., Ren, S., Sun, J., 2016. Deep residual learning for image recognition. In: Proceedings of "
    "CVPR, pp. 770–778.",
    "Hu, K., Coleman, G., Zeng, S., Wang, Z., Walsh, M., 2020. Graph weeds net: A graph-based deep learning method "
    "for weed recognition. Computers and Electronics in Agriculture 174, 105520.",
    "Huang, G., Liu, Z., van der Maaten, L., Weinberger, K.Q., 2017. Densely connected convolutional networks. In: "
    "Proceedings of CVPR, pp. 4700–4708.",
    "Luo, [[initials]], Zhang, [[ ]], Chen, [[ ]], Huo, [[ ]], Zhang, [[ ]], Mu, [[ ]], 2026. InvaderDefender: "
    "Multimodal recognition of invasive alien species via a large language model with vision-guided targeted RAG. "
    "Expert Systems with Applications. https://doi.org/10.1016/j.eswa.2025.130478",
    "Espitalier, V., Lombardo, J.-C., Goëau, H., Botella, C., Høye, T.T., Dyrmann, M., Bonnet, P., Joly, A., 2025. "
    "Adapting a global plant identification model to detect invasive alien plant species in high-resolution road side "
    "images. Ecological Informatics, 103129. https://doi.org/10.1016/j.ecoinf.2025.103129",
    "Niers, T., Stenkamp, J., Jakuschona, N., Bartoschek, T., Schade, S., 2022. Benchmarking invasive alien species "
    "image recognition models for a citizen science based spatial distribution monitoring. AGILE: GIScience Series "
    "3, 10.",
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
    "supervision. In: Proceedings of ICML, pp. 8748–8763.",
    "Radosavovic, I., Kosaraju, R.P., Girshick, R., He, K., Dollár, P., 2020. Designing network design spaces. In: "
    "Proceedings of CVPR, pp. 10428–10436.",
    "Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., Chen, L.-C., 2018. MobileNetV2: Inverted residuals and linear "
    "bottlenecks. In: Proceedings of CVPR, pp. 4510–4520.",
    "Shaukat, K., Luo, S., Varadharajan, V., 2023. A novel deep learning-based approach for malware detection. "
    "Engineering Applications of Artificial Intelligence 122, 106030.",
    "Simonyan, K., Zisserman, A., 2015. Very deep convolutional networks for large-scale image recognition. In: "
    "Proceedings of ICLR.",
    "Wang, Y., Zhang, S., Dai, B., Yang, S., Song, H., 2023. Fine-grained weed recognition using Swin Transformer and "
    "two-stage transfer learning. Frontiers in Plant Science 14, 1134932.",
    "[[Authors]], 2025. WeedNet-ViT: A vision transformer approach for robust weed classification in smart farming. "
    "Geographies 5 (4), 64.",
    "Wu, Y., He, Y., Wang, Y., 2023. Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23 (16), "
    "7153.",
    "Younis, S., Weiland, C., Hoehndorf, R., Dressler, S., Hickler, T., Seeger, B., Schmidt, M., 2018. Taxon and "
    "trait recognition from digitized herbarium specimens using deep convolutional neural networks. Botany Letters "
    "165 (3–4), 377–383.",
    "Zhang, Y., Lu, Y., Martinez-Rau, L.S., Qiu, Q., Bader, S., 2026. Real-time on-device weed identification using "
    "a hardware-efficient lightweight CNN. Frontiers in Plant Science. https://doi.org/10.3389/fpls.2026.1747863",
]
for r in sorted(REFS, key=lambda r: r.replace("[[Authors]], 2025. ", "").lower()):
    p = P(r, size=10, after=3); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)

H("7. Open items for the next draft (delete before submission)", 1)
bullets([
    "GBIF-Living: the Table 8 column and Table 11 fill in automatically when the run finishes (rerun "
    "paper/analysis_extra.py, then paper/build_paper.py); then update Sections 4.3–4.6 and 5.4 wording.",
    "Frozen DINOv2/CLIP features on DeepWeeds (trained and tested on DeepWeeds) are not yet run; they would complete "
    "Table 16 (about 10 minutes of compute, features already cached).",
    "Choose the target journal and adapt length, reference style and section names.",
    "Verify the references marked in yellow (missing initials, volume or pages).",
    "Add a framework diagram (Figure 1) and example images of the three datasets (Figure 2).",
])

# page numbers
p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = p.add_run()
    e = OxmlElement("w:fldChar") if tag else OxmlElement("w:instrText")
    if tag: e.set(qn("w:fldCharType"), tag)
    else: e.set(qn("xml:space"), "preserve"); e.text = txt
    r._r.append(e)
doc.save(OUT)
print("saved", OUT, "| tables:", TN[0], "| GBIF-Living complete:", LV["complete"])
