"""
Statistical and sensitivity analysis for the Methods §2.6.2 plan, from saved predictions, features and weights only
(no model is trained or refitted):

  - 95% bootstrap CIs (2,000 resamples of the test images, paired across all 78 models of a dataset) for accuracy and
    macro-F1; paired CIs for each hybrid's gain over its E2E model (Δ accuracy, Δ macro-F1), for each classifier's
    mean Δ over the six backbones, and for each backbone's E2E accuracy difference from the most accurate backbone;
  - exact McNemar test of each hybrid against its E2E model, Holm-corrected over the 72 comparisons per dataset;
  - E2E training-set accuracy (final layer applied to the cached training features);
  - sensitivity analysis without the flagged test images (paper/stats/<dir>_test_exclude.npy from screen_*.py);
  - RQ3 criteria between datasets: Spearman's ρ of backbone E2E accuracy (with bootstrap CI), direction of each
    classifier's mean Δ, best classifier by mean Δ.

E2E test predictions: stored test_pred (DeepWeeds) or the fine-tuned final layer applied to the cached penultimate
features (GBIF-Invasive-Field; checked against the stored accuracy and against full forward passes where available).
Hybrid predictions: <results>/preds/<backbone>.npz, or paper/sig/<dir>/<backbone>_heads.npz for the two GBIF backbones
fitted before predictions were saved. Every accuracy is checked against the stored result.

    PYTHONPATH=. .venv/bin/python paper/analysis_stats.py   ->  paper/stats/stats.json
"""
import os, json
import numpy as np
import torch
from scipy.stats import binomtest, spearmanr

np.seterr(all="ignore")       # spurious floating-point warnings from macOS Accelerate matmul (results are finite)
BB = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
DATA = {"dw9": "results_hd_dw9", "invasive_field": "results_hd_invasive_field"}
NBOOT, SEED = 2000, 0


def final_layer(direction, b, K):
    """Weight and bias of the fine-tuned K-class output layer, from the saved checkpoint."""
    sd = torch.load(f"models_cache/hd_{direction}_{b}.pt", map_location="cpu")
    k = [k for k, v in sd.items() if k.endswith("weight") and v.ndim == 2 and v.shape[0] == K][-1]
    return sd[k].float().numpy(), sd[k[:-6] + "bias"].float().numpy()


def load(direction):
    res = DATA[direction]; P, train_acc, notes = {}, {}, {}
    for b in BB:
        f = np.load(f"{res}/feats/{b}.npz"); yte, ytr = f["yte"], f["ytr"]; K = int(max(yte.max(), ytr.max())) + 1
        e2e, heads = json.load(open(f"{res}/e2e/{b}.json")), json.load(open(f"{res}/heads/{b}.json"))
        W, c = final_layer(direction, b, K)
        p_feat = (f["Xte"].astype(np.float32) @ W.T + c).argmax(1)
        train_acc[b] = float(((f["Xtr"].astype(np.float32) @ W.T + c).argmax(1) == ytr).mean())
        if "test_pred" in e2e:
            p_e2e = np.array(e2e["test_pred"]); notes[b] = f"stored; feature-based agreement {np.mean(p_feat == p_e2e):.4f}"
        else:
            p_e2e = p_feat; sig = f"paper/sig/{direction}/{b}_e2e.npy"
            notes[b] = "from features" + (f"; agreement with forward pass {np.mean(np.load(sig) == p_feat):.4f}"
                                          if os.path.exists(sig) else "")
        assert abs(np.mean(p_e2e == yte) - e2e["in_domain"]["acc"]) < 6e-5, (direction, b, "E2E")
        pp = f"{res}/preds/{b}.npz" if os.path.exists(f"{res}/preds/{b}.npz") else f"paper/sig/{direction}/{b}_heads.npz"
        hp = np.load(pp)
        if "yte" in hp: assert (hp["yte"] == yte).all()
        P[b] = {"E2E": p_e2e, **{h: hp[h] for h in H12}}
        for h in H12: assert abs(np.mean(hp[h] == yte) - heads[h]["in_domain"]["acc"]) < 6e-5, (direction, b, h)
    return yte, K, P, train_acc, notes


def holm(p):
    p = np.asarray(p); o = np.argsort(p); out = np.empty_like(p); run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (len(p) - i) * p[j])); out[j] = run
    return out


