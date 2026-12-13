"""
The two models compared in the paper, as two separate infographics:
  fig_paper_model_e2e.png     end-to-end (E2E) model: a pretrained CNN is fine-tuned on the weed images and classifies
                              them itself;
  fig_paper_model_hybrid.png  hybrid model: the output layers of the same fine-tuned network are removed and a classical
                              classifier makes the decision.
Everything shown for the example is real: a CC0 test photograph of GBIF-Weeds, its ResNet-50 feature values and the
class probabilities of the fine-tuned ResNet-50. The example is read from fig_paper_model_swap.example.json, which
fig_paper_model_swap.py computed once on the CPU (that script also draws the earlier three-step, single-picture version).

    .venv/bin/python paper/fig_paper_model_parts.py
"""
import os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, Circle, Arc
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = json.load(open(f"{ROOT}/paper/fig_paper_model_swap.example.json"))
NSHOW = len(EX["feat"])
sp = lambda c: c.replace("_", " ").capitalize()         # lantana_camara -> Lantana camara
assert EX["top"][0][0] == EX["true"] == EX["svm"]        # the example is classified correctly by both models

INK, NAVY, PURPLE, GREEN, AMBER, RED, MUTED = "#222222", "#1F4E79", "#6C3483", "#2E7D32", "#B9770E", "#C0392B", "#5F6368"
plt.rcParams["font.family"] = "DejaVu Sans"
W, WIN = 162, 12.0                                       # canvas width in drawing units and in inches
fig = ax = None


def canvas(h, tint):
    """New picture of W x h units with one light background panel."""
    global fig, ax
    fig, ax = plt.subplots(figsize=(WIN, WIN * h / W))
    ax.set_position([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, W); ax.set_ylim(0, h); ax.set_aspect("equal")
    ax.add_patch(FancyBboxPatch((0.7, 0.7), W - 1.4, h - 1.4, boxstyle="round,pad=0,rounding_size=1.6", fc=tint, ec="none", zorder=1))


def T(x, y, s, fs=10, **kw):
    kw.setdefault("ha", "center"); kw.setdefault("va", "center"); kw.setdefault("color", INK)
    return ax.text(x, y, s, fontsize=fs, zorder=6, **kw)


def right_edge(t):
    fig.canvas.draw(); return t.get_window_extent().transformed(ax.transData.inverted()).x1


def pill(x, y, w, h, text="", fc="white", ec=INK, fs=10, r=0.9, lw=1.3, ls="-", **kw):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=4))
    if text: T(x + w / 2, y + h / 2, text, fs, **kw)


def arrow(x1, y1, x2, y2, c=INK, lw=1.8):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=5,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=c, mutation_scale=15, shrinkA=0, shrinkB=0))


def header(y, title, sub, c):
    ax.add_patch(Rectangle((3, y - 2.0), 1.1, 4.0, fc=c, ec="none", zorder=5))
    x1 = right_edge(T(5.6, y, title, 13.5, ha="left", weight="bold", color=c))
    T(x1 + 1.6, y - 0.1, sub, 10.5, ha="left", color=MUTED)


def chips(x, y, items, c):
    """Row of rounded labels, each as wide as its text."""
    for s in items:
        t = T(x + 1.3, y, s, 9, ha="left", color=c); x1 = right_edge(t)
        pill(x, y - 1.75, x1 + 1.3 - x, 3.5, fc="white", ec=c, r=1.6, lw=1.0); x = x1 + 2.7


def photo(yc):
    im = Image.open(os.path.join(ROOT, EX["file"])).convert("RGB"); s = min(im.size)
    l, t = (im.size[0] - s) // 2, (im.size[1] - s) // 2
    ax.imshow(im.crop((l, t, l + s, t + s)).resize((400, 400), Image.LANCZOS), extent=(3, 21, yc - 9, yc + 9), zorder=3)
    ax.add_patch(Rectangle((3, yc - 9), 18, 18, fc="none", ec=INK, lw=1.3, zorder=4))


