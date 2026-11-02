"""
Frozen foundation-model features and fusion on GBIF-Invasive35 (35 invasive plant species, in-domain only).

Same models as fusion.py / fusion_living.py: frozen DINOv2 ViT-B/14 @448 and CLIP ViT-L/14 (LAION-2B),
optionally the fine-tuned RegNetY-32GF features from results_hd_invasive35 once that run exists; per-block
L2 norm -> concat -> StandardScaler -> LR / RBF-SVM (C by 3-fold inner CV) or stacking.

Images are stored with the shorter side at 512 px, so the 448-px DINOv2 input is real resolution.
Split: the 60/20/20 stratified split used by the HD(LM)^2D invasive35 run (seed 42); fit on train only.
Five-fold grouped CV (near-duplicates, DINOv2 cosine > 0.95, kept in one fold) reuses the C chosen on
the fixed split, to keep the cost manageable at 35 classes. Writes results_fusion_invasive35/.
"""
import os, json, time, argparse, warnings
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC

os.environ.setdefault("HD_DIRECTION", "invasive35")      # HD_DIRECTION=invasive_field for the field-photo set
from fusion import extract_dinov2, extract_clip_l14, cached, dedup_info, concat, model, BlockNorm
from hd_common import list_dir, _stratified, GBIF_INVASIVE_DIR, INVASIVE_NAME, metrics, CLASSES, OUT as HD_OUT

warnings.filterwarnings("ignore")
OUT = HD_OUT.replace("results_hd_", "results_fusion_")
REGNET = f"{HD_OUT}/feats/regnet_y_32gf.npz"

def build_features():
    fs, ys = list_dir(GBIF_INVASIVE_DIR)
    idx = {f: i for i, f in enumerate(fs)}
    (ftr, ytr), _, (fte, yte) = _stratified(GBIF_INVASIVE_DIR)
    itr, ite = np.array([idx[f] for f in ftr]), np.array([idx[f] for f in fte])
    os.makedirs(f"{OUT}/feats", exist_ok=True)
    G = {"dinov2_448": cached(f"{OUT}/feats/dinov2_448.npz", lambda: extract_dinov2(448, fs)),
         "clip_l14": cached(f"{OUT}/feats/clip_l14.npz", lambda: extract_clip_l14(fs))}
    S = {k: dict(all=a, tr=a[itr], te=a[ite]) for k, a in G.items()}
    if os.path.exists(REGNET):
        r = np.load(REGNET); assert (r["ytr"] == ytr).all() and (r["yte"] == yte).all()
        S["regnet_y"] = dict(all=None, tr=r["Xtr"].astype(np.float32), te=r["Xte"].astype(np.float32))
    return S, ys, ytr, yte, itr, ite

def configs(S):
    singles = [n for n in ("dinov2_448", "clip_l14", "regnet_y") if n in S]
    fus = [("dinov2_448", "clip_l14")]       # DINOv2 + CLIP + fine-tuned RegNetY dropped: not used in the paper
    return [((n,), k) for n in singles for k in ("LR", "SVM")] + [(c, k) for c in fus for k in ("LR", "SVM", "Stack")]

def refit_fixed_c(kind, blocks, best_c):
    if kind == "LR": return make_pipeline(BlockNorm(blocks), StandardScaler(), LogisticRegression(C=best_c, max_iter=3000))
    if kind == "SVM": return make_pipeline(BlockNorm(blocks), StandardScaler(), SVC(C=best_c))
    return model(kind, blocks)

if __name__ == "__main__":
    if os.path.exists(f"{HD_OUT}/SKIP_FUSION"): print(f"skipped: {HD_OUT}/SKIP_FUSION exists"); raise SystemExit
    ap = argparse.ArgumentParser(); ap.add_argument("--no-cv", action="store_true"); a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    S, ys, ytr, yte, itr, ite = build_features(); cfgs = configs(S)
    groups, clean = dedup_info(S["dinov2_448"]["all"], itr, ite)
    print(f"{INVASIVE_NAME}: {len(ys)} images, {len(CLASSES)} classes; de-dup keeps {clean.sum()}/{len(clean)} test images",
          flush=True)
    F, C = {}, {}
    for names, kind in cfgs:
        Xtr, blocks = concat(S, names, "tr"); Xte, _ = concat(S, names, "te")
        t1 = time.time(); m = model(kind, blocks).fit(Xtr, ytr); p = m.predict(Xte)
        key = f"{'+'.join(names)} | {kind}"
        best_c = None
        if kind in ("LR", "SVM"): best_c = list(m.best_params_.values())[0]
        F[key] = dict(test=metrics(yte, p), test_dedup=metrics(yte[clean], p[clean]), best_c=best_c,
                      seconds=round(time.time() - t1, 1))
        print(f"  [fixed] {key:42s} test={F[key]['test']['acc']*100:5.2f}  dedup={F[key]['test_dedup']['acc']*100:5.2f}"
              f"  F1={F[key]['test']['macro_f1']:.3f}  C={best_c}  ({F[key]['seconds']:.0f}s)", flush=True)
        if not a.no_cv and all(S[n]["all"] is not None for n in names):
            X, blocks = concat(S, names, "all"); accs = []
            for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X, ys, groups):
                accs.append(float((refit_fixed_c(kind, blocks, best_c).fit(X[tr], ys[tr]).predict(X[te]) == ys[te]).mean()))
            C[key] = dict(mean=float(np.mean(accs)), std=float(np.std(accs)), folds=accs)
            print(f"  [cv]    {key:42s} {np.mean(accs)*100:5.2f} ± {np.std(accs)*100:.2f}", flush=True)
        json.dump(dict(fixed_split=F, cv=C, n_images=int(len(ys)), n_classes=len(CLASSES), classes=CLASSES,
                       n_test=int(len(yte)), n_test_dedup=int(clean.sum()), with_regnet="regnet_y" in S,
                       seconds=round(time.time() - t0, 1)), open(f"{OUT}/results.json", "w"), indent=2)
    print(f"done ({time.time()-t0:.0f}s)")
