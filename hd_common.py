"""
Replication of the HD(LM)^2D protocol (Shaukat, Luo & Varadharajan, 2023, EAAI 122:106030)
on weed imagery, plus a distribution-shift test the original paper never ran.

Their pipeline: fine-tune an ImageNet CNN end to end with a new head (dropout -> dense),
take the penultimate ("last fully connected") features, and refit classical classifiers
on them. Here the source domain is GBIF (8 species, 60/20/20) and the shift test is the
full DeepWeeds 8-class set.
"""
import os, glob
import numpy as np
import torch, torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from sklearn.metrics import accuracy_score, f1_score, balanced_accuracy_score

CLASSES = ["chinee_apple", "lantana", "parkinsonia", "parthenium",
           "prickly_acacia", "rubber_vine", "siam_weed", "snake_weed"]
NUM = len(CLASSES)
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
GBIF_DIR, DW_DIR = "weeds/global_raw", "weeds/dw8"
GBIF_LARGE_DIR = "weeds/global_900"   # balanced ~900/class re-download (gbif_download.py)
GBIF_LIVING_DIR = "weeds/gbif_living" # balanced, living-plant photos only (gbif_living_download.py)
# HD_DIRECTION=gbif2dw (default) trains on GBIF and shift-tests on DeepWeeds; dw2gbif is the reverse;
# gbif900_2dw is the forward run on the larger GBIF set; dw2gbif649 is the reverse with GBIF-649 as
# the shift test; living2dw trains on the living-plant-only GBIF set.
DIRECTION = os.environ.get("HD_DIRECTION", "gbif2dw")
OUT = {"gbif2dw": "results_hd", "dw2gbif": "results_hd_rev", "gbif900_2dw": "results_hd_900",
       "dw2gbif649": "results_hd_rev649", "living2dw": "results_hd_living",
       "invasive35": "results_hd_invasive35", "invasive_field": "results_hd_invasive_field", "dw9": "results_hd_dw9",
       "gbif_weeds": "results_hd_gbif_weeds", "gbif_weeds3k": "results_hd_gbif_weeds3k", "dw9w": "results_hd_dw9w"}[DIRECTION]
# invasive35: the IUCN worst-invasive plant species of GBIF-Invasive35 (gbif_invasive_download.py), in-domain only
# (no shift test); invasive_field is the same species with field photos only (no herbarium sheets).
# dw9: the full DeepWeeds set (8 weeds + Negative, 17,509 images), in-domain only.
# gbif_weeds: GBIF-Weeds, field photos of 26 weed species (gbif_weeds_download.py), in-domain only.
# Classes are read from the dataset folders, replacing the 8 DeepWeeds species.
# gbif_weeds3k: the same 26 weed species capped at 3,000 images instead of 1,000 (unequal class sizes), trained with
# class weighting (CLASS_WEIGHTED) instead of equal-size classes.
# dw9w: DeepWeeds-9 (same images and split as dw9) trained with class weighting, so that both datasets use the same method.
IN_DOMAIN_ONLY = ("invasive35", "invasive_field", "dw9", "gbif_weeds", "gbif_weeds3k", "dw9w")
GBIF_INVASIVE_DIR = {"invasive_field": "weeds/gbif_invasive_field", "dw9": "weeds/dw9",
                     "gbif_weeds": "weeds/gbif_weeds", "gbif_weeds3k": "weeds/gbif_weeds3k", "dw9w": "weeds/dw9"}.get(DIRECTION, "weeds/gbif_invasive35")
INVASIVE_NAME = {"invasive_field": "GBIF-Invasive-Field", "dw9": "DeepWeeds-9",
                 "gbif_weeds": "GBIF-Weeds", "gbif_weeds3k": "GBIF-Weeds", "dw9w": "DeepWeeds-9"}.get(DIRECTION, "GBIF-Invasive35")
# Class weighting: each training image is weighted by n / (K * n_c) (inverse class frequency, scikit-learn's
# "balanced" rule), in the CNN cross-entropy and in the classical classifiers.
CLASS_WEIGHTED = DIRECTION in ("gbif_weeds3k", "dw9w")

def balanced_weights(y, k):
    """Per-class weights n / (k * n_c) for integer labels y in 0..k-1."""
    counts = np.bincount(y, minlength=k).astype(np.float64)
    return len(y) / (k * counts)
if DIRECTION in IN_DOMAIN_ONLY:
    CLASSES = sorted(d for d in os.listdir(GBIF_INVASIVE_DIR) if os.path.isdir(os.path.join(GBIF_INVASIVE_DIR, d)))
    NUM = len(CLASSES)

# cheapest first, so partial results arrive early
BACKBONES = ["mobilenet_v2", "resnet50", "densenet201", "vgg16", "vgg19", "regnet_y_32gf"]
WEIGHTS = {
    "mobilenet_v2":  models.MobileNet_V2_Weights.IMAGENET1K_V1,
    "resnet50":      models.ResNet50_Weights.IMAGENET1K_V1,
    "densenet201":   models.DenseNet201_Weights.IMAGENET1K_V1,
    "vgg16":         models.VGG16_Weights.IMAGENET1K_V1,
    "vgg19":         models.VGG19_Weights.IMAGENET1K_V1,
    "regnet_y_32gf": models.RegNet_Y_32GF_Weights.IMAGENET1K_V1,
}

