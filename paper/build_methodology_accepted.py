"""
Methodology section of the thesis, written around the accepted framework figure (paper/fig_framework_visual.png): the
sub-sections follow the stages of the figure in order. Same structure and sources as build_methodology_section.py
(overview of a two-step framework, data preparation, hybrid framework with transfer-learning definition, models table,
rationale and classifier table, evaluation, implementation). Dataset counts and training epochs are read from the data
and result files.

    paper/.docenv/bin/python paper/build_methodology_accepted.py   ->  paper/Methodology_Section_Accepted.docx
"""
import os, re, csv, json, collections
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLD, DW9 = "results_hd_invasive_field", "results_hd_dw9"
BB = {"mobilenet_v2": ("MobileNetV2", "Sandler et al., 2018", "2018", "3.5", "1,280", "71.9"),
      "resnet50": ("ResNet-50", "He et al., 2016", "2016", "25.6", "2,048", "76.1"),
      "densenet201": ("DenseNet-201", "Huang et al., 2017", "2017", "20.0", "1,920", "76.9"),
      "vgg16": ("VGG16", "Simonyan and Zisserman, 2015", "2015", "138.4", "4,096", "71.6"),
      "vgg19": ("VGG19", "Simonyan and Zisserman, 2015", "2015", "143.7", "4,096", "72.4"),
      "regnet_y_32gf": ("RegNetY-32GF", "Radosavovic et al., 2020", "2020", "145.0", "3,712", "80.9")}

# ---------------------------------------------------------------- facts read from the data
summ = [s for s in csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/species_summary.csv")) if int(s["kept"]) >= 300]
man = list(csv.DictReader(open(f"{ROOT}/weeds/gbif_invasive_field/manifest.csv")))
n_fld, n_sp = len(man), len(summ)
n_avail = sum(int(s["available"]) for s in summ)
src = collections.Counter(m["dataset"] for m in man)
n_inat = src["50c9509d-22c7-4a22-a47d-8c48425ef4a7"]
cty = {m["country"] for m in man if m["country"]}
dw = {c: len(os.listdir(f"{ROOT}/weeds/dw9/{c}")) for c in sorted(os.listdir(f"{ROOT}/weeds/dw9"))
      if os.path.isdir(f"{ROOT}/weeds/dw9/{c}")}
n_dw = sum(dw.values()); weed_n = [n for c, n in dw.items() if c != "negative"]
E = {f: {b: json.load(open(f"{ROOT}/{f}/e2e/{b}.json")) for b in BB} for f in (DW9, FLD)}
ep = [e["best_epoch"] for f in E for e in E[f].values()]
hours = [e["seconds"] / 3600 for f in E for e in E[f].values()]
scr = json.load(open(f"{ROOT}/paper/screening_invasive_field.json"))
scr_dw = json.load(open(f"{ROOT}/paper/screening_dw9.json"))

# ---------------------------------------------------------------- document helpers
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2.5)
doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(12)
doc.styles["Normal"].paragraph_format.line_spacing = 1.5
TN, FN, EN = [0], [0], [0]


