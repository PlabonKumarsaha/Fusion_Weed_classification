"""
Results section written into the user's document (paper/Methodology_and_Results_GBIF_Weeds.docx, which is
"Methologology and Results (1).docx" with the GBIF values replaced; made by build_methods_results_gbif_update.py).
The text is that of Results_Draft_v3 (build_results_draft_v3.py), adapted to the document: the dataset is called
"DeepWeeds", the results tables are numbered from Table 6 (the methodology of the document has Tables 1-5; the
classifier abbreviations are in its Table 5), the classifier tables have the layout of the document's own tables
(networks as rows, classifiers as columns), and the four references are added to the document's reference list.
The empty placeholder of the Results part (introductory sentence and the "4.1 Evaluation measures" heading) is replaced;
everything else in the document is unchanged.

Every number is read from paper/stats/results_final.json (GBIF-Weeds = results_hd_gbif_weeds3k, class-weighted;
DeepWeeds = results_hd_dw9, unweighted). Statements about the pattern of the results are guarded by assert.

    paper/.docenv/bin/python paper/build_results_into_methods_doc.py  ->  paper/Methodology_and_Results_Draft.docx
"""
import os, re, json, datetime
from types import SimpleNamespace as NS
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(f"{ROOT}/paper/stats/results_final.json"))
BB = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
      "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
CN = {"XGBoost": "XGB", "GradBoost": "GB", "Bagging": "bagging"}   # abbreviations of Table 5 of the document
FULL = {"SVM": "support vector machine (SVM)", "RF": "random forest (RF)", "HGB": "histogram gradient boosting (HGB)",
        "XGBoost": "extreme gradient boosting (XGB)", "LR": "logistic regression (LR)",
        "LDA": "linear discriminant analysis (LDA)", "GradBoost": "gradient boosting (GB)",
        "kNN": "k-nearest neighbours (kNN)", "NB": "naive Bayes (NB)", "Bagging": "bagging", "DT": "decision tree (DT)",
        "AdaBoost": "AdaBoost"}
ALPHA = 0.05
# grasses (family Poaceae) among the GBIF-Weeds species
POACEAE = {"cynodon_dactylon", "echinochloa_crus-galli", "echinochloa_colona", "eleusine_indica", "sorghum_halepense",
           "imperata_cylindrica", "digitaria_sanguinalis", "avena_fatua", "paspalum_conjugatum",
           "rottboellia_cochinchinensis"}
# the eight DeepWeeds species as classes of GBIF-Weeds (Methodology, Section 3.1), and the DeepWeeds class names
DW8 = ["ziziphus_mauritiana", "lantana_camara", "parkinsonia_aculeata", "parthenium_hysterophorus",
       "vachellia_nilotica", "cryptostegia_grandiflora", "chromolaena_odorata", "stachytarpheta"]
DWN = {"chinee_apple": "Chinee apple", "lantana": "Lantana", "negative": "the negative class",
       "parkinsonia": "Parkinsonia", "parthenium": "Parthenium", "prickly_acacia": "Prickly acacia",
       "rubber_vine": "Rubber vine", "siam_weed": "Siam weed", "snake_weed": "Snake weed"}
PEND = "–"
NUM = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
       10: "ten", 11: "eleven", 12: "twelve"}

GW, DW = S["gbif_weeds"]["backbones"], S["deepweeds"]["backbones"]
assert GW and len(DW) == 6, "GBIF-Weeds needs at least one finished network and DeepWeeds all six"
assert all(r["class_weighted"] for r in GW.values()) and not any(r["class_weighted"] for r in DW.values())


def sp(c):
    """Class folder name -> italic species name."""
    return "*Stachytarpheta* spp." if c == "stachytarpheta" else "*" + c.replace("_", " ").capitalize() + "*"


