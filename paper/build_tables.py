"""
The three results tables in the layout of Shaukat et al. (2023): base networks (accuracy and macro-F1) and the
backbone x classifier accuracy matrix for each dataset. Pending backbones are shown as "–".

    paper/.docenv/bin/python paper/build_tables.py   ->  paper/Results_Tables.docx
"""
import os, json
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = [("GBIF-Invasive-Field", "results_hd_invasive_field"), ("DeepWeeds", "results_hd_dw9")]
BB = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
      "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}


def load(folder, kind, b):
    p = os.path.join(ROOT, folder, kind, f"{b}.json")
    return json.load(open(p)) if os.path.exists(p) else None


doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(1.5)
doc.styles["Normal"].font.name = "Arial"; doc.styles["Normal"].font.size = Pt(10)


def table(title, header, rows, bold):
    doc.add_heading(title, 2)
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; r = cells[j].paragraphs[0].add_run(v); r.bold = (i, j) in bold
            if j: cells[j].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs: r.font.size = Pt(9)
    doc.add_paragraph()


# Table 1: base networks
rows = []
for b, name in BB.items():
    row = [name]
    for _, folder in DATA:
        e = load(folder, "e2e", b)
        row += [f"{e['in_domain']['acc'] * 100:.2f}", f"{e['in_domain']['macro_f1']:.3f}"] if e else ["–", "–"]
    rows.append(row)
table("Base Deep Learning Models", ["Model", "GBIF", "GBIF macro-F1", "DeepWeeds", "DeepWeeds macro-F1"], rows, set())

# Tables 2 and 3: backbone x classifier accuracy, best per row in bold
for label, folder in DATA:
    rows, bold = [], set()
    for i, (b, name) in enumerate(BB.items()):
        e, h = load(folder, "e2e", b), load(folder, "heads", b)
        vals = [e["in_domain"]["acc"] * 100 if e else None] + [h[c]["in_domain"]["acc"] * 100 if h else None
                                                               for c in H12]
        best = max((v for v in vals if v is not None), default=None)
        bold |= {(i, j + 1) for j, v in enumerate(vals) if h and v is not None and f"{v:.2f}" == f"{best:.2f}"}
        rows.append([name] + [f"{v:.2f}" if v is not None else "–" for v in vals])
    table(f"Base model + classifier for {'GBIF' if label.startswith('GBIF') else label}",
          ["Model", "E2E"] + [SHORT.get(c, c) for c in H12], rows, bold)

acc = lambda folder, kind, b, c=None: (lambda d: d and (d[c] if c else d)["in_domain"]["acc"] * 100)(load(folder, kind, b))
fld, dw9, dw8 = "results_hd_invasive_field", "results_hd_dw9", "results_hd_rev"
e2e_f = [acc(fld, "e2e", b) for b in BB if load(fld, "e2e", b)]
best_f = max((acc(fld, "heads", b, c), BB[b], c) for b in BB if load(fld, "heads", b) for c in H12)

# Table 4: studies on GBIF / citizen-science images of weeds and invasive plants
table("Studies on GBIF and citizen-science images of invasive species and weeds",
      ["Study", "Dataset (source)", "What they did with the dataset", "Species", "Model", "Accuracy (%)"], [
    ["Aliño et al. (2023), J. Eng. Sci. Technol.", "2,581 images, mainly from the ASEAN Centre for Biodiversity, "
     "supplemented from the IUCN database, GBIF and Google Images", "Collected images by hand (no GBIF download, "
     "filters or DOI reported; some images cropped to the organism); compared three CNNs with five-fold "
     "cross-validation and a one-way ANOVA across folds", "24 invasive alien species of the Philippines, mixed taxa "
     "(e.g. frogs, rats/mice, ants); not plant-specific", "ResNet18 / MobileNetV2 / GoogLeNet",
     "90.8 / 87.4 / 87.0 (mean of 5 folds)"],
    ["Corceiro et al. (2023), Algorithms", "Vineyard flora images; public plant-image repositories (GBIF, "
     "iNaturalist, Flora-On) cited as sources", "Screened 80 CNN sub-architectures for vineyard flora, then trained "
     "the best ones and tested them on a second, new dataset", "Vineyard flora (number not stated in the abstract)",
     "EfficientNet-B1 / B5", "96.15 (95.13 on the new dataset)"],
    ["Espitalier et al. (2025), Ecol. Informatics", "Pl@ntNet model trained on citizen-science photos; 14,808 "
     "vehicle-mounted roadside images", "Applied a global plant-identification model to roadside images by tiling; "
     "fine-tuned and compared with a multi-label model", "6 invasive taxa", "Pl@ntNet vision transformer (tiling)",
     "84.9 without fine-tuning; 92.1 after fine-tuning"],
    ["WeedNet (2025), arXiv 2505.18930", "~14 million iNaturalist images (research grade, ≥100 images per species)",
     "Filtered iNaturalist with invasive-species lists; self-supervised pretraining, fine-tuned globally, then "
     "fine-tuned again for Iowa weeds", "1,593 weed species (global); 84 (Iowa)", "Vision transformer (MAE pretraining)",
     "91.02 global; 97.38 Iowa"],
    ["This study", "32,490 GBIF images (89.5% iNaturalist), field photographs only, 195 countries and territories",
     "Downloaded human-observation records of the IUCN worst invasive plants, one image per occurrence, herbarium "
     "sheets excluded; 60/20/20 split; fine-tuned six CNNs and fitted 12 classical classifiers on their features",
     "33 invasive species", "6 CNNs + 12 classical classifiers",
     f"{min(e2e_f):.2f}–{max(e2e_f):.2f} (CNN alone); best {best_f[0]:.2f} ({best_f[1]} + {SHORT.get(best_f[2], best_f[2])})"],
], set())

