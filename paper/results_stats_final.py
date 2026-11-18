"""
Numbers for the Results section, computed from the stored test predictions only (no model is trained or refitted).
Datasets: GBIF-Weeds (results_hd_gbif_weeds3k, class-weighted loss) and DeepWeeds-9 (results_hd_dw9, the existing run
with the unweighted loss; user decision of 15 Nov 2026 not to retrain it with class weights). Backbones that have not
finished are skipped, so the script can be rerun while training is still going on.

For every finished backbone:
  - accuracy and macro-F1 of the end-to-end (E2E) model and of the 12 hybrid models, checked against the stored values;
  - hybrid minus E2E accuracy, and the exact McNemar test on the images that the two models classify differently;
  - recall of every class for the E2E model and for each hybrid model.
The McNemar p-values of a dataset are Holm-corrected over all its hybrid-versus-E2E comparisons.

    .venv/bin/python paper/results_stats_final.py   ->  paper/stats/results_final.json
"""
import os, json
import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import f1_score, recall_score, confusion_matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = {"gbif_weeds": "results_hd_gbif_weeds3k", "deepweeds": "results_hd_dw9"}
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]


def holm(p):
    """Holm step-down adjusted p-values."""
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    adj = np.maximum.accumulate((m - np.arange(m)) * p[o]).clip(max=1.0)
    out = np.empty(m); out[o] = adj
    return out


out = {}
for name, folder in DATA.items():
    d = {"backbones": {}, "folder": folder}
    for b in BB:
        pe, ph, pp = (f"{ROOT}/{folder}/{k}/{b}.{x}" for k, x in (("e2e", "json"), ("heads", "json"), ("preds", "npz")))
        if not all(os.path.exists(p) for p in (pe, ph, pp)): continue
        e, h, z = json.load(open(pe)), json.load(open(ph)), np.load(pp, allow_pickle=True)
        y, pe2e = z["yte"].astype(int), np.asarray(e["test_pred"]).astype(int)
        K = len(e["classes"]); labels = list(range(K))
        acc = float((pe2e == y).mean())
        assert abs(acc - e["in_domain"]["acc"]) < 1e-4, (b, acc, e["in_domain"]["acc"])
        r = {"n_test": int(len(y)), "classes": e["classes"], "support": np.bincount(y, minlength=K).tolist(),
             "best_epoch": e.get("best_epoch"), "feat_dim": e.get("feat_dim"),
             "class_weighted": bool(e.get("class_weighted")),
             "E2E": {"acc": acc, "macro_f1": float(f1_score(y, pe2e, average="macro", labels=labels)),
                     "recall": recall_score(y, pe2e, average=None, labels=labels).tolist(),
                     "confusion": confusion_matrix(y, pe2e, labels=labels).tolist()}}
        for c in H12:
            p = z[c].astype(int); a = float((p == y).mean())
            assert abs(a - h[c]["in_domain"]["acc"]) < 1e-4, (b, c, a)
            hy_only, e_only = int(((p == y) & (pe2e != y)).sum()), int(((p != y) & (pe2e == y)).sum())
            r[c] = {"acc": a, "macro_f1": float(f1_score(y, p, average="macro", labels=labels)),
                    "delta": a - acc, "hybrid_only_correct": hy_only, "e2e_only_correct": e_only,
                    "p": float(binomtest(hy_only, hy_only + e_only, 0.5).pvalue) if hy_only + e_only else 1.0,
                    "recall": recall_score(y, p, average=None, labels=labels).tolist()}
        d["backbones"][b] = r
    done = list(d["backbones"])
    if done:
        ps = holm([d["backbones"][b][c]["p"] for b in done for c in H12])
        for i, (b, c) in enumerate((b, c) for b in done for c in H12): d["backbones"][b][c]["p_holm"] = float(ps[i])
        d["n_comparisons"] = len(ps)
    out[name] = d
    print(name, "finished backbones:", done)

os.makedirs(f"{ROOT}/paper/stats", exist_ok=True)
json.dump(out, open(f"{ROOT}/paper/stats/results_final.json", "w"))
print("saved paper/stats/results_final.json")