def pc(x): return f"{100 * x:.2f}"
def sg(x): return f"{'+' if x >= 0 else '−'}{abs(x):.2f}"
def rng(v, f="{:.2f}"): return f.format(min(v)) + " to " + f.format(max(v))
def mean(v): v = list(v); return sum(v) / len(v)
def join(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
def cn(c): return CN.get(c, c)
def cnt(k, n): return "all " + NUM[n] if k == n else f"{NUM[k]} of the {NUM[n]}"


def facts(B):
    """Numbers of one dataset that the text uses."""
    f = NS(B=B, done=[b for b in BB if b in B], todo=[BB[b] for b in BB if b not in B])
    f.nb = len(f.done)
    f.acc = {b: B[b]["E2E"]["acc"] for b in f.done}
    f.f1 = {b: B[b]["E2E"]["macro_f1"] for b in f.done}
    f.order = sorted(f.done, key=f.acc.get, reverse=True)
    f.top, f.low = f.order[0], f.order[-1]
    f.n_test = B[f.top]["n_test"]
    f.gap = [100 * f.acc[b] - 100 * f.f1[b] for b in f.done]
    f.delta = {c: [100 * B[b][c]["delta"] for b in f.done] for c in H12}
    f.mgain = {c: mean(f.delta[c]) for c in H12}
    f.rank = sorted(H12, key=f.mgain.get, reverse=True)
    f.bestacc = {b: max(B[b][c]["acc"] for c in H12) for b in f.done}
    f.best = {b: [c for c in H12 if B[b][c]["acc"] == f.bestacc[b]] for b in f.done}   # more than one if tied
    f.bgain = {b: 100 * (f.bestacc[b] - f.acc[b]) for b in f.done}
    f.up = lambda b, c: B[b][c]["p_holm"] < ALPHA and B[b][c]["delta"] > 0
    f.down = lambda b, c: B[b][c]["p_holm"] < ALPHA and B[b][c]["delta"] < 0
    f.n_up = sum(f.up(b, c) for b in f.done for c in H12)
    f.n_down = sum(f.down(b, c) for b in f.done for c in H12)
    f.nsig = {b: sum(f.up(b, c) for c in H12) for b in f.done}
    f.bh = max(f.done, key=f.bestacc.get)                       # network of the most accurate hybrid model
    return f


G, D = facts(GW), facts(DW)
assert S["gbif_weeds"]["n_comparisons"] == 12 * G.nb and S["deepweeds"]["n_comparisons"] == 12 * D.nb


def best_list(f):
    return join([f"{BB[b]} ({join([cn(c) for c in f.best[b]])}, {pc(f.bestacc[b])}%)" for b in f.done])


def best_overall(f):
    b, c = f.bh, f.best[f.bh][0]
    return (f"The highest accuracy overall was {pc(f.bestacc[b])}% (macro-F1 {f.B[b][c]['macro_f1']:.3f}), for {BB[b]} "
            f"with the {cn(c)} classifier, compared with {pc(f.acc[b])}% (macro-F1 {f.f1[b]:.3f}) for the E2E {BB[b]}"), f.up(b, c)


# ---------------------------------------------------------------- document helpers (as in the Methodology builder)
BASE = f"{ROOT}/paper/Methodology_and_Results_GBIF_Weeds.docx"
doc = Document(BASE)
PARS = doc.paragraphs
# the Results part ends with: intro sentence (wrongly in Heading 2 style), empty line, "4.1 Evaluation measures", empty
# line, "References"; the four placeholders are removed and the new section is put before "References"
iref = [k for k, q in enumerate(PARS) if q.text.strip() == "References"]
assert len(iref) == 1, iref
ANCHOR = PARS[iref[0]]
OLD = PARS[iref[0] - 4: iref[0]]
assert OLD[0].text.startswith("This section first defines") and OLD[2].text.strip() == "4.1 Evaluation measures", \
    [q.text[:40] for q in OLD]
assert not OLD[1].text.strip() and not OLD[3].text.strip()
for q in OLD: q._p.getparent().remove(q._p)
XBODY = doc.element.body
N0 = len(XBODY)                                                 # new elements are appended after this position
TN = [5]                                                       # Tables 1-5 are in the methodology of the document
FONT = "Times New Roman"


def runs(p, text, size=None):
    """**bold**, *italic*, ==highlighted==."""
    text = text.replace("spp..", "spp.")                         # a species name ending in "spp." at the end of a sentence
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|==.+?==)", text):
        if not part: continue
        mark = part[:1] in "*=" and len(part) > 2 and part[-1] == part[0]
        r = p.add_run(part.strip("*=") if mark else part)
        r.bold, r.italic = mark and part.startswith("**"), mark and part.startswith("*") and not part.startswith("**")
        if mark and part.startswith("=="): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        r.font.name = FONT; r.font.size = Pt(size or 12)


def P(text, size=None, after=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); runs(p, text, size); return p


def H(text, level): doc.add_heading(text, level)