def runs(p, text, size=None):
    """**bold**, *italic*."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part: continue
        r = p.add_run(part.strip("*") if part.startswith("*") else part)
        r.bold, r.italic = part.startswith("**"), part.startswith("*") and not part.startswith("**")
        if size: r.font.size = Pt(size)


def P(text, size=None, after=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); runs(p, text, size); return p


def H(text, level): doc.add_heading(text, level)


def bullets(items, style="List Bullet"):
    for it in items:
        p = P(it, after=2); p.style = doc.styles[style]


def eq(text):
    """Centred equation with a right-aligned number."""
    EN[0] += 1
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Cm(8), WD_TAB_ALIGNMENT.CENTER); ts.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run("\t"); r = p.add_run(text); r.italic = True; p.add_run(f"\t({EN[0]})")
    return EN[0]


def caption(text, kind="Table"):
    n = TN if kind == "Table" else FN; n[0] += 1
    p = P(f"**{kind} 3.{n[0]}.** {text}", size=10, after=4)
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
P("This chapter describes the proposed hybrid weed-classification framework and the methods applied in it. Figure 3.1 "
  "shows the complete framework, and the chapter follows its stages in order. The framework is composed of two steps. "
  "The first step prepares the weed images (Section 3.1). The second step fine-tunes a pretrained convolutional neural "
  "network (CNN) on these images and uses it in two ways: on its own, with its softmax output layer, and as a feature "
  "extractor whose features are classified by a classical machine-learning classifier (Section 3.2). The stages of "
  "Figure 3.1 are:")
bullets([
    "**Weed image datasets** (Sections 3.1.1 and 3.1.2): DeepWeeds from Australia and GBIF-Invasive-Field, a global "
    "dataset constructed for this study.",
    "**Stratified split** (Section 3.1.3): each dataset is divided into training (60%), validation (20%) and test (20%) "
    "sets. The images are then pre-processed and the training images augmented (Section 3.1.4).",
    "**Pre-trained CNN and transfer learning** (Section 3.2.1): six ImageNet-pretrained CNNs are fine-tuned on the "
    "training set, with early stopping on the validation set.",
    "**CNN alone (E2E)** (Section 3.2.2): each fine-tuned network predicts with its own softmax layer, which gives the "
    "baseline accuracy.",
    "**Extracted deep features** (Section 3.2.4): the penultimate-layer output of the fine-tuned network is extracted as "
    "a one-dimensional feature vector and standardised.",
    "**Final classical classifier** (Section 3.2.5): 12 alternative classifiers are trained on the training features and "
    "applied to the features of the test images.",
    "**Output** (Section 3.2.6): the predicted weed species of each test image.",
    "**Evaluation** (Section 3.3): the predictions of all models are compared on the same test images.",
], "List Number")
P("The framework is designed to answer three research questions: how accurately standard pretrained CNNs classify "
  "weed species on their own; whether a classical classifier that replaces the CNN's softmax output layer beats the "
  "CNN alone on the same test images; and whether these results hold on both an Australian and a global dataset of "
  "weed images.")
figure("fig_framework_visual.png", 16.5, "The proposed hybrid weed-classification framework. Weed images from both "
       "datasets are split into training, validation and test sets. A pre-trained CNN is fine-tuned on the training "
       "set, with early stopping on the validation set, and predicts with its own softmax layer (CNN alone, E2E). Its "
       "penultimate-layer features (shown: the first 24 of the 2,048 values of one ResNet-50 feature vector) are "
       "standardised and passed to one of 12 classical classifiers, which outputs the predicted weed species. Each map "
       "shows how one classifier divides real ResNet-50 features of three DeepWeeds classes, projected to two "
       "dimensions for display only; the experiments use the full feature vectors.")

# ---------------------------------------------------------------- 3.1
H("3.1. Data preparation", 2)
P("This section is divided into four sub-sections. Section 3.1.1 describes the two weed image datasets. Section 3.1.2 "
  "explains how the global dataset was constructed from the Global Biodiversity Information Facility. Section 3.1.3 "
  "describes how the images were labelled and split, and Section 3.1.4 how they were pre-processed and augmented.")

H("3.1.1. Weed image datasets", 3)
P("Two datasets were used (Table 3.1). They were chosen to contrast a regional dataset collected with a single "
  "camera system with a global dataset of photographs taken by many people with different cameras.")
caption("Datasets used in this study.")
table(["", "DeepWeeds", "GBIF-Invasive-Field"], [
    ["Source", "Olsen et al. (2019)", "GBIF occurrence records; constructed for this study (Section 3.1.2)"],
    ["Coverage", "8 rangeland locations in northern Australia", f"{len(cty)} countries and territories"],
    ["Image capture", "Ground-based camera system", "Citizen-science photographs from many observers"],
    ["Classes", "9 (8 weed species + negative class)", f"{n_sp} invasive plant species"],
    ["Images", f"{n_dw:,}", f"{n_fld:,}"],
    ["Images per class", f"{min(weed_n):,}–{max(weed_n):,} (weeds); {dw['negative']:,} (negative)",
     "1,000 (32 species); 490 (1 species)"],
    ["Image size", "256 × 256 pixels", "Shorter side ≤ 512 pixels, aspect ratio kept"],
    ["Training / validation / test", "10,502 / 3,498 / 3,509", "19,494 / 6,498 / 6,498"],
], [3.8, 5.6, 6.6])
P(f"**DeepWeeds.** DeepWeeds is a public benchmark of {n_dw:,} colour images of 256 × 256 pixels, collected in situ "
  "with a ground-based camera at eight rangeland locations across northern Australia (Olsen et al., 2019). It "
  "contains eight weed species — chinee apple (*Ziziphus mauritiana*), lantana (*Lantana camara*), parkinsonia "
  "(*Parkinsonia aculeata*), parthenium (*Parthenium hysterophorus*), prickly acacia (*Vachellia nilotica*), rubber "
  "vine (*Cryptostegia grandiflora*), Siam weed (*Chromolaena odorata*) and snake weed (*Stachytarpheta* spp.) — "
  f"with {min(weed_n):,} to {max(weed_n):,} images each, and a negative class of {dw['negative']:,} images "
  f"({100 * dw['negative'] / n_dw:.0f}% of the dataset) taken at the same locations without any of the target weeds "
  "(Olsen et al., 2019). All nine classes and the published labels were used. The images are released under the "
  "CC BY 4.0 licence.")
P("**GBIF-Invasive-Field.** The Global Biodiversity Information Facility (GBIF) is an international open-data "
  "infrastructure that publishes biodiversity occurrence records — observations of a species at a place and time — "
  "contributed by museums, herbaria and citizen-science platforms, many of them with photographs (GBIF.org, 2026). "
  f"GBIF-Invasive-Field was constructed for this study from these records and contains {n_fld:,} field photographs "
  f"of {n_sp} invasive plant species from {len(cty)} countries and territories (Section 3.1.2). "
  f"{100 * n_inat / n_fld:.1f}% of its images are iNaturalist research-grade observations, for which the species "
  "identification has been agreed by the iNaturalist community (iNaturalist contributors and iNaturalist, 2026); "
  "the remainder come mainly from Observation.org (2026) and Pl@ntNet (Affouard et al., 2025).")

H("3.1.2. Construction of the GBIF-Invasive-Field dataset", 3)
P("The target species were the plant species on the list of 100 of the world's worst invasive alien species compiled "
  "by the IUCN Invasive Species Specialist Group (Lowe et al., 2000), in its 2013 update (Luque et al., 2014). The two "
  "marine macroalgae on the list (*Caulerpa taxifolia* and *Undaria pinnatifida*) were excluded because they are not "
  "weeds, leaving 35 species. Each species name was matched to the GBIF backbone taxonomy, and records were retrieved "
  "by the accepted taxon, so that records filed under synonyms (for example *Eichhornia crassipes* for *Pontederia "
  "crassipes*) were included. Images were retrieved with a Python script through the GBIF occurrence API in October "
  "2026, using the steps shown in Figure 3.2:")
bullets([
    "**Field photographs only.** Only records whose basis of record is HUMAN_OBSERVATION — an observation of a living "
    "plant by a person — were used. Herbarium specimens (pressed, dried plants mounted on paper) were excluded.",
    "**Open licences.** Only images released under the CC0 1.0, CC BY 4.0 or CC BY-NC 4.0 licence were used.",
    "**One image per record.** The first image of each occurrence record was used, and records were drawn from "
    "randomly ordered pages of search results.",
    "**Image quality.** Images were stored with the shorter side reduced to at most 512 pixels, keeping the aspect "
    "ratio. Images with a shorter side below 128 pixels, files larger than 25 MB, downloads taking longer than 30 s "
    "and files that could not be read were discarded.",
    "**Class size.** Each species was capped at 1,000 images, and species with fewer than 300 usable images were "
    "removed: *Cinchona pubescens* (91 images) and *Ligustrum robustum* (28 images).",
])
P(f"The resulting dataset contains {n_fld:,} images of {n_sp} species, sampled from {n_avail:,} eligible records: "
  "1,000 images for each species except *Miconia calvescens*, for which all 490 eligible images were used. A "
  "manifest file records the GBIF occurrence key, country, licence and rights holder of every image.")
figure("fig_gbif_construction.png", 14.0, "Construction of the GBIF-Invasive-Field dataset.")

H("3.1.3. Labelling and stratified split", 3)
P("Each class was stored as one folder of images. The class names were sorted alphabetically and "
  "encoded as integers 0, …, K − 1, where K is the number of classes (K = 9 for DeepWeeds and 33 for "
  "GBIF-Invasive-Field). The same integer labels were used by the CNNs and by the classical classifiers.")
P("Each dataset was split once into training (60%), validation (20%) and test (20%) sets. The "
  "split was stratified: within each class, the images were shuffled with a fixed random seed (42) and divided in "
  "these proportions, so that every class has the same share in each set (Table 3.1). The same split was used by "
  "every model of a dataset, so all models were evaluated on exactly the same test images. The training set was "
  "used to fine-tune the CNNs and to fit the classical classifiers; the validation set was used only to adjust the "
  "learning rate and to decide when to stop fine-tuning; and the test set was used only for the final evaluation.")
H("3.1.4. Pre-processing and data augmentation", 3)
P("All images were resized to 224 × 224 pixels, the input size of the ImageNet-pretrained "
  "networks, scaled to the range [0, 1] and normalised with the ImageNet channel means (0.485, 0.456, 0.406) and "
  "standard deviations (0.229, 0.224, 0.225).")
P("Data augmentation enlarges the effective training set by applying label-preserving "
  "transformations to the training images, which reduces overfitting (Shorten and Khoshgoftaar, 2019). During "
  "fine-tuning, every training image was randomly transformed each time it was loaded, using the techniques in "
  "Table 3.2; no augmented copies were stored. Validation and test images were not augmented. No class weighting "
  f"or resampling was applied, so the class imbalance of DeepWeeds (the negative class is "
  f"{100 * dw['negative'] / n_dw:.0f}% of the images) was kept; for this reason the macro-averaged F1 score, which "
  "weights every class equally, is reported alongside accuracy (Section 3.3).")
caption("Augmentation techniques and their values (applied to training images only).")
table(["Sr#", "Technique", "Value"], [
    ["1", "Rescale", "1/255 (to [0, 1])"],
    ["2", "Shear range", "0.2 rad (≈ 11.5°)"],
    ["3", "Horizontal flip", "True (p = 0.5)"],
    ["4", "Vertical flip", "True (p = 0.5)"],
    ["5", "Zoom range", "0.8–1.2"],
    ["6", "Width shift", "0.1"],
    ["7", "Height shift", "0.1"],
    ["8", "Brightness", "0.9–1.1"],
    ["9", "Rotation range", "0"],
], [1.2, 6.0, 8.8],
    note="Implemented with torchvision; empty regions created by the shift, shear and zoom are filled with black.")

# ---------------------------------------------------------------- 3.2
H("3.2. Proposed hybrid weed-classification framework", 2)
P("This section explains the second step of the framework, following Figure 3.1. Section 3.2.1 describes the pretrained "
  "CNNs, transfer learning and fine-tuning, and Section 3.2.2 the CNN-alone baseline. Section 3.2.3 explains the rationale "
  "behind the hybrid framework. Sections 3.2.4 to 3.2.6 describe the extracted deep features, the final classical "
  "classifiers and the output. Six CNNs and 12 classical classifiers were used, giving 6 end-to-end (E2E) models and 72 "
  "hybrid models per dataset.")

H("3.2.1. Pre-trained CNN and transfer learning", 3)
P("A convolutional neural network learns a hierarchy of image features through stacked layers of convolution, "
  "non-linear activation and pooling, followed by fully connected layers that map these features to class scores "
  "(LeCun et al., 2015). Training such a network from random weights requires very large labelled datasets. "
  "Transfer learning addresses this by reusing knowledge learned on one problem to solve a related problem "
  "(Pan and Yang, 2010).")
P("Transfer learning can be defined formally in terms of domains and tasks (Pan and Yang, 2010); the notation is "
  "summarised in Table 3.3. A domain D = {𝒳, P(X)} consists of a feature space 𝒳 and a marginal probability "
  "distribution P(X), where X = {x₁, …, xₙ} ∈ 𝒳. Given a domain, a task T = {𝒴, f(·)} consists of a label space 𝒴 "
  "and an objective function f: 𝒳 → 𝒴, learned from training pairs {xᵢ, yᵢ}, which predicts the label of a new "
  "instance. Given a source domain D_S with learning task T_S and a target domain D_T with learning task T_T, where "
  "D_S ≠ D_T or T_S ≠ T_T, transfer learning aims to improve the learning of the target function f_T(·) in D_T using "
  "the knowledge in D_S and T_S (Pan and Yang, 2010). In this study, D_S is the ImageNet collection of natural "
  "images and T_S is its 1,000-class object-recognition task (Deng et al., 2009; Russakovsky et al., 2015); D_T is "
  "the collection of weed images and T_T is the classification of K weed classes.")
caption("Formal notation used for transfer learning (after Pan and Yang, 2010).")
table(["Notation", "Description", "Notation", "Description"], [
    ["D_S", "Source domain (ImageNet images)", "𝒳_S, 𝒳_T", "Source and target feature spaces"],
    ["T_S", "Source task (1,000 ImageNet classes)", "P(X_S), P(X_T)", "Marginal distributions of the source and target data"],
    ["D_T", "Target domain (weed images)", "𝒴_S, 𝒴_T", "Source and target label spaces"],
    ["T_T", "Target task (K weed classes)", "f_S, f_T", "Source and target objective (prediction) functions"],
], [2.0, 5.5, 2.6, 5.9])
P("Six CNNs pretrained on ImageNet-1k were used (Table 3.4). They represent the main families of CNN design: "
  "plain stacks of small 3 × 3 convolutions (VGG16 and VGG19; Simonyan and Zisserman, 2015); residual networks, in "
  "which skip connections add the input of a block to its output so that very deep networks can be trained (ResNet-50; "
  "He et al., 2016); densely connected networks, in which each layer receives the feature maps of all preceding "
  "layers (DenseNet-201; Huang et al., 2017); a lightweight network built from inverted residual blocks with linear "
  "bottlenecks for mobile devices (MobileNetV2; Sandler et al., 2018); and a large network from the RegNet design "
  "space, whose Y variant adds squeeze-and-excitation channel attention to its blocks (RegNetY-32GF; Radosavovic "
  "et al., 2020; Hu et al., 2018). The ImageNet weights distributed with torchvision were used for all six.")
caption("Overview of the pretrained models.")
table(["Sr#", "Model", "Year", "Parameters (M)", "ImageNet top-1 (%)", "Feature dimension", "Best epoch (DeepWeeds / GBIF)"],
      [[str(i + 1), f"{n} ({r})", y, p, a, f, f"{E[DW9][b]['best_epoch']} / {E[FLD][b]['best_epoch']}"]
       for i, (b, (n, r, y, p, f, a)) in enumerate(BB.items())],
      [1.0, 4.6, 1.2, 2.1, 2.2, 2.2, 2.7],
      note="Parameters and top-1 accuracy are those of the torchvision IMAGENET1K_V1 models. Feature dimension is the "
           "length of the penultimate-layer feature vector used by the classical classifiers. Best epoch is the "
           "epoch with the lowest validation loss.")
P("**Fine-tuning.** Each pretrained network was adapted to the weed classes by replacing its final 1,000-class "
  "fully connected layer with a dropout layer (p = 0.5) followed by a new fully connected layer with K outputs. All "
  "other layers were kept, including the existing dropout layers of MobileNetV2 and of the VGG fully connected "
  "layers. Dropout randomly sets a proportion p of its inputs to zero at each training step, which prevents units "
  "from co-adapting and reduces overfitting; it is inactive at inference (Srivastava et al., 2014). The new layer "
  "produces a vector of logits z = (z₁, …, z_K), which the softmax function converts into class probabilities "
  "(Goodfellow et al., 2016):")
eq("pₖ = exp(zₖ) / Σⱼ₌₁ᴷ exp(zⱼ),   k = 1, …, K")
P("The predicted class is the one with the highest probability. All layers of the network, not only the new layer, "
  "were fine-tuned (Yosinski et al., 2014) by minimising the cross-entropy loss over a mini-batch of N images, "
  "where yᵢ is the true class of image i (Goodfellow et al., 2016):")
eq("L = −(1/N) Σᵢ₌₁ᴺ log pᵢ,ᵧᵢ")
P("The loss was minimised with the Adam optimiser (Kingma and Ba, 2015). After each epoch, the validation loss was "
  "computed; the learning rate was halved when the validation loss had not decreased for four consecutive epochs, "
  "and training was stopped when it had not decreased for six consecutive epochs (early stopping; Prechelt, 1998). "
  f"The weights from the epoch with the lowest validation loss were restored; this was epoch {min(ep)}–{max(ep)}, "
  "depending on the network and dataset (Table 3.4). The settings, identical for every network and dataset, are "
  "listed in Table 3.5, and Figure 3.3 illustrates them.")
caption("Fine-tuning settings.")
table(["Setting", "Value"], [
    ["Input", "224 × 224 pixels, ImageNet normalisation; augmentation as in Table 3.2"],
    ["New output layers", "Dropout (p = 0.5) + fully connected layer with K outputs + softmax"],
    ["Layers trained", "All layers"],
    ["Loss function", "Cross-entropy (Eq. 2)"],
    ["Optimiser", "Adam, initial learning rate 10⁻⁴"],
    ["Batch size", "32 images (RegNetY-32GF: two mini-batches of 16 with accumulated gradients)"],
    ["Learning-rate schedule", "Halved after four consecutive epochs without a decrease in validation loss"],
    ["Early stopping", "After six consecutive epochs without a decrease in validation loss; best weights restored"],
    ["Maximum epochs", "150 (not reached; training ran for "
     f"{min(ep) + 6}–{max(ep) + 6} epochs)"],
], [4.2, 11.8])
figure("fig_finetuning.png", 15.5, "Fine-tuning of each CNN. (a) The ImageNet output layer is replaced by a new head "
       "for the weed classes, and all layers are trained. (b) Dropout switches off half of the features during "
       "training only. (c) RegNetY-32GF accumulates the gradients of two mini-batches of 16 images, so that every "
       "network is updated after 32 images. (d) A real training run (ResNet-50, DeepWeeds): the learning rate was "
       "halved at epochs 11 and 17, training stopped at epoch 19, and the weights of epoch 13 were kept.")

H("3.2.2. CNN alone (E2E)", 3)
P("After fine-tuning, each network classified the test images directly, in evaluation mode and without augmentation. "
  "The softmax function (Eq. 1) converted the logits of the new output layer into class probabilities, and the class "
  "with the highest probability was taken as the prediction. These end-to-end (E2E) predictions give the baseline "
  "accuracy of each network, against which every hybrid model is compared.")

H("3.2.3. Rationale behind the proposed framework", 3)
P("A trained CNN can be used in two ways. In the first, the network is used end to end: the final fully connected "
  "layer produces a vector of logits, and the softmax function (Eq. 1) assigns a probability to each class. This "
  "final layer is a linear classifier on the penultimate-layer features. In the second, the network is used as a "
  "feature extractor: the activations of a late layer serve as a generic image representation, which is passed to a "
  "separate classifier; Donahue et al. (2014) and Razavian et al. (2014) showed that such features, taken from "
  "ImageNet-trained networks, are effective for other recognition tasks. The proposed framework evaluates both uses "
  "with the same fine-tuned network.")
P("Classical classifiers differ from the softmax layer in how they draw boundaries between classes: kernel methods "
  "can draw curved boundaries, nearest-neighbour methods follow the training examples locally, and tree ensembles "
  "split the feature space into regions (Hastie et al., 2009). Hybrid pipelines of this kind, in which deep features are passed to a classical classifier, have been "
  "reported to improve on the network alone in weed recognition (Wu et al., 2023) and in other image-classification "
  "tasks (Shaukat et al., 2023). Whether such gains hold for fine-tuned networks on weed images, and whether they "
  "are consistent across datasets, is what the proposed framework tests. Because every hybrid model uses the same "
  "fine-tuned network, the same training images and the same test images as its E2E counterpart, any difference in "
  "accuracy between them is due only to the final classification step.")

H("3.2.4. Extracted deep features", 3)
P("After fine-tuning, every training and test image was passed once through the network in evaluation mode, without "
  "augmentation and with dropout inactive. The input to the final fully connected layer — the penultimate-layer "
  "activations — was extracted as a one-dimensional feature vector of 1,280 to 4,096 values, depending on the "
  "network (Table 3.4). Each feature j was then standardised to zero mean and unit variance:")
eq("x̃ⱼ = (xⱼ − μⱼ) / σⱼ")
P("where μⱼ and σⱼ are the mean and standard deviation of feature j computed on the training set only, so that no "
  "information from the test set was used in training (Pedregosa et al., 2011). As the test-image path in Figure 3.1 "
  "indicates, the test set took no part in training: its features were used only to obtain the final predictions.")

H("3.2.5. Final classical classifier: 12 alternatives", 3)
P("Twelve classical classifiers were trained on the standardised training features, using the same integer labels, "
  "and then used to classify the test features. They cover the main families of classical machine learning: kernel "
  "methods, linear models, nearest neighbours, decision trees, bagging and boosting ensembles, and probabilistic "
  "models (Table 3.6). Each classifier was used with the default settings of its library and a fixed random seed "
  "(42) where applicable, so that no classifier received more tuning than another; the only change from the "
  "defaults was a higher iteration limit for logistic regression. The 12 maps in Figure 3.1 show how differently the "
  "classifiers divide the same features: SVM, logistic regression, LDA and naive Bayes draw smooth boundaries, k-nearest "
  "neighbours follows individual training points, and the tree-based methods cut the space into rectangular blocks.")
P("**Support vector machine.** The support vector machine (SVM) separates two classes with the hyperplane that has "
  "the largest margin to the nearest training points, the support vectors (Cortes and Vapnik, 1995). Given training "
  "samples xᵢ with labels yᵢ ∈ {−1, +1}, the soft-margin SVM finds the weight vector w and bias b that solve")
eq("min_{w, b, ξ}  ½‖w‖² + C Σᵢ₌₁ᴺ ξᵢ   subject to   yᵢ(wᵀφ(xᵢ) + b) ≥ 1 − ξᵢ,  ξᵢ ≥ 0")
P("where the slack variables ξᵢ allow some points to fall inside the margin, C controls the penalty for these "
  "points, and φ maps the features into a higher-dimensional space in which the classes are separated (Cortes and "
  "Vapnik, 1995). The mapping is defined implicitly by a kernel function; the radial basis function (RBF) kernel "
  "was used:")
eq("K(x, x′) = exp(−γ‖x − x′‖²)")
P("with C = 1 and γ = 1/(d · Var(X)), where d is the number of features (the scikit-learn defaults). The multi-class "
  "problem is solved by training one SVM for every pair of classes (one-vs-one) and predicting by vote (Pedregosa "
  "et al., 2011). The other 11 classifiers are summarised in Table 3.6.")
caption("Overview of the classical classifiers used as the final classifier.")
table(["Classifier", "Family", "Principle", "Settings used"], [
    ["Support vector machine (SVM) (Cortes and Vapnik, 1995)", "Kernel", "Maximum-margin boundary in a kernel "
     "feature space (Eqs. 4–5)", "RBF kernel, C = 1, γ = 1/(d·Var(X)); one-vs-one"],
    ["Logistic regression (LR) (Cox, 1958)", "Linear", "Models class probabilities as a softmax of linear functions "
     "of the features", "L2 penalty, C = 1, L-BFGS, multinomial; up to 3,000 iterations"],
    ["Linear discriminant analysis (LDA) (Fisher, 1936)", "Linear", "Assumes Gaussian classes with a shared "
     "covariance, giving linear boundaries", "SVD solver, no shrinkage"],
    ["k-nearest neighbours (kNN) (Cover and Hart, 1967)", "Instance-based", "Assigns the majority class of the k "
     "nearest training samples", "k = 5, Euclidean distance, uniform weights"],
    ["Decision tree (DT) (Breiman et al., 1984)", "Single tree", "Recursive binary splits on one feature at a time",
     "CART, Gini impurity, unlimited depth"],
    ["Random forest (RF) (Breiman, 2001)", "Bagging ensemble", "Majority vote of trees grown on bootstrap samples "
     "with random feature subsets", "100 trees, √d features per split"],
    ["Bagging (Breiman, 1996)", "Bagging ensemble", "Majority vote of trees grown on bootstrap samples",
     "10 decision trees"],
    ["AdaBoost (Freund and Schapire, 1997; Zhu et al., 2009)", "Boosting ensemble", "Sequence of weak learners, each "
     "re-weighting the samples misclassified by the previous ones", "50 decision stumps, SAMME, learning rate 1"],
    ["Gradient boosting (GB) (Friedman, 2001)", "Boosting ensemble", "Trees added one at a time to reduce the loss "
     "along its gradient", "100 trees, depth 3, learning rate 0.1"],
    ["Histogram gradient boosting (HGB) (Ke et al., 2017)", "Boosting ensemble", "Gradient boosting on features "
     "binned into histograms", "100 iterations, learning rate 0.1, 31 leaves; internal early stopping"],
    ["Extreme gradient boosting (XGB) (Chen and Guestrin, 2016)", "Boosting ensemble", "Regularised gradient "
     "boosting of trees", "100 trees, depth 6, learning rate 0.3, histogram method"],
    ["Gaussian naive Bayes (NB) (Hastie et al., 2009)", "Probabilistic", "Bayes' rule with features assumed "
     "independent and Gaussian within each class", "Variance smoothing 10⁻⁹"],
], [4.4, 2.4, 5.0, 4.2], size=9,
    note="d = feature dimension. Implemented with scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 "
         "(Chen and Guestrin, 2016).")

H("3.2.6. Output: predicted weed species", 3)
P("For each test image, a hybrid model outputs one integer class index between 0 and K − 1, which corresponds to one "
  "class name in the alphabetical class list (Section 3.1.3): one of the 33 invasive plant species for "
  "GBIF-Invasive-Field, and one of the eight weed species or the negative class for DeepWeeds. Figure 3.1 shows three "
  "DeepWeeds classes as examples.")

# ---------------------------------------------------------------- 3.3
H("3.3. Evaluation", 2)
P("As shown in Figure 3.1, the evaluation asks whether the classical classifier beats the CNN alone on the same test "
  "images, and whether the results hold on both the Australian and the global dataset.")
P("All models were evaluated once, on the test set of their dataset. Two measures were used (Sokolova and Lapalme, "
  "2009). Accuracy is the proportion of test images whose class is predicted correctly:")
eq("Accuracy = (number of correctly classified test images) / N")
P("For each class k, precision, recall and the F1 score are computed from the true positives TPₖ, false positives "
  "FPₖ and false negatives FNₖ of that class:")
eq("Precisionₖ = TPₖ / (TPₖ + FPₖ),   Recallₖ = TPₖ / (TPₖ + FNₖ),   F1ₖ = 2 · Precisionₖ · Recallₖ / (Precisionₖ + Recallₖ)")
P("The macro-averaged F1 score is the unweighted mean of the per-class F1 scores, so every class counts equally "
  "regardless of its size (Sokolova and Lapalme, 2009):")
eq("Macro-F1 = (1/K) Σₖ₌₁ᴷ F1ₖ")
P("The three research questions were answered as follows. The base accuracy of the CNNs is given by the accuracy and "
  "macro-F1 of the six E2E models on each dataset. The effect of a classical classifier is its accuracy gain over "
  "the E2E model of the same network, in percentage points:")
eq("Δ = Accuracy(hybrid) − Accuracy(E2E)")
P("A positive Δ means the hybrid model classified more test images correctly than the network alone. Consistency "
  "between the Australian and the global dataset was assessed by comparing the ranking of the six networks by E2E "
  "accuracy (Spearman's rank correlation, treated as agreement when ρ > 0.83, which is P < 0.05 for six networks), the direction of each classifier's mean gain over the six networks, and "
  "whether the same classifier gave the largest mean gain on both datasets.")
P("**Statistical analysis.** Uncertainty was expressed as 95% confidence intervals from 2,000 bootstrap resamples "
  "of the test images (Efron and Tibshirani, 1993). The same resamples were used for every model of a dataset, so "
  "the intervals for differences between models are paired. A mean gain was classed as an improvement or a "
  "decrease if its interval lay entirely above or below zero, and otherwise as no detectable effect. Each hybrid "
  "model was compared with its E2E model by an exact McNemar test on the test images that the two models classified "
  "differently (McNemar, 1947), with Holm correction for the 72 comparisons per dataset (Holm, 1979). Because each "
  "network was trained once, these intervals and tests reflect the sampling of test images, not variation between "
  "training runs.")
P("**Data-quality check.** Because different observers can photograph the same plant, both datasets were screened "
  "for near-duplicate images across the splits. Every image was represented by the embedding of a frozen DINOv2 "
  "ViT-B/14 model (Oquab et al., 2024), and a test image was flagged if its cosine similarity to any training or "
  f"validation image exceeded 0.95. This flagged {scr['test_near_train_or_val']} of {scr['n_test']:,} GBIF-Invasive-"
  f"Field test images and {scr_dw['test_near_train_or_val']} of {scr_dw['n_test']:,} DeepWeeds test images. In "
  f"addition, {scr['usfws_images']} GBIF images from one survey dataset showed survey sites rather than the target "
  "plants. The evaluation was repeated without the flagged test images as a sensitivity analysis ("
  f"{scr['test_excluded_sensitivity']} GBIF-Invasive-Field and {scr_dw['test_near_train_or_val']} DeepWeeds test images).")

# ---------------------------------------------------------------- 3.4
H("3.4. Implementation details", 2)
P("The framework was implemented in Python 3.9.6 with PyTorch 2.8.0 and torchvision 0.23.0 (Paszke et al., 2019) "
  "for the CNNs, scikit-learn 1.6.1 (Pedregosa et al., 2011) and XGBoost 2.1.4 (Chen and Guestrin, 2016) for the "
  "classical classifiers, and SciPy 1.13.1 for the statistical tests. Experiments were run on an Apple M4 computer "
  f"with 24 GB of unified memory, using its GPU through the Metal Performance Shaders backend. Fine-tuning and feature "
  f"extraction took between {min(hours):.1f} h (MobileNetV2 on DeepWeeds) and {max(hours):.1f} h (RegNetY-32GF on "
  "GBIF-Invasive-Field) per network. The data split and the classical classifiers used a fixed random seed (42); "
  "each network was fine-tuned once per dataset. The code is available at "
  "https://github.com/PlabonKumarsaha/Fusion_Weed_classification.")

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
    "Efron, B., Tibshirani, R.J., 1993. An Introduction to the Bootstrap. Chapman & Hall, New York.",
    "Fisher, R.A., 1936. The use of multiple measurements in taxonomic problems. Annals of Eugenics 7 (2), 179–188.",
    "Freund, Y., Schapire, R.E., 1997. A decision-theoretic generalization of on-line learning and an application to "
    "boosting. Journal of Computer and System Sciences 55 (1), 119–139.",
    "Friedman, J.H., 2001. Greedy function approximation: A gradient boosting machine. Annals of Statistics 29 (5), "
    "1189–1232.",
    "GBIF.org, 2026. What is GBIF? Global Biodiversity Information Facility. https://www.gbif.org/what-is-gbif",
    "Goodfellow, I., Bengio, Y., Courville, A., 2016. Deep Learning. MIT Press, Cambridge, MA.",
    "Hastie, T., Tibshirani, R., Friedman, J., 2009. The Elements of Statistical Learning, 2nd ed. Springer, New York.",
    "He, K., Zhang, X., Ren, S., Sun, J., 2016. Deep residual learning for image recognition. In: Proc. CVPR, "
    "pp. 770–778.",
    "Holm, S., 1979. A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6, "
    "65–70.",
    "Hu, J., Shen, L., Sun, G., 2018. Squeeze-and-excitation networks. In: Proc. CVPR, pp. 7132–7141.",
    "Huang, G., Liu, Z., van der Maaten, L., Weinberger, K.Q., 2017. Densely connected convolutional networks. In: "
    "Proc. CVPR, pp. 4700–4708.",
    "iNaturalist contributors, iNaturalist, 2026. iNaturalist Research-grade Observations. iNaturalist.org. "
    "Occurrence dataset https://doi.org/10.15468/ab3s5x accessed via GBIF.org in October 2026.",
    "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.-Y., 2017. LightGBM: A highly efficient "
    "gradient boosting decision tree. In: Advances in Neural Information Processing Systems 30.",
    "Kingma, D.P., Ba, J., 2015. Adam: A method for stochastic optimization. In: Proc. ICLR.",
    "LeCun, Y., Bengio, Y., Hinton, G., 2015. Deep learning. Nature 521, 436–444.",
    "Lowe, S., Browne, M., Boudjelas, S., De Poorter, M., 2000. 100 of the World's Worst Invasive Alien Species: A "
    "selection from the Global Invasive Species Database. Invasive Species Specialist Group (ISSG), IUCN, Auckland.",
    "Luque, G.M., Bellard, C., Bertelsmeier, C., Bonnaud, E., Genovesi, P., Simberloff, D., Courchamp, F., 2014. The "
    "100th of the world's worst invasive alien species. Biological Invasions 16, 981–985.",
    "McNemar, Q., 1947. Note on the sampling error of the difference between correlated proportions or percentages. "
    "Psychometrika 12, 153–157.",
    "Observation.org, 2026. Observation.org, Nature data from around the World. Occurrence dataset "
    "https://doi.org/10.15468/5nilie accessed via GBIF.org in October 2026.",
    "Olsen, A., Konovalov, D.A., Philippa, B., Ridd, P., Wood, J.C., Johns, J., Banks, W., Girgenti, B., Kenny, O., "
    "Whinney, J., Calvert, B., Rahimi Azghadi, M., White, R.D., 2019. DeepWeeds: A multiclass weed species image "
    "dataset for deep learning. Scientific Reports 9, 2058.",
    "Oquab, M., Darcet, T., Moutakanni, T., et al., 2024. DINOv2: Learning robust visual features without "
    "supervision. Transactions on Machine Learning Research.",
    "Pan, S.J., Yang, Q., 2010. A survey on transfer learning. IEEE Transactions on Knowledge and Data Engineering 22 "
    "(10), 1345–1359.",
    "Paszke, A., Gross, S., Massa, F., et al., 2019. PyTorch: An imperative style, high-performance deep learning "
    "library. In: Advances in Neural Information Processing Systems 32.",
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
    "Sokolova, M., Lapalme, G., 2009. A systematic analysis of performance measures for classification tasks. "
    "Information Processing & Management 45 (4), 427–437.",
    "Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., Salakhutdinov, R., 2014. Dropout: A simple way to "
    "prevent neural networks from overfitting. Journal of Machine Learning Research 15, 1929–1958.",
    "Wu, Y., He, Y., Wang, Y., 2023. Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23 (16), "
    "7153.",
    "Yosinski, J., Clune, J., Bengio, Y., Lipson, H., 2014. How transferable are features in deep neural networks? "
    "In: Advances in Neural Information Processing Systems 27, pp. 3320–3328.",
    "Zhu, J., Zou, H., Rosset, S., Hastie, T., 2009. Multi-class AdaBoost. Statistics and Its Interface 2, 349–360.",
]
for r in REFS:
    p = P(r, size=10, after=3); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.line_spacing = 1.0

out = f"{ROOT}/paper/Methodology_Section_Accepted.docx"
doc.save(out); print("saved", out, "| tables", TN[0], "| figures", FN[0], "| equations", EN[0])
