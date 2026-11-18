"""
Manuscript "Materials and methods" section (journal style, submission formatting: double spacing, line numbers).
Separate from the thesis chapter (build_methodology.py). Dataset facts and training epochs are read from the data
and result files; text that still needs the author's input or an analysis not yet run is highlighted.

    .venv/bin/python paper/fig_method_pipeline.py                  (data-flow figure)
    paper/.docenv/bin/python paper/build_methods_manuscript.py    ->  paper/Methods_Manuscript.docx
"""
import os, re, csv, json, statistics, collections
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLD, DW9 = "results_hd_invasive_field", "results_hd_dw9"
BB = {"mobilenet_v2": ("MobileNetV2", "Sandler et al., 2018", "3.5", "1280"),
      "resnet50": ("ResNet-50", "He et al., 2016", "25.6", "2048"),
      "densenet201": ("DenseNet-201", "Huang et al., 2017", "20.0", "1920"),
      "vgg16": ("VGG16", "Simonyan and Zisserman, 2015", "138.4", "4096"),
      "vgg19": ("VGG19", "Simonyan and Zisserman, 2015", "143.7", "4096"),
      "regnet_y_32gf": ("RegNetY-32GF", "Radosavovic et al., 2020", "145.0", "3712")}
INAT, OBSORG, PLANTNET = ("50c9509d-22c7-4a22-a47d-8c48425ef4a7", "8a863029-f435-446a-821e-275f4f641165",
                          "7a3679ef-5582-4aaa-81f0-8c2545cafc81")      # GBIF dataset keys

# ---------------------------------------------------------------- facts read from the data
summ = [s for s in csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/species_summary.csv")) if int(s["kept"]) >= 300]
man = list(csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/manifest.csv")))
n_fld, n_sp = len(man), len(summ)
n_avail = sum(int(s["available"]) for s in summ)
n_reused = sum(int(s["reused"]) for s in summ)
big = [s["species"] for s in summ if int(s["available"]) > 100_000]
lic = collections.Counter(m["license"].split("/licenses/")[-1].split("/")[0] if "/licenses/" in m["license"]
                          else "cc0" for m in man)
src = collections.Counter(m["dataset"] for m in man)
cty = collections.Counter(m["country"] for m in man if m["country"])
n_nocty = sum(1 for m in man if not m["country"])
top_share = sorted((collections.Counter(m["rights_holder"] for m in man if m["class"] == c and m["rights_holder"].strip())
                    .most_common(1)[0][1] / sum(1 for m in man if m["class"] == c), c) for c in {m["class"] for m in man})
by_url = collections.defaultdict(set)
for m in man: by_url[m["url"]].add(m["class"])
n_conflict = sum(len(v) > 1 for v in by_url.values())             # same photograph under two species
dw9_dir = f"{ROOT}/weeds/dw9"
dw9 = {c: len(os.listdir(f"{dw9_dir}/{c}")) for c in sorted(os.listdir(dw9_dir)) if os.path.isdir(f"{dw9_dir}/{c}")}
n_dw = sum(dw9.values()); weed_n = [n for c, n in dw9.items() if c != "negative"]
fus = json.load(open(f"{ROOT}/results_fusion_invasive_field/results.json"))
n_dup = fus["n_test"] - fus["n_test_dedup"]
scr = json.load(open(f"{ROOT}/paper/screening_invasive_field.json"))      # paper/screen_invasive_field.py
assert scr["test_near_train"] == n_dup
n_tv, n_tt, n_vt, n_usfws = scr["test_near_val"], scr["test_near_train_or_val"], scr["val_near_train"], scr["usfws_images"]
n_noholder = sum(1 for m in man if not m["rights_holder"].strip())
dw_scr = json.load(open(f"{ROOT}/paper/screening_dw9.json")) if os.path.exists(f"{ROOT}/paper/screening_dw9.json") else None
STATS = json.load(open(f"{ROOT}/paper/stats/stats.json"))                   # paper/analysis_stats.py
E = {f: {b: json.load(open(f"{ROOT}/{f}/e2e/{b}.json")) for b in BB} for f in (DW9, FLD)}
ep = [e["best_epoch"] for f in E for e in E[f].values()]
hours = [e["seconds"] / 3600 for f in E for e in E[f].values()]
pct = lambda n, d=n_fld: f"{100 * n / d:.1f}%"


def accepted(s):
    """GBIF accepted name without authorship (keeps the hybrid sign, e.g. Salvinia × molesta)."""
    w = s["matched"].split()
    return " ".join(w[:3] if w[1] == "×" else w[:2])


# ---------------------------------------------------------------- document helpers
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2.5)
ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous")
sec._sectPr.append(ln)                                                     # continuous line numbers for review
doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(12)
doc.styles["Normal"].paragraph_format.line_spacing = 2.0
TN, FN = [0], [0]
MARK = r"(\*\*[^*]+\*\*|\*[^*]+\*|==.+?==)"


def runs(p, text, size=None):
    """**bold**, *italic*, ==highlighted (author to check)==."""
    for part in re.split(MARK, text):
        if not part: continue
        r = p.add_run(part.strip("*=") if part[:1] in "*=" else part)
        r.bold, r.italic = part.startswith("**"), part.startswith("*") and not part.startswith("**")
        if part.startswith("=="): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if size: r.font.size = Pt(size)


def P(text, size=None, after=0):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); runs(p, text, size); return p


