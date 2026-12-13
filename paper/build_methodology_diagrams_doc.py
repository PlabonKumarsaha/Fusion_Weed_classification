"""
All methodology diagrams with captions, in the order of the thesis methodology sections, for pasting into the draft.

    .venv/bin/python paper/fig_method_pipeline.py; .venv/bin/python paper/fig_methodology_diagrams.py
    .venv/bin/python paper/fig_finetuning.py
    paper/.docenv/bin/python paper/build_methodology_diagrams_doc.py   ->  paper/Methodology_Diagrams.docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGS = [
    ("Proposed framework", "fig_framework_visual.png",
     "The proposed hybrid weed-classification framework. Weed images are split into training, validation and test "
     "sets. An ImageNet-pretrained CNN is fine-tuned (training set; early stopping on the validation set) and predicts "
     "with its own softmax layer (CNN alone, E2E). Its penultimate-layer features are standardised and passed to one "
     "of 12 classical classifiers, which outputs the predicted weed species (hybrid). The 12 small maps show how each "
     "classifier divides the same features into classes: kernel, linear and probabilistic methods draw smooth "
     "boundaries, k-nearest neighbours follows the individual training points, and the tree-based methods (decision "
     "tree, bagging and boosting) cut the space into rectangular blocks. The maps use real ResNet-50 features of "
     "three DeepWeeds classes, projected to two dimensions for display; the experiments use the full features."),
    ("Research design and data flow", "fig_method_pipeline.png",
     "Overview of the study. Each dataset is labelled, split and pre-processed (top row). Each CNN is then fine-tuned "
     "and used either on its own (E2E), to measure its base accuracy, or as a feature extractor for 12 classical "
     "classifiers (hybrid), to test whether they improve on it. All models are scored on the same test images, and "
     "the results of the Australian and the global dataset are compared."),
    ("Research design and data flow", "fig_experiment_grid.png",
     "Experimental design. For each dataset, six CNNs are combined with their own softmax layer (E2E) and with 12 "
     "classical classifiers, giving 78 models per dataset and 156 in total. The CNN-alone column gives the base "
     "accuracy of each network; each hybrid is compared with the CNN alone in its row; and the two grids are compared "
     "to see whether the findings hold on both datasets."),
    ("Datasets", "fig_cea_examples.png",
     "Example images. Top row: DeepWeeds (Olsen et al., 2019), including the negative class. Bottom row: "
     "GBIF-Invasive-Field, photographs released under CC0 (GBIF occurrence keys in the manifest)."),
    ("Datasets: GBIF-Invasive-Field", "fig_gbif_construction.png",
     "How the GBIF-Invasive-Field dataset was built, from the IUCN list of invasive species to the final 33 species "
     "and 32,490 field photographs."),
    ("Data preparation", "fig_data_split.png",
     "Stratified 60/20/20 split of both datasets and the role of each part. The split is made once, before training, "
     "and shared by all models of a dataset."),
    ("Fine-tuning the pretrained CNNs", "fig_finetuning.png",
     "How each network was trained. (a) The last layer is replaced for the weed classes, and all layers are trained. "
     "(b) Dropout switches off half of the features during training only. (c) RegNetY-32GF combines two groups of 16 "
     "images, so every network learns from 32 images per update. (d) A real training run (ResNet-50, DeepWeeds): open "
     "circles are epochs without improvement, dashed lines show where the learning rate was halved, the red line shows "
     "where training stopped, and the star marks the epoch that was kept."),
    ("Hybrid CNN and classical classifiers", "fig_hybrid_stage.png",
     "Stage 2: hybrid models. Features from the fine-tuned CNN are standardised and passed to 12 classical "
     "classifiers. Each hybrid differs from its E2E model only in the final decision."),
]

doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2)
doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(11)
doc.add_heading("Methodology diagrams", 0)
doc.add_paragraph("One figure per methodology section, in order. Renumber the figures to match your chapter.")
section = None
for n, (sect, fname, cap) in enumerate(FIGS, 1):
    if sect != section: doc.add_heading(sect, 2); section = sect
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(f"{ROOT}/paper/{fname}", width=Cm(16.5))
    c = doc.add_paragraph(); r = c.add_run(f"Figure {n}. "); r.bold = True; r.font.size = Pt(10)
    c.add_run(cap).font.size = Pt(10)
out = f"{ROOT}/paper/Methodology_Diagrams.docx"
doc.save(out); print("saved", out)
