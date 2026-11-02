"""
Extra analysis for the paper, mirroring the reporting of Shaukat et al. (2023):

  1. Precision / recall / F1 / confusion matrices for the best base model + classifier combinations,
     by refitting the classifiers on the cached penultimate features (same pipeline and seed as
     hd_heads.py; accuracies are checked against the stored results).
  2. Wilcoxon signed-rank test of each classifier against the end-to-end (E2E) model, paired over
     base models x datasets, with Holm correction.
  3. Figures: framework diagram and confusion matrices.

No new training. Writes paper/extra_results.json and paper/fig_*.png.
    .venv/bin/python paper/analysis_extra.py
"""
import os, json, warnings
import numpy as np
from scipy.stats import wilcoxon
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from hd_heads import HEADS
from hd_common import CLASSES

warnings.filterwarnings("ignore")
OUT = "paper"
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
H12 = list(HEADS)
RUNS = {"GBIF-649": "results_hd_900", "DeepWeeds": "results_hd_rev", "GBIF-Living": "results_hd_living"}
LABELS = ["Chinee apple", "Lantana", "Parkinsonia", "Parthenium", "Prickly acacia", "Rubber vine", "Siam weed", "Snake weed"]
g = lambda d: d["in_domain"] if "in_domain" in d else d["gbif_test"]

def available(folder): return all(os.path.exists(f"{folder}/heads/{b}.json") for b in BB)

# ---------------------------------------------------------------- 1. detailed metrics for best combos
def detailed(folder, b, head):
    d = np.load(f"{folder}/feats/{b}.npz")
    clf = make_pipeline(StandardScaler(), HEADS[head]()).fit(d["Xtr"].astype(np.float32), d["ytr"])
    p = clf.predict(d["Xte"].astype(np.float32)); y = d["yte"]
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, average="macro", zero_division=0)
    _, _, f1c, _ = precision_recall_fscore_support(y, p, average=None, zero_division=0)
    stored = g(json.load(open(f"{folder}/heads/{b}.json"))[head])["acc"]
    acc = accuracy_score(y, p)
    assert abs(acc - stored) < 0.002, f"refit mismatch {folder} {b} {head}: {acc} vs {stored}"
    return dict(acc=acc, precision=pr, recall=rc, f1=f1, per_class_f1=f1c.tolist(),
                confusion=confusion_matrix(y, p, labels=range(8)).tolist())

R = {"detailed": {}, "wilcoxon": {}}
for ds, folder in RUNS.items():
    if not available(folder): print(f"skip {ds}: run incomplete"); continue
    R["detailed"][ds] = {}
    for head in ["kNN", "RF", "SVM", "LR"]:
        R["detailed"][ds][f"regnet_y_32gf | {head}"] = detailed(folder, "regnet_y_32gf", head)
        print(ds, head, {k: round(v, 4) for k, v in R["detailed"][ds][f"regnet_y_32gf | {head}"].items()
                         if k in ("acc", "precision", "recall", "f1")}, flush=True)

# ---------------------------------------------------------------- 2. Wilcoxon signed-rank vs E2E
def acc(folder, b, c):
    return g(json.load(open(f"{folder}/e2e/{b}.json")) if c == "E2E" else json.load(open(f"{folder}/heads/{b}.json"))[c])["acc"]

done = [f for ds, f in RUNS.items() if available(f)]
rows = []
for c in H12:
    diff = np.array([100 * (acc(f, b, c) - acc(f, b, "E2E")) for f in done for b in BB])
    nz = diff[diff != 0]
    p = float(wilcoxon(nz).pvalue) if len(nz) >= 2 else 1.0
    rows.append(dict(head=c, n=int(len(diff)), mean=float(diff.mean()), median=float(np.median(diff)),
                     wins=int((diff > 0).sum()), ties=int((diff == 0).sum()), losses=int((diff < 0).sum()), p=p))
order = np.argsort([r["p"] for r in rows]); run_max = 0.0
for i, j in enumerate(order):
    run_max = max(run_max, min(1.0, (len(rows) - i) * rows[j]["p"])); rows[j]["p_holm"] = run_max
