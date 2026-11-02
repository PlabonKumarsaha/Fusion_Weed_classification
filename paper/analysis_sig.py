"""
Per-model significance and robustness checks for the CEA manuscript (editor's points 4a and 6):

  1. McNemar exact test of each classifier against its own end-to-end (E2E) network on the shared test images,
     Holm-corrected over the 72 classifier models of a dataset (McNemar, 1947).
  2. Bootstrap 95% confidence intervals (2,000 resamples of the test images) for every model's accuracy, and paired
     bootstrap intervals for each classifier's gain over E2E (Efron and Tibshirani, 1993).
  3. Near-duplicate check: accuracy and gain on the test images with no near-copy in the training split
     (frozen DINOv2 ViT-B/14 at 448 px, cosine similarity > 0.95).

Needs per-image predictions. E2E: test_pred in the e2e json (new runs) or recomputed from the saved checkpoint.
Classifiers: <results>/preds/<backbone>.npz (new runs) or refitted on the cached features with the same pipeline
and seed as hd_heads.py; every refit is checked against the stored accuracy. Run once per dataset:

    HD_DIRECTION=dw2gbif649     HF_HUB_OFFLINE=1 PYTHONPATH=. .venv/bin/python paper/analysis_sig.py   # DeepWeeds-8, run 2
    HD_DIRECTION=invasive_field HF_HUB_OFFLINE=1 PYTHONPATH=. .venv/bin/python paper/analysis_sig.py
    HD_DIRECTION=dw9            HF_HUB_OFFLINE=1 PYTHONPATH=. .venv/bin/python paper/analysis_sig.py

Writes paper/sig/<direction>.json; caches predictions in paper/sig/<direction>/.
"""
import os, json, time, warnings
import numpy as np
import torch
from scipy.stats import binomtest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hd_common import DIRECTION, OUT as RES, DW_DIR, GBIF_INVASIVE_DIR, DEVICE, list_dir, splits, build, extract
from hd_heads import HEADS
from fusion import extract_dinov2, cached

warnings.filterwarnings("ignore")
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
H12 = list(HEADS)
CACHE = f"paper/sig/{DIRECTION}"; os.makedirs(CACHE, exist_ok=True)
NBOOT, RNG = 2000, np.random.default_rng(0)
g = lambda d: d["in_domain"]