def boot_weights(n, rng):
    """(NBOOT, n) resampling weights; the same resamples are used for every model of a dataset (paired)."""
    return np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(NBOOT)]).astype(np.float32)


def metrics_boot(y, preds, K, Wb):
    """Point and bootstrap accuracy / macro-F1 for a list of prediction vectors: arrays (NBOOT, M)."""
    n, M = len(y), len(preds)
    C = np.stack([p == y for p in preds], 1).astype(np.float32)                 # (n, M) correct
    acc = Wb @ C / n
    Y = np.eye(K, dtype=np.float32)[y]                                           # (n, K)
    true_c = Wb @ Y                                                              # (B, K)
    f1 = np.empty((NBOOT, M), np.float32)
    for m, p in enumerate(preds):
        Pm = np.eye(K, dtype=np.float32)[p]
        tp, pred_c = Wb @ (Pm * Y), Wb @ Pm
        den = pred_c + true_c
        f1[:, m] = np.where(den > 0, 2 * tp / np.maximum(den, 1e-9), 0).mean(1)
    full = np.ones((1, n), np.float32)
    acc0 = (full @ C / n)[0]
    tp0, pc0, tc0 = [(full @ (np.eye(K, dtype=np.float32)[p] * Y))[0] for p in preds], \
                    [(full @ np.eye(K, dtype=np.float32)[p])[0] for p in preds], (full @ Y)[0]
    f10 = np.array([np.where(pc + tc0 > 0, 2 * tp / np.maximum(pc + tc0, 1e-9), 0).mean() for tp, pc in zip(tp0, pc0)])
    assert all(np.isfinite(a).all() for a in (acc0, f10, acc, f1))
    return acc0, f10, acc, f1


ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
cat = lambda lo, hi: "improvement" if lo > 0 else ("decrease" if hi < 0 else "no effect")


