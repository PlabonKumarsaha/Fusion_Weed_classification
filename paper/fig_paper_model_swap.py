"""
Infographic of the two models compared in the paper:
  1. a pretrained CNN is fine-tuned on the weed images and predicts on its own (end to end, E2E);
  2. the output head of the same fine-tuned network is replaced by a classical classifier (hybrid model);
  3. both are compared on the same test images.
Everything shown for the example is real: a CC0 test photograph of GBIF-Weeds, its ResNet-50 feature values and the
class probabilities of the fine-tuned ResNet-50 (computed once on the CPU and cached in the .example.json file).

    .venv/bin/python paper/fig_paper_model_swap.py   ->  paper/fig_paper_model_swap.png
"""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, Circle, Arc
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = f"{ROOT}/paper/fig_paper_model_swap.example.json"
TEST_INDEX, NET, NSHOW = 8234, "resnet50", 32          # example test image; number of feature values drawn


def example():
    """Real example: image path, top class probabilities (E2E) and the first NSHOW feature values of the test image."""
    if os.path.exists(CACHE): return json.load(open(CACHE))
    import csv, torch
    os.environ["HD_DIRECTION"] = "gbif_weeds3k"; sys.path.insert(0, ROOT); os.chdir(ROOT)
    import hd_common as H
    H.DEVICE = "cpu"                                    # one image only; leaves the GPU to the running training
    (_, _), (_, _), (fte, yte), *_ = H.splits()
    f = fte[TEST_INDEX]
    man = {m["file"]: m for m in csv.DictReader(open("weeds/gbif_weeds3k/manifest.csv"))}[os.path.relpath(f, "weeds/gbif_weeds3k")]
    model, head = H.build(NET)
    model.load_state_dict(torch.load(f"models_cache/hd_gbif_weeds3k_{NET}.pt", map_location="cpu")); model.eval()
    buf = {}; head.register_forward_hook(lambda mod, inp, out: buf.__setitem__("f", inp[0]))
    with torch.no_grad(): p = torch.softmax(model(H.eval_tf(Image.open(f).convert("RGB"))[None])[0], 0).numpy()
    feat = buf["f"][0].numpy(); cached = np.load(f"results_hd_gbif_weeds3k/feats/{NET}.npz")
    assert np.abs(cached["Xte"][TEST_INDEX].astype(np.float32) - feat).max() < 0.01      # same features as the experiment
    preds = np.load(f"results_hd_gbif_weeds3k/preds/{NET}.npz")
    order = np.argsort(-p)[:4]
    ex = dict(file=str(f), occurrence=man["occurrence"], licence=man["license"], true=H.CLASSES[yte[TEST_INDEX]],
              top=[[H.CLASSES[k], float(p[k])] for k in order], feat_dim=int(feat.size), n_classes=len(H.CLASSES),
              feat=[float(v) for v in feat[:NSHOW]], svm=H.CLASSES[int(preds["SVM"][TEST_INDEX])])
    json.dump(ex, open(CACHE, "w"), indent=1)
    return ex


EX = example()
sp = lambda c: c.replace("_", " ").capitalize()         # lantana_camara -> Lantana camara
assert EX["top"][0][0] == EX["true"] == EX["svm"]        # the example is classified correctly by both routes

INK, NAVY, PURPLE, GREEN, AMBER, RED, MUTED = "#222222", "#1F4E79", "#6C3483", "#2E7D32", "#B9770E", "#C0392B", "#5F6368"
plt.rcParams["font.family"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(13.5, 8.82))
ax.set_position([0, 0, 1, 1]); ax.axis("off")


def T(x, y, s, fs=10, **kw):
    kw.setdefault("ha", "center"); kw.setdefault("va", "center"); kw.setdefault("color", INK)
    return ax.text(x, y, s, fontsize=fs, zorder=6, **kw)


def pill(x, y, w, h, text="", fc="white", ec=INK, fs=10, r=0.9, lw=1.3, ls="-", **kw):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=4))
    if text: T(x + w / 2, y + h / 2, text, fs, **kw)


def arrow(x1, y1, x2, y2, c=INK, lw=1.8):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=5,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=c, mutation_scale=15, shrinkA=0, shrinkB=0))