if __name__ == "__main__":                          # DataLoader workers re-import this module
    (ftr, ytr), _, (fte, yte), *_ = splits()
    done = [b for b in BB if os.path.exists(f"{RES}/e2e/{b}.json") and os.path.exists(f"{RES}/heads/{b}.json")]
    print(f"{DIRECTION}: {len(fte)} test images; finished backbones {done}", flush=True)

    def e2e_pred(b):
        E = json.load(open(f"{RES}/e2e/{b}.json"))
        if "test_pred" in E: return np.array(E["test_pred"])
        path = f"{CACHE}/{b}_e2e.npy"
        if not os.path.exists(path):
            model, head = build(b)
            model.load_state_dict(torch.load(f"models_cache/hd_{DIRECTION}_{b}.pt", map_location=DEVICE))
            _, logits = extract(model, head, fte); np.save(path, logits.argmax(1))
            del model; torch.mps.empty_cache() if DEVICE == "mps" else None
        p = np.load(path)
        a, ref = (p == yte).mean(), g(E)["acc"]
        assert abs(a - ref) < 0.0015, f"E2E {b}: recomputed {a:.4f} vs stored {ref:.4f}"
        return p

    def head_preds(b):
        if os.path.exists(f"{RES}/preds/{b}.npz"):
            d = np.load(f"{RES}/preds/{b}.npz"); return {c: d[c] for c in H12}
        path = f"{CACHE}/{b}_heads.npz"
        P = dict(np.load(path)) if os.path.exists(path) else {}
        stored = json.load(open(f"{RES}/heads/{b}.json"))
        missing = [c for c in H12 if c not in P]
        if missing:
            F = np.load(f"{RES}/feats/{b}.npz")
            Xtr, Xte = F["Xtr"].astype(np.float32), F["Xte"].astype(np.float32)
            assert (F["yte"] == yte).all() and (F["ytr"] == ytr).all(), "feature cache does not match the split"
            for c in sorted(missing, key=lambda c: c == "GradBoost"):          # slowest last
                t0 = time.time(); P[c] = make_pipeline(StandardScaler(), HEADS[c]()).fit(Xtr, ytr).predict(Xte)
                np.savez(path, **P)
                print(f"  refit {b} {c}: {(P[c] == yte).mean():.4f} (stored {g(stored[c])['acc']:.4f}, "
                      f"{time.time() - t0:.0f}s)", flush=True)
        for c in H12:
            a, ref = (P[c] == yte).mean(), g(stored[c])["acc"]
            assert abs(a - ref) < 0.002, f"{b} {c}: refit {a:.4f} vs stored {ref:.4f}"
        return P

    def near_duplicate_free():
        """Mask of test images whose most similar training image (DINOv2-448 cosine) is <= 0.95."""
        root = DW_DIR if DIRECTION == "dw2gbif649" else GBIF_INVASIVE_DIR
        fs, _ = list_dir(root); idx = {f: i for i, f in enumerate(fs)}
        out = (RES.replace("results_hd_", "results_fusion_") if DIRECTION != "dw2gbif649" else "results_fusion_dw8")
        os.makedirs(f"{out}/feats", exist_ok=True)
        Z = cached(f"{out}/feats/dinov2_448.npz", lambda: extract_dinov2(448, fs)).astype(np.float32)
        Z /= np.linalg.norm(Z, axis=1, keepdims=True)
        Ztr, Zte = Z[[idx[f] for f in ftr]], Z[[idx[f] for f in fte]]
        mx = np.concatenate([(Zte[i:i + 1024] @ Ztr.T).max(1) for i in range(0, len(Zte), 1024)])
        return mx <= 0.95, mx

    def boot_ci(correct, idx):
        s = correct[idx].mean(1) * 100; return [float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))]

    clean, maxsim = near_duplicate_free()
    print(f"  near-duplicate-free test images: {clean.sum()}/{len(clean)}", flush=True)
    idx = RNG.integers(0, len(yte), (NBOOT, len(yte)))
    R = dict(direction=DIRECTION, n_test=int(len(yte)), n_clean=int(clean.sum()), backbones={})
    for b in done:
        pe = e2e_pred(b); P = head_preds(b); ce = (pe == yte)
        B = {"E2E": dict(acc=float(ce.mean() * 100), ci=boot_ci(ce.astype(np.int8), idx),
                         acc_clean=float(ce[clean].mean() * 100))}
        for c in H12:
            cc = (P[c] == yte); d = cc.astype(np.int8) - ce.astype(np.int8)
            n01, n10 = int((ce & ~cc).sum()), int((~ce & cc).sum())     # E2E right only / classifier right only
            B[c] = dict(acc=float(cc.mean() * 100), ci=boot_ci(cc.astype(np.int8), idx),
                        gain=float(d.mean() * 100), gain_ci=boot_ci(d, idx), e2e_only=n01, clf_only=n10,
                        p=float(binomtest(min(n01, n10), n01 + n10, 0.5).pvalue) if n01 + n10 else 1.0,
                        acc_clean=float(cc[clean].mean() * 100), gain_clean=float(d[clean].mean() * 100))
        R["backbones"][b] = B
        print(f"  {b}: E2E {B['E2E']['acc']:.2f} [{B['E2E']['ci'][0]:.2f}, {B['E2E']['ci'][1]:.2f}]  "
              + "  ".join(f"{c} {B[c]['gain']:+.2f} p={B[c]['p']:.3f}" for c in ("SVM", "LR", "kNN", "RF")), flush=True)

    # Holm over all classifier models of this dataset
    tests = [(b, c) for b in R["backbones"] for c in H12]
    order = np.argsort([R["backbones"][b][c]["p"] for b, c in tests]); run_max = 0.0
    for i, j in enumerate(order):
        b, c = tests[j]; run_max = max(run_max, min(1.0, (len(tests) - i) * R["backbones"][b][c]["p"]))
        R["backbones"][b][c]["p_holm"] = run_max
    R["summary"] = dict(n_tests=len(tests),
                        better=[f"{b} | {c}" for b, c in tests if R["backbones"][b][c]["p_holm"] < 0.05
                                and R["backbones"][b][c]["gain"] > 0],
                        worse=[f"{b} | {c}" for b, c in tests if R["backbones"][b][c]["p_holm"] < 0.05
                               and R["backbones"][b][c]["gain"] < 0],
                        ci_excludes_zero_pos=[f"{b} | {c}" for b, c in tests if R["backbones"][b][c]["gain_ci"][0] > 0])
    os.makedirs("paper/sig", exist_ok=True); json.dump(R, open(f"paper/sig/{DIRECTION}.json", "w"), indent=2)
    print("better than E2E (Holm):", R["summary"]["better"]); print("worse (Holm):", len(R["summary"]["worse"]))
    print("saved", f"paper/sig/{DIRECTION}.json")
