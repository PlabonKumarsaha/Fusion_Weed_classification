"""
Revised draft (v5: GBIF-Weeds with at most 3,000 images per species, read from weeds/gbif_weeds3k, and class-weighted training to handle the unequal class sizes) of the paper's Methodology, following the section order of the Methodology of Shaukat et al. (2023):
overview, 3.1 dataset (datasets, preparing the images, augmentation), 3.2 hybrid framework (deep
models and transfer learning, rationale, feature extraction, final classifier). Describes how the data flow and how the
architecture works; results, metrics and statistics are left to the Results section.

    paper/.docenv/bin/python paper/build_methods_paper_v5.py   ->  paper/Methodology_Paper_v5.docx
"""
import os, re, csv, collections
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_COLOR_INDEX
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- facts read from the data
GW = f"{ROOT}/weeds/gbif_weeds3k"
# photographs reused from the earlier collection (GBIF-Invasive-Field) are counted in the 1,000-cap summary, because
# the 3,000-cap set was built on top of the 1,000-cap set
REUSED = sum(int(s["reused"]) for s in csv.DictReader(open(f"{ROOT}/weeds/gbif_weeds/species_summary.csv")))
PEND = "==[pending download]=="
HOLM = [("Cyperus rotundus", "purple nutsedge"), ("Cynodon dactylon", "bermudagrass"),
        ("Echinochloa crus-galli", "barnyardgrass"), ("Echinochloa colona", "jungle rice"), ("Eleusine indica", "goosegrass"),
        ("Sorghum halepense", "johnsongrass"), ("Imperata cylindrica", "cogongrass"),
        ("Pontederia crassipes", "water hyacinth"), ("Portulaca oleracea", "common purslane"),
        ("Chenopodium album", "fat hen"), ("Digitaria sanguinalis", "large crabgrass"),
        ("Convolvulus arvensis", "field bindweed"), ("Avena fatua", "wild oat"), ("Amaranthus hybridus", "smooth pigweed"),
        ("Amaranthus spinosus", "spiny amaranth"), ("Cyperus esculentus", "yellow nutsedge"),
        ("Paspalum conjugatum", "sour paspalum"), ("Rottboellia cochinchinensis", "itchgrass")]
DWS = [("Ziziphus mauritiana", "chinee apple"), ("Lantana camara", "lantana"), ("Parkinsonia aculeata", "parkinsonia"),
       ("Parthenium hysterophorus", "parthenium"), ("Vachellia nilotica", "prickly acacia"),
       ("Cryptostegia grandiflora", "rubber vine"), ("Chromolaena odorata", "Siam weed"), ("Stachytarpheta", "snake weed")]
DONE = os.path.exists(f"{GW}/manifest.csv")
if DONE:
    summ_all = list(csv.DictReader(open(f"{GW}/species_summary.csv")))
    summ = [s for s in summ_all if int(s["kept"]) >= 300]
    dropped = [(s["species"], int(s["kept"])) for s in summ_all if int(s["kept"]) < 300]
    man = list(csv.DictReader(open(f"{GW}/manifest.csv")))
    kept_n = {s["species"]: int(s["kept"]) for s in summ}
    src = collections.Counter(m["dataset"] for m in man)
    cty = {m["country"] for m in man if m["country"]}
    split = [sum(int(f * n) for n in kept_n.values()) for f in (0.6, 0.2)]
    G = dict(n=f"{len(man):,}", K=str(len(summ)), cty=str(len(cty)), avail=f"{sum(int(s['available']) for s in summ):,}",
             reused=f"{REUSED:,}", per=f"{min(kept_n.values()):,}–{max(kept_n.values()):,}",
             split=f"{split[0]:,} / {split[1]:,} / {len(man) - sum(split):,}",
             inat=f"{100 * src['50c9509d-22c7-4a22-a47d-8c48425ef4a7'] / len(man):.1f}%",
             dropped=("; ".join(f"*{n}* ({k} images)" for n, k in dropped) if dropped else "none"))
    CAP = 3000
    G["ncap"] = str(sum(v >= CAP for v in kept_n.values()))
    G["small"] = ", ".join(f"*{n}* ({v:,})" for v, n in sorted(((v, n) for n, v in kept_n.items() if v < CAP), reverse=True))
    G["ratio"] = f"{max(kept_n.values()) / min(kept_n.values()):.1f}"
    ntr = {n: int(0.6 * v) for n, v in kept_n.items()}                 # training images per class (stratified split)
    wts = {n: sum(ntr.values()) / (len(ntr) * v) for n, v in ntr.items()}
    G["wmin"], G["wmax"] = f"{min(wts.values()):.2f}", f"{max(wts.values()):.2f}"
    G["wmax_sp"] = min(ntr, key=ntr.get)
else:
    kept_n, G = {}, {k: PEND for k in ("n", "K", "cty", "avail", "reused", "per", "split", "inat", "dropped")}
    G["K"] = "26"
keys = json.load(open(f"{ROOT}/paper/fig_paper_gbif_weeds3k_flow.keys.json"))
dw = {c: len(os.listdir(f"{ROOT}/weeds/dw9/{c}")) for c in sorted(os.listdir(f"{ROOT}/weeds/dw9"))
      if os.path.isdir(f"{ROOT}/weeds/dw9/{c}")}
n_dw = sum(dw.values()); weed_n = [n for c, n in dw.items() if c != "negative"]
neg = 100 * dw["negative"] / n_dw

# ---------------------------------------------------------------- document helpers
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2.5)
doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(12)
doc.styles["Normal"].paragraph_format.line_spacing = 1.5
TN, FN, EN = [0], [0], [0]


