"""
Figure explaining how each CNN was adapted and fine-tuned (thesis Section 3.5): (a) new output layer and full
fine-tuning, (b) dropout, (c) gradient accumulation for RegNetY-32GF, (d) the learning-rate schedule and early
stopping, using the real validation-loss curve of ResNet-50 on DeepWeeds from logs/hd_dw9_train.log.

    .venv/bin/python paper/fig_finetuning.py   ->  paper/fig_paper_finetuning.png
"""
import os, re
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLUE, ORANGE, GREEN, GREY, RED = "#E8EEF7", "#FCEBD7", "#DFF0E1", "#F3F3F3", "#C0392B"
plt.rcParams["font.family"] = "DejaVu Sans"


def box(ax, x, y, w, h, text, fc, fs=8.5, ec="#333333", ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=1, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, x1, y1, x2, y2, c="#333333"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color=c))


fig = plt.figure(figsize=(12, 13))
gs = fig.add_gridspec(3, 2, height_ratios=[0.75, 0.7, 1.25], hspace=0.24, wspace=0.08)

# (a) new output layer, all layers trained
ax = fig.add_subplot(gs[0, :]); ax.set_xlim(0, 12); ax.set_ylim(0, 3.2); ax.axis("off")
ax.set_title("(a) Adapting a pretrained CNN: the 1,000-class ImageNet output layer is replaced, and all layers are "
             "trained", fontsize=10.5, loc="left")
box(ax, 0.1, 1.0, 1.5, 1.2, "Weed image\n224 × 224", BLUE)
box(ax, 2.0, 1.0, 3.0, 1.2, "Pretrained convolutional layers\n(ImageNet weights)", ORANGE)
box(ax, 5.4, 1.0, 1.6, 1.2, "Penultimate\nfeatures\n(e.g. 2,048 values)", ORANGE)
box(ax, 7.5, 2.25, 2.2, 0.75, "Original output layer\n1,000 ImageNet classes", GREY, ec=RED, ls="--")
ax.plot([7.5, 9.7], [2.25, 3.0], color=RED, lw=1.2, alpha=0.45); ax.plot([7.5, 9.7], [3.0, 2.25], color=RED, lw=1.2, alpha=0.45)
ax.text(9.85, 2.62, "removed", color=RED, fontsize=8.5, va="center")
box(ax, 7.5, 1.0, 1.25, 1.2, "Dropout\np = 0.5", GREEN)
box(ax, 9.05, 1.0, 1.3, 1.2, "Fully connected\nK outputs\n(K = 9 or 33)", GREEN)
box(ax, 10.65, 1.0, 1.25, 1.2, "Softmax\n→ class\nprobabilities", GREEN)
for x1, x2 in ((1.6, 2.0), (5.0, 5.4), (7.0, 7.5), (8.75, 9.05), (10.35, 10.65)): arrow(ax, x1, 1.6, x2, 1.6)
arrow(ax, 7.0, 1.9, 7.5, 2.5, "#999999")
ax.annotate("", xy=(2.0, 0.65), xytext=(10.35, 0.65), arrowprops=dict(arrowstyle="<->", lw=1.1, color="#1F618D"))
ax.text(6.2, 0.35, "Full fine-tuning: every layer is updated by back-propagation (not only the new head)",
        ha="center", fontsize=9, color="#1F618D")
ax.text(9.0, 0.0, "New head (green), added for the weed classes", ha="center", fontsize=8.5, color="#2E7D32")

# (b) dropout
ax = fig.add_subplot(gs[1, 0]); ax.set_xlim(0, 10); ax.set_ylim(-0.9, 2.9); ax.axis("off")
ax.set_title("(b) Dropout (p = 0.5) in the new head", fontsize=10.5, loc="left")
off = {1, 2, 5, 6}                                     # an example random half switched off in one training step
for k, (x0, label) in enumerate(((1.0, "Training: a random half of the\nfeatures is switched off each step"),
                                 (6.0, "Evaluation and feature extraction:\nall features are used"))):
    for i in range(8):
        y = 0.45 + i * 0.3; dead = k == 0 and i in off
        ax.add_patch(Circle((x0 + 0.3, y), 0.11, fc="#DDDDDD" if dead else ORANGE, ec="#333333", lw=0.8))
        if dead: ax.text(x0 + 0.3, y, "×", ha="center", va="center", fontsize=8, color=RED)
        for j in range(3):
            if not dead: ax.plot([x0 + 0.42, x0 + 2.0], [y, 0.9 + j * 0.75], color="#999999", lw=0.5)
    for j in range(3): ax.add_patch(Circle((x0 + 2.1, 0.9 + j * 0.75), 0.11, fc=GREEN, ec="#333333", lw=0.8))
    ax.text(x0 + 1.2, -0.35, label, fontsize=8.3, ha="center", va="center")
ax.text(5.5, 2.75, "features (orange) → class outputs (green)", fontsize=8, ha="center", color="#555555")

