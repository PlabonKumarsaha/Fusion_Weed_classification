"""
Stage 2 of the HD(LM)^2D replication: refit the paper's 12 classical heads on the cached
penultimate features of each fine-tuned backbone, and score each on GBIF test (in-domain)
and DeepWeeds (shift). Heads are fit on the GBIF training split only.

All heads use scikit-learn/XGBoost defaults (the paper reports no tuning) behind a
StandardScaler. Resumable per backbone.

HD_EXTRA_SHIFT=<dir> also scores each fitted head on <dir>/feats/<backbone>.npz (Xsh, ysh: another
shift-test set extracted by hd_retest_shift.py --extract-only) and writes <dir>/heads/, so the heads
are fit once for both shift sets.
"""
import os, json, time, warnings
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import (HistGradientBoostingClassifier, RandomForestClassifier,
                              BaggingClassifier, GradientBoostingClassifier, AdaBoostClassifier)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import GaussianNB
from xgboost import XGBClassifier

from hd_common import BACKBONES, OUT, metrics, CLASS_WEIGHTED, balanced_weights, NUM
EXTRA = os.environ.get("HD_EXTRA_SHIFT")

warnings.filterwarnings("ignore")
SEED = 42
# order follows the paper's Table 14 ranking
HEADS = {
    "SVM":       lambda: SVC(),
    "LR":        lambda: LogisticRegression(max_iter=3000),
    "HGB":       lambda: HistGradientBoostingClassifier(random_state=SEED),
    "kNN":       lambda: KNeighborsClassifier(),
    "RF":        lambda: RandomForestClassifier(n_jobs=-1, random_state=SEED),
    "XGBoost":   lambda: XGBClassifier(n_jobs=-1, random_state=SEED, tree_method="hist"),
    "LDA":       lambda: LinearDiscriminantAnalysis(),
    "Bagging":   lambda: BaggingClassifier(n_jobs=-1, random_state=SEED),
    "GradBoost": lambda: GradientBoostingClassifier(random_state=SEED),
    "AdaBoost":  lambda: AdaBoostClassifier(random_state=SEED),
    "DT":        lambda: DecisionTreeClassifier(random_state=SEED),
    "NB":        lambda: GaussianNB(),
}

def fit_head(hn, mk, Xtr, ytr):
    """StandardScaler + classifier hn. In CLASS_WEIGHTED runs every training image is weighted by n / (K * n_c)
    (sample_weight; for Gaussian NB this also makes the class priors equal); LDA, whose fit takes no sample weights,
    gets equal class priors instead; kNN has no weighting option and is left unweighted."""
    est, fit_kw = mk(), {}
    if CLASS_WEIGHTED and hn == "LDA":
        est.set_params(priors=np.full(NUM, 1.0 / NUM))
    elif CLASS_WEIGHTED and hn != "kNN":
        fit_kw = {f"{type(est).__name__.lower()}__sample_weight": balanced_weights(ytr, NUM)[ytr]}
    return make_pipeline(StandardScaler(), est).fit(Xtr, ytr, **fit_kw)

def run(name):
    feat_path, out_path = f"{OUT}/feats/{name}.npz", f"{OUT}/heads/{name}.json"
    if not os.path.exists(feat_path): print(f"[{name}] no features yet, skipping"); return
    if os.path.exists(out_path): print(f"[{name}] heads already done, skipping"); return
    d = np.load(feat_path)
    sh_key = "Xsh" if "Xsh" in d else ("Xdw" if "Xdw" in d else None)   # older caches used Xdw; invasive35 has none
    Xtr, Xte = (d[k].astype(np.float32) for k in ("Xtr", "Xte"))
    Xsh = d[sh_key].astype(np.float32) if sh_key else None
    ytr, yte = d["ytr"], d["yte"]
    ysh = (d["ysh"] if "ysh" in d else d["ydw"]) if sh_key else None
    ex = np.load(f"{EXTRA}/feats/{name}.npz") if EXTRA and os.path.exists(f"{EXTRA}/feats/{name}.npz") else None
    res, res_ex, preds = {}, {}, {}
    for hn, mk in HEADS.items():
        t0 = time.time()
        clf = fit_head(hn, mk, Xtr, ytr)
        preds[hn] = clf.predict(Xte)
        res[hn] = dict(in_domain=metrics(yte, preds[hn]),
                       shift=metrics(ysh, clf.predict(Xsh)) if Xsh is not None else None,
                       seconds=round(time.time() - t0, 1))
        if ex is not None:
            res_ex[hn] = dict(in_domain=res[hn]["in_domain"],
                              shift=metrics(ex["ysh"], clf.predict(ex["Xsh"].astype(np.float32))))
        print(f"  [{name}] {hn:9s} in-domain={res[hn]['in_domain']['acc']:.4f}  "
              + (f"shift={res[hn]['shift']['acc']:.4f}  " if res[hn]["shift"] else "") + f"({res[hn]['seconds']}s)", flush=True)
    os.makedirs(f"{OUT}/heads", exist_ok=True)
    json.dump(res, open(out_path, "w"), indent=2)
    os.makedirs(f"{OUT}/preds", exist_ok=True)                  # per-image test predictions (McNemar / bootstrap)
    np.savez(f"{OUT}/preds/{name}.npz", yte=yte, **preds)
    if ex is not None:
        os.makedirs(f"{EXTRA}/heads", exist_ok=True)
        json.dump(res_ex, open(f"{EXTRA}/heads/{name}.json", "w"), indent=2)

if __name__ == "__main__":
    import sys
    for nm in (sys.argv[1].split(",") if len(sys.argv) > 1 else BACKBONES):
        run(nm)
