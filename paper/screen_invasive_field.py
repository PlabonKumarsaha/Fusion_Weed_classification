"""
Data-quality screen of GBIF-Invasive-Field for the Methods section: near-duplicates between the training, validation
and test splits (cached frozen DINOv2 ViT-B/14 @448 features, cosine > 0.95, as in fusion.dedup_info) and images that
share a source URL across species. Read-only; no model is trained.

    HD_DIRECTION=invasive_field .venv/bin/python paper/screen_invasive_field.py   ->  paper/screening_invasive_field.json
"""
import os, csv, json, collections
import numpy as np
os.environ.setdefault("HD_DIRECTION", "invasive_field")
from hd_common import list_dir, _stratified, GBIF_INVASIVE_DIR

THR, USFWS = 0.95, "6e93498d-2585-4d2d-818a-81cb368c1165"   # GBIF dataset key: USFWS Region 7 Alaska nonnative plants
fs, _ = list_dir(GBIF_INVASIVE_DIR); idx = {f: i for i, f in enumerate(fs)}
parts = [np.array([idx[f] for f in p[0]]) for p in _stratified(GBIF_INVASIVE_DIR)]     # train, val, test
Z = np.load("results_fusion_invasive_field/feats/dinov2_448.npz"); Z = Z[Z.files[0]].astype(np.float64)
Z /= np.linalg.norm(Z, axis=1, keepdims=True)
np.seterr(all="ignore")       # spurious floating-point warnings from macOS Accelerate matmul; results match fusion.py
near = lambda a, b: (Z[a] @ Z[b].T).max(1) > THR
tr, va, te = parts
man = list(csv.DictReader(open(f"{GBIF_INVASIVE_DIR}/manifest.csv")))
by_url = collections.defaultdict(set)
for m in man: by_url[m["url"]].add(m["class"])
usfws = {os.path.join(GBIF_INVASIVE_DIR, m["file"]) for m in man if m["dataset"] == USFWS}
R = dict(threshold=THR, test_near_train=int(near(te, tr).sum()), test_near_val=int(near(te, va).sum()),
         test_near_train_or_val=int((near(te, tr) | near(te, va)).sum()), val_near_train=int(near(va, tr).sum()),
         n_val=len(va), n_test=len(te), url_conflicts=sum(len(v) > 1 for v in by_url.values()),
         usfws_images=len(usfws), usfws_by_split=[int(sum(fs[i] in usfws for i in p)) for p in parts],
         # sensitivity set: test images with a near-copy in training or validation, or from the USFWS survey dataset
         test_excluded_sensitivity=int((near(te, tr) | near(te, va) | np.array([fs[i] in usfws for i in te])).sum()))
json.dump(R, open("paper/screening_invasive_field.json", "w"), indent=2); print(R)
os.makedirs("paper/stats", exist_ok=True)                     # sensitivity-analysis mask, in test-split order
np.save("paper/stats/invasive_field_test_exclude.npy", near(te, tr) | near(te, va) | np.array([fs[i] in usfws for i in te]))
