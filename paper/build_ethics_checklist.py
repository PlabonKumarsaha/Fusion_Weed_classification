"""
Torrens HDR secondary-data ethics checklist, with an assessment note under every item for the two datasets of the
thesis (DeepWeeds and GBIF-Weeds). The boxes are NOT ticked: the checklist is the candidate's own self-assessment.
The original file in ~/Downloads is only read. Text broken by the PDF-to-Word conversion ("iden;fied",
"Considera0ons") is repaired.

Numbers about GBIF-Weeds are computed from weeds/gbif_weeds3k/manifest.csv. Facts about DeepWeeds are from Olsen et
al. (2019) and the DeepWeeds GitHub page (checked 18 Nov 2026: "The source code, images and annotations are licensed
under CC BY 4.0 license"; eight Queensland sites).

    paper/.docenv/bin/python paper/build_ethics_checklist.py  ->  paper/Ethics_Checklist_Assessment.docx
"""
import os, re, csv, copy, collections
from docx import Document
from docx.shared import Pt, RGBColor, Cm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser("~/Downloads/Torrens_HDR_Secondary_Data_Ethics_Checklist.docx")

rows = list(csv.DictReader(open(f"{ROOT}/weeds/gbif_weeds3k/manifest.csv")))
N = len(rows)
lic = collections.Counter("CC0" if "zero" in r["license"] else "CC BY-NC" if "by-nc" in r["license"] else "CC BY"
                          for r in rows)
assert sum(lic.values()) == N and set(lic) == {"CC0", "CC BY", "CC BY-NC"}
n_holders = len({r["rights_holder"] for r in rows})
n_sets = len({r["dataset"] for r in rows})
n_cty = len({r["country"] for r in rows if r["country"].strip()})
host = collections.Counter(r["url"].split("/")[2] for r in rows)
n_inat = host["inaturalist-open-data.s3.amazonaws.com"]
assert all(set(r) >= {"occurrence", "country", "license", "rights_holder"} for r in rows[:1])
assert not any(k in rows[0] for k in ("decimalLatitude", "lat", "latitude"))      # no coordinates are kept
OLD = [f for f in ("data/gbif_649_manifest.csv", "data/gbif_living_manifest.csv") if os.path.exists(f"{ROOT}/{f}")]
n_old = sum(sum(1 for _ in open(f"{ROOT}/{f}")) - 1 for f in OLD)