def header(n, y, title, sub, c):
    ax.add_patch(Circle((5, y), 2.3, fc=c, ec="none", zorder=5)); T(5, y - 0.05, str(n), 14, color="white", weight="bold")
    t = T(9, y, title, 13.5, ha="left", weight="bold", color=c)
    fig.canvas.draw(); x1 = t.get_window_extent().transformed(ax.transData.inverted()).x1
    T(x1 + 1.5, y - 0.1, sub, 10.5, ha="left", color=MUTED)


def photo(yc):
    im = Image.open(os.path.join(ROOT, EX["file"])).convert("RGB"); s = min(im.size)
    l, t = (im.size[0] - s) // 2, (im.size[1] - s) // 2
    ax.imshow(im.crop((l, t, l + s, t + s)).resize((400, 400), Image.LANCZOS), extent=(4, 22, yc - 9, yc + 9), zorder=3)
    ax.add_patch(Rectangle((4, yc - 9), 18, 18, fc="none", ec=INK, lw=1.3, zorder=4))


def cnn(yc, frozen=False):
    """Convolutional layers as blocks: the image area shrinks (height) while the number of feature maps grows (width)."""
    x = 28.5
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
    for i in range(NSHOW): ax.add_patch(Rectangle((73, yc + 11 - (i + 1) * h), 3.2, h, fc=c[i], ec="white", lw=0.3, zorder=4))
    ax.add_patch(Rectangle((73, yc - 11), 3.2, 22, fc="none", ec=AMBER, lw=1.5, zorder=5))


def lock(x, y, s, c):
    ax.add_patch(Arc((x + s / 2, y + 0.75 * s), 0.55 * s, 0.9 * s, theta1=0, theta2=180, ec=c, lw=2, zorder=6))
    ax.add_patch(FancyBboxPatch((x, y), s, 0.78 * s, boxstyle="round,pad=0,rounding_size=0.25", fc=c, ec=c, zorder=6))


def output(yc, c, tint):
    T(153.5, yc + 6.3, "Predicted\nspecies", 9, color=MUTED, linespacing=1.15)
    pill(148, yc - 3.4, 11, 6.8, sp(EX["true"]).replace(" ", "\n"), tint, c, 10, style="italic", weight="bold", color=c, lw=1.8)


# light background panel of each step
for y0, y1, fc in ((59.5, 103.5, "#F3F7FC"), (17.5, 57.5, "#F3FAF4"), (1, 15.5, "#FBF7EE")):
    ax.add_patch(FancyBboxPatch((1, y0), 158, y1 - y0, boxstyle="round,pad=0,rounding_size=1.6", fc=fc, ec="none", zorder=1))
ax.set_xlim(0, 160); ax.set_ylim(0, 104.5); ax.set_aspect("equal")

# ---------------------------------------------------------------- 1. fine-tuning, CNN alone
Y = 84.5
header(1, 100, "Fine-tune a pretrained CNN on the weed images", "the CNN alone gives the end-to-end (E2E) prediction", NAVY)
photo(Y); cnn(Y); strip(Y)
arrow(23, Y, 28, Y); arrow(68.5, Y, 72.3, Y); arrow(77, Y, 82.3, Y)
T(13, 73.4, "Weed photograph\n224 × 224 pixels", 9, va="top", linespacing=1.2)
T(48, 73.4, "Convolutional layers\npretrained on ImageNet, then fine-tuned", 9, va="top", linespacing=1.2)
T(74.6, 71.6, f"Feature vector\n{EX['feat_dim']:,} values", 9, va="top", linespacing=1.2, color=AMBER, weight="bold")
ax.add_patch(FancyBboxPatch((83, Y - 8.5), 38, 19.5, boxstyle="round,pad=0,rounding_size=1.3", fc="#F4EEF9", ec=PURPLE, lw=1.6, zorder=3))
T(102, Y + 8.4, "New output head", 10.5, weight="bold", color=PURPLE)
pill(85, Y - 5.5, 9, 10.5, "Dropout\np = 0.5", "white", PURPLE, 9.5)
pill(97, Y - 5.5, 11, 10.5, "Fully\nconnected\nK outputs", "white", PURPLE, 9.5)
pill(111, Y - 5.5, 8.5, 10.5, "Softmax", "white", PURPLE, 9.5)
arrow(94, Y - 0.25, 97, Y - 0.25, PURPLE, 1.5); arrow(108, Y - 0.25, 111, Y - 0.25, PURPLE, 1.5)
T(102, 73.4, "replaces the 1,000-class ImageNet layer\nK = 9 (DeepWeeds) or 26 (GBIF-Weeds)", 9, va="top", linespacing=1.2, color=PURPLE)
arrow(121.3, Y, 125.3, Y)
T(126.5, Y + 9.6, "Class probabilities", 9, ha="left", color=MUTED)
for i, (c, p) in enumerate(EX["top"]):                   # real softmax output of the fine-tuned ResNet-50
    y = Y + 6.6 - i * 4.3
    T(126.5, y, sp(c), 8.5, ha="left", style="italic", weight="bold" if i == 0 else "normal")
    ax.add_patch(Rectangle((126.5, y - 2.6), 13, 1.3, fc="#E3E6EA", ec="none", zorder=4))
    ax.add_patch(Rectangle((126.5, y - 2.6), max(13 * p, 0.15), 1.3, fc=PURPLE, ec="none", zorder=5))
    T(140.2, y - 1.95, "> 99.9%" if p > 0.999 else "< 0.1%" if p < 0.001 else f"{100 * p:.1f}%", 7.5, ha="left", color=MUTED)
