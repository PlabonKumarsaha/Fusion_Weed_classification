"""
Methodology diagrams for the thesis chapter, in the style of fig_method_pipeline.py:

  fig_gbif_construction.png   how GBIF-Invasive-Field was built (selection funnel with counts)
  fig_data_split.png          stratified 60/20/20 split of both datasets and the role of each part
  fig_hybrid_stage.png        Stage 2: features -> standardisation -> 12 classical classifiers, compared with E2E
  fig_experiment_grid.png     2 datasets x 6 CNNs x (E2E + 12 classifiers) and the research question each answers

Counts are read from the dataset files.

    .venv/bin/python paper/fig_methodology_diagrams.py
"""
import os, csv, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/paper"
BLUE, ORANGE, GREEN, GREY, RED, PURPLE = "#E8EEF7", "#FCEBD7", "#DFF0E1", "#F3F3F3", "#C0392B", "#EDE3F3"
plt.rcParams["font.family"] = "serif"


def box(ax, x, y, w, h, text, fc, fs=9, bold_first=False, ec="#333333", ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=1, ls=ls))
    if bold_first:
        head, _, rest = text.partition("\n")
        ax.text(x + w / 2, y + h - 0.22, head, ha="center", va="center", fontsize=fs + 0.3, weight="bold")
        ax.text(x + w / 2, y + (h - 0.4) / 2, rest, ha="center", va="center", fontsize=fs)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, x1, y1, x2, y2, c="#333333", lw=1.1):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=lw, color=c))


def save(fig, name):
    fig.savefig(f"{OUT}/{name}", dpi=250, bbox_inches="tight"); plt.close(fig); print("saved", name)