def H(text, level): doc.add_heading(text, level)


def caption(text, kind="Table"):
    n = TN if kind == "Table" else FN; n[0] += 1
    label = "Table" if kind == "Table" else "Fig."
    p = P(f"**{label} {n[0]}.** {text}", size=10, after=4)
    p.paragraph_format.line_spacing = 1.15; p.paragraph_format.keep_with_next = kind == "Table"


def table(header, rows, widths=None, note=None):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; runs(cells[j].paragraphs[0], v)
    for row in t.rows:
        for j, c in enumerate(row.cells):
            if widths: c.width = Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                for r in p.runs: r.font.size = Pt(9.5)
    if note:
        p = P(note, size=9, after=8); p.paragraph_format.line_spacing = 1.0
    else: doc.add_paragraph()


def figure(name, width, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(f"{ROOT}/paper/{name}", width=Cm(width))
    caption(text, "Figure")


# ================================================================ 2. Materials and methods
H("2. Materials and methods", 1)

# ---------------------------------------------------------------- 2.1 design
H("2.1. Study design", 2)
P("The study addressed three research questions (RQs). RQ1: how accurately do ImageNet-pretrained convolutional "
  "neural networks (CNNs), fine-tuned end to end, classify weed species? RQ2: does replacing the fine-tuned "
  "network's softmax layer with a classical machine-learning classifier trained on its penultimate-layer features "
  "change accuracy? RQ3: are the answers to RQ1 and RQ2 consistent between a regional dataset acquired with a "
  "single camera system at eight sites (DeepWeeds, Australia) and a global dataset of citizen-science photographs "
  "(GBIF-Invasive-Field)? The two-stage design of RQ2 follows the HD(LM)²D protocol of Shaukat et al. (2023), "
  "developed for image-based malware detection, and CNN–SVM hybrids for weed recognition (Wu et al., 2023). Fig. 1 "
  "shows the pipeline, which was applied to each dataset "
  "independently and yields 6 end-to-end (E2E) and 72 hybrid models per dataset.")
figure("fig_method_pipeline.png", 16.0, "Data flow, applied separately to each dataset. Top: data preparation. "
       "Bottom: Stage 1 (fine-tuning and prediction by the CNN alone), Stage 2 (classical classifiers on "
       "penultimate-layer features), test-set evaluation and comparison of the two datasets.")

# ---------------------------------------------------------------- 2.2 datasets
H("2.2. Datasets", 2)
P("Two datasets with contrasting image sources were used (Table 1; Fig. 2).")
caption("Datasets used in this study.")
table(["", "DeepWeeds", "GBIF-Invasive-Field"], [
    ["Source", "Olsen et al. (2019)", "GBIF occurrence records; compiled for this study"],
    ["Coverage", "8 rangeland locations, northern Australia",
     f"{len(cty)} countries and territories ({n_nocty} images without country)"],
    ["Acquisition", "Single ground-based camera system", "Citizen-science photographs from many observers"],
    ["Classes (K)", "9 (8 weed species + negative)", f"{n_sp} invasive plant species"],
    ["Images", f"{n_dw:,}", f"{n_fld:,}"],
    ["Images per class", f"{min(weed_n):,}–{max(weed_n):,} (weeds); {dw9['negative']:,} (negative)",
     "1,000 (32 species); 490 (1 species)"],
    ["Stored resolution", "256 × 256 px", "Shorter side ≤ 512 px, aspect ratio kept"],
    ["Training / validation / test", "10,502 / 3,498 / 3,509", "19,494 / 6,498 / 6,498"],
], [3.8, 5.8, 6.4])

H("2.2.1. DeepWeeds", 3)
P(f"DeepWeeds (Olsen et al., 2019) contains {n_dw:,} RGB images of 256 × 256 pixels acquired in situ with a "
  "ground-based camera at eight rangeland locations in northern Australia. Eight classes are weed species of "
  "concern in these rangelands: chinee apple (*Ziziphus mauritiana*), lantana (*Lantana camara*), parkinsonia "
  "(*Parkinsonia aculeata*), parthenium (*Parthenium hysterophorus*), prickly acacia (*Vachellia nilotica*), rubber "
  "vine (*Cryptostegia grandiflora*), Siam weed (*Chromolaena odorata*) and snake weed (*Stachytarpheta* spp.), "
  f"with {min(weed_n):,}–{max(weed_n):,} images each. The ninth, negative class ({dw9['negative']:,} images, "
  f"{100 * dw9['negative'] / n_dw:.0f}% of the dataset) contains images from the same locations without any target "
  "weed. All nine classes and the published labels were used without modification, as in the original benchmark.")

H("2.2.2. GBIF-Invasive-Field", 3)
P("GBIF-Invasive-Field was compiled for this study from the Global Biodiversity Information Facility (GBIF). The "
  "target taxa were the plant species on the Invasive Species Specialist Group list of 100 of the world's worst "
  "invasive alien species (Lowe et al., 2000) in its 2013 update, in which *Salvinia molesta* replaced rinderpest "
  "(Luque et al., 2014). The two marine macroalgae (*Caulerpa taxifolia* and *Undaria pinnatifida*) were excluded, "
  "leaving 35 species. Names were matched to the GBIF backbone taxonomy and records were retrieved by accepted "
  "taxon key, which includes synonyms (e.g. *Eichhornia crassipes* for *Pontederia crassipes*) and infraspecific "
  "taxa (e.g. *Pueraria montana* var. *lobata*).")
P("Occurrence records with still images were retrieved through the GBIF occurrence API in October 2026 under two "
  "inclusion criteria: (i) basis of record HUMAN_OBSERVATION, which excludes herbarium and other preserved "
  "specimens; and (ii) image licence CC0 1.0, CC BY 4.0 or CC BY-NC 4.0. Only the first image of each occurrence was "
  "used, and each image URL at most once per species. Result pages were visited in random order"
  + (f"; for species with more than 100,000 eligible records ({', '.join(f'*{b}*' for b in big)}), only the first "
     "100,000 records returned by the API could be sampled" if big else "") +
  ". Images were stored with the shorter side reduced to 512 pixels (aspect ratio preserved; smaller images were not "
  "upsampled). Images with a shorter side below 128 pixels, files larger than 25 MB, downloads exceeding 30 s and "
  "undecodable files were discarded. Each species was capped at 1,000 images, and species with fewer than 300 "
  "usable images were removed (*Cinchona pubescens*, 91; *Ligustrum robustum*, 28).")
P(f"The dataset was assembled in two passes. {n_reused:,} images ({pct(n_reused)}) were the HUMAN_OBSERVATION "
  "records of an earlier download of the same species that had applied the same rules to all record types, "
  "including preserved specimens, so they are an approximately random subset of a draw over all record types; the "
  "remaining images "
  "were drawn in a second download restricted to HUMAN_OBSERVATION records. Because images were "
  "retained in the order in which parallel downloads completed, the selection is not reproducible from a random "
  "seed; the dataset is therefore defined by its manifest (image file, species, GBIF occurrence key, country, "
  "licence, rights holder and source URL), which is released with this paper.")
P(f"The final dataset contains {n_fld:,} images of {n_sp} species (Supplementary Table S1), sampled from "
  f"{n_avail:,} eligible records: 1,000 images per species except *Miconia calvescens* (490, all eligible records). "
  f"Most images ({pct(src[INAT])}) are iNaturalist research-grade observations (iNaturalist contributors and "
  "iNaturalist, 2026), whose identifications are confirmed by community agreement; the remainder come mainly from "
  "Observation.org (2026) and Pl@ntNet (Affouard et al., 2025), whose identifications may be assisted by automated "
  "image recognition (sources, countries, licences and contributors: "
  "Supplementary Table S2). Labels are the species under which GBIF lists each record; images were not screened "
  "manually before training. Compared with DeepWeeds, viewpoint, distance, plant organ, "
  "phenological stage, camera and background vary widely. Two species, *Lantana camara* and *Chromolaena odorata*, "
  "occur in both datasets.")
figure("fig_cea_examples.png", 15.5, "Example images. Top: DeepWeeds (Olsen et al., 2019; images distributed under "
       "the Apache License 2.0), including the negative class. Bottom: GBIF-Invasive-Field, CC0 images; GBIF "
       "occurrence keys, left to right: 4011606967, 5206581538, 2898305110, 1562927242.")

# ---------------------------------------------------------------- 2.3 preparation
H("2.3. Data preparation", 2)
H("2.3.1. Label encoding and partitioning", 3)
P("Class names were sorted alphabetically and encoded as integers 0, …, K − 1 (K = 9 for DeepWeeds, 33 for "
  "GBIF-Invasive-Field); the same labels were used for the CNNs and the classical classifiers. Each dataset was "
  "partitioned once into training (60%), validation (20%) and test (20%) sets, stratified by class: the images of "
  "each class were shuffled with a fixed seed (42) and divided in these proportions (Table 1). The partition was "
  "shared by all 78 models of a dataset. The training set was used to fine-tune the CNNs and to fit the classical "
  "classifiers; the validation set only for learning-rate scheduling and early stopping during fine-tuning; and "
  "the test set only for the final evaluation. The partition was random at image level, not grouped by location, "
  "acquisition session or observer.")

H("2.3.2. Data-quality screening", 3)
P("GBIF-Invasive-Field was screened after training and before the statistical analyses (Section 2.6.2); flagged "
  "images were retained in all splits. Near-duplicates "
  "were identified by embedding all images with a frozen DINOv2 ViT-B/14 model (Oquab et al., 2024) at 448 × 448 "
  f"pixels and flagging pairs with cosine similarity above 0.95. {n_dup} test images ({pct(n_dup, fus['n_test'])}) "
  f"had a near-copy in the training set and {n_tv} in the validation set ({n_tt} in either), and {n_vt} validation "
  f"images ({pct(n_vt, fus['n_test'])}) had a near-copy in the training set, so early stopping used a validation "
  "set that partly overlaps the training data. The threshold detects near-identical photographs but not different "
  "photographs of the same plant or site, so these counts are lower bounds on overlap between splits. Label "
  "conflicts were identified by identical source URLs: "
  f"{n_conflict} photographs appear under both *Euphorbia esula* and *Sporobolus anglicus*. All come from one survey "
  f"dataset (USFWS Region 7 Alaska Nonnative Plant Surveys), whose {n_usfws} images (training/validation/test: "
  "25/10/6) were inspected visually and show survey sites, such as roads, buildings and open ground, rather than an "
  "identifiable target plant. DeepWeeds, whose images are frames from field sessions at eight locations, was "
  "screened in the same way: " + (
      f"{dw_scr['test_near_train_or_val']} of {dw_scr['n_test']:,} test images "
      f"({pct(dw_scr['test_near_train_or_val'], dw_scr['n_test'])}) had a near-copy in the training or validation set "
      f"and {dw_scr['val_near_train']} validation images ({pct(dw_scr['val_near_train'], dw_scr['n_val'])}) one in "
      "the training set." if dw_scr else "==[counts to be added: screen running]==."))

H("2.3.3. Pre-processing and augmentation", 3)
P("All images were resized to 224 × 224 pixels (bilinear interpolation with antialiasing; aspect ratio not "
  "preserved) and normalised with the ImageNet channel means (0.485, 0.456, 0.406) and standard deviations (0.229, "
  "0.224, 0.225). During fine-tuning, training images were augmented on the fly with the transformations in "
  "Table 2, drawn anew each time an image was loaded. Validation and test images, and all images passed through the "
  "networks for feature extraction, were only resized and normalised. No class weighting or resampling was used.")
caption("Training-time data augmentation (torchvision), applied after resizing.")
table(["Transformation", "Parameters"], [
    ["Random affine: translation", "up to ±10% of width and height"],
    ["Random affine: scaling (zoom)", "factor 0.8–1.2"],
    ["Random affine: shear", "horizontal, up to ±11.46° (0.2 rad); no rotation; nearest-neighbour interpolation; "
     "empty regions filled with black"],
    ["Horizontal flip", "p = 0.5"],
    ["Vertical flip", "p = 0.5"],
    ["Brightness", "factor 0.9–1.1"],
], [5.0, 11.0])

# ---------------------------------------------------------------- 2.4 stage 1
H("2.4. Stage 1: CNN fine-tuning", 2)
P("Six CNNs representing lightweight, residual, densely connected, plain and design-space architecture families "
  "were initialised with torchvision ImageNet-1k weights (IMAGENET1K_V1; Table 3). In each, the final classification "
  "layer was replaced by dropout (p = 0.5; Srivastava et al., 2014) followed by a fully connected layer with K "
  "outputs; all other layers were kept, including the existing dropout layers of MobileNetV2 (p = 0.2) and of the "
  "VGG fully connected layers. All layers were fine-tuned with cross-entropy loss and the Adam optimiser (Kingma and "
  "Ba, 2015) at an initial learning rate of 10⁻⁴ and a batch size of 32. RegNetY-32GF used mini-batches of 16 with "
  "gradients accumulated over two steps (effective batch size 32) to fit in memory; its batch-normalisation "
  "statistics were therefore computed over 16 images. The learning rate was halved after four consecutive epochs "
  "without a relative decrease in validation loss of at least 10⁻⁴, and training stopped after six consecutive "
  "epochs without a decrease of at least 10⁻⁵ (limit 150 epochs). The weights from the epoch with the lowest "
  f"validation loss were restored; this was epoch {min(ep)}–{max(ep)} (Table 3), and training ran for "
  f"{min(ep) + 6}–{max(ep) + 6} epochs. The same settings were used for every network and dataset; no "
  "hyperparameters were tuned.")
caption("CNN backbones. Parameters are those of the ImageNet model; feature dimension is the length of the "
        "penultimate-layer vector used in Stage 2.")
table(["Backbone", "Parameters (M)", "Feature dim.", "Best epoch, DeepWeeds", "Best epoch, GBIF-Invasive-Field"],
      [[f"{n} ({r})", p, f, str(E[DW9][b]["best_epoch"]), str(E[FLD][b]["best_epoch"])]
       for b, (n, r, p, f) in BB.items()], [6.0, 2.2, 2.0, 2.6, 3.2])

# ---------------------------------------------------------------- 2.5 stage 2
H("2.5. Stage 2: classical classifiers on fine-tuned features", 2)
P("After fine-tuning, every training and test image was passed once through the network in evaluation mode (no "
  "augmentation, dropout inactive), and the input to the final fully connected layer was stored as the feature "
  "vector (1,280–4,096 dimensions; Table 3) in 16-bit floating point, converted to 32-bit for Stage 2. Features "
  "were standardised to zero mean and unit variance with statistics from the training set only. Twelve classifiers "
  "spanning kernel, linear, instance-based, tree, ensemble and probabilistic methods (Table 4) were trained on the "
  "standardised training features and applied to the test features. Library defaults were used (except the "
  "logistic-regression iteration limit), with a fixed seed (42) where applicable; no classifier was tuned and the "
  "validation set was not used in Stage 2. Each hybrid differs from its E2E counterpart only in the final "
  "classification step. Because the training features come from a network optimised on the same images, they are "
  "more separable than the test features; RQ2 therefore measures the effect of refitting the final decision on "
  "these features, as in the published hybrid pipelines.")
caption("Classical classifiers and their settings. d = feature dimension.")
table(["Classifier", "Abbr.", "Settings"], [
    ["Support vector machine", "SVM", "RBF kernel, C = 1, γ = 1/(d·Var(X)); one-vs-one for multiple classes"],
    ["Logistic regression", "LR", "L2, C = 1, L-BFGS, multinomial; max. 3,000 iterations (default 100)"],
    ["Histogram gradient boosting", "HGB", "100 iterations, learning rate 0.1, 31 leaves; early stopping on 10% "
     "of the training set"],
    ["k-nearest neighbours", "kNN", "k = 5, Euclidean, uniform weights"],
    ["Random forest", "RF", "100 trees, √d features per split"],
    ["Extreme gradient boosting", "XGB", "100 trees, depth 6, learning rate 0.3, histogram method"],
    ["Linear discriminant analysis", "LDA", "SVD solver, no shrinkage"],
    ["Bagging", "Bag", "10 decision trees, bootstrap samples"],
    ["Gradient boosting", "GB", "100 trees, depth 3, learning rate 0.1"],
    ["AdaBoost", "Ada", "50 decision stumps, SAMME, learning rate 1"],
    ["Decision tree", "DT", "Gini impurity, unrestricted depth"],
    ["Gaussian naive Bayes", "NB", "Variance smoothing 10⁻⁹"],
], [5.0, 1.5, 9.5])

# ---------------------------------------------------------------- 2.6 evaluation
H("2.6. Evaluation", 2)
H("2.6.1. Metrics and research-question criteria", 3)
P("Models were evaluated on the test set by accuracy, the proportion of correctly classified images, and by "
  "macro-averaged F1 score, the unweighted mean of the per-class F1 scores, which gives each class equal weight and "
  "is therefore reported alongside accuracy for the imbalanced DeepWeeds dataset. RQ1 was answered by the accuracy "
  "and macro-F1 of the six E2E models on each dataset. For RQ2, the effect of each classifier was its gain over the "
  "E2E model of the same backbone, Δ = Acc(hybrid) − Acc(E2E), in percentage points (pp), together with the "
  "corresponding difference in macro-F1; because both models are scored on identical test images, Δ isolates the "
  "final classification step.")
P("RQ3 was assessed with three criteria, each reported separately; a finding is called consistent only where its "
  "criterion is met. (i) Backbone ranking: the six backbones' E2E accuracies are rank-correlated between datasets "
  "at Spearman's ρ > 0.83, i.e. a sum of squared rank differences Σd² ≤ 4 (exact two-sided P = 0.033 for n = 6; the "
  "next attainable value, ρ = 0.83, gives P > 0.05). (ii) Direction of classifier "
  "effects: for each classifier, the mean Δ over the six backbones is classified as an improvement, a decrease or "
  "no effect according to whether its paired 95% bootstrap interval lies above zero, below zero or includes zero, "
  "and the classifier is consistent if it falls in the same category on both datasets. (iii) Best classifier: the "
  "classifier with the largest mean Δ is the same on both datasets. Because the datasets differ in number of "
  "classes, class balance, size, resolution and image source, absolute accuracies are not compared between them; "
  "RQ3 concerns the pattern of results, not transfer of models between datasets.")

H("2.6.2. Statistical analysis", 3)
dw_ex = STATS["dw9"].get("sensitivity", {}).get("excluded")
P("Uncertainty in test accuracy and macro-F1 was expressed as 95% percentile confidence intervals from 2,000 "
  "bootstrap resamples of the test images (Efron and Tibshirani, 1993). The same resamples were used for all 78 "
  "models of a dataset, so intervals for differences are paired; they were computed for each gain Δ, for each "
  "classifier's mean Δ over the six backbones (criterion ii), for the accuracy difference between each backbone and "
  "the most accurate one, and for Spearman's ρ. Each hybrid was compared with its E2E model by an exact (binomial) "
  "McNemar test on the discordant test images (McNemar, 1947), with Holm correction over the 72 comparisons per "
  "dataset (Holm, 1979). E2E training-set accuracy was obtained by applying each fine-tuned output layer to the "
  "stored training features. For GBIF-Invasive-Field, E2E test predictions were recomputed in the same way from the "
  "stored test features; they reproduced the reported accuracies exactly and agreed with full forward passes for "
  "every image where both were available. Sensitivity analyses repeated the evaluation without the "
  f"{scr['test_excluded_sensitivity']} GBIF-Invasive-Field test images that have a near-copy in the training or "
  f"validation set or come from the survey dataset ({n_tt} and {scr['usfws_by_split'][2]} images, overlapping), and "
  + (f"without the {dw_ex} flagged DeepWeeds test images." if dw_ex else
     "==without the flagged DeepWeeds test images [running]==.") +
  " No model was retrained for these analyses. Because each network was trained once, the intervals and tests "
  "reflect test-set sampling only, not variation between training runs; differences whose paired interval includes "
  "zero are reported as no detectable effect.")

# ---------------------------------------------------------------- 2.7 implementation
H("2.7. Implementation and reproducibility", 2)
P("Experiments were implemented in Python 3.9.6 with PyTorch 2.8.0 and torchvision 0.23.0 (Paszke et al., 2019), "
  "scikit-learn 1.6.1 (Pedregosa et al., 2011), XGBoost 2.1.4 (Chen and Guestrin, 2016) and SciPy 1.13.1, and run on an Apple M4 "
  "system (24 GB unified memory) with the Metal Performance Shaders (MPS) backend. Fine-tuning and feature "
  f"extraction took {min(hours):.1f}–{max(hours):.1f} h per network. Data partitioning and the classical "
  "classifiers used a fixed seed (42); initialisation of the new output layer, mini-batch order and augmentation "
  "were not seeded, and each network was trained once per dataset. Preliminary runs of the same pipeline used an "
  "earlier version of the GBIF dataset that also contained herbarium specimens, and DeepWeeds without its negative "
  "class (eight classes); the decision to restrict the GBIF dataset to field photographs was made after those runs, "
  "which are not reported.")

H("Data and code availability", 2)
P("DeepWeeds is publicly available (Olsen et al., 2019). The GBIF-Invasive-Field manifest and all code are "
  "available at https://github.com/PlabonKumarsaha/Fusion_Weed_classification. The occurrence records used are "
  f"cited as GBIF.org ==(date) GBIF Derived Dataset, https://doi.org/10.15468/[DOI to be registered]==, which "
  f"credits the {len(src)} source datasets.")

# ---------------------------------------------------------------- references
H("References", 2)
REFS = [
    "Affouard, A., Joly, A., Lombardo, J., Champ, J., Goeau, H., Chouet, M., Gresse, H., Bonnet, P., 2025. Pl@ntNet "
    "observations. Version 1.9. Pl@ntNet. Occurrence dataset https://doi.org/10.15468/gtebaa accessed via GBIF.org in "
    "October 2026.",
    "Chen, T., Guestrin, C., 2016. XGBoost: A scalable tree boosting system. In: Proc. 22nd ACM SIGKDD Int. Conf. "
    "Knowledge Discovery and Data Mining, pp. 785–794.",
    "Efron, B., Tibshirani, R.J., 1993. An Introduction to the Bootstrap. Chapman & Hall, New York.",
    "He, K., Zhang, X., Ren, S., Sun, J., 2016. Deep residual learning for image recognition. In: Proc. CVPR, "
    "pp. 770–778.",
    "Holm, S., 1979. A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6, "
    "65–70.",
    "Huang, G., Liu, Z., van der Maaten, L., Weinberger, K.Q., 2017. Densely connected convolutional networks. In: "
    "Proc. CVPR, pp. 4700–4708.",
    "iNaturalist contributors, iNaturalist, 2026. iNaturalist Research-grade Observations. iNaturalist.org. "
    "Occurrence dataset https://doi.org/10.15468/ab3s5x accessed via GBIF.org in October 2026.",
    "Kingma, D.P., Ba, J., 2015. Adam: A method for stochastic optimization. In: Proc. ICLR.",
    "Lowe, S., Browne, M., Boudjelas, S., De Poorter, M., 2000. 100 of the World's Worst Invasive Alien Species: A "
    "selection from the Global Invasive Species Database. Invasive Species Specialist Group (ISSG), IUCN, Auckland.",
    "Luque, G.M., Bellard, C., Bertelsmeier, C., Bonnaud, E., Genovesi, P., Simberloff, D., Courchamp, F., 2014. The "
    "100th of the world's worst invasive alien species. Biological Invasions 16, 981–985.",
    "McNemar, Q., 1947. Note on the sampling error of the difference between correlated proportions or percentages. "
    "Psychometrika 12, 153–157.",
    "Observation.org, 2026. Observation.org, Nature data from around the World. Occurrence dataset "
    "https://doi.org/10.15468/5nilie accessed via GBIF.org in October 2026.",
    "Olsen, A., Konovalov, D.A., Philippa, B., et al., 2019. DeepWeeds: A multiclass weed species image dataset for "
    "deep learning. Scientific Reports 9, 2058.",
    "Oquab, M., Darcet, T., Moutakanni, T., et al., 2024. DINOv2: Learning robust visual features without "
    "supervision. Transactions on Machine Learning Research.",
    "Paszke, A., Gross, S., Massa, F., et al., 2019. PyTorch: An imperative style, high-performance deep learning "
    "library. In: Advances in Neural Information Processing Systems 32.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., et al., 2011. Scikit-learn: Machine learning in Python. Journal of "
    "Machine Learning Research 12, 2825–2830.",
    "Radosavovic, I., Kosaraju, R.P., Girshick, R., He, K., Dollár, P., 2020. Designing network design spaces. In: "
    "Proc. CVPR, pp. 10428–10436.",
    "Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., Chen, L.-C., 2018. MobileNetV2: Inverted residuals and linear "
    "bottlenecks. In: Proc. CVPR, pp. 4510–4520.",
    "Shaukat, K., Luo, S., Varadharajan, V., 2023. A novel deep learning-based approach for malware detection. "
    "Engineering Applications of Artificial Intelligence 122, 106030.",
    "Simonyan, K., Zisserman, A., 2015. Very deep convolutional networks for large-scale image recognition. In: "
    "Proc. ICLR.",
    "Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., Salakhutdinov, R., 2014. Dropout: A simple way to "
    "prevent neural networks from overfitting. Journal of Machine Learning Research 15, 1929–1958.",
    "Wu, Y., He, Y., Wang, Y., 2023. Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23 (16), "
    "7153.",
]
for r in REFS:
    p = P(r, size=10, after=2); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.line_spacing = 1.15

# ---------------------------------------------------------------- supplementary table S1
doc.add_page_break()
P("**Supplementary Table S1.** GBIF-Invasive-Field species (GBIF accepted names) and number of images.", size=10,
  after=4)
sp = sorted((accepted(s), int(s["kept"])) for s in summ)
third = -(-len(sp) // 3); cols = [sp[i * third:(i + 1) * third] for i in range(3)]
table(["Species", "Images"] * 3,
      [sum(([f"*{c[r][0]}*", f"{c[r][1]:,}"] if r < len(c) else ["", ""] for c in cols), []) for r in range(third)],
      [3.9, 1.4] * 3)

P("**Supplementary Table S2.** Composition of GBIF-Invasive-Field.", size=10, after=4)
table(["Attribute", "Value"], [
    ["Source datasets (GBIF)", f"iNaturalist research-grade observations {pct(src[INAT])}; Observation.org "
     f"{pct(src[OBSORG])}; Pl@ntNet observations {pct(src[PLANTNET])}; "
     f"{len(src) - 3} other datasets {pct(n_fld - src[INAT] - src[OBSORG] - src[PLANTNET])}"],
    ["Countries and territories", f"{len(cty)}; most frequent: United States {pct(cty['US'])}, Taiwan "
     f"{pct(cty['TW'])}, Australia {pct(cty['AU'])}; {n_nocty} images without country"],
    ["Licences", f"CC BY-NC 4.0 {pct(lic['by-nc'])}; CC BY 4.0 {pct(lic['by'])}; CC0 1.0 {pct(lic['cc0'])}"],
    ["Contributors", f"Share of a species' images from its most frequent rights holder: median "
     f"{100 * statistics.median(t for t, _ in top_share):.1f}%, maximum {100 * top_share[-1][0]:.1f}% "
     f"(*{top_share[-1][1].replace('_', ' ').capitalize()}*); {n_noholder} images without a recorded rights holder"],
    ["Eligible records sampled from", f"{n_avail:,}"],
], [4.5, 11.5])

out = f"{ROOT}/paper/Methods_Manuscript.docx"
doc.save(out); print("saved", out, "| tables", TN[0], "| figures", FN[0])