def cnn(yc, frozen=False):
    """Convolutional layers as blocks: the image area shrinks (height) while the number of feature maps grows (width)."""
    x = 27.5
    shades = ["#DCE6F2", "#C5D6EA", "#A9C2E0", "#8BABD3", "#6E94C4"] if not frozen else ["#E9ECEF", "#DDE1E6", "#CFD5DB", "#C0C8D0", "#B1BAC4"]
    for (w, h), fc in zip(((2.5, 18), (3.5, 14.5), (4.5, 11), (5.5, 8), (6.5, 5.5)), shades):
        d, y0, y1 = 0.22 * h, yc - h / 2, yc + h / 2
        ec = NAVY if not frozen else "#6B7785"
        ax.add_patch(Polygon([(x, y1), (x + d, y1 + 0.6 * d), (x + w + d, y1 + 0.6 * d), (x + w, y1)], fc="white", ec=ec, lw=1.1, zorder=3))
        ax.add_patch(Polygon([(x + w, y0), (x + w + d, y0 + 0.6 * d), (x + w + d, y1 + 0.6 * d), (x + w, y1)], fc=fc, ec=ec, lw=1.1, alpha=0.75, zorder=3))
        ax.add_patch(Rectangle((x, y0), w, h, fc=fc, ec=ec, lw=1.1, zorder=4))
        x += w + d + 1.1


def strip(yc):
    """The first NSHOW real feature values of the example image as a colour strip."""
    v = np.array(EX["feat"]); c = plt.cm.YlOrBr(0.08 + 0.85 * (v - v.min()) / (v.max() - v.min())); h = 22 / NSHOW
    for i in range(NSHOW): ax.add_patch(Rectangle((72, yc + 11 - (i + 1) * h), 3.2, h, fc=c[i], ec="white", lw=0.3, zorder=4))
    ax.add_patch(Rectangle((72, yc - 11), 3.2, 22, fc="none", ec=AMBER, lw=1.5, zorder=5))


def lock(x, y, s, c):
    ax.add_patch(Arc((x + s / 2, y + 0.75 * s), 0.55 * s, 0.9 * s, theta1=0, theta2=180, ec=c, lw=2, zorder=6))
    ax.add_patch(FancyBboxPatch((x, y), s, 0.78 * s, boxstyle="round,pad=0,rounding_size=0.25", fc=c, ec=c, zorder=6))


def output(yc, c, tint):
    T(154.6, yc + 6.3, "Predicted\nspecies", 9, color=MUTED, linespacing=1.15)
    pill(149.1, yc - 3.4, 11, 6.8, sp(EX["true"]).replace(" ", "\n"), tint, c, 10, style="italic", weight="bold", color=c, lw=1.8)


def left_part(Y, frozen):
    """Photograph -> convolutional layers -> feature vector: identical in both pictures, except that the layers are frozen."""
    photo(Y); cnn(Y, frozen); strip(Y)
    arrow(22, Y, 27, Y); arrow(67.6, Y, 71.3, Y)
    T(12, Y - 11.1, "Weed photograph\n224 × 224 pixels", 9, va="top", linespacing=1.2)
    T(73.6, Y - 12.9, f"Feature vector\n{EX['feat_dim']:,} values", 9, va="top", linespacing=1.2, color=AMBER, weight="bold")


def save(name):
    out = f"{ROOT}/paper/{name}"; fig.savefig(out, dpi=250); plt.close(fig); print("saved", out)


