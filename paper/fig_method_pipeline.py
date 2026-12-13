"""
Data-flow figure for the methodology chapter: data preparation (top row, left to right), then modelling and
evaluation (bottom row, right to left), with the research question each output answers.

    .venv/bin/python paper/fig_method_pipeline.py   ->  paper/fig_method_pipeline.png
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREEN, GREY = "#E8EEF7", "#FCEBD7", "#DFF0E1", "#F3F3F3"


def box(ax, x, y, w, h, text, fc, bold_first=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec="#333333", lw=1))
    head, _, rest = text.partition("\n")
    if bold_first:
        ax.text(x + w / 2, y + h - 0.2, head, ha="center", va="center", fontsize=8.8, family="serif", weight="bold")
        ax.text(x + w / 2, y + (h - 0.3) / 2, rest, ha="center", va="center", fontsize=8.2, family="serif")
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, family="serif")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#333333"))


fig, ax = plt.subplots(figsize=(10, 5.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 5.0); ax.axis("off")

# data preparation, left to right
y1, h1 = 3.3, 1.25
box(ax, 0.1, y1, 2.2, h1, "Image datasets\nDeepWeeds\n(Australia, 17,509)\nGBIF-Invasive-Field\n(global, 32,490)", BLUE, True)
box(ax, 2.6, y1, 2.2, h1, "Label encoding\nclass folder → index\n0 … K−1\n(K = 9 or 33)", BLUE, True)
box(ax, 5.1, y1, 2.2, h1, "Stratified split\n60 % training\n20 % validation\n20 % test (seed 42)", BLUE, True)
box(ax, 7.6, y1, 2.3, h1, "Pre-processing\nresize 224 × 224,\nImageNet normalisation;\naugmentation (train only)", BLUE, True)
for x in (2.3, 4.8, 7.3): arrow(ax, x, y1 + h1 / 2, x + 0.3, y1 + h1 / 2)
ax.text(5.0, 4.78, "Data preparation", ha="center", fontsize=9.5, style="italic", family="serif")

# modelling and evaluation, right to left
box(ax, 7.6, 1.0, 2.3, 1.3, "Fine-tuned CNN\nImageNet initialisation;\nnew K-class output layer;\ntrained on training set;\nvalidation set: LR schedule\n+ early stopping", ORANGE, True)
arrow(ax, 8.75, y1, 8.75, 2.3)
box(ax, 4.9, 1.95, 2.3, 0.95, "CNN alone (E2E)\nsoftmax prediction:\nbase accuracy", GREY, True)
box(ax, 4.9, 0.1, 2.3, 1.25, "Hybrid (CNN + classifier)\npenultimate features →\nstandardise → 12 classical\nclassifiers: do they beat\nthe CNN alone?", GREEN, True)
arrow(ax, 7.6, 1.85, 7.2, 2.35); arrow(ax, 7.6, 1.45, 7.2, 0.8)
box(ax, 2.5, 1.0, 2.0, 1.3, "Evaluation\ntest set only:\naccuracy, macro-F1\n(same images\nfor all models)", GREY, True)
arrow(ax, 4.9, 2.35, 4.5, 1.9); arrow(ax, 4.9, 0.8, 4.5, 1.4)
box(ax, 0.1, 1.0, 2.0, 1.3, "Compare datasets\nAustralia vs global:\nsame best CNN?\nclassifiers help or\nhurt the same way?", GREY, True)
arrow(ax, 2.5, 1.65, 2.1, 1.65)
ax.text(3.0, 2.75, "Modelling and evaluation", ha="center", fontsize=9.5, style="italic", family="serif")

plt.tight_layout(); plt.savefig(f"{OUT}/fig_method_pipeline.png", dpi=300); plt.close()
print("saved", f"{OUT}/fig_method_pipeline.png")