def analyse(y, K, P, mask=None, seed=SEED):
    """All per-dataset statistics on the test images selected by mask (None = all)."""
    keep = np.ones(len(y), bool) if mask is None else ~mask
    y = y[keep]; rng = np.random.default_rng(seed); Wb = boot_weights(len(y), rng)
    names = [(b, m) for b in BB for m in ["E2E"] + H12]
    acc0, f10, acc, f1 = metrics_boot(y, [P[b][m][keep] for b, m in names], K, Wb)
    col = {nm: i for i, nm in enumerate(names)}
    R = dict(n_test=int(len(y)), models={}, classifier_mean_delta={}, backbone_vs_best={})
    pvals = []
    for b in BB:
        e = col[(b, "E2E")]
        R["models"][b] = {"E2E": dict(acc=float(acc0[e]), acc_ci=ci(acc[:, e]), f1=float(f10[e]), f1_ci=ci(f1[:, e]))}
        for h in H12:
            j = col[(b, h)]; pe, ph = P[b]["E2E"][keep], P[b][h][keep]
            n01, n10 = int(((pe == y) & (ph != y)).sum()), int(((pe != y) & (ph == y)).sum())   # E2E-only, hybrid-only correct
            p = binomtest(min(n01, n10), n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
            pvals.append(p)
            R["models"][b][h] = dict(acc=float(acc0[j]), acc_ci=ci(acc[:, j]), f1=float(f10[j]),
                                     d_acc=float(acc0[j] - acc0[e]), d_acc_ci=ci(acc[:, j] - acc[:, e]),
                                     d_f1=float(f10[j] - f10[e]), d_f1_ci=ci(f1[:, j] - f1[:, e]),
                                     e2e_only=n01, hybrid_only=n10, p=float(p))
    for (b, h), ph in zip([(b, h) for b in BB for h in H12], holm(pvals)):
        R["models"][b][h]["p_holm"] = float(ph)
    for h in H12:
        d = np.mean([acc[:, col[(b, h)]] - acc[:, col[(b, "E2E")]] for b in BB], 0)
        d0 = float(np.mean([acc0[col[(b, h)]] - acc0[col[(b, "E2E")]] for b in BB]))
        df = float(np.mean([f10[col[(b, h)]] - f10[col[(b, "E2E")]] for b in BB]))
        lo, hi = ci(d)
        sig = [R["models"][b][h] for b in BB]
        R["classifier_mean_delta"][h] = dict(d_acc=d0, d_acc_ci=[lo, hi], category=cat(lo, hi), d_f1=df,
                                             sig_better=sum(s["p_holm"] < 0.05 and s["d_acc"] > 0 for s in sig),
                                             sig_worse=sum(s["p_holm"] < 0.05 and s["d_acc"] < 0 for s in sig))
    best = max(BB, key=lambda b: acc0[col[(b, "E2E")]])
    for b in BB:
        d = acc[:, col[(b, "E2E")]] - acc[:, col[(best, "E2E")]]
        R["backbone_vs_best"][b] = dict(diff=float(acc0[col[(b, "E2E")]] - acc0[col[(best, "E2E")]]), ci=ci(d))
    R["best_backbone"] = best
    R["e2e_boot"] = acc[:, [col[(b, "E2E")] for b in BB]]                      # for the RQ3 interval; dropped on save
    return R


if __name__ == "__main__":
    os.makedirs("paper/stats", exist_ok=True); OUT = {}
    for d in DATA:
        y, K, P, train_acc, notes = load(d)
        R = analyse(y, K, P)
        R["e2e_train_acc"], R["e2e_source"] = train_acc, notes
        mpath = f"paper/stats/{d}_test_exclude.npy"
        if os.path.exists(mpath):
            S = analyse(y, K, P, np.load(mpath)); S.pop("e2e_boot")
            R["sensitivity"] = dict(excluded=int(np.load(mpath).sum()), **S)
        OUT[d] = R
        print(f"\n== {d}: n_test={R['n_test']}  best backbone {R['best_backbone']}")
        for b in BB:
            e = R["models"][b]["E2E"]
            print(f"  {b:14s} E2E {100*e['acc']:.2f} [{100*e['acc_ci'][0]:.2f}, {100*e['acc_ci'][1]:.2f}]  F1 {e['f1']:.3f}"
                  f"  train {100*train_acc[b]:.2f}  vs best {100*R['backbone_vs_best'][b]['diff']:+.2f} "
                  f"[{100*R['backbone_vs_best'][b]['ci'][0]:+.2f}, {100*R['backbone_vs_best'][b]['ci'][1]:+.2f}]  ({notes[b]})")
        for h in H12:
            c = R["classifier_mean_delta"][h]
            s = R.get("sensitivity", {}).get("classifier_mean_delta", {}).get(h)
            print(f"  {h:9s} mean Δ {100*c['d_acc']:+.2f} [{100*c['d_acc_ci'][0]:+.2f}, {100*c['d_acc_ci'][1]:+.2f}] "
                  f"{c['category']:11s} ΔF1 {c['d_f1']:+.4f}  Holm-sig better/worse {c['sig_better']}/{c['sig_worse']}"
                  + (f"  | sensitivity {100*s['d_acc']:+.2f} {s['category']}" if s else ""))
    a, b = (np.array([OUT[d]["models"][x]["E2E"]["acc"] for x in BB]) for d in DATA)
    rb = [spearmanr(OUT["dw9"]["e2e_boot"][i], OUT["invasive_field"]["e2e_boot"][i])[0] for i in range(NBOOT)]
    rho = float(spearmanr(a, b)[0])
    agree = {h: OUT["dw9"]["classifier_mean_delta"][h]["category"] == OUT["invasive_field"]["classifier_mean_delta"][h]["category"]
             for h in H12}
    bestc = {d: max(H12, key=lambda h: OUT[d]["classifier_mean_delta"][h]["d_acc"]) for d in DATA}
    RQ3 = dict(spearman_rho=rho, rho_ci=ci(np.nan_to_num(rb)), criterion_i=rho > 0.83,
               direction_agreement=agree, criterion_ii_n=int(sum(agree.values())),
               best_classifier=bestc, criterion_iii=bestc["dw9"] == bestc["invasive_field"],
               best_backbone={d: OUT[d]["best_backbone"] for d in DATA})
    for d in DATA: OUT[d].pop("e2e_boot")
    OUT["rq3"] = RQ3
    json.dump(OUT, open("paper/stats/stats.json", "w"), indent=2)
    print(f"\n== RQ3: Spearman ρ {rho:.3f} [{RQ3['rho_ci'][0]:.3f}, {RQ3['rho_ci'][1]:.3f}] → (i) {RQ3['criterion_i']};"
          f" (ii) same direction {RQ3['criterion_ii_n']}/12; (iii) best classifier {bestc} → {RQ3['criterion_iii']}")