# ================================================================ end-to-end (E2E) model
Y = 29.5
canvas(49, "#F3F7FC")
header(Y + 15.3, "End-to-end (E2E) model", "a pretrained CNN is fine-tuned on the weed images and classifies them itself", NAVY)
left_part(Y, frozen=False)
T(47, Y - 11.1, "Convolutional layers\npretrained on ImageNet,\nthen fine-tuned", 9, va="top", linespacing=1.2)
arrow(76, Y, 81.3, Y)
ax.add_patch(FancyBboxPatch((82, Y - 8.5), 39, 19.5, boxstyle="round,pad=0,rounding_size=1.3", fc="#F4EEF9", ec=PURPLE, lw=1.6, zorder=3))
T(101.5, Y + 8.4, "New output layers", 10.5, weight="bold", color=PURPLE)
pill(84, Y - 5.5, 9.6, 10.5, "Dropout\np = 0.5", "white", PURPLE, 9.5)
pill(96.4, Y - 5.5, 11.6, 10.5, "Fully\nconnected\nK outputs", "white", PURPLE, 9.5)
pill(110.8, Y - 5.5, 8.8, 10.5, "Softmax", "white", PURPLE, 9.5)
arrow(93.6, Y - 0.25, 96.4, Y - 0.25, PURPLE, 1.5); arrow(108, Y - 0.25, 110.8, Y - 0.25, PURPLE, 1.5)
T(101.5, Y - 11.1, "replace the 1,000-class\nImageNet output layer\nK = 9 (DeepWeeds) or 26 (GBIF-Weeds)", 9, va="top", linespacing=1.2, color=PURPLE)
arrow(121.3, Y, 125.3, Y)
T(126.5, Y + 9.6, "Class probabilities", 9, ha="left", color=MUTED)
for i, (c, p) in enumerate(EX["top"]):                   # real softmax output of the fine-tuned ResNet-50
    y = Y + 6.6 - i * 4.3
    T(126.5, y, sp(c), 8.5, ha="left", style="italic", weight="bold" if i == 0 else "normal")
    ax.add_patch(Rectangle((126.5, y - 2.6), 12.5, 1.3, fc="#E3E6EA", ec="none", zorder=4))
    ax.add_patch(Rectangle((126.5, y - 2.6), max(12.5 * p, 0.15), 1.3, fc=PURPLE, ec="none", zorder=5))
    T(139.6, y - 1.95, "> 99.9%" if p > 0.999 else "< 0.1%" if p < 0.001 else f"{100 * p:.1f}%", 7.5, ha="left", color=MUTED)
T(126.5, Y - 10.4, f"… {EX['n_classes']} classes", 8.5, ha="left", color=MUTED)
output(Y, PURPLE, "#F4EEF9")
T(3, Y - 21.2, "Training:", 9.5, ha="left", weight="bold", color=NAVY)
chips(15, Y - 21.2, ("all layers updated", "Adam, initial learning rate 10⁻⁴", "batches of 32 images", "class-weighted cross-entropy loss"), NAVY)
chips(15, Y - 25.6, ("learning rate halved when the validation loss stops improving", "early stopping, best weights kept"), NAVY)
save("fig_paper_model_e2e.png")

