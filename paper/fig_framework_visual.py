"""
Visual overview of the proposed hybrid framework, drawn with real data: example weed photographs from both datasets,
the stratified split, the fine-tuned CNN, one real penultimate-layer feature vector (ResNet-50, DeepWeeds), and an SVM
trained on real ResNet-50 features of three DeepWeeds classes (projected to 2-D with PCA for display only).

    .venv/bin/python paper/fig_framework_visual.py   ->  paper/fig_framework_visual.png
"""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from PIL import Image
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from hd_heads import HEADS      # the same 12 classifiers and default settings as the experiments

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plt.rcParams["font.family"] = "DejaVu Sans"
DW = [("chinee_apple", "20160928-140314-0.jpg"), ("lantana", "20161207-112141-0.jpg"),
      ("parthenium", "20170906-091113-4.jpg"), ("negative", "20161207-112417-0.jpg")]
# GBIF-Weeds thumbnails: CC0 photos, the same four shown in Fig. 2 (GBIF occurrence keys 4599837102, 4039296414,
# 4993958353, 6334984865)
GB = ["lantana_camara/lantana_camara_0046.jpg", "pontederia_crassipes/pontederia_crassipes_0009.jpg",
      "cyperus_rotundus/cyperus_rotundus_0048.jpg", "parthenium_hysterophorus/parthenium_hysterophorus_0004.jpg"]
CLS = {0: ("Chinee apple", "#E74C3C"), 1: ("Lantana", "#27AE60"), 4: ("Parthenium", "#2E86C1")}   # DeepWeeds indices

fig = plt.figure(figsize=(16, 9.6))


def link(p1, p2, style="dotted", rad=0.0, color="#333333", lw=1.6):
    fig.add_artist(FancyArrowPatch(p1, p2, transform=fig.transFigure, arrowstyle="-|>", mutation_scale=16, lw=lw,
                                   color=color, linestyle=style, connectionstyle=f"arc3,rad={rad}"))


def path(points, color="#333333", lw=1.6):
    """Dotted elbow connector through figure-coordinate points, arrow on the last segment."""
    xs, ys = zip(*points)
    fig.add_artist(plt.Line2D(xs[:-1], ys[:-1], transform=fig.transFigure, ls=":", lw=lw, color=color))
    link(points[-2], points[-1], color=color, lw=lw)


def label(x, y, text, fs=12.5, **kw):
    fig.text(x, y, text, ha="center", va="top", fontsize=fs, weight="bold", **kw)


# ---------------------------------------------------------------- 1. image datasets (2 x 4 thumbnails)
def square(path):
    im = Image.open(path).convert("RGB"); w, h = im.size; s = min(w, h)
    return im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((256, 256))


for r, files in enumerate([[f"{ROOT}/weeds/dw9/{c}/{f}" for c, f in DW],
                           [f"{ROOT}/weeds/gbif_weeds/{f}" for f in GB]]):
    for c, f in enumerate(files):
        ax = fig.add_axes([0.015 + c * 0.052, 0.80 - r * 0.092, 0.05, 0.088]); ax.imshow(square(f)); ax.axis("off")
fig.text(0.008, 0.844, "DeepWeeds", rotation=90, va="center", ha="right", fontsize=9, color="#555555")
fig.text(0.008, 0.752, "GBIF", rotation=90, va="center", ha="right", fontsize=9, color="#555555")
label(0.118, 0.695, "Weed image datasets\n(DeepWeeds · GBIF-Weeds)")

# ---------------------------------------------------------------- 2. stratified split
ax = fig.add_axes([0.255, 0.70, 0.085, 0.27]); ax.set_xlim(0, 1); ax.set_ylim(0, 3); ax.axis("off")
for i, (t, fc) in enumerate((("Training\n60%", "#E8EEF7"), ("Validation\n20%", "#FCEBD7"), ("Testing\n20%", "#DFF0E1"))):
    ax.add_patch(Rectangle((0, 2 - i), 1, 1, fc=fc, ec="black", lw=1.4))
    ax.text(0.5, 2.5 - i, t, ha="center", va="center", fontsize=11.5, weight="bold")
for y in (0.925, 0.835, 0.745):
    link((0.228, y - 0.03), (0.255, y - 0.03))
label(0.298, 0.685, "Stratified split\n(seed 42)")