# Paper's augmentation table: rescale, shear 0.2, zoom 0.2, h+v flip, shift 0.1,
# brightness 0.9-1.1, rotation 0. Shear read as 0.2 rad (~11.5 deg); torchvision pads
# with constant fill rather than Keras' "nearest".
train_tf = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomAffine(degrees=0, translate=(0.1, 0.1), scale=(0.8, 1.2), shear=11.46),
    transforms.RandomHorizontalFlip(), transforms.RandomVerticalFlip(),
    transforms.ColorJitter(brightness=(0.9, 1.1)),
    transforms.ToTensor(), transforms.Normalize(MEAN, STD),
])
eval_tf = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(),
                              transforms.Normalize(MEAN, STD)])

class ImgDS(Dataset):
    def __init__(self, files, labels, tf): self.f, self.y, self.tf = files, labels, tf
    def __len__(self): return len(self.f)
    def __getitem__(self, i): return self.tf(Image.open(self.f[i]).convert("RGB")), int(self.y[i])

def loader(files, labels, tf, shuffle, bs=32):
    return DataLoader(ImgDS(files, labels, tf), batch_size=bs, shuffle=shuffle,
                      num_workers=4, persistent_workers=True)

def list_dir(root):
    fs, ys = [], []
    for ci, c in enumerate(CLASSES):
        for fp in sorted(glob.glob(os.path.join(root, c, "*"))):
            fs.append(fp); ys.append(ci)
    return np.array(fs), np.array(ys)

def _stratified(root, seed=42, frac=(0.6, 0.2, 0.2)):
    """Paper-faithful stratified 60/20/20 split over an image-folder tree."""
    fs, ys = list_dir(root); rng = np.random.default_rng(seed)
    parts = ([], [], [])
    for c in range(NUM):
        idx = np.where(ys == c)[0]; rng.shuffle(idx)
        a = int(frac[0]*len(idx)); b = a + int(frac[1]*len(idx))
        for p, sl in zip(parts, (idx[:a], idx[a:b], idx[b:])): p.extend(sl)
    return [(fs[np.array(p)], ys[np.array(p)]) for p in parts]

def gbif_splits(seed=42, frac=(0.6, 0.2, 0.2)):   # 240/80/80 per class
    return _stratified(GBIF_DIR, seed, frac)

def deepweeds_splits(seed=42, frac=(0.6, 0.2, 0.2)):   # ~5,039/1,677/1,687
    return _stratified(DW_DIR, seed, frac)

def deepweeds_all(): return list_dir(DW_DIR)
def gbif_all():      return list_dir(GBIF_DIR)

def splits():
    """(train, val, in-domain test, shift test, in-domain name, shift name) for DIRECTION."""
    if DIRECTION == "gbif2dw":
        tr, va, te = gbif_splits();      return tr, va, te, deepweeds_all(), "GBIF", "DeepWeeds"
    if DIRECTION == "gbif900_2dw":
        tr, va, te = _stratified(GBIF_LARGE_DIR); return tr, va, te, deepweeds_all(), "GBIF-900", "DeepWeeds"
    if DIRECTION in IN_DOMAIN_ONLY:
        tr, va, te = _stratified(GBIF_INVASIVE_DIR)
        return tr, va, te, (np.array([]), np.array([], int)), INVASIVE_NAME, None
    if DIRECTION == "living2dw":
        tr, va, te = _stratified(GBIF_LIVING_DIR); return tr, va, te, deepweeds_all(), "GBIF-Living", "DeepWeeds"
    tr, va, te = deepweeds_splits()
    if DIRECTION == "dw2gbif649":       return tr, va, te, list_dir(GBIF_LARGE_DIR), "DeepWeeds", "GBIF-649"
    return tr, va, te, gbif_all(), "DeepWeeds", "GBIF"

def build(name, p_drop=0.5):
    """ImageNet backbone with its final layer replaced by the paper's head: dropout -> dense(8).
    Returns (model, head); the head's *input* is the penultimate feature vector."""
    m = getattr(models, name)(weights=WEIGHTS[name])
    if name.startswith("vgg"):        parent, key = m.classifier, 6     # keeps fc1/fc2 -> 4096-d
    elif name == "mobilenet_v2":      parent, key = m.classifier, 1     # 1280-d
    elif name == "densenet201":       parent, key = m, "classifier"      # 1920-d
    else:                             parent, key = m, "fc"              # resnet 2048, regnet 3712
    old = parent[key] if isinstance(key, int) else getattr(parent, key)
    head = nn.Sequential(nn.Dropout(p_drop), nn.Linear(old.in_features, NUM))
    if isinstance(key, int): parent[key] = head
    else: setattr(parent, key, head)
    return m.to(DEVICE), head

@torch.no_grad()
def extract(model, head, files, bs=64):
    """Penultimate features (input to the head) and logits for a list of images."""
    buf = {}
    hook = head.register_forward_hook(lambda mod, inp, out: buf.__setitem__("f", inp[0]))
    model.eval(); feats, logits = [], []
    for xb, _ in loader(files, np.zeros(len(files), int), eval_tf, False, bs):
        out = model(xb.to(DEVICE))
        feats.append(buf["f"].float().cpu().numpy()); logits.append(out.float().cpu().numpy())
    hook.remove()
    return np.concatenate(feats), np.concatenate(logits)

def metrics(y, p):
    return dict(acc=round(float(accuracy_score(y, p)), 4),
                macro_f1=round(float(f1_score(y, p, average="macro")), 4),
                bal_acc=round(float(balanced_accuracy_score(y, p)), 4))
