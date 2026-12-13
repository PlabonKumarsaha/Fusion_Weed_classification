# Hybrid CNN and classical classifiers for weed classification

This repository holds the code for an MRes research project by Plabon Kumar Saha (supervisor: Kamran Shaukat). The project asks whether a classical machine-learning classifier trained on the features of a fine-tuned convolutional neural network (CNN) identifies weed species more accurately than the fine-tuned CNN on its own. The paper is being prepared for *Computers and Electronics in Agriculture*.

Six ImageNet-pretrained CNNs are fine-tuned on two weed datasets. Each fine-tuned CNN is then used in two ways. As an **end-to-end (E2E) model**, it classifies the image with its own softmax layer. As the feature extractor of a **hybrid model**, it is frozen, its output layer is removed, and the features from its last hidden layer go to one of 12 classical classifiers. Every hybrid model is compared with the E2E model of its own network on the same test images, with the exact McNemar test and Holm correction.

The study asks three questions:

1. How accurately do six fine-tuned CNNs classify weed species?
2. Does a classical classifier on their features classify weeds more accurately than the CNN alone?
3. Are the answers the same on a regional benchmark (DeepWeeds, northern Australia) and on field photographs from many countries (GBIF-Weeds)?

## Datasets

| | DeepWeeds | GBIF-Weeds |
|---|---|---|
| Source | Olsen et al. (2019), *Scientific Reports* 9, 2058; [github.com/AlexOlsen/DeepWeeds](https://github.com/AlexOlsen/DeepWeeds) | Compiled for this study from occurrence records of the Global Biodiversity Information Facility (GBIF) |
| Images | 17,509 (256 × 256 px), ground-based camera at eight rangeland sites in northern Australia | 65,962 field photographs from 220 countries and territories (84.3% from iNaturalist research-grade observations; also Observation.org and Pl@ntNet) |
| Classes | 9: eight weed species and a negative class | 26 weed species: 18 from Holm et al. (1977), *The World's Worst Weeds*, and the eight DeepWeeds species |
| Images per class | 1,009 to 1,125 per weed species; 9,106 negative | 349 to 3,000 (capped at 3,000 per species) |
| Split (stratified 60/20/20, seed 42) | 10,502 / 3,498 / 3,509 | 39,575 / 13,190 / 13,197 |
| Class weighting | No | Yes, w_c = N / (K · n_c), from 0.85 to 7.28 |
| Licence | CC BY 4.0 | Per image: CC BY-NC 4.0, CC BY 4.0 or CC0 |

GBIF-Weeds was built with these rules: basis of record `HUMAN_OBSERVATION` only (no herbarium sheets), licences CC0, CC BY 4.0 or CC BY-NC 4.0, one image per occurrence, shorter side stored at no more than 512 px, at most 3,000 images per species, and species with fewer than 300 usable images dropped (none were). Every image is linked to its GBIF occurrence key, country, licence, rights holder and source dataset in `manifest.csv`. The images and the manifest are not stored in this repository; the image list needed to rebuild the dataset is available from the author on request.

The 26 GBIF-Weeds species are *Cyperus rotundus, Cynodon dactylon, Echinochloa crus-galli, Echinochloa colona, Eleusine indica, Sorghum halepense, Imperata cylindrica, Pontederia crassipes, Portulaca oleracea, Chenopodium album, Digitaria sanguinalis, Convolvulus arvensis, Avena fatua, Amaranthus hybridus, Amaranthus spinosus, Cyperus esculentus, Paspalum conjugatum, Rottboellia cochinchinensis*, and the DeepWeeds species *Ziziphus mauritiana, Lantana camara, Parkinsonia aculeata, Parthenium hysterophorus, Vachellia nilotica, Cryptostegia grandiflora, Chromolaena odorata* and *Stachytarpheta* spp.

## System flow

```mermaid
flowchart LR
    A[GBIF occurrence API] -->|gbif_weeds_download.py| B[weeds/gbif_weeds3k<br/>26 species + manifest.csv]
    C[DeepWeeds images.zip + labels.csv] -->|sorted into class folders| D[weeds/dw9<br/>9 classes]
    B --> E[Stratified 60/20/20 split, seed 42<br/>hd_common.py]
    D --> E
    E --> F[Fine-tune 6 ImageNet CNNs<br/>hd_train.py]
    F --> G[E2E predictions<br/>results_hd_*/e2e]
    F --> H[Last-hidden-layer features<br/>results_hd_*/feats]
    H --> I[Standardise + 12 classical classifiers<br/>hd_heads.py]
    I --> J[Hybrid predictions<br/>results_hd_*/heads, preds]
    G --> K[Accuracy, macro-F1, recall,<br/>exact McNemar + Holm<br/>paper/results_stats_final.py]
    J --> K
    K --> L[paper/stats/results_final.json<br/>tables and figures for the paper]
```

The pipeline has two steps. The first step collects the images, splits them and prepares them: images are resized to 224 × 224 and normalised with the ImageNet mean and standard deviation, and training images are augmented with shifts of up to 10%, scaling from 0.8 to 1.2, shear of up to 11.5°, horizontal and vertical flips, and brightness changes of ±10%. In the second step each CNN is fine-tuned and scored as an E2E model, its features are cached, and the 12 classical classifiers are fitted on the features of the training images. All models of a dataset are scored on the same test images.

## Models and settings

**CNNs** (torchvision, ImageNet weights): MobileNetV2 (1,280 features), ResNet-50 (2,048), DenseNet-201 (1,920), VGG16 (4,096), VGG19 (4,096) and RegNetY-32GF (3,712).

| Fine-tuning setting | Value |
|---|---|
| New output layers | Dropout (p = 0.5) and a fully connected layer with one output per class |
| Layers trained | All, starting from the ImageNet weights |
| Loss | Cross-entropy, class-weighted for GBIF-Weeds only |
| Optimiser | Adam, initial learning rate 10⁻⁴ |
| Batch size | 32 (RegNetY-32GF: two batches of 16 with gradient accumulation) |
| Learning-rate schedule | ReduceLROnPlateau, factor 0.5, patience 3 |
| Early stopping | Six epochs without improvement in validation loss, best weights kept, at most 150 epochs |
| Runs | One fine-tuning run per network and dataset, no fixed seed |

**Classical classifiers** (scikit-learn and XGBoost, library defaults, on standardised features): SVM (RBF kernel), logistic regression (up to 3,000 iterations), histogram gradient boosting, k-nearest neighbours (k = 5), random forest (100 trees), XGBoost, linear discriminant analysis, bagging (10 trees), gradient boosting, AdaBoost (50 stumps), decision tree and Gaussian naive Bayes. On GBIF-Weeds the class weights are passed to every classifier that accepts them; LDA gets equal class priors and kNN is unweighted.

**Evaluation**: accuracy (primary) and macro-F1 on the held-out test set, and recall per class. Each hybrid model is compared with its own E2E model by the exact (binomial) McNemar test on the test images that only one of the two classifies correctly. The p-values of the 72 comparisons of each dataset are Holm-corrected, and a difference counts as significant when the adjusted p-value is below 0.05.

## Results

Test accuracy (%) of the E2E models, with macro-F1 in brackets:

| Network | GBIF-Weeds | DeepWeeds |
|---|---|---|
| MobileNetV2 | 86.48 (0.848) | 96.35 (0.951) |
| ResNet-50 | 87.31 (0.855) | 97.21 (0.964) |
| DenseNet-201 | 88.95 (0.873) | 97.06 (0.963) |
| VGG16 | 84.72 (0.825) | 95.73 (0.943) |
| VGG19 | 84.31 (0.823) | 95.55 (0.943) |
| RegNetY-32GF | **91.18** (0.899) | **97.86** (0.973) |

| | Best E2E model | Best hybrid model | Significant after Holm correction? |
|---|---|---|---|
| GBIF-Weeds | RegNetY-32GF, 91.18% | RegNetY-32GF + SVM, **92.20%** | Yes |
| DeepWeeds | RegNetY-32GF, 97.86% | RegNetY-32GF + kNN, **98.43%** | No |

Of the 72 hybrid models on GBIF-Weeds, 26 were significantly more accurate than their E2E model and 17 significantly less accurate; the SVM hybrid was significantly better for all six networks. On DeepWeeds, 6 hybrid models were significantly more accurate and 13 significantly less accurate. AdaBoost and the single decision tree were significantly worse than the E2E model on both datasets. The gain from a classical classifier is clear on the larger and more varied GBIF-Weeds and small or absent on DeepWeeds, and the choice of network changes accuracy more than the choice of classifier.

## Repository layout

The scripts used for the paper are these:

| Step | File | Output |
|---|---|---|
| Download GBIF-Weeds | `gbif_weeds_download.py` (uses `gbif_invasive_download.py`) | `weeds/gbif_weeds3k/` with `manifest.csv` and `species_summary.csv` |
| Shared settings: classes, split, augmentation, networks, class weights | `hd_common.py` | – |
| Fine-tune the CNNs, score the E2E models, cache features | `hd_train.py` | `results_hd_<dataset>/e2e/`, `feats/` |
| Fit the 12 classical classifiers | `hd_heads.py <network>` | `results_hd_<dataset>/heads/`, `preds/` |
| Training chains used for the runs | `logs/run_gbif_weeds3k.sh`, `logs/run_dw9.sh` | logs in `logs/` |
| Statistics: accuracy, macro-F1, recall, McNemar, Holm | `paper/results_stats_final.py` | `paper/stats/results_final.json` |
| Near-duplicate screen of DeepWeeds (DINOv2, cosine > 0.95) | `paper/screen_dw9.py` | `paper/stats/dw9_test_exclude.npy` |
| Results tables (Word) | `paper/build_tables_gbif_weeds.py` | `paper/Results_Tables_GBIF_Weeds.docx` |
| Figures | `paper/fig_framework_visual.py`, `paper/fig_paper_gbif_weeds3k_flow.py`, `paper/fig_paper_model_parts.py` | PNG files in `paper/` |

`HD_DIRECTION` selects the dataset: `gbif_weeds3k` for GBIF-Weeds and `dw9` for DeepWeeds. The other `paper/build_*.py` scripts write the manuscript drafts as Word files; the drafts themselves are not part of the repository.

The repository also keeps the code of earlier experiments that are not part of the paper: cross-dataset shift tests between GBIF and DeepWeeds (`hd_retest_shift.py`, `reverse_*.py`, `shift_check.py`), test-time and domain adaptation (`adapt_*.py`, `tta.py`, `hd_adapt.py`), vision-language and self-supervised backbones (`clip_*.py`, `blip_backbone.py`, `bench_vlm.py`, `fusion*.py`), image pre-processing (`prep_*.py`), and earlier GBIF subsets (`gbif_download.py`, `gbif_living_download.py`, `gbif_invasive_download.py`). Their notes are in the `*.md` files at the top level.

## Reproducing the experiments

The experiments ran on an Apple M4 with 24 GB of memory (PyTorch MPS backend) with Python 3.9.6.

```bash
python3 -m venv .venv
.venv/bin/pip install torch==2.8.0 torchvision==0.23.0 scikit-learn==1.6.1 xgboost==2.1.4 numpy==2.0.2 scipy==1.13.1 pillow==11.3.0
```

**DeepWeeds.** Download `images.zip` and `labels.csv` as described in the [DeepWeeds repository](https://github.com/AlexOlsen/DeepWeeds) into `weeds/_dw_full_download/`, unzip the images, and sort them into one folder per class:

```bash
.venv/bin/python - <<'EOF'
import csv, os, shutil
src, dst = "weeds/_dw_full_download/images", "weeds/dw9"
for row in csv.DictReader(open("weeds/_dw_full_download/labels.csv")):
    cls = row["Species"].lower().replace(" ", "_")      # e.g. "Chinee apple" -> chinee_apple
    os.makedirs(f"{dst}/{cls}", exist_ok=True)
    shutil.copy(f"{src}/{row['Filename']}", f"{dst}/{cls}/{row['Filename']}")
EOF
```

**GBIF-Weeds.** A new download draws a new random sample of GBIF records, so it gives a dataset like GBIF-Weeds but not the same images. The exact image list is available on request.

```bash
.venv/bin/python gbif_weeds_download.py --basis HUMAN_OBSERVATION --cap 3000 --out weeds/gbif_weeds3k
```

**Training and classifiers.** `hd_train.py` fine-tunes the six networks in turn and skips any network that is already done, so it can be restarted.

```bash
export HD_DIRECTION=gbif_weeds3k          # or dw9 for DeepWeeds
.venv/bin/python hd_train.py
for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do .venv/bin/python hd_heads.py $b; done
```

**Statistics and tables.** These read the stored predictions only; nothing is retrained.

```bash
.venv/bin/python paper/results_stats_final.py
paper/.docenv/bin/python paper/build_tables_gbif_weeds.py     # needs python-docx
```

Datasets, model weights and cached features are excluded by `.gitignore` and are not pushed.

## Data use and licences

DeepWeeds is used under CC BY 4.0. Each GBIF-Weeds image keeps the licence of its source record (CC BY-NC 4.0, CC BY 4.0 or CC0) and is credited to its rights holder in the manifest. The images are not redistributed here. GBIF asks users of its data to cite a derived-dataset DOI, which will be registered on GBIF.org before publication.

## References

- Holm, L.G., Plucknett, D.L., Pancho, J.V., Herberger, J.P., 1977. *The World's Worst Weeds: Distribution and Biology*. East-West Center and University Press of Hawaii, Honolulu.
- Olsen, A., Konovalov, D.A., Philippa, B., et al., 2019. DeepWeeds: A multiclass weed species image dataset for deep learning. *Scientific Reports* 9, 2058. https://doi.org/10.1038/s41598-018-38343-3
- Shaukat, K., Luo, S., Varadharajan, V., 2023. A novel deep learning-based approach for malware detection. *Engineering Applications of Artificial Intelligence* 122, 106030. https://doi.org/10.1016/j.engappai.2023.106030 (the two-step framework this project follows)