# ---------------------------------------------------------------- facts
summ = list(csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/species_summary.csv")))
kept = [s for s in summ if int(s["kept"]) >= 300]
man = list(csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/manifest.csv")))
src = collections.Counter(m["dataset"] for m in man)
n_cty = len({m["country"] for m in man if m["country"]})
n_avail = sum(int(s["available"]) for s in kept)
dropped = [(s["species"], int(s["kept"])) for s in summ if int(s["kept"]) < 300]
dw = {c: len(os.listdir(f"{ROOT}/weeds/dw9/{c}")) for c in os.listdir(f"{ROOT}/weeds/dw9")
      if os.path.isdir(f"{ROOT}/weeds/dw9/{c}")}

# ---------------------------------------------------------------- 1. GBIF construction funnel
fig, ax = plt.subplots(figsize=(10, 8.0)); ax.set_xlim(0, 10); ax.set_ylim(0.75, 10.4); ax.axis("off")
steps = [
    ("Target species", "Plant species on the IUCN list of the 100 world's worst invasive alien species\n"
     "(Lowe et al., 2000; 2013 update, Luque et al., 2014)", BLUE),
    ("Remove non-weeds", "2 marine seaweeds excluded (Caulerpa taxifolia, Undaria pinnatifida)\n→ 35 species; names "
     "matched to the GBIF taxonomy (synonyms included)", BLUE),
    ("Query the GBIF occurrence API (October 2026)", "Records with photographs · basis of record HUMAN_OBSERVATION "
     "(no herbarium sheets)\n· licence CC0, CC BY 4.0 or CC BY-NC 4.0", ORANGE),
    ("Download images", "One photo per record, from randomly ordered result pages · shorter side stored at ≤ 512 px\n"
     "· discard images < 128 px, files > 25 MB, downloads > 30 s, unreadable files", ORANGE),
    ("Balance the classes", "Up to 1,000 images per species · species with < 300 usable images removed:\n"
     + ", ".join(f"{n} ({k})" for n, k in dropped), ORANGE),
    ("GBIF-Invasive-Field", f"{len(kept)} species · {len(man):,} images (from {n_avail:,} eligible records)\n"
     f"{100 * src.most_common(1)[0][1] / len(man):.1f}% iNaturalist · {n_cty} countries and territories\n"
     "a manifest lists every image's GBIF record, licence and rights holder", GREEN),
]
y, h = 9.0, 1.15
for i, (head, body, fc) in enumerate(steps):
    w = 9.0 - 0.3 * i
    x = (10 - w) / 2
    hh = h + (0.3 if i == len(steps) - 1 else 0); yy = y - (0.3 if i == len(steps) - 1 else 0)
    box(ax, x, yy, w, hh, f"{head}\n{body}", fc, fs=8.6, bold_first=True)
    if i < len(steps) - 1: arrow(ax, 5, y, 5, y - 0.38)
    y -= h + 0.38
ax.set_title("How GBIF-Invasive-Field was built", fontsize=12, loc="left")
save(fig, "fig_gbif_construction.png")

# ---------------------------------------------------------------- 2. data split
fig, ax = plt.subplots(figsize=(11, 5.2)); ax.set_xlim(0, 11); ax.set_ylim(0, 5.6); ax.axis("off")
ax.set_title("Stratified 60 / 20 / 20 split (seed 42), made once and shared by all 78 models of a dataset",
             fontsize=11.5, loc="left")
rows = [("DeepWeeds", f"{sum(dw.values()):,} images, 9 classes", (10502, 3498, 3509)),
        ("GBIF-Invasive-Field", f"{len(man):,} images, {len(kept)} classes", (19494, 6498, 6498))]
cols = [("Training 60%", BLUE), ("Validation 20%", ORANGE), ("Test 20%", GREEN)]
for r, (name, sub, n) in enumerate(rows):
    y = 4.55 - r * 1.15; x = 2.6
    ax.text(0.05, y + 0.42, name, fontsize=10, weight="bold"); ax.text(0.05, y + 0.08, sub, fontsize=8.6)
    for (lab, fc), k, frac in zip(cols, n, (0.6, 0.2, 0.2)):
        w = 8.2 * frac
        ax.add_patch(Rectangle((x, y), w, 0.75, fc=fc, ec="#333333", lw=1))
        ax.text(x + w / 2, y + 0.375, f"{lab}\n{k:,} images", ha="center", va="center", fontsize=8.8)
        x += w
ax.text(0.05, 2.75, "Within every class the images are shuffled and divided 60/20/20, so each class keeps the same "
        "share in all three parts.", fontsize=8.8, style="italic")
roles = [("Training set", "• fine-tunes the CNNs (Stage 1)\n• fits the 12 classical\n  classifiers (Stage 2)", BLUE),
         ("Validation set", "• checked after every epoch\n• halves the learning rate\n• decides when to stop\n"
          "• not used in Stage 2", ORANGE),
         ("Test set", "• untouched during training\n• used once, at the end\n• same images for every model\n"
          "• all reported results", GREEN)]
for i, (head, body, fc) in enumerate(roles):
    box(ax, 0.3 + i * 3.6, 0.1, 3.3, 2.25, f"{head}\n{body}", fc, fs=8.8, bold_first=True)
save(fig, "fig_data_split.png")

# ---------------------------------------------------------------- 3. hybrid stage
fig, ax = plt.subplots(figsize=(12, 6.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 6.9); ax.axis("off")
ax.set_title("Stage 2: hybrid models — the fine-tuned CNN supplies the features, a classical classifier makes the "
             "decision", fontsize=11.5, loc="left")
box(ax, 0.1, 3.0, 1.9, 1.5, "Fine-tuned CNN\n(from Stage 1,\nweights frozen;\nno dropout,\nno augmentation)", ORANGE,
    fs=8.4, bold_first=True)
box(ax, 2.4, 3.0, 2.0, 1.5, "1. Feature extraction\nlast hidden layer\n→ 1,280–4,096\nnumbers per image", ORANGE,
    fs=8.4, bold_first=True)
box(ax, 4.8, 3.0, 2.0, 1.5, "2. Standardisation\nzero mean, unit\nvariance; computed\non training set only",
    BLUE, fs=8.4, bold_first=True)
arrow(ax, 2.0, 3.75, 2.4, 3.75); arrow(ax, 4.4, 3.75, 4.8, 3.75)
fam = [("Kernel", "SVM"), ("Linear", "LR · LDA"), ("Instance-based", "kNN"), ("Single tree", "DT"),
       ("Bagging", "RF · Bagging"), ("Boosting", "AdaBoost · GB · HGB · XGB"),
       ("Probabilistic", "Gaussian NB")]
ax.text(9.0, 6.55, "3. Classification: 12 classifiers (default settings, seed 42)", ha="center", fontsize=9.3,
        weight="bold")
for i, (f, c) in enumerate(fam):
    yy = 5.85 - i * 0.78
    box(ax, 7.4, yy, 3.2, 0.62, f"{f}:  {c}", GREEN, fs=8.5)
    arrow(ax, 6.8, 3.75, 7.4, yy + 0.31, c="#888888", lw=0.7)
    arrow(ax, 10.6, yy + 0.31, 11.0, 3.75, c="#888888", lw=0.7)
box(ax, 11.0, 3.05, 0.95, 1.4, "class\nlabel\nper\nimage", GREY, fs=8.4)
box(ax, 0.1, 0.2, 6.7, 1.75, "Compared with the CNN alone (E2E)\nSame fine-tuned network, same training images, same "
    "test images:\nthe only difference is the final decision (softmax layer vs classical classifier).\n"
    "Gain Δ = accuracy(hybrid) − accuracy(E2E), in percentage points", PURPLE, fs=8.6, bold_first=True)
box(ax, 7.4, 0.2, 4.55, 0.8, "6 CNNs × 12 classifiers = 72 hybrid models per dataset", GREY, fs=8.8)
save(fig, "fig_hybrid_stage.png")

# ---------------------------------------------------------------- 4. experiment grid
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
heads = ["E2E", "SVM", "LR", "HGB", "kNN", "RF", "XGB", "LDA", "Bag", "GB", "Ada", "DT", "NB"]
nets = ["MobileNetV2", "ResNet-50", "DenseNet-201", "VGG16", "VGG19", "RegNetY-32GF"]
for ax, name in zip(axes, ("DeepWeeds (Australia)", "GBIF-Invasive-Field (global)")):
    ax.set_xlim(-0.2, 13.2); ax.set_ylim(-1.6, 7.4); ax.axis("off"); ax.invert_yaxis()
    ax.text(6.5, -1.1, name, ha="center", fontsize=11, weight="bold")
    for j, hd in enumerate(heads):
        ax.text(j + 0.5, -0.25, hd, ha="center", fontsize=7.8, rotation=0, weight="bold" if j == 0 else None)
    for i, nt in enumerate(nets):
        ax.text(-0.1, i + 0.5, nt, ha="right", va="center", fontsize=8.3)
        for j in range(13):
            ax.add_patch(Rectangle((j, i), 1, 1, fc=GREY if j == 0 else GREEN, ec="white", lw=1.5))
    ax.add_patch(Rectangle((0, 0), 1, 6, fill=False, ec="#1F618D", lw=2))
    ax.add_patch(Rectangle((1, 0), 12, 6, fill=False, ec="#2E7D32", lw=2))
    ax.text(0.5, 6.55, "CNN alone", ha="center", fontsize=9, color="#1F618D", weight="bold")
    ax.text(7.0, 6.55, "each hybrid is compared with the CNN alone in its row", ha="center", fontsize=9,
            color="#2E7D32", weight="bold")
fig.suptitle("Experimental design: 2 datasets × 6 CNNs × (CNN alone + 12 classifiers) = 156 models; all scored on "
             "the test set of their dataset", fontsize=11.5, x=0.5, y=1.02)
fig.text(0.5, -0.04, "The two grids are then compared: do the same CNNs rank highest, and do the classifiers help "
         "or hurt in the same way on both datasets?", ha="center", fontsize=10, color="#7D3C98", weight="bold")
plt.tight_layout(); save(fig, "fig_experiment_grid.png")