# ---------------------------------------------------------------- 3. pretrained CNN + transfer learning
ax = fig.add_axes([0.385, 0.69, 0.40, 0.29]); ax.set_xlim(0, 10); ax.set_ylim(-0.6, 5.4); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.1, -0.15), 6.2, 5.3, boxstyle="round,pad=0.05,rounding_size=0.35", fill=False,
                            ec="black", lw=2.6, ls=(0, (6, 2, 1, 2))))
cols = ["#AED6F1", "#F9E79F", "#D7BDE2", "#AEB6BF"]
X = [0.9, 2.5, 4.1, 5.7]; Y = [0.5, 1.5, 2.5, 3.5, 4.5]
for i in range(3):
    for a in Y:
        for b in Y: ax.plot([X[i], X[i + 1]], [a, b], color="#555555", lw=0.45, ls=(0, (1, 1.5)), zorder=1)
for x, c in zip(X, cols):
    for y in Y: ax.scatter(x, y, s=260, color=c, ec="#333333", lw=1.1, zorder=3)
# new head: dropout -> K outputs -> softmax
ax.scatter(7.0, 2.5, s=300, color="#BBBBBB", ec="#333333", zorder=3); ax.text(7.0, 2.5, "×", ha="center", va="center",
                                                                               fontsize=11, color="#C0392B", zorder=4)
for y in Y: ax.plot([5.7, 7.0], [y, 2.5], color="#999999", lw=0.6, ls=":", zorder=1)
for y, c in zip((1.6, 2.5, 3.4), ("#E74C3C", "#27AE60", "#2E86C1")):
    ax.plot([7.0, 8.1], [2.5, y], color="#999999", lw=0.6, ls=":", zorder=1)
    ax.scatter(8.1, y, s=230, color=c, ec="#333333", zorder=3)
    ax.plot([8.1, 9.3], [y, 2.5], color="#999999", lw=0.6, ls=":", zorder=1)
ax.scatter(9.3, 2.5, s=300, color="#5D6D7E", ec="#333333", zorder=3)
for x, t in ((7.0, "dropout\np = 0.5"), (8.1, "K class\noutputs"), (9.3, "softmax")):
    ax.text(x, 0.45 if x != 8.1 else 0.55, t, ha="center", va="top", fontsize=8.5, color="#333333")
label(0.535, 1.035, "Pre-trained CNN and transfer learning (ImageNet weights, all layers fine-tuned)", fs=12.5)
fig.text(0.535, 0.995, "6 backbones: MobileNetV2 · ResNet-50 · DenseNet-201 · VGG16 · VGG19 · RegNetY-32GF",
         ha="center", va="top", fontsize=10, color="#333333")
fig.text(0.622, 0.62, "penultimate-layer features", fontsize=8.5, color="#333333", ha="left")
link((0.340, 0.925), (0.392, 0.925))                                     # training -> network
fig.text(0.366, 0.94, "fine-tune", ha="center", fontsize=8.5, color="#555555")
link((0.340, 0.835), (0.392, 0.835), style="dashed", color="#E67E22")    # validation -> network
fig.text(0.366, 0.85, "early stop", ha="center", fontsize=8.5, color="#E67E22")

# E2E output
ax = fig.add_axes([0.83, 0.79, 0.16, 0.12]); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.03, 0.08), 0.94, 0.84, boxstyle="round,pad=0.02,rounding_size=0.08", fc="#F3F3F3",
                            ec="#333333", lw=1.2, transform=ax.transAxes))
ax.text(0.5, 0.5, "CNN alone (E2E)\nprediction from the\nnetwork's own softmax:\nbaseline accuracy", ha="center", va="center", fontsize=10.5,
        weight="bold", transform=ax.transAxes)
link((0.785, 0.835), (0.83, 0.85))

# ---------------------------------------------------------------- 4. extracted features (real vector)
f = np.load(f"{ROOT}/results_hd_dw9/feats/resnet50.npz")
Xtr, ytr = f["Xtr"].astype(np.float32), f["ytr"]
z = StandardScaler().fit(Xtr).transform(Xtr[:1])[0][:24]
ax = fig.add_axes([0.04, 0.12, 0.17, 0.36])
ax.imshow(np.tile(z, (10, 1)), aspect="auto", cmap="Spectral", vmin=-2.5, vmax=2.5)
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_lw(1.8)
label(0.125, 0.105, "Extracted deep features (1-D)", fs=12)
fig.text(0.125, 0.077, "1,280–4,096 values per image, standardised", ha="center", va="top", fontsize=10)
fig.text(0.125, 0.49, "first 24 of 2,048 values (ResNet-50, one DeepWeeds image)", ha="center", fontsize=8,
         color="#555555")
