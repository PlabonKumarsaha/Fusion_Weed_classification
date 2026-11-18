"""
Review log for the manuscript Methods section: three rounds of independent review (reviewer instance) and the
changes made in response. Companion to paper/Methods_Manuscript.docx.

    paper/.docenv/bin/python paper/build_methods_review_log.py   ->  paper/Methods_Review_Log.docx
"""
import os
from docx import Document
from docx.shared import Pt, Cm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2)
doc.styles["Normal"].font.name = "Arial"; doc.styles["Normal"].font.size = Pt(10)
doc.add_heading("Methods section: review log (3 rounds)", 0)
doc.add_paragraph("Each round: an independent reviewer instance read the draft, verified every number and claim "
                  "against the code and data (read-only), and wrote a referee report; the draft was then revised. "
                  "Verdicts: round 1 major revision; round 2 minor revision; round 3 accept after minor revision.")


def table(title, rows):
    doc.add_heading(title, 2)
    t = doc.add_table(rows=1, cols=2); t.style = "Table Grid"
    for j, h in enumerate(["Reviewer point", "Action taken"]):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for a, b in rows:
        cells = t.add_row().cells; cells[0].text, cells[1].text = a, b
    for row in t.rows:
        row.cells[0].width, row.cells[1].width = Cm(8.5), Cm(8.5)
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs: r.font.size = Pt(9)
    doc.add_paragraph()


table("Round 1: major revision", [
    ("LR schedule misdescribed: PyTorch halves after 4 bad epochs (relative threshold 1e-4), not 3", "Corrected; "
     "early-stopping threshold (1e-5) added"),
    ("GBIF sampling misdescribed: 80.5% of images reused from an earlier download; selection depends on download "
     "completion order, not the seed; 100,000-record API cap", "Two-pass procedure described; dataset defined by its "
     "manifest; cap stated for Lythrum salicaria"),
    ("Same photographs under two species (USFWS Alaska survey)", "Verified (9 URLs, 18 files); reported in §2.3.2"),
    ("Near-duplicate rate called an 'upper bound'", "Corrected to a lower bound"),
    ("GBIF accepted names differ (Psidium cattleianum, Salvinia × molesta)", "Table S1 uses GBIF accepted names"),
    ("Missing exclusion rules (25 MB, 30 s); '512 px' not true for all images", "Added; Table 1 says '≤ 512 px'"),
    ("LR max_iter is not a default", "Stated"),
    ("MobileNetV2 and VGG keep their own dropout layers", "Stated"),
    ("Timing includes feature extraction", "Corrected"),
    ("Earlier runs on the same split not disclosed", "Preliminary runs disclosed in §2.7"),
    ("DeepWeeds not screened for leakage", "Risk stated; screen added to the pending analysis"),
    ("Stage-2 features come from images the CNN was trained on", "Stated in §2.5"),
    ("RQ3 not operationalised", "Criteria added (refined in round 2)"),
    ("Single unseeded run; statistics paragraph written as if done", "Stated; paragraph marked pending, future tense"),
    ("Label quality of non-iNaturalist sources; no class weighting; BN micro-batch; fp16 features", "All stated"),
    ("Fig. 1 labels; Fig. 2 occurrence keys; interpolation; removals (top-1 column, redundant overview, 'never "
     "reached')", "All applied"),
])
table("Round 2: minor revision", [
    ("All 41 USFWS images show survey sites, not plants", "Verified by inspecting all 41; §2.3.2 rewritten"),
    ("Validation set overlaps training (80 images); 36 test images have a near-copy in validation",
     "Verified with new read-only script paper/screen_invasive_field.py; reported"),
    ("'Uniform conditions' wrong for DeepWeeds", "Replaced"),
    ("Rights-holder statistic counted blank holders", "Recomputed (median 3.9%, max 21.4%); 284 blank reported"),
    ("Unreported tuned/significance analyses in the repository", "Not part of this paper; must be labelled or "
     "removed from the released code"),
    ("RQ3 criteria not decidable", "Explicit rules: Spearman threshold, interval-based direction, best classifier "
     "by mean Δ; each reported separately"),
    ("Backbone ranking needs paired differences", "Paired bootstrap vs best backbone added to the pending analysis"),
    ("§2.2.2 too long; literature claim in Methods; duplicated versions", "Composition moved to Table S2; claim "
     "and duplicate removed"),
])
table("Round 3: accept after minor revision", [
    ("Table 1 / Fig. 2 not cited in text", "Citation added"),
    ("Spearman threshold 0.886 excludes the critical value 0.8857", "Rewritten as ρ > 0.83 (Σd² ≤ 4, P = 0.033)"),
    ("'Random subset' contradicts completion-order selection", "'Approximately random'"),
    ("Ambiguous preliminary-runs sentence", "Reworded"),
    ("'Not interpreted' vs 'no effect' category", "'Reported as no detectable effect'"),
    ("Sensitivity set not specified", "91 test images (86 near-copies, 6 survey images, overlapping)"),
    ("Screen timing; Fig. 1 wording for criterion (ii)", "Both fixed"),
])
doc.add_heading("Still to do before submission (needs the author)", 2)
doc.add_paragraph("Done after round 3: DeepWeeds licence confirmed (Apache License 2.0; caption updated); repository URL "
                  "inserted; source datasets cited with GBIF DOIs; statistical and sensitivity analyses run "
                  "(paper/analysis_stats.py, paper/screen_dw9.py; tables in Statistical_Analysis.docx) and §2.6.2 "
                  "rewritten in the past tense.")
for s in ["Register the GBIF derived-dataset DOI (paper/gbif_derived_dataset_sources.csv) and insert it.",
          "Label or remove paper/sig/ and paper/tuned/ in the released code.",
          "Limitations (single split, default classifiers, label noise, 224-px input) belong in the Discussion."]:
    doc.add_paragraph(s, style="List Bullet")
out = f"{ROOT}/paper/Methods_Review_Log.docx"
doc.save(out); print("saved", out)