def borders(t):
    """Single lines around and inside the table (the document has no 'Table Grid' style)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tblPr = t._tbl.tblPr; b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "000000")
        b.append(e)
    tblPr.append(b)


def caption(text):
    TN[0] += 1
    p = P(f"**Table {TN[0]}.** {text}", size=10, after=4)
    p.paragraph_format.keep_with_next = True; p.paragraph_format.line_spacing = 1.15


def table(header, rows, widths, note=None, size=9.5, centre_from=1):
    t = doc.add_table(rows=1, cols=len(header)); borders(t); t.autofit = False
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            if v.startswith("**"):                              # bold cell; a trailing * is the significance mark
                rr = cells[j].paragraphs[0].add_run(v.replace("**", "")); rr.bold = True; rr.font.name = FONT
            else: runs(cells[j].paragraphs[0], v)               # italic species names; a single * stays as it is
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                if j >= centre_from: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs: r.font.size = Pt(size); r.font.name = FONT
    if note:
        p = P(note, size=9, after=10); p.paragraph_format.line_spacing = 1.0
    else: doc.add_paragraph()


SHORT = {"XGBoost": "XGB", "Bagging": "Bag", "GradBoost": "GB", "AdaBoost": "Ada"}   # column labels of the document


def matrix(f, label):
    """Networks as rows, E2E + 12 classifiers as columns (as in the document's own tables), plus a mean-gain row."""
    B = f.B
    caption(f"Test accuracy (%) of the E2E models and the hybrid models on {label}.")
    rows = []
    for b in BB:
        vals = [B[b]["E2E"]["acc"]] + [B[b][c]["acc"] for c in H12]
        best = max(pc(v) for v in vals)
        row = [BB[b]]
        for j, v in enumerate(vals):
            t = pc(v) + ("*" if j and B[b][H12[j - 1]]["p_holm"] < ALPHA else "")
            row.append(f"**{t}**" if pc(v) == best else t)
        rows.append(row)
    rows.append(["Mean gain", "–"] + [sg(f.mgain[c]) for c in H12])
    table(["Model", "E2E"] + [SHORT.get(c, c) for c in H12], rows, [2.6] + [1.12] * 13, size=8,
          note="Bold = most accurate model of the network. An asterisk marks a significant difference from the E2E model "
               f"of the same network (exact McNemar test, Holm-adjusted p < {ALPHA}). Mean gain = mean difference from "
               "the E2E model over the six networks, in percentage points. Abbreviations as in Table 5.")


T_E2E, T_REC, T_GW, T_DW = 6, 7, 8, 9                           # table numbers used in the text (checked at the end)

# ---------------------------------------------------------------- 4
P("This section first defines the evaluation measures (Section 4.1). It then reports the accuracy of the fine-tuned "
  "CNNs when they classify the images themselves (Section 4.2), compares the hybrid models with these end-to-end (E2E) "
  "models (Section 4.3), and examines whether the findings are the same on DeepWeeds and GBIF-Weeds (Section 4.4).")

# ---------------------------------------------------------------- 4.1
H("4.1. Evaluation measures", 2)
P(f"All models of a dataset were evaluated on its test set, which was not used for training or for choosing the best "
  f"epoch: {G.n_test:,} images for GBIF-Weeds and {D.n_test:,} images for DeepWeeds (Section 3.1.2). Two measures "
  "are reported. Accuracy is the percentage of test images that are assigned to the correct class. The macro-averaged "
  "F1 score (macro-F1) is the unweighted mean of the F1 scores of the classes, where the F1 score of a class is the "
  "harmonic mean of its precision and its recall. Every class therefore counts equally, whatever its number of images "
  "(Sokolova and Lapalme, 2009). Accuracy is the main measure; macro-F1 is given because the classes differ in size. "
  "The recall of a class is the percentage of its test images that are classified correctly.")
P("A hybrid model and its E2E model classify the same test images. They were therefore compared with McNemar's test "
  "(McNemar, 1947), which uses only the images that one of the two models classifies correctly and the other "
  "incorrectly, and which is recommended when each model can be trained only once (Dietterich, 1998). The exact "
  "(binomial) form of the test was used. Within each dataset, the p-values were adjusted for the number of comparisons "
  "(12 classifiers for each network) with the procedure of Holm (1979). A difference is called significant when the "
  f"adjusted p-value is below {ALPHA}.")

# ---------------------------------------------------------------- 4.2
H("4.2. End-to-end models", 2)
assert min(G.gap) > 0 and sorted(G.done, key=G.f1.get, reverse=True) == G.order
P(f"Table {T_E2E} gives the test accuracy and macro-F1 of the fine-tuned CNNs. On GBIF-Weeds, the accuracy ranged from "
  f"{pc(G.acc[G.low])}% ({BB[G.low]}) to {pc(G.acc[G.top])}% ({BB[G.top]}). From the most to the least accurate, the "
  f"order was {join([BB[b] for b in G.order])}. The macro-F1 ranged from {G.f1[G.low]:.3f} to {G.f1[G.top]:.3f} and "
  f"gave the same order. For every network, the macro-F1 was lower than the accuracy (by {rng(G.gap, '{:.1f}')} points "
  f"when both are written as percentages), because the classes were not classified equally well (Table {T_REC}).")
if G.todo: P(f"==Pending: {join(G.todo)} on GBIF-Weeds.==", size=10)

# DeepWeeds: classes of the most accurate E2E model
r = DW[D.top]; cl, sup, rec = r["classes"], r["support"], r["E2E"]["recall"]
assert set(cl) == set(DWN) and min(D.gap) > 0
K = len(cl); lo = min(range(K), key=lambda i: rec[i]); hi = [i for i in range(K) if f"{100 * rec[i]:.1f}" == f"{100 * max(rec):.1f}"]   # ties at one decimal
cm = r["E2E"]["confusion"]
n_err, ei, ej = max((cm[i][j], i, j) for i in range(K) for j in range(K) if i != j)
P(f"On DeepWeeds, the accuracy was higher and the networks were closer to each other: from {pc(D.acc[D.low])}% "
  f"({BB[D.low]}) to {pc(D.acc[D.top])}% ({BB[D.top]}), in the order {join([BB[b] for b in D.order])}. The macro-F1 "
  f"ranged from {min(D.f1.values()):.3f} to {max(D.f1.values()):.3f} and was again lower than the accuracy for every "
  f"network (by {rng(D.gap, '{:.1f}')} points). For {BB[D.top]}, the recall of the classes ranged from "
  f"{100 * rec[lo]:.1f}% ({DWN[cl[lo]]}) to {100 * max(rec):.1f}% ({join([DWN[cl[i]] for i in hi])}), and the most "
  f"frequent error was {DWN[cl[ei]]} classified as {DWN[cl[ej]]} ({n_err} of its {sup[ei]} test images).")
assert 100 * (D.acc[D.top] - D.acc[D.low]) < 100 * (G.acc[G.top] - G.acc[G.low]) and min(D.acc.values()) > max(G.acc.values())

caption("Test accuracy (%) and macro-F1 of the end-to-end (E2E) models.")
rows = []
for b, name in BB.items():
    g = [pc(G.acc[b]), f"{G.f1[b]:.3f}"] if b in GW else [PEND, PEND]
    rows.append([name] + g + [pc(D.acc[b]), f"{D.f1[b]:.3f}"])
table(["Model", "GBIF-Weeds accuracy", "GBIF-Weeds macro-F1", "DeepWeeds accuracy", "DeepWeeds macro-F1"], rows,
      [3.6, 3.1, 3.1, 3.1, 3.1],
      note=f"GBIF-Weeds: 26 classes, {G.n_test:,} test images. DeepWeeds: nine classes, {D.n_test:,} test images."
           + (f" {PEND} = training not finished." if G.todo else ""))

# GBIF-Weeds: species of the most accurate E2E model
r = GW[G.top]; cl, sup, rec = r["classes"], r["support"], r["E2E"]["recall"]
K = len(cl); idx = sorted(range(K), key=lambda i: rec[i])
M = 8                                                           # the eight species with the lowest recall
top_g = [i for i in reversed(idx) if f"{100 * rec[i]:.1f}" == f"{100 * rec[idx[-1]]:.1f}"]   # ties at one decimal
low_g = [i for i in idx[:M] if cl[i] in POACEAE]; low_o = [i for i in idx[:M] if cl[i] not in POACEAE]
assert len(low_g) >= 6 and len(low_g) > len(low_o)
assert all(c in cl for c in DW8), [c for c in DW8 if c not in cl]
dw8 = [100 * rec[cl.index(c)] for c in DW8]
cm = r["E2E"]["confusion"]
pairs = sorted(((cm[i][j], i, j) for i in range(K) for j in range(K) if i != j), reverse=True)[:4]
assert all(cl[i] in POACEAE and cl[j] in POACEAE for _, i, j in pairs[:3]), pairs
assert sup[idx[0]] == min(sup)
P(f"Table {T_REC} gives the recall of each GBIF-Weeds species for {BB[G.top]}, the most accurate E2E model on this "
  f"dataset. The recall ranged from {100 * rec[idx[0]]:.1f}% for {sp(cl[idx[0]])}, the smallest class ({sup[idx[0]]} "
  f"test images), to {100 * rec[idx[-1]]:.1f}% for {join([sp(cl[i]) for i in top_g])}. {NUM[len(low_g)].capitalize()} of the "
  f"{NUM[M]} species with the lowest recall were grasses ({join([sp(cl[i]) for i in low_g])}); the "
  f"{'exception was' if len(low_o) == 1 else 'exceptions were'} {join([sp(cl[i]) for i in low_o])}. The most frequent "
  "errors were between grass species: "
  + "; ".join(f"{100 * n / sup[i]:.1f}% of the test images of {sp(cl[i])} were classified as {sp(cl[j])}"
              for n, i, j in pairs[:3]) + f". The eight species that are also in DeepWeeds had a recall of "
  f"{rng(dw8, '{:.1f}')}%.")

c_top = G.best[G.top][0]
caption(f"Recall (%) of each GBIF-Weeds species for {BB[G.top]}: E2E model and hybrid model with the {cn(c_top)} "
        "classifier. The species are ordered by the recall of the E2E model.")
table(["Species", "Test images", "E2E", f"Hybrid ({cn(c_top)})"],
      [[sp(cl[i]), f"{sup[i]:,}", f"{100 * rec[i]:.1f}", f"{100 * r[c_top]['recall'][i]:.1f}"] for i in reversed(idx)],
      [6.0, 2.6, 2.6, 3.2], size=9)

# ---------------------------------------------------------------- 4.3
H("4.3. Hybrid models compared with the end-to-end models", 2)
H("4.3.1. GBIF-Weeds", 3)
assert all(G.bgain[b] > 0 for b in G.done)
txt, s_ = best_overall(G); assert s_
P(f"Table {T_GW} gives the test accuracy of the {12 * G.nb} hybrid models on GBIF-Weeds, next to the E2E models. For "
  f"{cnt(G.nb, G.nb)} networks, the most accurate model was a hybrid model: {best_list(G)}. {txt}.")

always = [c for c in G.rank if all(d > 0 for d in G.delta[c])]
assert always[:1] == ["SVM"] and G.rank[0] == "SVM" and all(G.up(b, "SVM") for b in G.done)
others = [c for c in always if c != "SVM"]
mixed = [c for c in G.rank if c not in always and G.mgain[c] > 0]
txt = (f"The classifiers differed clearly. The {FULL['SVM']} was more accurate than the E2E model on {cnt(G.nb, G.nb)} "
       f"networks, by {rng(G.delta['SVM'])} percentage points (mean {G.mgain['SVM']:.2f}), and every one of these "
       "differences was significant. ")
if others:
    txt += (f"The {join([FULL[c] for c in others])} {'was' if len(others) == 1 else 'were'} also more accurate on "
            f"{cnt(G.nb, G.nb)} networks ("
            + "; ".join(f"{cn(c)}: {rng(G.delta[c])} points, significant on {NUM[sum(G.up(b, c) for b in G.done)]}"
                        for c in others) + "). ")
if mixed:
    txt += (f"{join([cn(c) for c in mixed])} gave a higher accuracy on average (mean gains of "
            f"{rng([G.mgain[c] for c in mixed])} points), but not on every network. ")
P(txt.strip())

neg = [c for c in G.rank if G.mgain[c] <= 0]
assert set(neg) == {"NB", "Bagging", "DT", "AdaBoost"}, neg
assert all(G.down(b, c) for b in G.done for c in ("DT", "AdaBoost"))
P(f"Four classifiers did not improve on the E2E models. Naive Bayes was close to them ({sg(min(G.delta['NB']))} to "
  f"{sg(max(G.delta['NB']))} points). Bagging was lower on {NUM[sum(d < 0 for d in G.delta['Bagging'])]} networks "
  f"(mean {sg(G.mgain['Bagging'])} points; significant on {NUM[sum(G.down(b, 'Bagging') for b in G.done)]}). The single "
  f"decision tree and AdaBoost were significantly lower on every network, by {rng([-d for d in G.delta['DT']])} points "
  f"and by {rng([-d for d in G.delta['AdaBoost']])} points.")

spread = 100 * (G.acc[G.top] - G.acc[G.low])
assert spread > max(G.bgain.values())
smin, smax = min(G.nsig, key=G.nsig.get), max(G.nsig, key=G.nsig.get)
P(f"In total, {G.n_up} of the {12 * G.nb} hybrid models were significantly more accurate than their E2E model, "
  f"{G.n_down} were significantly less accurate, and {12 * G.nb - G.n_up - G.n_down} did not differ significantly. The "
  f"number of significantly better hybrid models ranged from {NUM[G.nsig[smin]]} ({BB[smin]}) to {NUM[G.nsig[smax]]} "
  f"({BB[smax]}). The gains were small compared with the differences between networks: the best hybrid model of a "
  f"network was {rng(G.bgain.values())} points above its E2E model, whereas the E2E accuracies of the networks "
  f"differed by up to {spread:.2f} points (Table {T_E2E}).")

# gains by class size (cl, sup still refer to GBIF-Weeds)
small = [i for i in range(K) if sup[i] < 300]; large = [i for i in range(K) if sup[i] >= 300]


def rchg(b, c, ids):
    return mean([100 * (GW[b][c]["recall"][i] - GW[b]["E2E"]["recall"][i]) for i in ids])


sv_l, sv_s = [rchg(b, "SVM", large) for b in G.done], [rchg(b, "SVM", small) for b in G.done]
rf_l, rf_s = [rchg(b, "RF", large) for b in G.done], [rchg(b, "RF", small) for b in G.done]
assert min(sv_l) > 0 and max(sv_s) < 0 and min(rf_l) > 0 and max(rf_s) < 0
f1gain = [GW[b][G.best[b][0]]["macro_f1"] - G.f1[b] for b in G.done]
assert min(f1gain) > 0
P(f"The gain was not the same for all classes. With the SVM, the mean recall of the {len(large)} classes with at "
  f"least 300 test images rose on every network (by {rng(sv_l)} points), whereas the mean recall of the "
  f"{NUM[len(small)]} smallest classes ({min(sup[i] for i in small)} to {max(sup[i] for i in small)} test images) "
  f"did not rise on any network (it fell by {rng([-x for x in sv_s])} points). With the random forest, the rise for "
  f"the larger classes was {rng(rf_l)} points and the fall for the smallest classes was {rng([-x for x in rf_s])} "
  f"points. Table {T_REC} shows this for {BB[G.top]}. The macro-F1 of the best hybrid model was nevertheless higher "
  f"than that of the E2E model on every network (by {rng(f1gain, '{:.3f}')}).")
matrix(G, "GBIF-Weeds")

# ................................................................ DeepWeeds
H("4.3.2. DeepWeeds", 3)
assert all(D.bgain[b] > 0 for b in D.done)
txt, s_ = best_overall(D)
P(f"Table {T_DW} gives the test accuracy of the {12 * D.nb} hybrid models on DeepWeeds. As on GBIF-Weeds, the most "
  f"accurate model of every network was a hybrid model: {best_list(D)}. {txt}"
  + ("; this difference was significant." if s_ else "; this difference was not significant after the adjustment."))

always = [c for c in D.rank if all(d > 0 for d in D.delta[c])]
svm_pos = sum(d > 0 for d in D.delta["SVM"])
assert not always and not any(D.up(b, "SVM") for b in D.done) and svm_pos >= D.nb - 1
P(f"The differences from the E2E models were small. The mean gain of a classifier over the {NUM[D.nb]} networks ranged "
  f"from {sg(D.mgain[D.rank[-1]])} points ({cn(D.rank[-1])}) to {sg(D.mgain[D.rank[0]])} points ({cn(D.rank[0])}), and "
  f"no classifier was more accurate than the E2E model on every network. The SVM was more accurate on {NUM[svm_pos]} "
  f"networks (by up to {max(D.delta['SVM']):.2f} points), but none of these differences was significant.")

upnet = sorted(((k, b) for b, k in D.nsig.items() if k), reverse=True)
dt_ada = sum(D.down(b, c) for b in D.done for c in ("DT", "AdaBoost"))
assert D.n_up > 0 and dt_ada > D.n_down / 2
P(f"In total, {D.n_up} of the {12 * D.nb} hybrid models were significantly more accurate than their E2E model "
  f"({join([f'{NUM[k]} for {BB[b]}' for k, b in upnet])}), {D.n_down} were significantly less accurate, and "
  f"{12 * D.nb - D.n_up - D.n_down} did not differ significantly. Of the {D.n_down} significantly less accurate "
  f"models, {dt_ada} used the single decision tree or AdaBoost.")
matrix(D, "DeepWeeds")

# ---------------------------------------------------------------- 4.4
H("4.4. Consistency between DeepWeeds and GBIF-Weeds", 2)
com = [b for b in BB if b in GW and b in DW]; nc = len(com)
if G.todo:
    P(f"==Note: {join(G.todo)} has not finished on GBIF-Weeds. The comparison below uses the {NUM[nc]} networks that "
      "are finished on both datasets and has to be checked again afterwards.==", size=10)
oG, oD = sorted(com, key=G.acc.get, reverse=True), sorted(com, key=D.acc.get, reverse=True)
sw = [k for k in range(nc) if oG[k] != oD[k]]                  # positions where the two orders differ
assert oG[0] == oD[0] and oG[-1] == oD[-1] and len(sw) == 2 and sw[1] == sw[0] + 1 and oG[sw[0]] == oD[sw[1]], (oG, oD)
P(f"The E2E models were more accurate on DeepWeeds ({rng([100 * D.acc[b] for b in com])}%), which has nine "
  f"classes, than on GBIF-Weeds ({rng([100 * G.acc[b] for b in com])}%), which has 26. The order of the networks was "
  f"almost the same. {BB[oG[0]]} was the most accurate network and {BB[oG[-1]]} the least accurate on both datasets. "
  f"In between, the order was the same except that {BB[oG[sw[0]]]} and {BB[oG[sw[1]]]} changed places: "
  f"{BB[oG[sw[0]]]} was ranked {['first', 'second', 'third', 'fourth', 'fifth'][sw[0]]} on GBIF-Weeds and "
  f"{BB[oD[sw[0]]]} on DeepWeeds.")

mg = {c: mean(100 * GW[b][c]["delta"] for b in com) for c in H12}
md = {c: mean(100 * DW[b][c]["delta"] for b in com) for c in H12}
order_c = sorted(H12, key=mg.get, reverse=True)
pos = [c for c in order_c if mg[c] > 0 and md[c] > 0]; ngb = [c for c in order_c if mg[c] < 0 and md[c] < 0]
dif = [c for c in order_c if c not in pos and c not in ngb]
assert len(pos) >= 6 and len(ngb) >= 3 and len(dif) <= 2, (pos, ngb, dif)
assert all(G.bgain[b] > 0 and D.bgain[b] > 0 for b in com)
P(f"The hybrid models changed the accuracy in the same direction on both datasets. For every network, the most "
  f"accurate model was a hybrid model on both datasets. {join([cn(c) for c in pos])} had a positive mean gain over the "
  f"E2E models on both datasets, and {join([cn(c) for c in ngb])} had a negative mean gain on both"
  + ("." if not dif else ". The exception" + (" was " if len(dif) == 1 else "s were ")
     + join([f"{cn(c)} ({sg(mg[c])} points on GBIF-Weeds, {sg(md[c])} points on DeepWeeds)" for c in dif]) + "."))

bgG, bgD = [G.bgain[b] for b in com], [D.bgain[b] for b in com]
upG, upD = sum(G.up(b, c) for b in com for c in H12), sum(D.up(b, c) for b in com for c in H12)
adG, adD = [-100 * GW[b]["AdaBoost"]["delta"] for b in com], [-100 * DW[b]["AdaBoost"]["delta"] for b in com]
assert mean(bgD) < mean(bgG) and upD < upG and min(adD) > 0 and max(adD) < min(adG)
assert all(G.up(b, "SVM") for b in com) and not any(D.up(b, "SVM") for b in com)
P(f"The size of the gains was not the same. On GBIF-Weeds, the best hybrid model of a network was {rng(bgG)} points "
  f"above its E2E model, and {upG} of the {12 * nc} hybrid models were significantly more accurate. On DeepWeeds, "
  f"for the same networks, the best hybrid model was {rng(bgD)} points above its E2E model, and {upD} of the "
  f"{12 * nc} were significantly more accurate. The SVM was significantly more accurate than the E2E model on "
  f"{cnt(nc, nc)} networks on GBIF-Weeds and on none on DeepWeeds. The losses were also smaller on DeepWeeds: "
  f"AdaBoost was {rng(adG)} points below the E2E model on GBIF-Weeds and {rng(adD)} points below it on DeepWeeds.")
P("In short, the two datasets agreed on which networks and which classifiers were better, but the gain from the "
  "hybrid models was larger and more often significant on GBIF-Weeds.")
# ---------------------------------------------------------------- 4.5 comparison with the studies listed in the document
def lit_rows():
    """Rows of the document's table 'DeepWeeds used by other researchers' (the copy in the Results part)."""
    ts = [t for t in doc.tables if [c.text.strip() for c in t.rows[0].cells] == ["Paper", "Method", "Claimed accuracy"]]
    assert ts, "literature table not found"
    return [[c.text.strip() for c in r.cells] for r in ts[-1].rows[1:]]


LIT = lit_rows()
vals = [float(v) for r in LIT for v in re.findall(r"(\d+(?:\.\d+)?)%", r[2])]
olsen = [r for r in LIT if r[0].startswith("Olsen")]; wu = [r for r in LIT if r[0].startswith("Wu")]
assert olsen and "ResNet-50 95.7%" in olsen[0][2] and wu and wu[0][2] == "97.6%" and "SVM" in wu[0][1]
lo_l, hi_l = min(vals), max(vals)
rb, rs = DW["resnet50"]["E2E"]["acc"], DW["resnet50"]["SVM"]["acc"]
bb, bc = D.bh, D.best[D.bh][0]
assert lo_l < 100 * D.bestacc[bb] < hi_l
H("4.5. Comparison with previous studies", 2)
P(f"The accuracies reported by earlier studies on DeepWeeds (table 'DeepWeeds used by other researchers') range from "
  f"{lo_l:g}% to {hi_l:g}%. The fine-tuned ResNet-50 reached {pc(rb)}% in this study, compared with 95.7% reported for "
  f"ResNet-50 by Olsen et al. (2019), and the hybrid of ResNet-50 with the SVM reached {pc(rs)}%, compared with 97.6% "
  f"reported for ResNet-50 features with an SVM by Wu et al. (2023). The most accurate model of this study, {BB[bb]} "
  f"with the {cn(bc)} classifier ({pc(D.bestacc[bb])}%), lies within the reported range, below the highest reported "
  f"value ({hi_l:g}%). These values were not obtained on the test split of this study, so they show the reported range "
  "rather than a direct comparison. The studies that used GBIF images (table 'GBIF dataset (weed classifier) used by "
  "other researchers') classified other species from other image collections, so their accuracies cannot be compared "
  "with those on GBIF-Weeds.")
P("==Note for the authors: the DeepWeeds results were obtained without class weights, whereas Section 3.1.3, the "
  "fine-tuning paragraph of Section 3.2.1, Section 3.2.4 and Table 4 of this document describe class weights for both "
  "datasets. Correct the methodology, and name this difference when the datasets are compared in the Discussion.==",
  size=10)

# ---------------------------------------------------------------- move the new section before "References"
from docx.oxml.ns import qn
NEW = [e for e in list(XBODY)[N0 - 1:] if e.tag != qn("w:sectPr")]
for e in NEW: ANCHOR._p.addprevious(e)

# ---------------------------------------------------------------- add the cited references to the document's list
import copy
REFS = [
    "Dietterich, T.G., 1998. Approximate statistical tests for comparing supervised classification learning "
    "algorithms. Neural Computation 10 (7), 1895–1923. https://doi.org/10.1162/089976698300017197",
    "Holm, S., 1979. A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6 "
    "(2), 65–70.",
    "McNemar, Q., 1947. Note on the sampling error of the difference between correlated proportions or percentages. "
    "Psychometrika 12 (2), 153–157. https://doi.org/10.1007/BF02295996",
    "Sokolova, M., Lapalme, G., 2009. A systematic analysis of performance measures for classification tasks. "
    "Information Processing & Management 45 (4), 427–437. https://doi.org/10.1016/j.ipm.2009.03.002",
]
TEXT = "\n".join(q.text for q in doc.paragraphs)
pars = doc.paragraphs
k0 = [k for k, q in enumerate(pars) if q._p is ANCHOR._p][0]
reflist = [q for q in pars[k0 + 1:] if q.text.strip()]
assert reflist and reflist[0].text.startswith("Affouard")
for ref in REFS:
    name, year = ref.split(",")[0], re.search(r"(19|20)\d\d", ref).group(0)
    assert re.search(name + r"[^;()]{0,40}?\(?" + year, TEXT), "not cited: " + name
    assert not any(q.text.startswith(ref[:20]) for q in reflist), "already listed: " + name
    after = next(q for q in reflist if q.text.lower() > ref.lower())       # first entry that sorts after it
    new = copy.deepcopy(after._p); after._p.addprevious(new)
    from docx.text.paragraph import Paragraph
    q = Paragraph(new, after._parent); rs = q.runs
    rs[0].text = ref
    for r in rs[1:]: r._r.getparent().remove(r._r)
    reflist = [x for x in doc.paragraphs[k0 + 1:] if x.text.strip()]
for w in ("Olsen, A.", "Wu, Y."): assert any(q.text.startswith(w) for q in reflist), w

assert TN[0] == T_DW, TN
TEXT = "\n".join(q.text for q in doc.paragraphs)
out = f"{ROOT}/paper/Methodology_and_Results_Draft.docx"
doc.save(out); print("saved", out, "| results tables", T_E2E, "to", TN[0])
