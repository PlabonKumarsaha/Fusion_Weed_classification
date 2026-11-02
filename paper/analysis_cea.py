"""
Analysis for the Computers and Electronics in Agriculture manuscript (paper/build_paper_cea.py).

Benchmark question: does replacing the softmax layer of a fine-tuned CNN with a classical classifier improve weed
species classification? Datasets: DeepWeeds-8 (weed species only), DeepWeeds-9 (with the Negative class) and
GBIF-Invasive-Field (33 invasive species, field photographs). Only finished backbones are used; everything else is
reported as pending by the builder.

  1. Mean gain over the end-to-end (E2E) model per classifier and dataset.
  2. Friedman test over (dataset, backbone) blocks with 13 treatments (E2E + 12 classifiers), average ranks and the
     Nemenyi critical difference (Demsar, 2006); critical-difference diagram.
  3. Wilcoxon signed-rank test of each classifier against E2E with Holm correction.
  4. Figures: pipeline diagram, critical-difference diagram, example images.

No training. Writes paper/cea_results.json and paper/fig_cea_*.png.
    PYTHONPATH=. .venv/bin/python paper/analysis_cea.py
"""
import os, csv, json, random, warnings
import numpy as np
from scipy.stats import wilcoxon, friedmanchisquare, studentized_range, rankdata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

warnings.filterwarnings("ignore")
OUT = "paper"
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
# main datasets (pooled in the rank tests); DeepWeeds-8 is the same images without the negative class, so it is a
# supplementary analysis and never pooled with DeepWeeds. It has two independent fine-tuning runs on the same split.
RUNS = {"DeepWeeds": "results_hd_dw9", "GBIF-Invasive-Field": "results_hd_invasive_field"}
SUPP = {"DeepWeeds-8 run 1": "results_hd_rev", "DeepWeeds-8 run 2": "results_hd_rev649"}
g = lambda d: d["in_domain"] if "in_domain" in d else d["gbif_test"]

def grid(folder):
    """{backbone: {E2E, classifiers: accuracy %}} for backbones whose 12 classifiers are finished."""
    out = {}
    for b in BB:
        e, h = f"{folder}/e2e/{b}.json", f"{folder}/heads/{b}.json"
        if os.path.exists(e) and os.path.exists(h):
            E, Hd = json.load(open(e)), json.load(open(h))
            if all(c in Hd for c in H12):
                out[b] = {"E2E": 100 * g(E)["acc"], **{c: 100 * g(Hd[c])["acc"] for c in H12}}
    return out

R = {"grids": {ds: grid(f) for ds, f in RUNS.items()}, "supp_grids": {ds: grid(f) for ds, f in SUPP.items()}}
blocks = [(ds, b) for ds, G in R["grids"].items() for b in G]
R["blocks"] = [f"{ds} | {b}" for ds, b in blocks]
print("blocks:", len(blocks), {ds: len(G) for ds, G in R["grids"].items()})

# ---------------------------------------------------------------- 1. mean gain per classifier and dataset
gain = lambda G: {c: dict(mean=float(np.mean([G[b][c] - G[b]["E2E"] for b in G])),
                          worst=float(min(G[b][c] - G[b]["E2E"] for b in G)),
                          best=float(max(G[b][c] - G[b]["E2E"] for b in G)),
                          up=int(sum(G[b][c] >= G[b]["E2E"] for b in G)), n=len(G)) for c in H12}
R["gain"] = {ds: gain(G) for ds, G in R["grids"].items() if G}
R["supp_gain"] = {ds: gain(G) for ds, G in R["supp_grids"].items() if G}