R["wilcoxon"] = dict(datasets=[ds for ds, f in RUNS.items() if available(f)], rows=rows)
for r in rows: print(f"{r['head']:9s} mean {r['mean']:+.2f} median {r['median']:+.2f} W/T/L {r['wins']}/{r['ties']}/{r['losses']}  p={r['p']:.4f}  holm={r['p_holm']:.4f}")
json.dump(R, open(f"{OUT}/extra_results.json", "w"), indent=2)

# ---------------------------------------------------------------- 3. figures
def box(ax, x, y, w, h, text, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec="#333333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, family="serif", wrap=True)

def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#333333"))

fig, ax = plt.subplots(figsize=(10, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off")
box(ax, 0.1, 1.3, 1.6, 1.0, "Weed images\n(GBIF-649, GBIF-Living\nor DeepWeeds)\n224 × 224", "#E8EEF7")
box(ax, 2.1, 1.3, 1.7, 1.0, "Pre-processing\n& augmentation\n(train split only)", "#E8EEF7")
box(ax, 4.2, 1.3, 1.9, 1.0, "ImageNet-pretrained CNN\nfine-tuned end to end\n(dropout 0.5 → dense 8)", "#FCEBD7")
box(ax, 6.5, 2.35, 1.6, 0.85, "Softmax output\n(E2E baseline)", "#F3F3F3")
box(ax, 6.5, 0.35, 1.6, 0.95, "Penultimate-layer\nfeatures\n(1,280–4,096-d)", "#FCEBD7")
box(ax, 8.4, 0.35, 1.5, 0.95, "StandardScaler +\n12 classical\nclassifiers", "#DFF0E1")
box(ax, 8.4, 2.35, 1.5, 0.85, "Predicted species\n(8 classes)", "#F3F3F3")
arrow(ax, 1.7, 1.8, 2.1, 1.8); arrow(ax, 3.8, 1.8, 4.2, 1.8)
arrow(ax, 6.1, 2.0, 6.5, 2.75); arrow(ax, 6.1, 1.6, 6.5, 0.85)
arrow(ax, 8.1, 0.82, 8.4, 0.82); arrow(ax, 8.1, 2.77, 8.4, 2.77); arrow(ax, 9.15, 1.3, 9.15, 2.35)
ax.text(5.15, 3.35, "Stage 1: fine-tuning", ha="center", fontsize=9, style="italic", family="serif")
ax.text(8.2, 0.08, "Stage 2: classical classifier on deep features", ha="center", fontsize=9, style="italic", family="serif")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_framework.png", dpi=300); plt.close()

if R["detailed"]:
    pairs = [(ds, k) for ds in R["detailed"] for k in R["detailed"][ds]
             if k.endswith("kNN") and ds == "GBIF-649" or k.endswith("RF") and ds == "DeepWeeds"]
    fig, axes = plt.subplots(1, len(pairs), figsize=(5.2 * len(pairs), 4.6))
    for ax, (ds, k) in zip(np.atleast_1d(axes), pairs):
        cm = np.array(R["detailed"][ds][k]["confusion"]); cmn = cm / cm.sum(1, keepdims=True)
        ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
        for i in range(8):
            for j in range(8):
                if cm[i, j]: ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7.5,
                                     color="white" if cmn[i, j] > 0.6 else "black")
        ax.set_xticks(range(8)); ax.set_yticks(range(8))
        ax.set_xticklabels(LABELS, rotation=45, ha="right", fontsize=7.5); ax.set_yticklabels(LABELS, fontsize=7.5)
        ax.set_xlabel("Predicted", fontsize=8.5); ax.set_ylabel("True", fontsize=8.5)
        ax.set_title(f"({'ab'[pairs.index((ds, k))]}) {ds}: RegNetY-32GF + {k.split(' | ')[1]}", fontsize=9)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_confusion.png", dpi=300); plt.close()
print("saved extra_results.json and figures")