T(126.5, Y - 10.4, f"… {EX['n_classes']} classes", 8.5, ha="left", color=MUTED)
output(Y, PURPLE, "#F4EEF9")
T(4, 62.9, "Training:", 9.5, ha="left", weight="bold", color=NAVY)
x = 15
for s, w in (("all layers updated", 18), ("Adam, learning rate 10⁻⁴", 23.5), ("batches of 32 images", 20.5), ("class-weighted loss", 19),
             ("learning rate halved, then early stopping, on validation loss", 54)):
    pill(x, 61.2, w, 3.4, s, "white", NAVY, 9, r=1.6, lw=1.0, color=NAVY); x += w + 1.4

# ---------------------------------------------------------------- 2. the head is replaced by a classical classifier
Y = 37.5
header(2, 54, "Replace the output head with a classical classifier", "the hybrid model", GREEN)
photo(Y); cnn(Y, frozen=True); strip(Y)
arrow(23, Y, 28, Y); arrow(68.5, Y, 72.3, Y); arrow(77, Y, 80.8, Y); arrow(94.6, Y, 98.3, Y); arrow(145.1, Y, 147.6, Y)
T(13, 26.4, "Same image", 9, va="top")
lock(30.2, 23.2, 2.3, "#4A5560")
T(34, 26.4, "Same fine-tuned network, frozen\n(no further training)", 9, va="top", ha="left", linespacing=1.2)
T(74.6, 24.6, "Same\nfeatures", 9, va="top", linespacing=1.2, color=AMBER, weight="bold")
pill(80.5, 45.6, 15, 4.6, "Output head", "#F7F7F7", RED, 9, ls="--", lw=1.1, color="#9AA0A6")       # the removed head
ax.plot([80.5, 95.5], [45.6, 50.2], color=RED, lw=1.3, alpha=0.7, zorder=6); ax.plot([80.5, 95.5], [50.2, 45.6], color=RED, lw=1.3, alpha=0.7, zorder=6)
T(88, 43.9, "removed", 9, color=RED)
pill(81, Y - 3.2, 13.4, 6.4, "Standardise", "#FCEBD7", AMBER, 9.5)
T(87.7, Y - 4.4, "zero mean,\nunit variance", 8.5, va="top", color=MUTED, linespacing=1.15)
ax.add_patch(FancyBboxPatch((98.6, 21.2), 46.3, 29.6, boxstyle="round,pad=0,rounding_size=1.3", fc="#E6F3E8", ec=GREEN, lw=1.6, zorder=3))
T(121.7, 48.4, "One of 12 classical classifiers", 10.5, weight="bold", color=GREEN)
R, B = "#C0392B", "#2874A6"
dot = lambda x, y, c, r=0.42: ax.add_patch(Circle((x, y), r, fc=c, ec="white", lw=0.4, zorder=6))
cx, cy = 104.6, 43.6                                       # a line separating two classes
for dx, dy in ((-2.3, -0.7), (-1.4, 0.4), (-2.5, 1.0)): dot(cx + dx, cy + dy, R)
for dx, dy in ((2.3, 0.6), (1.3, -0.5), (2.4, -1.1)): dot(cx + dx, cy + dy, B)
ax.plot([cx - 0.7, cx + 0.7], [cy - 1.9, cy + 1.9], color=INK, lw=1.4, zorder=6)
cx = 117.8                                                 # the neighbours of a new image
ax.add_patch(Circle((cx, cy), 1.75, fc="none", ec=INK, lw=1.0, ls=(0, (3, 2)), zorder=6))
for dx, dy in ((-0.9, 0.6), (0.8, 0.8), (0.1, -1.1)): dot(cx + dx, cy + dy, R)
for dx, dy in ((2.9, -0.9), (-3.0, -0.6), (-2.6, 1.3), (2.7, 1.2)): dot(cx + dx, cy + dy, B)
ax.add_patch(Circle((cx, cy), 0.42, fc="white", ec=INK, lw=1.2, zorder=7))
cx = 134.9                                               # a decision tree
nodes = [(0, 1.7), (-1.8, 0.1), (1.8, 0.1), (-2.7, -1.6), (-0.9, -1.6), (0.9, -1.6), (2.7, -1.6)]
for a, b in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)):
    ax.plot([cx + nodes[a][0], cx + nodes[b][0]], [cy + nodes[a][1], cy + nodes[b][1]], color=INK, lw=1.1, zorder=5)
