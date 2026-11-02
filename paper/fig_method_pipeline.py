"""
Pipeline figure for the methodology chapter (same layout as the CEA figure, without the rank tests that were dropped).

    .venv/bin/python paper/fig_method_pipeline.py   ->  paper/fig_method_pipeline.png
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec="#333333", lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.5, family="serif")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#333333"))


fig, ax = plt.subplots(figsize=(10, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off")
box(ax, 0.1, 1.3, 1.6, 1.0, "Weed images\n(DeepWeeds or\nGBIF-Invasive-Field)\n60 / 20 / 20 split", "#E8EEF7")
box(ax, 2.1, 1.3, 1.7, 1.0, "Resize 224 × 224\naugmentation\n(training split only)", "#E8EEF7")
box(ax, 4.2, 1.3, 1.9, 1.0, "ImageNet-pretrained CNN\nfine-tuned end to end\n(early stopping on val.)", "#FCEBD7")
box(ax, 6.5, 2.35, 1.6, 0.85, "Softmax layer\n(E2E baseline)", "#F3F3F3")
box(ax, 6.5, 0.35, 1.6, 0.95, "Penultimate-layer\nfeatures\n(1,280–4,096-d)", "#FCEBD7")
box(ax, 8.4, 0.35, 1.5, 0.95, "Standardise +\n12 classical\nclassifiers", "#DFF0E1")
box(ax, 8.4, 2.35, 1.5, 0.85, "Same test split:\naccuracy,\nmacro-F1", "#F3F3F3")
arrow(ax, 1.7, 1.8, 2.1, 1.8); arrow(ax, 3.8, 1.8, 4.2, 1.8)
arrow(ax, 6.1, 2.0, 6.5, 2.75); arrow(ax, 6.1, 1.6, 6.5, 0.85)
arrow(ax, 8.1, 0.82, 8.4, 0.82); arrow(ax, 8.1, 2.77, 8.4, 2.77); arrow(ax, 9.15, 1.3, 9.15, 2.35)
ax.text(5.15, 3.35, "Stage 1: end-to-end fine-tuning", ha="center", fontsize=9, style="italic", family="serif")
ax.text(8.2, 0.08, "Stage 2: classical classifier on frozen fine-tuned features", ha="center", fontsize=9,
        style="italic", family="serif")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_method_pipeline.png", dpi=300); plt.close()
print("saved", f"{OUT}/fig_method_pipeline.png")
