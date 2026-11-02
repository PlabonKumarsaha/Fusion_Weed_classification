"""
Editor-style review of the first manuscript draft (Weed_Classification_Paper_Draft.docx), written as if for a
Q1 journal (Computers and Electronics in Agriculture). Each point records how the redraft
(Weed_Classification_CEA_Draft.docx) handles it.

    paper/.docenv/bin/python paper/build_review.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
doc = Document()
sec = doc.sections[0]; sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for s in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(sec, s, Cm(2.2))
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman"); st.paragraph_format.space_after = Pt(6)
for hs in ("Heading 1", "Heading 2"):
    s = doc.styles[hs]; s.font.name = "Times New Roman"; s.font.color.rgb = RGBColor(0, 0, 0)
STATUS = {"fixed": ("Fixed in redraft", RGBColor(0x1E, 0x7B, 0x34)),
          "pending": ("Fixed; results pending (runs in progress)", RGBColor(0xB0, 0x6A, 0x00)),
          "proposed": ("Needs a new analysis: proposed, not yet run", RGBColor(0xB0, 0x1E, 0x1E)),
          "partial": ("Analysis added; done on the DeepWeeds eight-class subset, main datasets pending",
                      RGBColor(0xB0, 0x6A, 0x00))}

def P(text, bold=False, italic=False, size=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    return p

def point(n, title, problem, fix, status, note=None):
    p = doc.add_paragraph(); r = p.add_run(f"{n}. {title}"); r.bold = True
    P(problem)
    p = doc.add_paragraph(); r = p.add_run("Required: "); r.bold = True; p.add_run(fix)
    label, colour = STATUS[status]
    p = doc.add_paragraph(); r = p.add_run(f"Status: {label}" + (f". {note}" if note else "")); r.italic = True
    r.font.color.rgb = colour
    p.paragraph_format.space_after = Pt(12)

P("Editor's assessment", bold=True, size=15)
P("Manuscript: “Do classical classifiers improve fine-tuned CNN features for weed species classification? "
  "A replication of the HD(LM)²D framework on web and field imagery”", italic=True)
P("Assessed for: Computers and Electronics in Agriculture (Elsevier, Q1)", italic=True)

doc.add_heading("Summary of the submission", 1)
P("The authors fine-tune six ImageNet-pretrained CNNs on DeepWeeds and on two GBIF image sets of the same eight weed "
  "species, replace each network's softmax layer with twelve classical classifiers, and find that none improves on "
  "the end-to-end network. Frozen DINOv2 features outperform all fine-tuned CNNs. The experiments are carefully run "
  "and the negative result is potentially useful, because hybrid ‘CNN features + SVM/RF’ pipelines are common in the "
  "weed-recognition literature.")

doc.add_heading("Decision: major revision (would be desk-rejected in its current form)", 1)
P("The core experiment is sound, but the manuscript reads as a course report on replicating one malware paper rather "
  "than as a contribution to agricultural computer vision. The framing, the choice of datasets, the statistics and "
  "the presentation all need substantial work before the paper can go to reviewers.")

doc.add_heading("Major concerns", 1)
point(1, "The paper has no identity of its own",
      "The title, abstract, introduction, methods and results are organised around Shaukat et al. (2023), a malware "
      "paper. Readers of an agricultural journal are told repeatedly to compare against “Table 14 of the original "
      "study”, and the headline comparison is with accuracy gains on malware images, which is irrelevant to weed "
      "control. Section 3 even opens with “This section follows the structure of Shaukat et al.”.",
      "Reframe the work as a controlled benchmark of a practice that is common in weed recognition: replacing the "
      "softmax layer of a fine-tuned CNN with a classical classifier. Shaukat et al. becomes one of several cited "
      "sources for the protocol. State explicit research questions about weed recognition and answer them.", "fixed")
point(2, "The evidence base is too narrow and partly confounded",
      "Both GBIF sets contain the same eight species as DeepWeeds, so the paper effectively tests one eight-class "
      "problem three times. GBIF-649 is 61% herbarium sheets, which is not a realistic weed-recognition setting and "
      "introduces an image-type shortcut, and GBIF-Living is incomplete.",
      "Use datasets that differ in the factors that matter: species count, imaging conditions and class balance. "
      "Replace the GBIF sets with a larger, field-photograph-only set of many species.", "pending")
point(3, "DeepWeeds results cannot be compared with the literature",
      "The authors drop the Negative class (52% of DeepWeeds), while almost every published DeepWeeds result uses "
      "all nine classes. The comparison table therefore sets 8-class accuracies against 9-class ones.",
      "Report the standard 9-class task as the primary DeepWeeds benchmark. Keep the 8-class task only as a "
      "secondary analysis.", "pending")
point(4, "The statistical design does not support the conclusion",
      "Each CNN is trained once, on one split. The Wilcoxon test pools backbones and datasets as if they were "
      "independent, and with only 12 pairs it has little power. There are no confidence intervals, so “no "
      "significant gain” could simply reflect an underpowered test.",
      "(a) Use the Friedman test with Nemenyi post-hoc and a critical-difference diagram over (dataset × backbone) "
      "blocks, the standard approach for comparing classifiers over multiple data sets (Demšar, 2006). "
      "(b) Add per-combination McNemar tests and bootstrap 95% confidence intervals on the shared test set. "
      "(c) Repeat fine-tuning with at least three seeds for two backbones, to show that classifier effects are "
      "smaller than run-to-run variation.",
      "partial", "(a) and (b) are in Sections 4.3–4.4; (c) is covered by two complete fine-tuning runs of all six "
      "networks on the DeepWeeds eight-class split (Appendix A).")
point(5, "The classical classifiers are deliberately left untuned",
      "Default settings are used “because the original study reports no tuning”. That makes the negative result easy "
      "to dismiss: AdaBoost with 50 stumps and LDA on 4,096-dimensional VGG features fail for reasons unrelated to "
      "the research question.",
      "Keep the default-settings experiment, which matches common practice, but add a tuned condition for at least "
      "SVM, LR, kNN and RF, with hyperparameters chosen by cross-validation on the training split only. The "
      "conclusion must hold for tuned classifiers too.", "partial",
      "Hyperparameters are selected on the validation split rather than by cross-validation on the training split, "
      "because the fine-tuned features of training images are nearly separable and cross-validated scores saturate")
point(6, "Possible near-duplicate leakage",
      "DeepWeeds images were captured in sequences at the same sites, and the GBIF sets may contain repeated photos "
      "of the same plant. A random split can place near-duplicates in both training and test sets, which inflates "
      "accuracy and compresses the differences between classifiers.",
      "Report accuracy on a de-duplicated test set (for example DINOv2 cosine similarity > 0.95 to any training "
      "image) alongside the standard split.", "partial")
point(7, "The most useful finding is buried",
      "Frozen DINOv2 features with an SVM, which is itself a ‘deep features + classical classifier’ hybrid, beat every "
      "fine-tuned CNN. This is the practically important result, yet it appears as a side comparison on the GBIF "
      "sets only.",
      "Make frozen foundation-model features an integral condition on every dataset, and discuss when a classical "
      "classifier helps (frozen features) and when it does not (a converged fine-tuned network).", "pending")
point(8, "Presentation",
      "The draft has 17 tables, a 330-word abstract, no highlights, “open items” left in the text, and literature "
      "tables that list results without analysing them, such as differences in class count or split protocol. "
      "Several references are incomplete (Aliño et al., Luo et al., “Authors 2025”).",
      "Follow the CEA guide for authors: highlights, an abstract of at most 250 words, numbered sections, about 10 "
      "display items, Elsevier reference style, and a data-availability statement with a GBIF derived-dataset DOI. "
      "Literature tables should include the protocol columns needed to compare studies fairly.", "fixed")

doc.add_heading("Minor concerns", 1)
for t in [
    "State training cost (time per backbone, hardware) and feature dimensionality; agricultural readers care about "
    "deployability.",
    "Report macro-F1 as well as accuracy, especially for DeepWeeds-9, where the Negative class is 52% of the images.",
    "Avoid “comparable to the state of the art” when protocols differ; describe the differences instead.",
    "Explain why VGG + LDA and AdaBoost fail (singular covariance; too few weak learners), and present them as "
    "practical warnings rather than as results.",
    "Licensing: CC-BY-NC images restrict commercial reuse. Say so in the data statement and release a manifest, "
    "not the images.",
    "Example images of each dataset should be shown, with CC0 images chosen for the figure.",
    "Remove claims about GBIF-649 and GBIF-Living from the main text if those sets are no longer used.",
]:
    doc.add_paragraph(t, style="List Bullet")

doc.add_heading("What changed in the redraft", 1)
for t in [
    "New title and framing: a controlled benchmark for weed recognition, with four research questions. Shaukat et "
    "al. is cited only as the source of the protocol.",
    "Datasets: DeepWeeds-9 (primary, comparable with the literature), DeepWeeds-8 (secondary) and the new "
    "GBIF-Invasive-Field set (33 IUCN worst invasive plants, 32,490 field photographs). GBIF-649 and GBIF-Living "
    "are removed.",
    "Statistics: Friedman test with Nemenyi critical-difference diagram over (dataset × backbone) blocks, Wilcoxon "
    "with Holm correction as a secondary test, and per-dataset mean gains.",
    "Frozen DINOv2 / CLIP features as a standard condition on every dataset.",
    "Structure and length follow CEA: highlights, a 250-word abstract, 11 tables and 3 figures, a single merged and "
    "analysed literature table, and incomplete references removed or flagged.",
    "Everything that waits on a run is highlighted in yellow and fills in automatically when the run finishes.",
]:
    doc.add_paragraph(t, style="List Bullet")

out = os.path.join(ROOT, "paper", "Editor_Review_of_Draft1.docx"); doc.save(out); print("saved", out)