def runs(p, text, size=None):
    """**bold**, *italic*."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|==.+?==)", text):
        if not part: continue
        r = p.add_run(part.strip("*=") if part[:1] in "*=" else part)
        r.bold, r.italic = part.startswith("**"), part.startswith("*") and not part.startswith("**")
        if part.startswith("=="): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if size: r.font.size = Pt(size)


def P(text, size=None, after=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); runs(p, text, size); return p


def H(text, level): doc.add_heading(text, level)


def bullets(items, style="List Bullet"):
    for it in items:
        p = P(it, after=2); p.style = doc.styles[style]


def eq(text):
    """Centred equation with a right-aligned number; returns the number."""
    EN[0] += 1
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Cm(8), WD_TAB_ALIGNMENT.CENTER); ts.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run("\t"); r = p.add_run(text); r.italic = True; p.add_run(f"\t({EN[0]})")
    return EN[0]


def caption(text, kind="Table"):
    n = TN if kind == "Table" else FN; n[0] += 1
    p = P(f"**{'Table' if kind == 'Table' else 'Fig.'} {n[0]}.** {text}", size=10, after=4)
    p.paragraph_format.keep_with_next = kind == "Table"; p.paragraph_format.line_spacing = 1.15


def table(header, rows, widths=None, note=None, size=9.5):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; runs(cells[j].paragraphs[0], v)
    for row in t.rows:
        for j, c in enumerate(row.cells):
            if widths: c.width = Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                for r in p.runs: r.font.size = Pt(size)
    if note:
        p = P(note, size=9, after=10); p.paragraph_format.line_spacing = 1.0
    else: doc.add_paragraph()


def figure(name, width, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(f"{ROOT}/paper/{name}", width=Cm(width))
    caption(text, "Figure")


# ================================================================ 3. Methodology
H("3. Methodology", 1)
P("This section describes the proposed weed classification framework and the methods applied in it. The framework is "
  "composed of two steps. In the first step, two weed image datasets are prepared: the images are collected and "
  "labelled, split into training, validation and test sets, and pre-processed, and the training images are augmented. "
  "The details are given in Section 3.1. In the second step, deep learning and classical machine learning models are "
  "combined for weed classification. A pretrained convolutional neural network (CNN) is fine-tuned on the weed images, "
  "its deep features are extracted, and a classical classifier makes the final decision. The details are given in "
  "Section 3.2. Fig. 1 illustrates the complete framework.")
figure("fig_framework_visual.png", 16.5, "The proposed hybrid weed classification framework. The maps of the 12 classical "
       "classifiers use ResNet-50 features of three DeepWeeds classes, projected to two dimensions for display only. "
       "Example images: DeepWeeds (Olsen et al., 2019; CC BY 4.0) and GBIF-Weeds (CC0).")

# ---------------------------------------------------------------- 3.1
H("3.1. Dataset and data preparation", 2)
P("This section is divided into three sub-sections. Section 3.1.1 describes the two datasets used in this study. Section "
  "3.1.2 explains how the images were collected, labelled, split and pre-processed. Section 3.1.3 describes how the "
  "unequal class sizes are handled and the data augmentation applied to the training images.")

H("3.1.1. Dataset", 3)
P("Two datasets with contrasting image sources were used (Table 1): a regional dataset collected with a ground-based "
  "camera system and a global dataset of photographs taken by many observers.")
caption("Datasets used in this study.")
table(["Attribute", "DeepWeeds", "GBIF-Weeds"], [
    ["Source", "Olsen et al. (2019)", "GBIF occurrence records; compiled for this study"],
    ["Weed species", "8 rangeland weeds of northern Australia", "18 world's worst weeds (Holm et al., 1977) + the 8 DeepWeeds species"],
    ["Coverage", "8 rangeland locations in northern Australia", f"{G['cty']} countries and territories"],
    ["Image capture", "Ground-based camera system", "Field photographs from many observers"],
    ["Classes (K)", "9 (8 weed species + negative class)", f"{G['K']} weed species"],
    ["Images", f"{n_dw:,}", G["n"]],
    ["Images per class", f"{min(weed_n):,}–{max(weed_n):,} (weeds); {dw['negative']:,} (negative)", f"{G['per']} (at most 3,000)"],
    ["Stored image size", "256 × 256 pixels", "Shorter side ≤ 512 pixels, aspect ratio kept"],
    ["Training / validation / test", "10,502 / 3,498 / 3,509", G["split"]],
], [3.8, 5.6, 6.6])
P(f"DeepWeeds is a public benchmark of {n_dw:,} colour images of 256 × 256 pixels, collected in situ with a ground-based "
  "camera at eight rangeland locations across northern Australia (Olsen et al., 2019). It contains eight weed species: "
  "chinee apple (*Ziziphus mauritiana*), lantana (*Lantana camara*), parkinsonia (*Parkinsonia aculeata*), parthenium "
  "(*Parthenium hysterophorus*), prickly acacia (*Vachellia nilotica*), rubber vine (*Cryptostegia grandiflora*), Siam "
  f"weed (*Chromolaena odorata*) and snake weed (*Stachytarpheta* spp.), with {min(weed_n):,} to {max(weed_n):,} images "
  f"each. A ninth, negative class of {dw['negative']:,} images contains scenes from the same locations without any of "
  "the target weeds (Olsen et al., 2019). All nine classes and the published labels were used. The images are "
  "released under the CC BY 4.0 licence.")
P("The Global Biodiversity Information Facility (GBIF) is an international open-data infrastructure that publishes "
  "records of species occurrences contributed by museums, herbaria and citizen-science platforms, many of them with "
  "photographs (GBIF.org, 2026). GBIF-Weeds was compiled for this study from these records so that every class is a "
  f"recognised weed. It contains {G['n']} field photographs of {G['K']} weed species from {G['cty']} countries and "
  "territories: the 18 species of *The World's Worst Weeds* (Holm et al., 1977), a ranking of the most serious weeds of "
  "world agriculture compiled from reports from more than 100 countries, and the eight weed species of DeepWeeds, which are "
  "therefore represented in both datasets (Supplementary Table S1). The photographs come from citizen-science platforms "
  "including iNaturalist (iNaturalist contributors and iNaturalist, 2026), Observation.org (2026) and Pl@ntNet (Affouard "
  f"et al., 2025); {G['inat']} of them are iNaturalist research-grade observations.")

H("3.1.2. Image collection, labelling, splitting and pre-processing", 3)
P("**Collection of the global dataset.** The target species were the 18 species of *The World's Worst Weeds* (Holm et al., "
  "1977) and the eight weed species of DeepWeeds, 26 in total. Where names have changed since 1977, the current accepted "
  "names were used (*Pontederia crassipes* for *Eichhornia crassipes* and *Rottboellia cochinchinensis* for *R. exaltata*), "
  "and snake weed was retrieved at genus level (*Stachytarpheta*), as it is labelled in DeepWeeds. Each name was matched to "
  "the GBIF backbone taxonomy so that records filed under synonyms were included. Images were retrieved through the GBIF occurrence API, "
  "following the steps in Fig. 2. Only records with the basis of record HUMAN_OBSERVATION were used, which excludes "
  "herbarium sheets, and only images released under the CC0 1.0, CC BY 4.0 or CC BY-NC 4.0 licences. The first image of "
  "each record was used. Images were stored with the shorter side reduced to at most 512 pixels, and images with a "
  "shorter side below 128 pixels, files larger than 25 MB, downloads longer than 30 s and unreadable files were "
  "discarded. Each species was capped at 3,000 images, so that the most frequently recorded species could not dominate the dataset; species with fewer usable images kept all of them, and species with fewer than 300 usable images were removed "
  f"(removed: {G['dropped']}). For four species (*Lantana camara*, *Chromolaena odorata*, *Imperata cylindrica* and "
  f"*Pontederia crassipes*), {G['reused']} field photographs collected earlier under the same rules were reused, and the "
  "remaining images were downloaded in November 2026. In total, the images were sampled from "
  f"{G['avail']} eligible records, and a manifest records the occurrence key, country, licence and rights holder of every "
  "image.")
P("**Data-quality screening.** Because different observers can photograph the same plant, both datasets were screened "
  "for near-duplicate images across the splits. Every image was represented by the embedding of a frozen DINOv2 ViT-B/14 "
  "model at 448 × 448 pixels (Oquab et al., 2024), and a test or validation image was flagged when its cosine similarity "
  "to any training image (and, for test images, to any validation image) exceeded 0.95. In GBIF-Weeds, images of "
  "different species that share the same source URL were also flagged and inspected visually. Flagged images were kept in all splits; their number and their effect on the results are "
  "reported in the Results section.")
figure("fig_paper_gbif_weeds3k_flow.png", 16.5, "Construction of the GBIF-Weeds dataset. Example photographs are CC0 images "
       f"(GBIF occurrence keys {', '.join(keys[:-1])} and {keys[-1]}).")
P("**Labelling.** Each class is stored as one folder of images. The class names are sorted alphabetically and encoded as "
  f"integers 0, …, K − 1, where K is the number of classes (K = 9 for DeepWeeds and {G['K']} for GBIF-Weeds). The same "
  "integer labels are used by the CNNs and by the classical classifiers.")
P("**Data splitting.** Each dataset is split once into training, validation and test sets in the ratio 60:20:20. The split "
  "is stratified: the images of each class c are shuffled with a generator seeded at 42, the first ⌊0.6 n_c⌋ images form "
  "the training set, the next ⌊0.2 n_c⌋ the validation set, and the remainder the test set, where n_c is the number of "
  "images in the class. The same split is used by every model of a dataset. The training set is used to fine-tune the "
  "CNNs and to fit the classical classifiers. The validation set is used only during fine-tuning, to adjust the learning "
  "rate and to decide when to stop. The test set is not used in any training step.")
P("**Pre-processing.** Every image is converted to RGB and resized to 224 × 224 pixels with bilinear interpolation, without "
  "preserving the aspect ratio, "
  "because this is the input size of the pretrained networks. Pixel values are scaled to the range [0, 1] and normalised "
  "with the ImageNet channel means (0.485, 0.456, 0.406) and standard deviations (0.229, 0.224, 0.225), so that the input "
  "statistics match those on which the networks were pretrained.")

H("3.1.3. Class imbalance and data augmentation", 3)
P("**Class imbalance.** A dataset is imbalanced when some classes have many more examples than others. A classifier "
  "trained on such data tends to favour the large classes, because they dominate the training loss (He and Garcia, 2009). "
  f"Both datasets are imbalanced. In DeepWeeds, the negative class contains {dw['negative']:,} images ({neg:.1f}% of the "
  f"dataset), {dw['negative'] / max(weed_n):.1f} times as many as the largest weed class, while the eight weed classes are "
  f"of similar size ({min(weed_n):,}–{max(weed_n):,} images). In GBIF-Weeds, {G['ncap']} of the {G['K']} species reached "
  f"the cap of 3,000 images, while the others had fewer usable records (images in brackets): {G['small']}. The largest class is "
  f"therefore {G['ratio']} times the smallest.")
P("Imbalance can be addressed by resampling the training data or by cost-sensitive learning, in which errors on the "
  "smaller classes are given a larger weight (He and Garcia, 2009). Cost-sensitive learning was applied to GBIF-Weeds, so "
  "that no images are discarded or duplicated. Each class c receives the weight")
eq_w = eq("w_c = N / (K · n_c)")
P("where N is the number of training images, K the number of classes and n_c the number of training images of class c, "
  "so that every class contributes the same total weight. This is the 'balanced' rule of scikit-learn (Pedregosa et al., "
  f"2011), inspired by King and Zeng (2001). In GBIF-Weeds, the weights range from {G['wmin']} for the species at the cap "
  f"to {G['wmax']} for *{G['wmax_sp']}*. They are applied in the loss of the CNNs (Section 3.2.1) and in the final "
  "classifiers (Section 3.2.4). ==DeepWeeds was used with its published class distribution and without class weights.==")
P("**Data augmentation.** Data augmentation enlarges the effective training set by applying label-preserving transformations to the images, which "
  "reduces overfitting (Shorten and Khoshgoftaar, 2019). A pipeline of augmentation techniques was used, with the values in "
  "Table 2. The pipeline processes each training image sequentially: the image is resized, a random affine transformation "
  "combines translation, scaling and shear (nearest-neighbour interpolation; uncovered areas filled with black), the "
  "image is flipped horizontally and vertically, each with a probability of "
  "0.5, its brightness is changed, and it is finally converted to a tensor and normalised. A new random version is drawn "
  "each time an image is loaded during fine-tuning, and no augmented copies are stored. Only the training images are "
  "augmented; validation and test images, and all images passed through the networks to extract features, are only "
  "resized and normalised.")
caption("Augmentation techniques and respective values.")
table(["Sr#", "Technique", "Value"], [
    ["1", "Rescale", "1/255"],
    ["2", "Shear range", "0.2 rad (≈ 11.5°)"],
    ["3", "Vertical flip", "True (p = 0.5)"],
    ["4", "Horizontal flip", "True (p = 0.5)"],
    ["5", "Zoom range", "0.8–1.2"],
    ["6", "Height shift", "0.1"],
    ["7", "Width shift", "0.1"],
    ["8", "Brightness", "0.9–1.1"],
    ["9", "Rotation range", "0"],
    ["10", "Fill mode", "Constant (black)"],
], [1.2, 6.0, 8.8])

# ---------------------------------------------------------------- 3.2
H("3.2. Proposed hybrid weed classification framework", 2)
P("This section explains the second step of the framework, i.e., the hybrid of deep learning and classical machine "
  "learning for the final weed classification. Section 3.2.1 explains the deep learning models and transfer learning. "
  "Section 3.2.2 describes the rationale behind the proposed framework. Section 3.2.3 explains how the deep features are "
  "extracted, and Section 3.2.4 introduces the final classifiers.")
P("As depicted in Fig. 1, the framework takes the pre-processed weed images as input. The training and validation images "
  "are used for transfer learning, and the fine-tuned network is then used in two ways. In the first, it classifies each "
  "image end to end with its own softmax layer (E2E). In the second, the deep features are extracted from its last "
  "hidden layer as a one-dimensional vector and fed into a classical classifier, which makes the final decision (hybrid). "
  "The test images follow both routes after all training is complete. Table 3 traces a single image through the framework. "
  "Six CNNs and 12 classical classifiers were used, giving 6 E2E models and 72 hybrid models per dataset.")
caption("Data flow through the framework for one image. d is the feature dimension of the network and K the number of classes.")
table(["Stage", "Operation", "Output"], [
    ["1. Stored image", "Read from the dataset and converted to RGB", "256 × 256 pixels (DeepWeeds); shorter side ≤ 512 pixels (GBIF)"],
    ["2. Pre-processing", "Resize, scale, normalise (training images also augmented)", "Tensor of 3 × 224 × 224"],
    ["3. Convolutional layers", "Stacked convolution, activation and pooling, specific to each network", "Feature maps"],
    ["4. Penultimate layer", "Global pooling and flattening (VGG: two fully connected layers)", "Feature vector of length d"],
    ["5a. E2E route", "Dropout (training only), fully connected layer, softmax", "K class probabilities"],
    ["5b. Hybrid route", "Standardisation, then one classical classifier", "One class index"],
    ["6. Output", "Index mapped to the class name", "Predicted weed species or negative class"],
], [3.6, 7.6, 4.8])

H("3.2.1. Deep learning models and transfer learning", 3)
P("A CNN learns a hierarchy of image features through stacked layers of convolution, non-linear activation and pooling, "
  "followed by layers that map these features to class scores (LeCun et al., 2015). The rectified linear unit (ReLU) "
  "activation outputs max(0, x) for its input x (Nair and Hinton, 2010), and batch normalisation standardises the "
  "activations of each mini-batch, which stabilises and speeds up training (Ioffe and Szegedy, 2015).")
P("Transfer learning reuses the knowledge learned on one problem to solve a related problem, which reduces the amount of "
  "labelled data needed (Pan and Yang, 2010). It can be defined in terms of domains and tasks (Table 4). A domain "
  "D = {𝒳, P(X)} consists of a feature space 𝒳 and a marginal probability distribution P(X). Given a domain, a task "
  "T = {𝒴, f(·)} consists of a label space 𝒴 and an objective function f: 𝒳 → 𝒴, learned from training pairs {xᵢ, yᵢ}. "
  "Given a source domain D_S with task T_S and a target domain D_T with task T_T, where D_S ≠ D_T or T_S ≠ T_T, transfer "
  "learning aims to improve the learning of f_T in D_T using the knowledge in D_S and T_S (Pan and Yang, 2010). In our case, "
  "D_S is the ImageNet collection of natural images and T_S its 1,000-class recognition task (Deng et al., 2009; Russakovsky "
  "et al., 2015), while D_T is the collection of weed images and T_T the classification of K weed classes.")
caption("Formal notations and their descriptions.")
table(["Notation", "Description", "Notation", "Description"], [
    ["D_S", "Source domain (ImageNet images)", "𝒳_S, 𝒳_T", "Source and target feature spaces"],
    ["T_S", "Source learning task (1,000 ImageNet classes)", "P(X_S), P(X_T)", "Marginal probability distributions of the source and target data"],
    ["D_T", "Target domain (weed images)", "𝒴_S, 𝒴_T", "Source and target label spaces"],
    ["T_T", "Target learning task (K weed classes)", "f_S, f_T", "Source and target objective functions"],
], [2.0, 5.5, 2.6, 5.9])
P("Six pretrained models were applied (Table 5), using the ImageNet weights distributed with torchvision. Their "
  "architectures work as follows.")
P("**VGG16 and VGG19** are plain stacks of 3 × 3 convolutions separated by max pooling, followed by two fully connected "
  "layers of 4,096 units (Simonyan and Zisserman, 2015).")
P("**ResNet-50** is built from residual blocks with skip connections. A block learns a residual mapping F, and adds its input "
  "x to its output (He et al., 2016):")
eq("y = F(x, {Wᵢ}) + x")
P("The skip connection lets gradients flow through very deep networks and overcomes the degradation of accuracy with depth.")
P("**DenseNet-201** connects each layer to all preceding layers of its dense block. Layer ℓ receives the concatenated feature "
  "maps of all earlier layers, and H_ℓ applies batch normalisation, ReLU and convolution (Huang et al., 2017):")
eq("x_ℓ = H_ℓ([x₀, x₁, …, x_ℓ₋₁])")
P("**MobileNetV2** is a lightweight network built from inverted residual blocks. Each block expands the channels with a 1 × 1 "
  "convolution, filters them with a depthwise convolution, and projects them back with a linear 1 × 1 convolution; a skip "
  "connection is added when the input and output of the block have the same shape (Sandler et al., 2018).")
P("**RegNetY-32GF** comes from the RegNet design space, in which the width of each block j follows a linear rule, with an "
  "initial width w₀ and slope w_a (Radosavovic et al., 2020):")
eq("u_j = w₀ + w_a · j,   0 ≤ j < depth")
P("The Y variant adds a squeeze-and-excitation unit to each block (Radosavovic et al., 2020). This unit summarises each channel "
  "by global average pooling and uses a small network to compute a weight that rescales the channel, so that informative "
  "channels are emphasised (Hu et al., 2018).")
caption("Overview of the pretrained models.")
table(["Sr#", "Model", "Year", "Building block", "Conv. layers", "FC layers", "Parameters (M)", "Feature dim. (d)"], [
    ["1", "MobileNetV2", "2018", "Inverted residual", "52", "1", "3.5", "1,280"],
    ["2", "ResNet-50", "2016", "Residual (bottleneck)", "53", "1", "25.6", "2,048"],
    ["3", "DenseNet-201", "2017", "Dense block", "200", "1", "20.0", "1,920"],
    ["4", "VGG16", "2015", "Plain 3 × 3 convolutions", "13", "3", "138.4", "4,096"],
    ["5", "VGG19", "2015", "Plain 3 × 3 convolutions", "16", "3", "143.7", "4,096"],
    ["6", "RegNetY-32GF", "2020", "Residual + squeeze-and-excitation", "105", "1", "145.0", "3,712"],
], [1.0, 2.8, 1.2, 4.0, 1.5, 1.2, 2.0, 2.0],
    note="Layer and parameter counts are those of the torchvision models with 1,000 output classes. Convolutional layers include "
         "those in shortcut and squeeze-and-excitation paths.")
P("**Fine-tuning.** Each pretrained network is adapted to the weed classes by replacing its final 1,000-class fully connected "
  "layer with a dropout layer (p = 0.5) followed by a new fully connected layer with K outputs. All other layers are kept, "
  "including the existing dropout layers of MobileNetV2 and of the VGG fully connected layers. Dropout randomly sets a "
  "proportion p of its inputs to zero at each training step, which prevents units from co-adapting and reduces overfitting; "
  "it is inactive at inference (Srivastava et al., 2014). The new layer produces a vector of logits z = (z₁, …, z_K), which "
  "the softmax function converts into class probabilities (Goodfellow et al., 2016):")
eq_soft = eq("pₖ = exp(zₖ) / Σⱼ₌₁ᴷ exp(zⱼ),   k = 1, …, K")
P("All layers of the network, not only the new layer, are trained, using the ImageNet weights as the starting point "
  "(Yosinski et al., 2014). Training minimises the cross-entropy loss over a mini-batch of N images, where yᵢ is the true "
  "class of image i (Goodfellow et al., 2016):")
eq_ce = eq("L = −(1/N) Σᵢ₌₁ᴺ log pᵢ,ᵧᵢ")
P(f"For GBIF-Weeds, the loss of each image is multiplied by the weight of its class (Eq. ({eq_w})), and the sum is "
  "divided by the total weight of the mini-batch (Paszke et al., 2019), so that an error on an image of a small class "
  "costs more than an error on an image of a large class:")
eq_wce = eq("L_w = −Σᵢ₌₁ᴺ w_yᵢ log pᵢ,ᵧᵢ / Σᵢ₌₁ᴺ w_yᵢ")
P("The loss is minimised with the Adam optimiser (Kingma and Ba, 2015). After each epoch, the loss on the validation set is "
  f"computed (for GBIF-Weeds, with the class weights of Eq. ({eq_wce})). The learning rate is halved after four consecutive epochs in which the validation loss does not fall by at "
  "least 0.01% of its best value, and training stops after six consecutive epochs in which it does not fall by more than "
  "10⁻⁵ (early stopping; Prechelt, 1998), at which point the weights from the epoch with the lowest validation loss are "
  "restored. Because RegNetY-32GF is too large to process 32 images at once in the available memory, it "
  "uses mini-batches of 16 and accumulates the gradients over two steps before each weight update, which keeps the "
  "effective batch size at 32. The settings are listed in Table 6 and illustrated in Fig. 3. The same settings are used for "
  "every network and dataset, except for the class weighting of GBIF-Weeds.")
caption("Fine-tuning settings.")
table(["Setting", "Value"], [
    ["Input", "224 × 224 pixels, ImageNet normalisation; augmentation as in Table 2"],
    ["New output layers", "Dropout (p = 0.5) + fully connected layer with K outputs + softmax"],
    ["Layers trained", "All layers"],
    ["Loss function", f"Cross-entropy (Eq. ({eq_ce})); class-weighted for GBIF-Weeds (Eq. ({eq_wce}))"],
    ["Optimiser", "Adam, initial learning rate 10⁻⁴"],
    ["Batch size", "32 images (RegNetY-32GF: two mini-batches of 16 with accumulated gradients)"],
    ["Learning-rate schedule", "Halved (factor 0.5) after four consecutive epochs without a relative decrease of at least 10⁻⁴ in validation loss"],
    ["Early stopping", "After six consecutive epochs without a decrease greater than 10⁻⁵ in validation loss; best weights restored"],
    ["Maximum epochs", "150"],
], [4.2, 11.8])
figure("fig_paper_finetuning.png", 15.5, "Fine-tuning of each CNN: (a) the new output head, with all layers trained; (b) dropout, active "
       "during training only; (c) gradient accumulation for RegNetY-32GF; (d) learning-rate halving and early stopping, "
       "illustrated with the training curve of ResNet-50 on DeepWeeds.")

H("3.2.2. Rationale behind the proposed framework", 3)
P(f"A trained CNN can be used in two ways. In the first, the network is used end to end: the final fully connected layer "
  f"returns a vector of logits, and the softmax function (Eq. ({eq_soft})) assigns a probability to each class. This final "
  "layer is a linear classifier on the deep features. In the second, the network is used as a feature extractor: the "
  "activations of a late layer serve as an image representation that is passed to a separate classifier. Donahue et al. "
  "(2014) and Razavian et al. (2014) showed that such features, taken from ImageNet-trained networks, are effective for "
  "other recognition tasks.")
P("The proposed framework uses both ways with the same fine-tuned network. Classical classifiers differ from a softmax layer "
  "in how they separate classes: kernel methods can draw curved boundaries, nearest-neighbour methods follow the training "
  "points locally, and tree ensembles divide the feature space into regions (Hastie et al., 2009). Pipelines that pass deep "
  "features to a classical classifier have been applied to weed recognition (Wu et al., 2023) and to image-based malware "
  "detection (Shaukat et al., 2023). Because a hybrid model and its E2E counterpart share the same fine-tuned network, "
  "training images and test images, they differ only in the final classification step.")

H("3.2.3. Feature extraction", 3)
P("After fine-tuning, every training and test image is passed once through the network in evaluation mode, without "
  "augmentation and with dropout inactive. The input to the final fully connected layer, which is the output of the last "
  "hidden layer, is stored as a one-dimensional feature vector. Its length d depends on the architecture (Table 5). Each "
  "feature j is then standardised to zero mean and unit variance:")
eq("x̃ⱼ = (xⱼ − μⱼ) / σⱼ")
P("where μⱼ and σⱼ are the mean and standard deviation of feature j computed on the training set only (Pedregosa et al., "
  "2011). The training features and their integer labels are used to fit the final classifier. The test features are "
  "used only to obtain the final predictions.")

H("3.2.4. Final classifiers", 3)
P("The final classifier is not involved in computing the features. Twelve classical classifiers from the main families of "
  "machine learning were used (Table 7). Each was used with the default settings of its library and a fixed random seed "
  "(42) where applicable; the only change from the defaults is a higher iteration limit for logistic regression. "
  f"For GBIF-Weeds, the classifiers are fitted with the class weights of Eq. ({eq_w}): every training sample carries the "
  "weight of its class. The exceptions are linear discriminant analysis, which accepts no sample weights and is given "
  "equal class priors πₖ = 1/K instead, and k-nearest neighbours, which has no weighting option and is used unweighted. "
  "In naive Bayes, the weighted class counts also make the class priors equal. As the "
  "small maps in Fig. 1 show, the classifiers divide the same features in different ways: support vector machine, logistic "
  "regression, linear discriminant analysis and naive Bayes draw smooth boundaries, k-nearest neighbours follows the "
  "individual training points, and the tree-based methods cut the space into rectangular blocks. Throughout this "
  "section, x is a standardised feature vector of length d.")
P("**Support vector machine (SVM).** The SVM separates two classes with the hyperplane that has the largest margin to the "
  "nearest training points, the support vectors (Cortes and Vapnik, 1995). Given training samples xᵢ with labels "
  "yᵢ ∈ {−1, +1}, it finds the weight vector w and bias b that solve")
eq_svm = eq("min_{w, b, ξ}  ½‖w‖² + C Σᵢ₌₁ᴺ ξᵢ   subject to   yᵢ(wᵀφ(xᵢ) + b) ≥ 1 − ξᵢ,  ξᵢ ≥ 0")
P("where the slack variables ξᵢ allow some points to violate the margin, C sets the penalty for doing so, and φ maps the "
  "features into a higher-dimensional space. The mapping is defined implicitly by a kernel; the radial basis function "
  "kernel was used, which produces curved boundaries in the feature space:")
eq_rbf = eq("K(x, x′) = exp(−γ‖x − x′‖²)")
P("The multi-class problem is solved by training one SVM for each pair of classes and predicting by vote (one-vs-one; "
  "Pedregosa et al., 2011).")
P("**Linear models.** Logistic regression models the probability of class k as a softmax of linear functions of the features "
  "and is fitted by minimising the L2-regularised cross-entropy (Cox, 1958; Hastie et al., 2009):")
eq("P(y = k | x) = exp(wₖᵀx + bₖ) / Σⱼ exp(wⱼᵀx + bⱼ)")
P("Linear discriminant analysis assumes that the features of each class follow a Gaussian distribution with mean μₖ and a "
  "shared covariance Σ (Fisher, 1936), and assigns x to the class with the largest discriminant, where πₖ is the class prior "
  "(Hastie et al., 2009):")
eq("δₖ(x) = xᵀΣ⁻¹μₖ − ½ μₖᵀΣ⁻¹μₖ + log πₖ")
P("Both models produce linear boundaries between pairs of classes.")
P("**k-nearest neighbours (kNN).** kNN stores the training features and assigns a test sample the most frequent class among "
  "its k nearest training samples, measured by Euclidean distance (Cover and Hart, 1967). It therefore has no training phase "
  "beyond storing the data, and its boundary follows the local arrangement of the training points.")
P("**Decision tree (DT).** A decision tree splits the training data recursively, one feature and threshold at a time, choosing "
  "the split that most reduces the impurity of the resulting nodes, until the leaves are pure (Breiman et al., 1984). The "
  "Gini impurity of a node with class proportions pₖ was used:")
eq("G = 1 − Σₖ₌₁ᴷ pₖ²")
P("Because each split tests one feature, the tree divides the feature space into axis-aligned rectangular regions, and a test "
  "sample takes the majority class of its leaf.")
P("**Bagging ensembles.** Bagging trains several decision trees on bootstrap samples of the training set, drawn with "
  "replacement, and combines them (Breiman, 1996). Random forest additionally restricts each split to a random subset of √d "
  "features, which decorrelates the trees (Breiman, 2001). In both, the implementation averages the class probabilities of "
  "the trees and predicts the most probable class (Pedregosa et al., 2011).")
P("**Boosting ensembles.** Boosting builds an ensemble sequentially, with each new weak learner concentrating on what the "
  "previous ones got wrong. AdaBoost re-weights the training samples after each stump h_m: misclassified samples receive more "
  "weight, and each stump receives a vote α_m based on its weighted error err_m, with the multi-class SAMME correction "
  "(Freund and Schapire, 1997; Zhu et al., 2009):")
eq("α_m = ln((1 − err_m) / err_m) + ln(K − 1)")
P("Gradient boosting instead adds trees h_m that are fitted to the negative gradient of the loss of the current model F, "
  "scaled by a learning rate ν (Friedman, 2001); with K classes, K regression trees are added at each stage, one per "
  "class (Pedregosa et al., 2011):")
eq("F_m(x) = F_m₋₁(x) + ν h_m(x)")
P("Histogram gradient boosting applies the same principle after binning each feature into at most 255 integer bins, "
  "which makes split finding much faster (Ke et al., 2017; Pedregosa et al., 2011). Extreme gradient boosting adds a "
  "regularisation term to the objective that penalises the number of leaves T and the leaf weights ω of each tree (Chen and "
  "Guestrin, 2016):")
eq("Obj = Σᵢ l(yᵢ, ŷᵢ) + Σ_m (γT_m + ½λ‖ω_m‖²)")
P("**Gaussian naive Bayes (NB).** NB applies Bayes' rule under the assumption that the features are independent within each "
  "class and follow a Gaussian distribution with class-specific mean μₖⱼ and variance σ²ₖⱼ (Hastie et al., 2009). It assigns "
  "x to the class that maximises the following product, in which a small amount (10⁻⁹ of the largest feature variance) "
  "is added to every variance for numerical stability (Pedregosa et al., 2011):")
eq("P(y = k) Πⱼ₌₁ᵈ N(xⱼ; μₖⱼ, σ²ₖⱼ)")
caption("A compact overview of the classical classifiers used as the final classifier.")
table(["Model", "Ref.", "Family", "How it decides", "Boundary", "Settings"], [
    ["SVM", "Cortes and Vapnik (1995)", "Kernel", f"Largest margin in kernel space (Eqs. ({eq_svm}) and ({eq_rbf}))", "Curved", "RBF, C = 1, γ = 1/(d·Var(X)); one-vs-one"],
    ["Logistic regression (LR)", "Cox (1958)", "Linear", "Softmax of linear functions", "Linear", "L2, C = 1, L-BFGS; up to 3,000 iterations"],
    ["Linear discriminant analysis (LDA)", "Fisher (1936)", "Linear", "Gaussian classes with shared covariance", "Linear", "SVD solver, no shrinkage"],
    ["k-nearest neighbours (kNN)", "Cover and Hart (1967)", "Instance-based", "Majority of nearest training samples", "Follows training points", "k = 5, Euclidean, uniform weights"],
    ["Decision tree (DT)", "Breiman et al. (1984)", "Single tree", "Sequence of single-feature splits", "Rectangular", "Gini, unlimited depth"],
    ["Random forest (RF)", "Breiman (2001)", "Bagging", "Averages trees on bootstrap samples and random features", "Rectangular", "100 trees, √d features per split"],
    ["Bagging", "Breiman (1996)", "Bagging", "Averages trees on bootstrap samples", "Rectangular", "10 decision trees"],
    ["AdaBoost", "Freund and Schapire (1997); Zhu et al. (2009)", "Boosting", "Weighted vote of stumps", "Rectangular", "50 stumps, SAMME, learning rate 1"],
    ["Gradient boosting (GB)", "Friedman (2001)", "Boosting", "Trees fitted to the loss gradient", "Rectangular", "100 stages (K trees each), depth 3, learning rate 0.1"],
    ["Histogram gradient boosting (HGB)", "Ke et al. (2017)", "Boosting", "Gradient boosting on binned features", "Rectangular", "100 iterations, ≤ 255 bins, learning rate 0.1, 31 leaves; internal early stopping"],
    ["Extreme gradient boosting (XGB)", "Chen and Guestrin (2016)", "Boosting", "Regularised gradient boosting", "Rectangular", "100 trees, depth 6, learning rate 0.3, histogram method"],
    ["Gaussian naive Bayes (NB)", "Hastie et al. (2009)", "Probabilistic", "Bayes' rule, independent Gaussian features", "Curved (quadratic)", "Variance smoothing 10⁻⁹"],
], [3.0, 2.6, 1.7, 3.8, 1.6, 3.3], size=8.5,
    note="Implemented with scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 (Chen and Guestrin, 2016). For "
         "GBIF-Weeds, all classifiers except kNN are class-weighted (LDA through equal class priors).")
P("For each test image, the final classifier outputs one class index between 0 and K − 1, which corresponds to one class "
  f"name in the alphabetical class list: one of the {G['K']} weed species for GBIF-Weeds, or one of the eight "
  "weed species or the negative class for DeepWeeds. All models of a dataset are evaluated on the same test images; the "
  "evaluation measures are given in the Results section.")

# ---------------------------------------------------------------- 3.3
H("3.3. Implementation details", 2)
P("The framework was implemented in Python 3.9.6 with PyTorch 2.8.0 and torchvision 0.23.0 (Paszke et al., 2019) for the "
  "CNNs, and scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 (Chen and Guestrin, 2016) for the classical "
  "classifiers. Experiments were run on an Apple M4 computer with 24 GB of unified memory, using its GPU through the Metal "
  "Performance Shaders backend. The data split and the classical classifiers used a fixed random seed (42). Each network "
  "was fine-tuned once per dataset; the initialisation of the new output layer, the order of the mini-batches and the "
  "augmentation were not seeded. The extracted features were stored as 16-bit floating-point values and converted to "
  "32-bit values before the final classifiers were fitted.")

# ---------------------------------------------------------------- references
H("References", 2)
REFS = [
    "Affouard, A., Joly, A., Lombardo, J., Champ, J., Goeau, H., Chouet, M., Gresse, H., Bonnet, P., 2025. Pl@ntNet "
    "observations. Version 1.9. Pl@ntNet. Occurrence dataset https://doi.org/10.15468/gtebaa accessed via GBIF.org in "
    "October 2026.",
    "Breiman, L., 1996. Bagging predictors. Machine Learning 24, 123–140.",
    "Breiman, L., 2001. Random forests. Machine Learning 45, 5–32.",
    "Breiman, L., Friedman, J.H., Olshen, R.A., Stone, C.J., 1984. Classification and Regression Trees. Wadsworth, "
    "Belmont, CA.",
    "Chen, T., Guestrin, C., 2016. XGBoost: A scalable tree boosting system. In: Proc. 22nd ACM SIGKDD Int. Conf. "
    "Knowledge Discovery and Data Mining, pp. 785–794.",
    "Cortes, C., Vapnik, V., 1995. Support-vector networks. Machine Learning 20, 273–297.",
    "Cover, T., Hart, P., 1967. Nearest neighbor pattern classification. IEEE Transactions on Information Theory 13 "
    "(1), 21–27.",
    "Cox, D.R., 1958. The regression analysis of binary sequences. Journal of the Royal Statistical Society: Series B "
    "20 (2), 215–242.",
    "Deng, J., Dong, W., Socher, R., Li, L.-J., Li, K., Fei-Fei, L., 2009. ImageNet: A large-scale hierarchical image "
    "database. In: Proc. CVPR, pp. 248–255.",
    "Donahue, J., Jia, Y., Vinyals, O., Hoffman, J., Zhang, N., Tzeng, E., Darrell, T., 2014. DeCAF: A deep "
    "convolutional activation feature for generic visual recognition. In: Proc. ICML, pp. 647–655.",
    "Fisher, R.A., 1936. The use of multiple measurements in taxonomic problems. Annals of Eugenics 7 (2), 179–188.",
    "Freund, Y., Schapire, R.E., 1997. A decision-theoretic generalization of on-line learning and an application to "
    "boosting. Journal of Computer and System Sciences 55 (1), 119–139.",
    "Friedman, J.H., 2001. Greedy function approximation: A gradient boosting machine. Annals of Statistics 29 (5), "
    "1189–1232.",
    "GBIF.org, 2026. What is GBIF? Global Biodiversity Information Facility. https://www.gbif.org/what-is-gbif",
    "Goodfellow, I., Bengio, Y., Courville, A., 2016. Deep Learning. MIT Press, Cambridge, MA.",
    "Hastie, T., Tibshirani, R., Friedman, J., 2009. The Elements of Statistical Learning, 2nd ed. Springer, New York.",
    "He, H., Garcia, E.A., 2009. Learning from imbalanced data. IEEE Transactions on Knowledge and Data Engineering 21 "
    "(9), 1263–1284.",
    "He, K., Zhang, X., Ren, S., Sun, J., 2016. Deep residual learning for image recognition. In: Proc. CVPR, "
    "pp. 770–778.",
    "Holm, L.G., Plucknett, D.L., Pancho, J.V., Herberger, J.P., 1977. The World's Worst Weeds: Distribution and Biology. "
    "East-West Center and University Press of Hawaii, Honolulu.",
    "Hu, J., Shen, L., Sun, G., 2018. Squeeze-and-excitation networks. In: Proc. CVPR, pp. 7132–7141.",
    "Huang, G., Liu, Z., van der Maaten, L., Weinberger, K.Q., 2017. Densely connected convolutional networks. In: "
    "Proc. CVPR, pp. 4700–4708.",
    "iNaturalist contributors, iNaturalist, 2026. iNaturalist Research-grade Observations. iNaturalist.org. "
    "Occurrence dataset https://doi.org/10.15468/ab3s5x accessed via GBIF.org in October 2026.",
    "Ioffe, S., Szegedy, C., 2015. Batch normalization: Accelerating deep network training by reducing internal covariate "
    "shift. In: Proc. ICML, pp. 448–456.",
    "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.-Y., 2017. LightGBM: A highly efficient "
    "gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30.",
    "King, G., Zeng, L., 2001. Logistic regression in rare events data. Political Analysis 9 (2), 137–163.",
    "Kingma, D.P., Ba, J., 2015. Adam: A method for stochastic optimization. In: Proc. ICLR.",
    "LeCun, Y., Bengio, Y., Hinton, G., 2015. Deep learning. Nature 521, 436–444.",
    "Nair, V., Hinton, G.E., 2010. Rectified linear units improve restricted Boltzmann machines. In: Proc. ICML, "
    "pp. 807–814.",
    "Observation.org, 2026. Observation.org, Nature data from around the World. Occurrence dataset "
    "https://doi.org/10.15468/5nilie accessed via GBIF.org in October 2026.",
    "Oquab, M., Darcet, T., Moutakanni, T., et al., 2024. DINOv2: Learning robust visual features without supervision. "
    "Transactions on Machine Learning Research. https://openreview.net/forum?id=a68SUt6zFt",
    "Olsen, A., Konovalov, D.A., Philippa, B., Ridd, P., Wood, J.C., Johns, J., Banks, W., Girgenti, B., Kenny, O., "
    "Whinney, J., Calvert, B., Rahimi Azghadi, M., White, R.D., 2019. DeepWeeds: A multiclass weed species image "
    "dataset for deep learning. Scientific Reports 9, 2058.",
    "Pan, S.J., Yang, Q., 2010. A survey on transfer learning. IEEE Transactions on Knowledge and Data Engineering 22 "
    "(10), 1345–1359.",
    "Paszke, A., Gross, S., Massa, F., et al., 2019. PyTorch: An imperative style, high-performance deep learning library. "
    "In: Advances in Neural Information Processing Systems 32, pp. 8024–8035.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., et al., 2011. Scikit-learn: Machine learning in Python. Journal of "
    "Machine Learning Research 12, 2825–2830.",
    "Prechelt, L., 1998. Early stopping — but when? In: Orr, G.B., Müller, K.-R. (Eds.), Neural Networks: Tricks of "
    "the Trade. Springer, Berlin, pp. 55–69.",
    "Radosavovic, I., Kosaraju, R.P., Girshick, R., He, K., Dollár, P., 2020. Designing network design spaces. In: "
    "Proc. CVPR, pp. 10428–10436.",
    "Razavian, A.S., Azizpour, H., Sullivan, J., Carlsson, S., 2014. CNN features off-the-shelf: An astounding "
    "baseline for recognition. In: Proc. CVPR Workshops, pp. 806–813.",
    "Russakovsky, O., Deng, J., Su, H., et al., 2015. ImageNet large scale visual recognition challenge. International "
    "Journal of Computer Vision 115, 211–252.",
    "Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., Chen, L.-C., 2018. MobileNetV2: Inverted residuals and linear "
    "bottlenecks. In: Proc. CVPR, pp. 4510–4520.",
    "Shaukat, K., Luo, S., Varadharajan, V., 2023. A novel deep learning-based approach for malware detection. "
    "Engineering Applications of Artificial Intelligence 122, 106030.",
    "Shorten, C., Khoshgoftaar, T.M., 2019. A survey on image data augmentation for deep learning. Journal of Big Data "
    "6, 60.",
    "Simonyan, K., Zisserman, A., 2015. Very deep convolutional networks for large-scale image recognition. In: "
    "Proc. ICLR.",
    "Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., Salakhutdinov, R., 2014. Dropout: A simple way to "
    "prevent neural networks from overfitting. Journal of Machine Learning Research 15, 1929–1958.",
    "Wu, Y., He, Y., Wang, Y., 2023. Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23 (16), "
    "7153.",
    "Yosinski, J., Clune, J., Bengio, Y., Lipson, H., 2014. How transferable are features in deep neural networks? "
    "In: Advances in Neural Information Processing Systems 27, pp. 3320–3328.",
    "Zhu, J., Zou, H., Rosset, S., Hastie, T., 2009. Multi-class AdaBoost. Statistics and Its Interface 2, 349–360.",
]
# DOIs verified on Crossref; appended to the matching reference
DOI = {"Breiman, L., 1996.": "10.1007/BF00058655", "Breiman, L., 2001.": "10.1023/A:1010933404324",
       "Chen, T.": "10.1145/2939672.2939785", "Cortes, C.": "10.1007/BF00994018", "Cover, T.": "10.1109/TIT.1967.1053964",
       "Cox, D.R.": "10.1111/j.2517-6161.1958.tb00292.x", "Deng, J.": "10.1109/CVPR.2009.5206848",
       "Fisher, R.A.": "10.1111/j.1469-1809.1936.tb02137.x", "Freund, Y.": "10.1006/jcss.1997.1504",
       "Friedman, J.H., 2001": "10.1214/aos/1013203451", "Hastie, T.": "10.1007/978-0-387-84858-7",
       "He, H.": "10.1109/TKDE.2008.239", "He, K.": "10.1109/CVPR.2016.90", "King, G.": "10.1093/oxfordjournals.pan.a004868", "Hu, J.": "10.1109/CVPR.2018.00745", "Huang, G.": "10.1109/CVPR.2017.243",
       "LeCun, Y.": "10.1038/nature14539", "Luque, G.M.": "10.1007/s10530-013-0561-5", "Olsen, A.": "10.1038/s41598-018-38343-3",
       "Pan, S.J.": "10.1109/TKDE.2009.191", "Prechelt, L.": "10.1007/3-540-49430-8_3",
       "Radosavovic, I.": "10.1109/CVPR42600.2020.01044", "Razavian, A.S.": "10.1109/CVPRW.2014.131",
       "Russakovsky, O.": "10.1007/s11263-015-0816-y", "Sandler, M.": "10.1109/CVPR.2018.00474",
       "Shaukat, K.": "10.1016/j.engappai.2023.106030", "Shorten, C.": "10.1186/s40537-019-0197-0",
       "Wu, Y.": "10.3390/s23167153", "Zhu, J.": "10.4310/SII.2009.v2.n3.a8"}
for r in REFS:
    d = [v for k, v in DOI.items() if r.startswith(k)]
    assert len(d) <= 1, r[:40]
    if d: r = r.rstrip(".") + ". https://doi.org/" + d[0]
    p = P(r, size=10, after=3); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.line_spacing = 1.0

doc.add_page_break()
P("**Supplementary Table S1.** Weed species in GBIF-Weeds.", size=10, after=4)
table(["Species", "Common name", "Source list", "Images"],
      [[f"*{n}*", c, "Holm et al. (1977)", f"{kept_n[n]:,}" if n in kept_n else PEND] for n, c in HOLM]
      + [[f"*{n}*" + (" spp." if n == "Stachytarpheta" else ""), c, "DeepWeeds (Olsen et al., 2019)",
          f"{kept_n[n]:,}" if n in kept_n else PEND] for n, c in DWS], [5.2, 3.6, 4.6, 2.2], size=9)
out = f"{ROOT}/paper/Methodology_Paper_v5.docx"
doc.save(out); print("saved", out, "| tables", TN[0], "| figures", FN[0], "| equations", EN[0])