for k, (dx, dy) in enumerate(nodes): dot(cx + dx, cy + dy, "#4A5560" if k < 3 else (R, B, B, R)[k - 3])
for x, s in ((104.6, "Linear and\nkernel"), (117.8, "Instance-based\nand probabilistic"), (134.9, "Tree-based")):
    T(x, 39.5, s, 8.5, color=GREEN, weight="bold", linespacing=1.15)
chip = lambda x, row, s, w: pill(x - w / 2, 34.9 - 3.5 * row - 1.35, w, 2.7, s, "white", GREEN, 9, r=1.2, lw=1.0)
for row, s in enumerate(("SVM", "LR", "LDA")): chip(104.6, row, s, 7)
for row, s in enumerate(("kNN", "NB")): chip(117.8, row, s, 7)
for row, s in enumerate(("DT", "RF", "Bagging", "AdaBoost")): chip(130.3, row, s, 9)
for row, s in enumerate(("GB", "HGB", "XGBoost")): chip(139.8, row, s, 8.4)
ax.plot([110.7, 110.7], [22.6, 45.8], color=GREEN, lw=0.6, alpha=0.5, zorder=4); ax.plot([125.0, 125.0], [22.6, 45.8], color=GREEN, lw=0.6, alpha=0.5, zorder=4)
T(121.7, 19.5, "trained on the features of the training images, with default settings", 8.5, color=MUTED)
output(Y, GREEN, "#E6F3E8")

# ---------------------------------------------------------------- 3. comparison
header(3, 11.6, "Compare the two on the same test images", "", AMBER)
pill(9, 3.2, 31, 5.2, "6 CNN-alone models (E2E)", "#F4EEF9", PURPLE, 10, r=1.4, color=PURPLE, weight="bold")
T(43.5, 5.8, "vs", 10.5, color=MUTED)
pill(47, 3.2, 52, 5.2, "72 hybrid models (6 CNNs × 12 classifiers)", "#E6F3E8", GREEN, 10, r=1.4, color=GREEN, weight="bold")
arrow(100.5, 5.8, 105, 5.8)
pill(106, 2.6, 52, 6.4, "Test accuracy on two datasets\nDeepWeeds (9 classes) · GBIF-Weeds (26 classes)", "white", AMBER, 9.5, r=1.4, linespacing=1.25)

out = f"{ROOT}/paper/fig_paper_model_swap.png"
fig.savefig(out, dpi=250); plt.close()
print("saved", out, "| example:", EX["file"], "GBIF occurrence", EX["occurrence"], EX["licence"],
      "| top:", [(c, round(p, 4)) for c, p in EX["top"]])
