"""
Near-duplicate screen of DeepWeeds-9 for the Methods/sensitivity analysis, using the same procedure as GBIF-Invasive-Field
(frozen DINOv2 ViT-B/14 at 448 px, cosine > 0.95; fusion.dedup_info). Extracts the DINOv2 features once (cached), then
counts test/validation images with a near-copy in another split. No model is trained.

    HD_DIRECTION=dw9 HF_HUB_OFFLINE=1 PYTHONPATH=. .venv/bin/python paper/screen_dw9.py
      ->  paper/screening_dw9.json, paper/stats/dw9_test_exclude.npy (test order of hd_common splits)
"""
import os, json
import numpy as np
os.environ.setdefault("HD_DIRECTION", "dw9")
from hd_common import list_dir, _stratified, GBIF_INVASIVE_DIR
from fusion import extract_dinov2, cached

if __name__ == "__main__":                          # DataLoader workers re-import this module
    THR = 0.95
    os.makedirs("paper/stats", exist_ok=True)
    fs, _ = list_dir(GBIF_INVASIVE_DIR); idx = {f: i for i, f in enumerate(fs)}
    tr, va, te = [np.array([idx[f] for f in p[0]]) for p in _stratified(GBIF_INVASIVE_DIR)]
    Z = cached("paper/stats/dinov2_448_dw9.npz", lambda: extract_dinov2(448, fs)).astype(np.float64)
    Z /= np.linalg.norm(Z, axis=1, keepdims=True)
    np.seterr(all="ignore")       # spurious floating-point warnings from macOS Accelerate matmul
    near = lambda a, b: (Z[a] @ Z[b].T).max(1) > THR
    t_tr, t_va = near(te, tr), near(te, va)
    np.save("paper/stats/dw9_test_exclude.npy", t_tr | t_va)
    R = dict(threshold=THR, test_near_train=int(t_tr.sum()), test_near_val=int(t_va.sum()),
             test_near_train_or_val=int((t_tr | t_va).sum()), val_near_train=int(near(va, tr).sum()),
             n_val=len(va), n_test=len(te))
    json.dump(R, open("paper/screening_dw9.json", "w"), indent=2); print(R)