# run-to-run variation: the two DeepWeeds-8 runs share the split, so differences are due to training randomness
G1, G2 = R["supp_grids"]["DeepWeeds-8 run 1"], R["supp_grids"]["DeepWeeds-8 run 2"]
if len(G1) == len(G2) == len(BB):
    de = [abs(G1[b]["E2E"] - G2[b]["E2E"]) for b in BB]
    ga1 = {(b, c): G1[b][c] - G1[b]["E2E"] for b in BB for c in H12}
    ga2 = {(b, c): G2[b][c] - G2[b]["E2E"] for b in BB for c in H12}
    safe = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA"]
    R["run_variation"] = dict(
        e2e_abs_diff_mean=float(np.mean(de)), e2e_abs_diff_max=float(max(de)),
        best_model_run1=max(((b, c) for b in BB for c in ["E2E"] + H12), key=lambda k: G1[k[0]][k[1]]),
        best_model_run2=max(((b, c) for b in BB for c in ["E2E"] + H12), key=lambda k: G2[k[0]][k[1]]),
        mean_abs_gain_strong=float(np.mean([abs(ga1[k]) for k in ga1 if k[1] in safe] +
                                           [abs(ga2[k]) for k in ga2 if k[1] in safe])),
        same_sign_strong=float(np.mean([np.sign(ga1[k]) == np.sign(ga2[k]) for k in ga1 if k[1] in safe])),
        gain_mean_run1={c: float(np.mean([ga1[(b, c)] for b in BB])) for c in H12},
        gain_mean_run2={c: float(np.mean([ga2[(b, c)] for b in BB])) for c in H12})
    print("run variation", {k: v for k, v in R["run_variation"].items() if not isinstance(v, dict)})

# ---------------------------------------------------------------- 2. Friedman + Nemenyi over all blocks
T = ["E2E"] + H12
A = np.array([[R["grids"][ds][b][t] for t in T] for ds, b in blocks])          # blocks x treatments
if len(blocks) >= 2:
    ranks = np.array([rankdata(-row) for row in A])                              # 1 = best, ties averaged
    k, N = len(T), len(blocks)
    q = studentized_range.ppf(0.95, k, np.inf) / np.sqrt(2)
    R["friedman"] = dict(stat=float(friedmanchisquare(*A.T).statistic), p=float(friedmanchisquare(*A.T).pvalue),
                         N=N, k=k, avg_rank={t: float(r) for t, r in zip(T, ranks.mean(0))},
                         cd=float(q * np.sqrt(k * (k + 1) / (6 * N))))
    print("Friedman", round(R["friedman"]["stat"], 2), "p", f"{R['friedman']['p']:.2e}", "CD", round(R["friedman"]["cd"], 2))

# ---------------------------------------------------------------- 3. Wilcoxon vs E2E, Holm
rows = []
for c in H12:
    d = A[:, T.index(c)] - A[:, 0]; nz = d[d != 0]
    p = float(wilcoxon(nz).pvalue) if len(nz) >= 2 else 1.0
    rows.append(dict(head=c, n=int(len(d)), mean=float(d.mean()), median=float(np.median(d)),
                     wins=int((d > 0).sum()), ties=int((d == 0).sum()), losses=int((d < 0).sum()), p=p))
order = np.argsort([r["p"] for r in rows]); run_max = 0.0
for i, j in enumerate(order):
    run_max = max(run_max, min(1.0, (len(rows) - i) * rows[j]["p"])); rows[j]["p_holm"] = run_max
R["wilcoxon"] = rows
for r in rows: print(f"{r['head']:9s} mean {r['mean']:+.2f}  W/T/L {r['wins']}/{r['ties']}/{r['losses']}  p_holm={r['p_holm']:.4f}")
json.dump(R, open(f"{OUT}/cea_results.json", "w"), indent=2)

# ---------------------------------------------------------------- 4a. pipeline figure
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
box(ax, 8.4, 2.35, 1.5, 0.85, "Same test split:\naccuracy, macro-F1,\nrank tests", "#F3F3F3")
arrow(ax, 1.7, 1.8, 2.1, 1.8); arrow(ax, 3.8, 1.8, 4.2, 1.8)
arrow(ax, 6.1, 2.0, 6.5, 2.75); arrow(ax, 6.1, 1.6, 6.5, 0.85)
arrow(ax, 8.1, 0.82, 8.4, 0.82); arrow(ax, 8.1, 2.77, 8.4, 2.77); arrow(ax, 9.15, 1.3, 9.15, 2.35)
ax.text(5.15, 3.35, "Stage 1: end-to-end fine-tuning", ha="center", fontsize=9, style="italic", family="serif")
ax.text(8.2, 0.08, "Stage 2: classical classifier on frozen fine-tuned features", ha="center", fontsize=9,
        style="italic", family="serif")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_cea_pipeline.png", dpi=300); plt.close()