# ================================================================ hybrid model
Y = 21.5
canvas(42.5, "#F3FAF4")
header(Y + 16.8, "Hybrid model", "the output layers of the fine-tuned CNN are replaced by a classical classifier", GREEN)
left_part(Y, frozen=True)
lock(29.2, Y - 14.3, 2.3, "#4A5560")
T(33, Y - 11.1, "Fine-tuned CNN, frozen\n(no further training)", 9, va="top", ha="left", linespacing=1.2)
arrow(76, Y, 79.7, Y); arrow(93.7, Y, 96.2, Y); arrow(146.3, Y, 148.8, Y)
pill(79.2, Y + 8.1, 15, 4.6, "Output layers", "#F7F7F7", RED, 9, ls="--", lw=1.1, color="#9AA0A6")     # the removed layers
for a, b in ((8.1, 12.7), (12.7, 8.1)): ax.plot([79.2, 94.2], [Y + a, Y + b], color=RED, lw=1.3, alpha=0.7, zorder=6)
T(86.7, Y + 6.4, "removed", 9, color=RED)
pill(80, Y - 3.2, 13.4, 6.4, "Standardise", "#FCEBD7", AMBER, 9.5)
T(86.7, Y - 4.4, "zero mean,\nunit variance", 8.5, va="top", color=MUTED, linespacing=1.15)
ax.add_patch(FancyBboxPatch((96.5, Y - 16.3), 49.5, 29.6, boxstyle="round,pad=0,rounding_size=1.3", fc="#E6F3E8", ec=GREEN, lw=1.6, zorder=3))
T(121.2, Y + 10.9, "One of 12 classical classifiers", 10.5, weight="bold", color=GREEN)
C1, C2, C3 = 102.7, 117.9, 136.4                        # centres of the three classifier families
R, B = "#C0392B", "#2874A6"
dot = lambda x, y, c, r=0.42: ax.add_patch(Circle((x, y), r, fc=c, ec="white", lw=0.4, zorder=6))
cy = Y + 6.1
for dx, dy in ((-2.3, -0.7), (-1.4, 0.4), (-2.5, 1.0)): dot(C1 + dx, cy + dy, R)          # a line separating two classes
for dx, dy in ((2.3, 0.6), (1.3, -0.5), (2.4, -1.1)): dot(C1 + dx, cy + dy, B)
ax.plot([C1 - 0.7, C1 + 0.7], [cy - 1.9, cy + 1.9], color=INK, lw=1.4, zorder=6)
ax.add_patch(Circle((C2, cy), 1.75, fc="none", ec=INK, lw=1.0, ls=(0, (3, 2)), zorder=6))  # the neighbours of a new image
for dx, dy in ((-0.9, 0.6), (0.8, 0.8), (0.1, -1.1)): dot(C2 + dx, cy + dy, R)
for dx, dy in ((2.9, -0.9), (-3.0, -0.6), (-2.6, 1.3), (2.7, 1.2)): dot(C2 + dx, cy + dy, B)
ax.add_patch(Circle((C2, cy), 0.42, fc="white", ec=INK, lw=1.2, zorder=7))
nodes = [(0, 1.7), (-1.8, 0.1), (1.8, 0.1), (-2.7, -1.6), (-0.9, -1.6), (0.9, -1.6), (2.7, -1.6)]   # a decision tree
for a, b in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)):
    ax.plot([C3 + nodes[a][0], C3 + nodes[b][0]], [cy + nodes[a][1], cy + nodes[b][1]], color=INK, lw=1.1, zorder=5)
for k, (dx, dy) in enumerate(nodes): dot(C3 + dx, cy + dy, "#4A5560" if k < 3 else (R, B, B, R)[k - 3])
for x, s in ((C1, "Linear and\nkernel"), (C2, "Instance-based\nand probabilistic"), (C3, "Tree-based")):
    T(x, Y + 2.0, s, 8.5, color=GREEN, weight="bold", linespacing=1.15)
chip = lambda x, row, s, w: pill(x - w / 2, Y - 2.6 - 3.5 * row - 1.35, w, 2.7, s, "white", GREEN, 9, r=1.2, lw=1.0)
for row, s in enumerate(("SVM", "LR", "LDA")): chip(C1, row, s, 7)
for row, s in enumerate(("kNN", "NB")): chip(C2, row, s, 7)
for row, s in enumerate(("DT", "RF", "Bagging", "AdaBoost")): chip(C3 - 4.5, row, s, 9)
for row, s in enumerate(("GB", "HGB", "XGBoost")): chip(C3 + 5.0, row, s, 8.4)
for x in (109.0, 126.8): ax.plot([x, x], [Y - 14.9, Y + 8.3], color=GREEN, lw=0.6, alpha=0.5, zorder=4)
T(121.2, Y - 18.1, "trained on the features of the training images, with default settings", 8.5, color=MUTED)
output(Y, GREEN, "#E6F3E8")
save("fig_paper_model_hybrid.png")
print("example:", EX["file"], "GBIF occurrence", EX["occurrence"], EX["licence"])