# Table 5: hybrid CNN features + SVM on DeepWeeds
f2 = lambda x: f"{x:.2f}" if x is not None else "still running"
gain = lambda a, b: f"{b - a:+.2f}" if a is not None and b is not None else "still running"
rows = [["Olsen et al. (2019), Sci. Rep.", "DeepWeeds, 9 classes, five-fold cross-validation",
         "Released DeepWeeds; fine-tuned ImageNet CNNs end to end (reference baseline, no SVM)", "ResNet-50",
         "95.7", "Not tested", "Not applicable"],
        ["Wu et al. (2023), Sensors", "DeepWeeds, 8 weed classes (negative class excluded); mean of 5 runs",
         "Trained the CNN from random initial weights, removed the fully connected layer, fed the features to a one-vs-rest RBF SVM tuned by grid "
         "search with five-fold CV (C = 2⁻¹, γ = 2⁻³)", "VGG16", "93.2", "95.9", "+2.70"],
        ["Wu et al. (2023), Sensors", "As above", "As above", "ResNet-50", "96.1", "97.6", "+1.50"]]
for label, folder, proto in (("This study", dw9, "DeepWeeds, 9 classes, 60/20/20 split, single run"),):
    for b in ("vgg16", "resnet50"):
        a, s = acc(folder, "e2e", b), acc(folder, "heads", b, "SVM") if load(folder, "heads", b) else None
        rows.append([label, proto, "Fine-tuned the CNN to convergence (early stopping), extracted penultimate features, "
                     "fitted an RBF SVM with default settings (C = 1, γ = 'scale')", BB[b], f2(a), f2(s), gain(a, s)])
table("Hybrid CNN features + SVM on DeepWeeds", ["Study", "Dataset and protocol", "What they did", "CNN",
                                                 "CNN alone (%)", "CNN + SVM (%)", "Gain (points)"], rows, set())

doc.add_paragraph("GBIF = GBIF-Invasive-Field (33 invasive weed species, field photographs only, 32,490 images). "
                  "DeepWeeds = all nine classes (17,509 images). Both use a stratified 60/20/20 split (seed 42); "
                  "values are test accuracy (%). Bold = best result for that backbone. – = still running.").runs[0].font.size = Pt(8)
doc.add_heading("Sources", 2)
for ref in [
    "Aliño et al. (2023). Classifying invasive alien species in the Philippines using convolutional neural networks. "
    "Journal of Engineering Science and Technology, Special Issue 6/2023. https://archium.ateneo.edu/physics-faculty-pubs/162",
    "Corceiro, A., Pereira, N., Alibabaei, K., Gaspar, P.D. (2023). Leveraging machine learning for weed management and "
    "crop enhancement: vineyard flora classification. Algorithms 17(1), 19. https://www.mdpi.com/1999-4893/17/1/19",
    "Espitalier, V. et al. (2025). Adapting a global plant identification model to detect invasive alien plant species "
    "in high-resolution road side images. Ecological Informatics 89, 103129.",
    "WeedNet (2025). A foundation model-based global-to-local AI approach for real-time weed species identification and "
    "classification. arXiv:2505.18930. https://arxiv.org/abs/2505.18930",
    "Olsen, A. et al. (2019). DeepWeeds: a multiclass weed species image dataset for deep learning. Scientific Reports "
    "9, 2058. https://www.nature.com/articles/s41598-018-38343-3",
    "Wu, Y., He, Y., Wang, Y. (2023). Multi-class weed recognition using hybrid CNN-SVM classifier. Sensors 23(16), "
    "7153. https://doi.org/10.3390/s23167153",
]:
    doc.add_paragraph(ref).runs[0].font.size = Pt(8)
out = os.path.join(ROOT, "paper", "Results_Tables.docx")
doc.save(out); print("saved", out)