# (c) gradient accumulation
ax = fig.add_subplot(gs[1, 1]); ax.set_xlim(0, 10); ax.set_ylim(0, 2.9); ax.axis("off")
ax.set_title("(c) Effective batch size of 32 images for every network", fontsize=10.5, loc="left")
ax.text(0.1, 2.6, "Five networks:", fontsize=8.8, weight="bold")
box(ax, 0.1, 1.85, 4.8, 0.5, "batch of 32 images → gradients", BLUE, 8.3)
box(ax, 5.6, 1.85, 4.2, 0.5, "update weights", GREEN, 8.3); arrow(ax, 4.9, 2.1, 5.6, 2.1)
ax.text(0.1, 1.45, "RegNetY-32GF (32 images do not fit in memory):", fontsize=8.8, weight="bold")
box(ax, 0.1, 0.8, 3.4, 0.45, "16 images → gradients", BLUE, 8.3)
box(ax, 0.1, 0.1, 3.4, 0.45, "16 images → gradients", BLUE, 8.3)
box(ax, 4.1, 0.4, 1.9, 0.55, "add gradients", GREY, 8.3)
box(ax, 6.6, 0.32, 3.2, 0.72, "update weights\n(once per 32 images)", GREEN, 8.3)
arrow(ax, 3.5, 1.02, 4.1, 0.8); arrow(ax, 3.5, 0.32, 4.1, 0.55); arrow(ax, 6.0, 0.68, 6.6, 0.68)

# (d) real validation-loss curve with LR halving and early stopping
ep, vl, lr = [], [], []
for line in open(f"{ROOT}/logs/hd_dw9_train.log"):
    m = re.search(r"\[resnet50\] epoch\s+(\d+) val_loss=([\d.]+) lr=([\d.e+-]+)", line)
    if m: ep.append(int(m[1])); vl.append(float(m[2])); lr.append(float(m[3]))
best, run, bad, halves = 1e9, [], 0, []
for e, v in zip(ep, vl):                                # replay the rule to mark improving and non-improving epochs
    if v < best - 1e-5: best, bad, best_ep = v, 0, e
    else: bad += 1
    run.append(bad)
halves = [e for i, e in enumerate(ep) if i and lr[i] < lr[i - 1]]
ax = fig.add_subplot(gs[2, :])
ax.set_title("(d) Learning-rate halving and early stopping (real training run: ResNet-50 on DeepWeeds)", fontsize=10.5, loc="left")
ax.plot(ep, vl, "-o", color="#1F618D", ms=4, lw=1.4, label="Validation loss")
for e, v, b in zip(ep, vl, run):
    if b: ax.plot(e, v, "o", ms=6, mfc="white", mec="#1F618D", zorder=3)
    if b: ax.text(e, v + 0.012, str(b), ha="center", fontsize=7, color="#7F8C8D")
bi = ep.index(best_ep)
ax.plot(best_ep, vl[bi], "*", ms=16, color="#F1C40F", mec="#333333", zorder=4)
ax.annotate(f"Best epoch {best_ep}:\nthese weights are kept", xy=(best_ep, vl[bi]), xytext=(best_ep - 5.2, 0.29),
            fontsize=8.5, arrowprops=dict(arrowstyle="->", lw=0.9))
for i, h in enumerate(halves):                          # first note right of its line, later ones left of it
    ax.axvline(h, color="#E67E22", ls="--", lw=1)
    ax.text(h + (0.12 if i == 0 else -0.12), 0.415, "learning rate halved\n(4th epoch in a row\nwithout improvement)",
            fontsize=7.6, color="#E67E22", va="top", ha="left" if i == 0 else "right")
ax.axvline(ep[-1], color=RED, lw=1.4)
ax.text(ep[-1] - 0.12, 0.30, "training stopped\n(6th epoch in a row\nwithout improvement)", fontsize=7.6, color=RED, ha="right", va="top")
ax.set_xlabel("Epoch (one pass through the training set)"); ax.set_ylabel("Validation loss (cross-entropy)")
ax.set_xticks(ep); ax.tick_params(labelsize=8); ax.set_ylim(0.1, 0.43); ax.grid(alpha=0.25)
ax2 = ax.twinx(); ax2.step(ep, [x * 1e4 for x in lr], where="post", color="#E67E22", lw=1.2, alpha=0.7)
ax2.set_ylabel("Learning rate (× 10⁻⁴)", color="#E67E22"); ax2.set_ylim(0, 1.6); ax2.tick_params(labelsize=8, colors="#E67E22")
ax.plot([], [], "o", mfc="white", mec="#1F618D", label="No improvement (count shown)")
ax.plot([], [], color="#E67E22", label="Learning rate (right axis)")
ax.legend(fontsize=8, loc="lower left", framealpha=0.95)

plt.savefig(f"{ROOT}/paper/fig_paper_finetuning.png", dpi=250, bbox_inches="tight"); plt.close()
print("saved paper/fig_paper_finetuning.png | best epoch", best_ep, "| LR halved at", halves, "| stopped at", ep[-1])
