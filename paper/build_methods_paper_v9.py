"""
Revised draft (v9: as v8, but class weighting is described for GBIF-Weeds only, because the DeepWeeds results kept for the paper (results_hd_dw9) were trained without class weights; v8: as v7, with the old four-panel fine-tuning figure replaced by two infographics, Fig. 3 (E2E model) and Fig. 4 (hybrid model), and the wording of Section 3.2 aligned with them; v7: as v6, with Sections 3.1.3 to 3.3 rewritten in plainer language: rationale kept, detail moved to the tables, only two equations, uncited references removed) of the paper's Methodology, following the section order of the Methodology of Shaukat et al. (2023):
overview, 3.1 dataset (datasets, preparing the images, augmentation), 3.2 hybrid framework (deep
models and transfer learning, rationale, feature extraction, final classifier). Describes how the data flow and how the
architecture works; results, metrics and statistics are left to the Results section.

    paper/.docenv/bin/python paper/build_methods_paper_v9.py   ->  paper/Methodology_Paper_v9.docx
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
P("**Collection of the global dataset.** The images were downloaded from GBIF following the steps in Fig. 2. Only field "
  "photographs were used (basis of record HUMAN_OBSERVATION, which excludes herbarium sheets), only images under the open "
  "licences CC0 1.0, CC BY 4.0 or CC BY-NC 4.0, and one image per record. Each species was limited to 3,000 images, so "
  "that the most frequently recorded species do not dominate the dataset, and species with fewer than 300 images were to "
  "be removed; "
  + ("none fell below this limit. " if G["dropped"] == "none" else f"{G['dropped']} were removed. ")
  + "A manifest lists the occurrence key, country, licence and rights holder of every image.")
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
  "is stratified, so that each set keeps the class proportions of the full dataset: the images of each class are shuffled "
  "with a fixed random seed (42), and the first 60% (rounded down) are assigned to the training set, the next 20% (rounded "
  "down) to the validation set and the remaining images to the test set. All models of a dataset use the same split. The "
  "training set is used to fine-tune the CNNs and to fit the classical classifiers. The validation set is used only during "
  "fine-tuning, to adjust the learning rate and to decide when to stop training. The test set is not used in any training "
  "step and serves only for the final evaluation.")
P("**Pre-processing.** Every image is converted to RGB and resized to 224 × 224 pixels with bilinear interpolation, without "
  "preserving the aspect ratio, "
  "because this is the input size of the pretrained networks. Pixel values are scaled to the range [0, 1] and normalised "
  "with the ImageNet channel means (0.485, 0.456, 0.406) and standard deviations (0.229, 0.224, 0.225), so that the input "
  "statistics match those on which the networks were pretrained.")

H("3.1.3. Class imbalance and data augmentation", 3)
P("**Class imbalance.** Both datasets have classes of unequal size. In DeepWeeds, the negative class has "
  f"{dw['negative']:,} images ({neg:.1f}% of the dataset), {dw['negative'] / max(weed_n):.1f} times as many as the largest "
  f"weed class, while the eight weed classes are of similar size ({min(weed_n):,}–{max(weed_n):,} images). In GBIF-Weeds, "
  f"{G['ncap']} of the {G['K']} species reached the cap of 3,000 images, and the class sizes range from {G['per']} images. "
  "A model trained on such data tends to favour the large classes, because they contribute most to the training loss (He "
  "and Garcia, 2009). For GBIF-Weeds, this is prevented without removing or duplicating images: each class c is given a "
  "weight that is inversely proportional to its size:")
eq_w = eq("w_c = N / (K · n_c)")
P("where N is the number of training images, K the number of classes and n_c the number of training images in class c. "
  "This is the 'balanced' rule of scikit-learn (Pedregosa et al., 2011), based on King and Zeng (2001), and it gives every "
  f"class the same total weight. The weights range from {G['wmin']} to {G['wmax']}. They are used both when fine-tuning "
  "the CNNs (Section 3.2.2) and when fitting the classical classifiers (Section 3.2.4). DeepWeeds was used without class "
  "weights: every image counts equally when its CNNs are fine-tuned and when its classifiers are fitted.")
P("**Data augmentation.** To reduce overfitting, each training image is randomly transformed every time it is loaded, so "
  "that the network rarely sees exactly the same image twice (Shorten and Khoshgoftaar, 2019). The transformations are "
  "small shifts, zoom and shear, horizontal and vertical flips, and changes in brightness (Table 2); none of them changes "
  "the identity of the plant. Validation and test images are not augmented.")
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
P("The framework uses each fine-tuned CNN in two ways (Fig. 1). In the end-to-end (E2E) route, the network classifies "
  "the image itself with its own output layers (Fig. 3). In the hybrid route, the output layers are removed: the network "
  "only extracts features, and a classical classifier makes the final decision (Fig. 4). Six CNNs and 12 classical classifiers were used, giving 6 E2E and 72 "
  "hybrid models per dataset. Table 3 traces one image through the framework. Section 3.2.1 explains the rationale, "
  "Section 3.2.2 the CNNs and their fine-tuning, Section 3.2.3 the feature extraction and Section 3.2.4 the classical "
  "classifiers.")
caption("Data flow through the framework for one image. d is the feature dimension of the network and K the number of classes.")
table(["Stage", "Operation", "Output"], [
    ["1. Input", "Stored image, converted to RGB", "Colour image"],
    ["2. Pre-processing", "Resize and normalise (training images also augmented)", "Tensor of 3 × 224 × 224"],
    ["3. Convolutional layers", "Convolution, activation and pooling, specific to each network", "Feature maps"],
    ["4. Last hidden layer", "Pooling and flattening (VGG: two fully connected layers)", "Feature vector of length d"],
    ["5a. E2E route", "Fully connected layer with softmax", "K class probabilities"],
    ["5b. Hybrid route", "Standardisation, then one classical classifier", "One class"],
    ["6. Output", "Class number mapped to the class name", "Predicted weed species (or negative class)"],
], [3.6, 7.6, 4.8])

H("3.2.1. Rationale", 3)
P("A fine-tuned CNN ends with a fully connected layer and the softmax function, which together form a linear classifier "
  "on the features learned by the network. The "
  "same features can instead be passed to a separate classifier; features of networks trained on ImageNet have proved "
  "effective in this way for other recognition tasks (Donahue et al., 2014; Razavian et al., 2014). Classical "
  "classifiers separate classes differently from a linear layer: kernel methods can draw curved boundaries, "
  "nearest-neighbour methods follow the training points locally and tree ensembles divide the feature space into "
  "regions (Hastie et al., 2009). They may therefore separate weed species that the output layers confuse. Hybrid models "
  "of this kind have been applied to weed recognition (Wu et al., 2023) and to other image-based tasks (Shaukat et al., "
  "2023). Because a hybrid model and its E2E counterpart share the same fine-tuned network and the same images, any "
  "difference between them is due only to the final classifier.")

H("3.2.2. Deep learning models and transfer learning", 3)
P("A CNN learns a hierarchy of image features through stacked convolution and pooling layers and maps them to class "
  "scores with a final fully connected layer (LeCun et al., 2015).")
P("Transfer learning reuses what a model has learned on one task to solve a related task, which reduces the amount of "
  "labelled data needed (Pan and Yang, 2010). The knowledge is learned in a source domain, on a source task, and is reused "
  "in a target domain, on a target task, where the two differ in their images, their classes or both (Pan and Yang, 2010). "
  "In this study, the source domain is the ImageNet collection of natural images and the source task is its 1,000-class "
  "recognition task (Deng et al., 2009; Russakovsky et al., 2015). The target domain is the collection of weed images, "
  "and the target task is their classification into K weed classes. Each network is therefore first trained on ImageNet, "
  "and the features it has learned are then adapted to the weed images by fine-tuning, as described below.")
P("Six widely used CNNs were selected (Table 4). They cover different designs and sizes, from 3.5 to 145 million "
  "parameters, and all were pretrained on ImageNet (torchvision weights). VGG16 and VGG19 are plain stacks of small "
  "3 × 3 convolutions (Simonyan and Zisserman, 2015). ResNet-50 adds skip connections, which let each block learn a "
  "correction to its input and make very deep networks trainable (He et al., 2016). DenseNet-201 connects every layer to "
  "all earlier layers of its block, so that features are reused (Huang et al., 2017). MobileNetV2 is a lightweight "
  "network designed for mobile devices (Sandler et al., 2018). RegNetY-32GF is a large network from a systematically "
  "designed family, with units that reweight the feature channels (Radosavovic et al., 2020; Hu et al., 2018).")
caption("Overview of the pretrained models.")
table(["Sr#", "Model", "Year", "Building block", "Parameters (M)", "Feature dim. (d)"], [
    ["1", "MobileNetV2", "2018", "Inverted residual", "3.5", "1,280"],
    ["2", "ResNet-50", "2016", "Residual (bottleneck)", "25.6", "2,048"],
    ["3", "DenseNet-201", "2017", "Dense block", "20.0", "1,920"],
    ["4", "VGG16", "2015", "Plain 3 × 3 convolutions", "138.4", "4,096"],
    ["5", "VGG19", "2015", "Plain 3 × 3 convolutions", "143.7", "4,096"],
    ["6", "RegNetY-32GF", "2020", "Residual + squeeze-and-excitation", "145.0", "3,712"],
], [1.0, 3.0, 1.3, 5.2, 2.7, 2.8],
    note="Parameter counts are those of the torchvision models with 1,000 output classes.")
P("**Fine-tuning.** The 1,000-class output layer of each network is replaced by a dropout layer (p = 0.5) and a new "
  "fully connected layer with one output per weed class (Fig. 3). Dropout randomly switches off part of its inputs during "
  "training, which reduces overfitting (Srivastava et al., 2014), and the softmax function turns the outputs into class "
  "probabilities. All layers are then trained on the weed images, starting from the ImageNet weights, because adapting "
  "the whole network transfers better than training the new layer alone (Yosinski et al., 2014). Training minimises the "
  "class-weighted cross-entropy loss:")
eq_wce = eq("L = − Σᵢ w_yᵢ log pᵢ / Σᵢ w_yᵢ")
P(f"where, for each image i of a mini-batch, pᵢ is the predicted probability of its true class yᵢ and w_yᵢ is the "
  f"weight of that class (Eq. ({eq_w})). An error on a small class therefore costs more than an error on a large class. "
  f"For DeepWeeds, every weight is 1, so that Eq. ({eq_wce}) is the ordinary cross-entropy loss. "
  "The Adam optimiser (Kingma and Ba, 2015) is used with an initial learning rate of 10⁻⁴ and batches of 32 images. The "
  "learning rate is halved when the validation loss stops improving, and training stops when the validation loss has "
  "not improved for six epochs (early stopping; Prechelt, 1998); the weights of the best epoch are kept. Each network "
  "therefore trains for as long as it benefits, without overfitting. RegNetY-32GF does not fit in memory with 32 images, "
  "so it processes two batches of 16 and adds their gradients before each update. Apart from the class weights, the "
  "same settings are used for every network and both datasets (Table 5).")
caption("Fine-tuning settings.")
table(["Setting", "Value"], [
    ["Input", "224 × 224 pixels, ImageNet normalisation; training images augmented (Table 2)"],
    ["New output layers", "Dropout (p = 0.5) + fully connected layer with K outputs + softmax"],
    ["Layers trained", "All layers"],
    ["Loss function", f"Cross-entropy (Eq. ({eq_wce})); class weights of Eq. ({eq_w}) for GBIF-Weeds, none for DeepWeeds"],
    ["Optimiser", "Adam, initial learning rate 10⁻⁴"],
    ["Batch size", "32 images (RegNetY-32GF: two batches of 16)"],
    ["Learning-rate schedule", "Halved after four epochs without improvement in validation loss"],
    ["Early stopping", "After six epochs without improvement in validation loss; best weights kept"],
    ["Maximum epochs", "150"],
], [4.2, 11.8])
figure("fig_paper_model_e2e.png", 16.5, "The end-to-end (E2E) model. The 1,000-class output layer of the pretrained CNN is "
       "replaced by new output layers, and all layers are fine-tuned on the weed images (settings in Table 5; the class-weighted loss shown is that of GBIF-Weeds). The class "
       "with the highest probability is the prediction. The example is a test image of GBIF-Weeds (*Lantana camara*; GBIF "
       "occurrence 3032029450, CC0), shown with the feature values and class probabilities given by the fine-tuned "
       "ResNet-50. The coloured strip shows the first 32 of the 2,048 feature values; the other networks give 1,280 to "
       "4,096 values (Table 4).")

H("3.2.3. Feature extraction", 3)
P("After fine-tuning, the network is frozen, that is, it is not trained any further, and its output layers are removed "
  "(Fig. 4). Each training and test image is passed once through the network, without augmentation. The output of the "
  "last hidden layer (the penultimate layer of the network), which was the input to the output layers, is stored as a "
  "feature vector of 1,280 to 4,096 values, depending on the network (Table 4). Each feature is then standardised to "
  "zero mean and unit variance, using the mean and standard deviation of the training images only, so that features "
  "with large values do not dominate classifiers that rely on distances (Pedregosa et al., 2011).")
figure("fig_paper_model_hybrid.png", 16.5, "The hybrid model. The fine-tuned CNN of Fig. 3 is frozen and its output layers are "
       "removed. The feature vector is standardised and passed to one of the 12 classical classifiers (Table 6), which is "
       "trained on the features of the training images. The image and the network are the same as in Fig. 3; all 12 "
       "classifiers predict the correct species for this image.")

H("3.2.4. Final classifiers", 3)
P("Twelve classical classifiers from the main families of machine learning were tested (Table 6 and Fig. 4), so that the comparison "
  "covers linear, kernel, instance-based, probabilistic and tree-based decision rules. All were used with the default "
  "settings of their libraries, because the aim is to compare the classifiers as they are commonly applied rather than "
  "to tune each one; the only change is a higher iteration limit for logistic regression, to allow it to converge. "
  f"For GBIF-Weeds, the class weights of Eq. ({eq_w}) are applied to every classifier that accepts them; linear discriminant "
  "analysis is instead given equal class priors, and k-nearest neighbours, which has no weighting option, is used "
  "unweighted. For DeepWeeds, no classifier is weighted.")
P("**Linear and kernel classifiers.** Logistic regression (LR) models the class probabilities with linear functions of "
  "the features (Cox, 1958). Linear discriminant analysis (LDA) assumes that each class follows a Gaussian distribution "
  "with a shared covariance (Fisher, 1936). Both draw straight boundaries between classes. The support vector machine "
  "(SVM) finds the boundary with the largest margin between classes, and with a radial basis function kernel this "
  "boundary can be curved (Cortes and Vapnik, 1995).")
P("**Instance-based and probabilistic classifiers.** k-nearest neighbours (kNN) assigns the most common class among the "
  "five closest training images (Cover and Hart, 1967). Gaussian naive Bayes (NB) applies Bayes' rule, assuming that the "
  "features are independent within each class (Hastie et al., 2009).")
P("**Tree-based classifiers.** A decision tree (DT) splits the data step by step on single features (Breiman et al., "
  "1984). Bagging (Breiman, 1996) and random forest (RF; Breiman, 2001) average many trees trained on random samples of "
  "the data, which makes them more stable than a single tree. Boosting methods build trees one after another, each "
  "correcting the errors of the previous ones: AdaBoost (Freund and Schapire, 1997; Zhu et al., 2009), gradient boosting "
  "(GB; Friedman, 2001), histogram gradient boosting (HGB; Ke et al., 2017) and extreme gradient boosting (XGB; Chen and "
  "Guestrin, 2016).")
caption("The classical classifiers used as the final classifier.")
table(["Classifier", "Family", "How it decides", "Main settings (library defaults)"], [
    ["Logistic regression (LR)", "Linear", "Linear functions of the features", "L2 penalty, C = 1; up to 3,000 iterations"],
    ["Linear discriminant analysis (LDA)", "Linear", "Gaussian classes with a shared covariance", "SVD solver; equal class priors"],
    ["Support vector machine (SVM)", "Kernel", "Largest-margin boundary", "RBF kernel, C = 1; one-vs-one"],
    ["k-nearest neighbours (kNN)", "Instance-based", "Majority of the nearest training images", "k = 5, Euclidean distance"],
    ["Gaussian naive Bayes (NB)", "Probabilistic", "Bayes' rule with independent features", "Default"],
    ["Decision tree (DT)", "Single tree", "Sequence of single-feature splits", "Gini impurity, unlimited depth"],
    ["Bagging", "Bagging", "Average of trees on random samples", "10 trees"],
    ["Random forest (RF)", "Bagging", "Average of trees on random samples and features", "100 trees"],
    ["AdaBoost", "Boosting", "Weighted vote of small trees", "50 one-split trees"],
    ["Gradient boosting (GB)", "Boosting", "Trees added to correct the remaining error", "100 stages, depth 3"],
    ["Histogram gradient boosting (HGB)", "Boosting", "Gradient boosting on binned features", "100 iterations, 31 leaves"],
    ["Extreme gradient boosting (XGB)", "Boosting", "Regularised gradient boosting", "100 trees, depth 6"],
], [4.2, 2.4, 5.0, 4.4], size=9,
    note="Implemented with scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 (Chen and Guestrin, 2016). All "
         "classifiers except kNN are class-weighted for GBIF-Weeds (LDA through equal class priors); none is weighted for "
         "DeepWeeds.")
P("Each classifier is trained on the standardised features of the training images. Each model outputs one class for "
  "every test image. All models of a dataset are evaluated on the same test images; "
  "the evaluation measures are given in the Results section.")

# ---------------------------------------------------------------- 3.3
H("3.3. Implementation details", 2)
P("The framework was implemented in Python with PyTorch 2.8.0 and torchvision 0.23.0 (Paszke et al., 2019) for the CNNs, "
  "and scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 (Chen and Guestrin, 2016) for the classical "
  "classifiers, and run on an Apple M4 computer with 24 GB of memory. The data split and the classical classifiers use a "
  "fixed random seed (42). Each network was fine-tuned once per dataset, without a fixed seed.")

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
import re
BODY = "\n".join(p.text for p in doc.paragraphs) + "\n".join(c.text for t in doc.tables for row in t.rows for c in row.cells)
def cited(r):
    name, year = r.split(",")[0].strip(), re.search(r"(19|20)\d\d", r).group(0)
    return re.search(re.escape(name) + r"[^;()]{0,60}?\(?" + year, BODY) is not None
DROPPED = [r[:40] for r in REFS if not cited(r)]
REFS = [r for r in REFS if cited(r)]
print("references not cited, left out:", DROPPED)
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
out = f"{ROOT}/paper/Methodology_Paper_v9.docx"
doc.save(out); print("saved", out, "| tables", TN[0], "| figures", FN[0], "| equations", EN[0])