pc = lambda k: f"{lic[k]:,} ({100 * lic[k] / N:.0f}%)"
DW, GW = "DeepWeeds", "GBIF-Weeds"
YOU = "For you to decide (with your supervisor)."
# (status for DeepWeeds, status for GBIF-Weeds, note); keyed by the first words of the checklist item
A = {
 "I know who originally": ("Yes", "Yes",
   f"{DW}: Olsen et al. (2019), at eight rangeland sites in Queensland. {GW}: {n_holders:,} citizen-science "
   f"photographers, mainly through iNaturalist ({n_inat:,} images), Observation.org and Pl@ntNet, published on GBIF by "
   f"{n_sets} datasets."),
 "I understand why": ("Yes", "Yes",
   f"{DW}: to train deep learning models to classify weed species. {GW}: to record where species occur "
   "(biodiversity recording); the records are published openly on GBIF for reuse."),
 "I can explain how": ("Yes", "Yes",
   f"{DW}: same purpose (weed classification). {GW}: different purpose (classification instead of recording), but the "
   "open licences chosen by the photographers allow this reuse."),
 "I have identified the data": ("Yes", "Yes",
   f"{DW}: owners and custodians are the authors (GitHub AlexOlsen/DeepWeeds). {GW}: each photographer owns the "
   "copyright of their photo (the rights holder is listed per image); the custodians are the publishing platforms and GBIF."),
 "Participants consented": ("Not applicable", "Yes, through the licence",
   f"No human participants in either dataset; the images show plants. {GW}: each photographer released the photo "
   "under an open Creative Commons licence, which permits reuse in research."),
 "I have reviewed the original consent": ("Yes", "Partly",
   f"{DW}: licence read on the GitHub page (CC BY 4.0). {GW}: the licence of every image was checked when it was "
   "downloaded (only CC0, CC BY 4.0 and CC BY-NC 4.0 were accepted). To do: read the terms of use of GBIF, iNaturalist, "
   "Observation.org and Pl@ntNet."),
 "The proposed use is consistent": ("Yes", "Yes",
   f"Non-commercial thesis research. {GW}: {pc('CC BY-NC')} images are CC BY-NC (non-commercial use only), "
   f"{pc('CC BY')} CC BY (credit required) and {pc('CC0')} CC0."),
 "I have sought advice": ("Not needed", "Not needed",
   "The licences state the permitted use clearly. Tick only if you also want written confirmation."),
 "The dataset is appropriately": ("Yes", "Partly",
   f"{DW}: contains no personal information. {GW}: the photos are of plants, and the image list keeps only the country "
   "(no coordinates). It does keep the name or username of every photographer, which is needed for credit. Not done: "
   "the photos have not been checked for people or houses that appear by chance."),
 "I have assessed risks": ("Yes", "Yes",
   f"{GW}: a photographer can be identified from the rights holder or the occurrence key, but only as the public author "
   "of a photo they chose to publish under their name. Risk is low. Locations are not used."),
 "Data access is restricted": ("Not applicable", "Partly",
   f"{DW} is a public dataset. {GW}: the images and the image list are only on your computer, and the weeds/ folder is "
   f"excluded from git. To do: two older image lists with photographer names ({', '.join(OLD)}; {n_old:,} rows; not "
   "used in the thesis) are in the GitHub repository. Remove them if the repository is public."),
 "Names and identifiers": ("Yes", "Not yet",
   f"{GW}: names are kept for attribution. To do: leave the rights-holder column out of anything you share, and give "
   "credit through the GBIF derived-dataset DOI (see Section 7)."),
 "Re-identification is unlikely": ("Yes", "Yes",
   "No human subjects. Photographers are already publicly named on GBIF by their own choice."),
 "I have independently assessed": ("Yes", "Yes",
   "The fields of the image list were checked (18 Nov 2026): occurrence key, country, licence, rights holder, dataset "
   "and image URL; no coordinates or other personal data."),
 "The content is publicly": ("Yes", "Yes", "Both datasets are freely available online."),
 "Terms and conditions": ("Yes", "Not yet",
   f"{GW}: the GBIF data user agreement requires the data to be cited with a DOI. Because the images were retrieved "
   "through the GBIF search service, this means registering a derived dataset on GBIF.org (only you can do this). The "
   "list of source datasets for it (paper/gbif_derived_dataset_sources.csv) is out of date and must be rebuilt for "
   f"{GW}."),
 "Use of quotations": ("Not applicable", "Not applicable", "No text or quotations are used; only images."),
 "The research is unlikely": ("Yes", "Yes", "No human participants; images of plants."),
 "Potential community": ("Yes", "Yes",
   "The aim, better identification of weeds, supports weed management. No model is deployed in this research."),
 "Cultural sensitivities": ("Partly", "Yes",
   f"{DW}: the sites are in northern Queensland. To do: add one sentence on whether any site is on Indigenous land or "
   f"involves cultural considerations. {GW}: species occurrence photos only; no cultural or traditional knowledge content."),
 "Permission from the data": ("Yes, through the licence", "Yes, through the licence",
   "Open licences grant permission without a separate request (DeepWeeds CC BY 4.0; GBIF-Weeds per-image CC licences "
   "and the GBIF data user agreement)."),
 "Data-sharing conditions": ("Yes", "Yes",
   f"{DW}: give credit (cite Olsen et al., 2019). {GW}: cite the GBIF DOI; do not share the images for commercial use "
   "(CC BY-NC); keep the licence and credit with any image you share."),
 "Copyright and IP": ("Yes", "Yes",
   "Figures show only DeepWeeds images (CC BY 4.0, credited) and CC0 GBIF images."),
 "I have determined whether": ("For you", "For you",
   "The National Statement on Ethical Conduct in Human Research allows institutions to exempt research that uses only "
   "existing, non-identifiable data from ethics review. Neither dataset has human participants. Whether this applies "
   "at Torrens is a decision for your supervisor or the HREC."),
 "I have consulted my supervisor": ("For you", "For you", YOU),
 "I have sought HREC": ("For you", "For you", YOU),
 "I am confident": ("For you", "For you",
   "Tick after the open items above are done (GBIF DOI, older image lists, terms of use, cultural sentence) and your "
   "supervisor agrees."),
}

doc = Document(SRC)


def repair(p):
    """Undo the PDF-to-Word ligature damage: 'iden;fied' -> 'identified', 'Considera0ons' -> 'Considerations'."""
    for r in p.runs:
        t = r.text.replace("ﬁ", "fi").replace("ﬀ", "ff").replace("ﬂ", "fl")
        t = re.sub(r"(?<=[A-Za-z]);(?=[A-Za-z])", "ti", t)
        t = re.sub(r"(?<=[a-z])0(?=[a-z])", "ti", t)
        if t != r.text: r.text = t


for p in doc.paragraphs: repair(p)
used = set()
for p in list(doc.paragraphs):
    if p.style.name != "List Paragraph" or not p.text.strip(): continue
    key = next((k for k in A if p.text.startswith(k)), None)
    assert key, "no assessment for: " + p.text
    used.add(key); s_dw, s_gw, note = A[key]
    new = copy.deepcopy(p._p)                                    # same indentation, without the checkbox
    p._p.addnext(new)
    from docx.text.paragraph import Paragraph
    q = Paragraph(new, p._parent)
    pPr = new.pPr
    if pPr is not None and pPr.numPr is not None: pPr.remove(pPr.numPr)
    for r in list(q.runs): r._r.getparent().remove(r._r)
    q.paragraph_format.left_indent = Cm(1.71); q.paragraph_format.first_line_indent = Cm(0)
    q.paragraph_format.line_spacing = 1.0; q.paragraph_format.space_before = Pt(2); q.paragraph_format.space_after = Pt(6)
    for text, bold in ((f"{DW}: {s_dw}. {GW}: {s_gw}. ", True), (note, False)):
        r = q.add_run(text); r.bold = bold; r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
assert used == set(A), set(A) - used

body = "\n".join(p.text for p in doc.paragraphs)
assert ";" not in "".join(re.findall(r"[A-Za-z];[A-Za-z]", body)) and "Considerations" in body
out = f"{ROOT}/paper/Ethics_Checklist_Assessment.docx"
doc.save(out); print("saved", out, "| items", len(used))
