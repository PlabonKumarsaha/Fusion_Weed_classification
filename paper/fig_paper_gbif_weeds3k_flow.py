"""
Paper Fig. 2: construction of GBIF-Weeds (18 world's worst weeds of Holm et al., 1977, plus the 8 DeepWeeds species), drawn in the visual style of the framework figure
(fig_framework_visual.py): sans-serif type, light rounded boxes, dotted connectors, real CC0 example photographs.
Version for the 3,000-image cap (weeds/gbif_weeds3k, class sizes unequal). Counts are read from weeds/gbif_weeds3k when the download has finished; until then they show as 'pending'.

    .venv/bin/python paper/fig_paper_gbif_weeds3k_flow.py   ->  paper/fig_paper_gbif_weeds3k_flow.png
"""
import os, csv, collections
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plt.rcParams["font.family"] = "DejaVu Sans"
BLUE, ORANGE, GREEN, INK = "#E8EEF7", "#FCEBD7", "#DFF0E1", "#222222"
DATA = f"{ROOT}/weeds/gbif_weeds3k"
PREFER = ["lantana_camara", "pontederia_crassipes", "cyperus_rotundus", "parthenium_hysterophorus", "amaranthus_spinosus",
          "convolvulus_arvensis"]
DONE = os.path.exists(f"{DATA}/manifest.csv")
if DONE:
    summ = list(csv.DictReader(open(f"{DATA}/species_summary.csv")))
    kept = [s for s in summ if int(s["kept"]) >= 300]
    dropped = [(s["species"], int(s["kept"])) for s in summ if int(s["kept"]) < 300]
    man = list(csv.DictReader(open(f"{DATA}/manifest.csv")))
    inat = collections.Counter(m["dataset"] for m in man)["50c9509d-22c7-4a22-a47d-8c48425ef4a7"]
    n_cty = len({m["country"] for m in man if m["country"]})
    n_avail = sum(int(s["available"]) for s in kept)
    cc0 = [next((m for m in man if m["class"] == c and "publicdomain/zero" in m["license"]), None) for c in PREFER]
    THUMBS = [(f"{DATA}/{m['file']}", m["occurrence"]) for m in cc0 if m][:4]
else:                                   # download running: CC0 photos of two included species from the earlier dataset
    dropped = []
    THUMBS = [(f"{ROOT}/weeds/gbif_invasive_field/lantana_camara/lantana_camara_0872.jpg", "4011606967"),
              (f"{ROOT}/weeds/gbif_invasive_field/pontederia_crassipes/pontederia_crassipes_0652.jpg", "5206581538")]

fig = plt.figure(figsize=(16, 4.55))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16); ax.set_ylim(0.15, 4.7); ax.axis("off")


def card(x, y, w, h, title, lines, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec="#333333", lw=1.3))
    ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="center", fontsize=12, weight="bold", color=INK)
    ty = y + h - 0.78
    for ln in lines:
        ax.text(x + 0.18, ty, ln, ha="left", va="top", fontsize=10.6, color=INK); ty -= 0.36


def dotted(x1, x2, y):
    ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>", mutation_scale=16, lw=1.6, color="#333333",
                                 linestyle=(0, (1.2, 2.0))))


steps = [
    ("1. Target weeds", ["18 world's worst weeds", "(Holm et al., 1977)", "+ 8 weed species of", "DeepWeeds", "",
                         "→ 26 weed species"], BLUE),
    ("2. GBIF occurrence API", ["Records with photographs", "Basis of record:", "HUMAN_OBSERVATION",
                                "(no herbarium sheets)", "Licence: CC0, CC BY 4.0", "or CC BY-NC 4.0"], ORANGE),
    ("3. Download and filter", ["First image of each record", "Shorter side ≤ 512 px", "Removed: < 128 px,",
                                "> 25 MB, > 30 s download", "or unreadable file"], ORANGE),
    ("4. Class size", ["At most 3,000 images per", "species; species with", "< 300 images removed:"]
     + ([f"{n} ({k})" for n, k in dropped] if dropped else ["none" if DONE else "(pending download)"]), ORANGE),
]
w, h, y0, gap = 2.75, 3.65, 0.8, 0.42
for i, (t, ls, fc) in enumerate(steps):
    x = 0.15 + i * (w + gap); card(x, y0, w, h, t, ls, fc)
    dotted(x + w + 0.04, x + w + gap - 0.04, y0 + h / 2)

# final dataset card with real CC0 photographs
x5 = 0.15 + 4 * (w + gap); w5 = 16 - x5 - 0.15
ax.add_patch(FancyBboxPatch((x5, y0), w5, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=GREEN, ec="#333333", lw=1.3))
ax.text(x5 + w5 / 2, y0 + h - 0.32, "GBIF-Weeds", ha="center", va="center", fontsize=12, weight="bold", color=INK)
for j, (f, _) in enumerate(THUMBS):
    im = Image.open(f).convert("RGB"); s = min(im.size)
    im = im.crop(((im.size[0] - s) // 2, (im.size[1] - s) // 2, (im.size[0] - s) // 2 + s, (im.size[1] - s) // 2 + s))
    side = (w5 - 0.5) / 4
    ax.imshow(im, extent=(x5 + 0.18 + j * (side + 0.05), x5 + 0.18 + j * (side + 0.05) + side, y0 + 1.5, y0 + 1.5 + side), zorder=3)
LINES = ([f"{len(kept)} species · {len(man):,} images", f"{n_cty} countries and territories",
          f"{100 * inat / len(man):.1f}% iNaturalist research grade", f"from {n_avail:,} eligible records"]
         if DONE else ["counts pending", "(download running)"])
for k, ln in enumerate(LINES):
    ax.text(x5 + w5 / 2, y0 + 1.25 - k * 0.32, ln, ha="center", va="center", fontsize=10.2, color=INK,
            weight="bold" if k == 0 else None)
ax.text(8.0, 0.42, "Each image is linked to its GBIF occurrence key, licence and rights holder in the dataset manifest",
        ha="center", va="center", fontsize=10, style="italic", color="#555555")
plt.savefig(f"{ROOT}/paper/fig_paper_gbif_weeds3k_flow.png", dpi=220, bbox_inches="tight", pad_inches=0.05); plt.close()
import json; json.dump([k for _, k in THUMBS], open(f"{ROOT}/paper/fig_paper_gbif_weeds3k_flow.keys.json", "w"))
print("saved paper/fig_paper_gbif_weeds3k_flow.png | keys:", [k for _, k in THUMBS])