path([(0.613, 0.70), (0.613, 0.555), (0.125, 0.555), (0.125, 0.505)])          # penultimate layer -> features

# ---------------------------------------------------------------- 5. classical classifier (real SVM on real features)
rng = np.random.default_rng(0)
idx = np.concatenate([rng.choice(np.where(ytr == k)[0], 70, replace=False) for k in CLS])
Z = PCA(2, random_state=0).fit_transform(StandardScaler().fit_transform(Xtr[idx]))
keys = list(CLS); yy = np.array([keys.index(k) for k in ytr[idx]])          # 0..2 (XGBoost needs consecutive labels)
gx, gy = np.meshgrid(np.linspace(Z[:, 0].min() - 3, Z[:, 0].max() + 3, 200),
                     np.linspace(Z[:, 1].min() - 3, Z[:, 1].max() + 3, 200))
ORDER = [("SVM", "kernel"), ("LR", "linear"), ("LDA", "linear"), ("kNN", "neighbours"), ("DT", "single tree"),
         ("RF", "bagging"), ("Bagging", "bagging"), ("AdaBoost", "boosting"), ("GradBoost", "boosting"),
         ("HGB", "boosting"), ("XGBoost", "boosting"), ("NB", "probabilistic")]
SHOW = {"GradBoost": "GB", "XGBoost": "XGB"}
x0, y0, w, h, gxp, gyp = 0.285, 0.13, 0.082, 0.098, 0.009, 0.022       # 4 x 3 grid of small decision maps
for n, (name, fam) in enumerate(ORDER):
    r, c = divmod(n, 4)
    ax = fig.add_axes([x0 + c * (w + gxp), y0 + (2 - r) * (h + gyp), w, h])
    G = HEADS[name]().fit(Z, yy).predict(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape)
    ax.contourf(gx, gy, G, levels=[-0.5, 0.5, 1.5, 2.5], colors=[CLS[k][1] for k in keys], alpha=0.18)
    ax.contour(gx, gy, G, levels=[0.5, 1.5], colors="#1F618D", linewidths=0.9)
    for j, k in enumerate(keys):
        m = yy == j; ax.scatter(Z[m, 0], Z[m, 1], s=3, color=CLS[k][1], lw=0)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{SHOW.get(name, name)} ({fam})", fontsize=8.2, pad=2)
label(0.455, 0.105, "Final classical classifier: 12 alternatives", fs=12)
fig.text(0.455, 0.077, "Each map shows how one classifier divides the same CNN features into classes (real ResNet-50\n"
         "features of three DeepWeeds classes, shown in 2-D; colours match the output classes)", ha="center", va="top",
         fontsize=9.3)
link((0.21, 0.30), (0.284, 0.30))                                        # features -> classifiers
path([(0.340, 0.735), (0.365, 0.735), (0.365, 0.59), (0.255, 0.59), (0.255, 0.40), (0.284, 0.40)], color="#2E7D32")   # test set
fig.text(0.26, 0.597, "test images", fontsize=8.5, color="#2E7D32", ha="left")

# ---------------------------------------------------------------- 6. output
for i, (k, (name, c)) in enumerate(CLS.items()):
    y = 0.42 - i * 0.075
    link((0.66, y), (0.78, y), color=c, lw=1.8)
    fig.text(0.72, y + 0.012, name, ha="center", fontsize=12, weight="bold", color=c)
fig.text(0.72, 0.19, "… one of 9 (DeepWeeds) or\n26 (GBIF) weed classes", ha="center", fontsize=9.5, color="#555555")
ax = fig.add_axes([0.81, 0.17, 0.18, 0.28]); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.03, 0.03), 0.94, 0.94, boxstyle="round,pad=0.02,rounding_size=0.06", fc="#EDE3F3",
                            ec="#333333", lw=1.2, transform=ax.transAxes))
ax.text(0.5, 0.82, "Evaluation", ha="center", va="center", fontsize=12, weight="bold", transform=ax.transAxes)
ax.text(0.5, 0.40, "Does the classical classifier\nbeat the CNN alone on the\nsame test images?\n\n"
        "Do the results hold on both\nthe Australian and the\nglobal dataset?", ha="center", va="center",
        fontsize=10, transform=ax.transAxes)
label(0.72, 0.105, "Output: predicted weed species", fs=12)

plt.savefig(f"{ROOT}/paper/fig_framework_visual.png", dpi=220, bbox_inches="tight"); plt.close()
print("saved paper/fig_framework_visual.png")
