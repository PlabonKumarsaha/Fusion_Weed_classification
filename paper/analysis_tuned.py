"""
Tuned classifiers for the CEA manuscript (editor's point 5: "the defaults may be a straw man").

SVM, LR, kNN and RF get a small hyperparameter grid. Every candidate is fit on the training features and scored on
the validation features; the best one is refit on the training features (the same data the default heads use) and
scored once on the test set. The validation split is used rather than cross-validation on the training split
because the network was fine-tuned on the training images, so their features are close to linearly separable and
any CV score on them saturates.

Gain over E2E is tested with the exact McNemar test (Holm over the tuned models of the dataset) and a paired
bootstrap CI, using the E2E test predictions from analysis_sig.py, so run that first. Run once per dataset:

    HD_DIRECTION=dw2gbif649     PYTHONPATH=. .venv/bin/python paper/analysis_tuned.py   # DeepWeeds-8, run 2
    HD_DIRECTION=invasive_field PYTHONPATH=. .venv/bin/python paper/analysis_tuned.py
    HD_DIRECTION=dw9            PYTHONPATH=. .venv/bin/python paper/analysis_tuned.py

Writes paper/tuned/<direction>.json; resumable per backbone.
"""
import os, json, time, itertools, warnings
import numpy as np
from scipy.stats import binomtest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier

from hd_common import DIRECTION, OUT as RES

warnings.filterwarnings("ignore")
SEED, NBOOT = 42, 2000
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
grid = lambda **kw: [dict(zip(kw, v)) for v in itertools.product(*kw.values())]
# gamma is a multiple of sklearn's "scale" value 1 / n_features (features are standardised, so var = 1)
GRIDS = {
    "SVM": (lambda C, g, d: SVC(C=C, gamma=g / d), grid(C=[0.1, 1, 10, 100], g=[0.1, 1, 10])),
    "LR":  (lambda C, d: LogisticRegression(C=C, max_iter=3000), grid(C=[0.001, 0.01, 0.1, 1, 10])),
    "kNN": (lambda k, w, m, d: KNeighborsClassifier(n_neighbors=k, weights=w, metric=m),
            grid(k=[1, 3, 5, 11, 21], w=["uniform", "distance"], m=["euclidean", "cosine"])),
    "RF":  (lambda mf, leaf, d: RandomForestClassifier(n_estimators=500, max_features=mf, min_samples_leaf=leaf,
                                                       n_jobs=4, random_state=SEED),
            grid(mf=["sqrt", "log2", 0.05], leaf=[1, 3])),
}
OUTF = f"paper/tuned/{DIRECTION}.json"


def e2e_pred(b):
    E = json.load(open(f"{RES}/e2e/{b}.json"))
    if "test_pred" in E: return np.array(E["test_pred"])
    path = f"paper/sig/{DIRECTION}/{b}_e2e.npy"
    return np.load(path) if os.path.exists(path) else None


def boot_ci(x, idx):
    s = x[idx].mean(1) * 100; return [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]


if __name__ == "__main__":
    os.makedirs("paper/tuned", exist_ok=True)
    R = json.load(open(OUTF)) if os.path.exists(OUTF) else dict(direction=DIRECTION, backbones={})
    for b in BB:
        if b in R["backbones"] or not os.path.exists(f"{RES}/feats/{b}.npz"): continue
        pe = e2e_pred(b)
        if pe is None: print(f"{b}: no E2E predictions yet (run analysis_sig.py first)"); continue
        F = np.load(f"{RES}/feats/{b}.npz")
        sc = StandardScaler().fit(F["Xtr"].astype(np.float32))
        Xtr, Xva, Xte = (sc.transform(F[k].astype(np.float32)) for k in ("Xtr", "Xva", "Xte"))
        ytr, yva, yte = F["ytr"], F["yva"], F["yte"]
        assert len(pe) == len(yte), "E2E predictions do not match the feature cache"
        d, ce = Xtr.shape[1], pe == yte
        idx = np.random.default_rng(0).integers(0, len(yte), (NBOOT, len(yte)))
        B = {"E2E": dict(acc=float(ce.mean() * 100))}
        for name, (make, cands) in GRIDS.items():
            t0, scores = time.time(), []
            for p in cands:
                scores.append(float((make(**p, d=d).fit(Xtr, ytr).predict(Xva) == yva).mean()))
            best = cands[int(np.argmax(scores))]
            cc = make(**best, d=d).fit(Xtr, ytr).predict(Xte) == yte
            n01, n10 = int((ce & ~cc).sum()), int((~ce & cc).sum())
            B[name] = dict(best=best, val_acc=max(scores) * 100, acc=float(cc.mean() * 100),
                           gain=float((cc.mean() - ce.mean()) * 100),
                           gain_ci=boot_ci(cc.astype(np.int8) - ce.astype(np.int8), idx),
                           e2e_only=n01, clf_only=n10,
                           p=float(binomtest(min(n01, n10), n01 + n10, 0.5).pvalue) if n01 + n10 else 1.0)
            print(f"  {b} {name}: best {best} val {max(scores):.4f} test {cc.mean():.4f} "
                  f"(E2E {ce.mean():.4f}, {time.time() - t0:.0f}s)", flush=True)
        R["backbones"][b] = B
        json.dump(R, open(OUTF, "w"), indent=2)

    # Holm over all tuned models of this dataset
    tests = [(b, c) for b in R["backbones"] for c in GRIDS]
    order = np.argsort([R["backbones"][b][c]["p"] for b, c in tests]); run_max = 0.0
    for i, j in enumerate(order):
        b, c = tests[j]; run_max = max(run_max, min(1.0, (len(tests) - i) * R["backbones"][b][c]["p"]))
        R["backbones"][b][c]["p_holm"] = run_max
    R["summary"] = dict(n_tests=len(tests),
                        better=[f"{b} | {c}" for b, c in tests if R["backbones"][b][c]["p_holm"] < 0.05
                                and R["backbones"][b][c]["gain"] > 0],
                        worse=[f"{b} | {c}" for b, c in tests if R["backbones"][b][c]["p_holm"] < 0.05
                               and R["backbones"][b][c]["gain"] < 0],
                        mean_gain={c: float(np.mean([R["backbones"][b][c]["gain"] for b in R["backbones"]]))
                                   for c in GRIDS} if tests else {})
    json.dump(R, open(OUTF, "w"), indent=2)
    print("mean gain:", R["summary"]["mean_gain"]); print("better (Holm):", R["summary"]["better"])
    print("saved", OUTF)