# ---------------------------------------------------------------- 4b. critical-difference diagram
if "friedman" not in R and os.path.exists(f"{OUT}/fig_cea_cd.png"): os.remove(f"{OUT}/fig_cea_cd.png")
if "friedman" in R:
    F = R["friedman"]; ar = F["avg_rank"]; items = sorted(ar.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(9, 3.2)); lo, hi = 1, len(T)
    ax.set_xlim(lo - 0.5, hi + 0.5); ax.set_ylim(0, 1); ax.axis("off")
    ax.plot([lo, hi], [0.8, 0.8], color="k", lw=1)
    for r in range(lo, hi + 1):
        ax.plot([r, r], [0.8, 0.83], color="k", lw=1); ax.text(r, 0.86, str(r), ha="center", fontsize=8)
    half = (len(items) + 1) // 2
    for i, (t, r) in enumerate(items):
        left = i < half; y = 0.7 - (i if left else len(items) - 1 - i) * 0.085
        xt = lo - 0.3 if left else hi + 0.3
        ax.plot([r, r, xt], [0.8, y, y], color="#333333", lw=0.8)
        ax.text(xt + (-0.05 if left else 0.05), y, f"{t} ({r:.2f})", ha="right" if left else "left", va="center",
                fontsize=8, fontweight="bold" if t == "E2E" else None)
    ax.plot([lo, lo + F["cd"]], [0.95, 0.95], color="k", lw=2)
    ax.text(lo + F["cd"] / 2, 0.97, f"CD = {F['cd']:.2f}", ha="center", fontsize=8)
    # bars joining treatments whose average ranks differ by less than CD
    ys, cliques = 0.76, []
    for i in range(len(items)):
        j = max(jj for jj in range(i, len(items)) if items[jj][1] - items[i][1] < F["cd"])
        if j > i and not any(a <= i and j <= b for a, b in cliques): cliques.append((i, j))
    for n, (i, j) in enumerate(cliques):
        y = ys - n * 0.025; ax.plot([items[i][1] - 0.03, items[j][1] + 0.03], [y, y], color="#C0392B", lw=2.5)
    plt.tight_layout(); plt.savefig(f"{OUT}/fig_cea_cd.png", dpi=300); plt.close()

# ---------------------------------------------------------------- 4c. example images (DeepWeeds + CC0 field photos)
rng = random.Random(0)
dw = ["chinee_apple", "lantana", "parthenium", "negative"]
man = [r for r in csv.DictReader(open("weeds/gbif_invasive_field/manifest.csv")) if "publicdomain/zero" in r["license"]]
fld = ["lantana_camara", "pontederia_crassipes", "opuntia_stricta", "reynoutria_japonica"]
fig, axes = plt.subplots(2, 4, figsize=(9, 4.8))
for ax, c in zip(axes[0], dw):
    d = f"weeds/dw9/{c}"; f = rng.choice(sorted(os.listdir(d)))
    ax.imshow(Image.open(f"{d}/{f}").convert("RGB")); ax.set_title(f"DeepWeeds: {c.replace('_', ' ')}", fontsize=8)
for ax, c in zip(axes[1], fld):
    r = rng.choice([m for m in man if m["class"] == c])
    im = Image.open(f"weeds/gbif_invasive_field/{r['file']}").convert("RGB"); s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
    ax.imshow(im); ax.set_title(f"GBIF: {r['species']}", fontsize=8, style="italic")
    R.setdefault("example_images", []).append(dict(file=r["file"], occurrence=r["occurrence"], rights_holder=r["rights_holder"]))
for ax in axes.flat: ax.axis("off")
plt.tight_layout(); plt.savefig(f"{OUT}/fig_cea_examples.png", dpi=250); plt.close()
json.dump(R, open(f"{OUT}/cea_results.json", "w"), indent=2)
print("saved cea_results.json and figures")
