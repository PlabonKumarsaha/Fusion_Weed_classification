"""
First draft of the paper's Results section (Section 4), written to follow Methodology_Paper_v8.docx (Tables 1-6,
Figs. 1-4, same terms: end-to-end (E2E) model, hybrid model, output layers).

Every number in the text and tables is read from paper/stats/results_final.json, which results_stats_final.py computes
from the stored test predictions. Statements about the pattern of the results are guarded by assert, so the build stops
if a later result (for example RegNetY-32GF) no longer supports a sentence. Parts whose runs have not finished are
written as highlighted "pending" notes; nothing is filled in from older experiments.

    .venv/bin/python paper/results_stats_final.py
    paper/.docenv/bin/python paper/build_results_draft_v1.py   ->  paper/Results_Draft_v1.docx
"""
import os, re, json, datetime
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(f"{ROOT}/paper/stats/results_final.json"))
BB = {"mobilenet_v2": "MobileNetV2", "resnet50": "ResNet-50", "densenet201": "DenseNet-201", "vgg16": "VGG16",
      "vgg19": "VGG19", "regnet_y_32gf": "RegNetY-32GF"}
H12 = ["SVM", "LR", "HGB", "kNN", "RF", "XGBoost", "LDA", "Bagging", "GradBoost", "AdaBoost", "DT", "NB"]
CN = {"XGBoost": "XGB", "GradBoost": "GB"}                     # abbreviations of Table 6 of the Methodology
FULL = {"SVM": "support vector machine (SVM)", "RF": "random forest (RF)", "HGB": "histogram gradient boosting (HGB)",
        "XGBoost": "extreme gradient boosting (XGB)", "LR": "logistic regression (LR)",
        "LDA": "linear discriminant analysis (LDA)", "GradBoost": "gradient boosting (GB)",
        "kNN": "k-nearest neighbours (kNN)", "NB": "naive Bayes (NB)", "Bagging": "bagging", "DT": "decision tree (DT)",
        "AdaBoost": "AdaBoost"}
N_TEST_DW = 3509                                               # DeepWeeds-9 test images (Methodology, Section 3.1.2)
ALPHA = 0.05
# grasses (family Poaceae) among the GBIF-Weeds species
POACEAE = {"cynodon_dactylon", "echinochloa_crus-galli", "echinochloa_colona", "eleusine_indica", "sorghum_halepense",
           "imperata_cylindrica", "digitaria_sanguinalis", "avena_fatua", "paspalum_conjugatum",
           "rottboellia_cochinchinensis"}
PEND = "–"

GW, DW = S["gbif_weeds"]["backbones"], S["deepweeds"]["backbones"]
assert GW, "no finished GBIF-Weeds backbone"
done, todo = [b for b in BB if b in GW], [BB[b] for b in BB if b not in GW]
nb = len(done)
NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
       11: "eleven", 12: "twelve"}


def sp(c):
    """Class folder name -> italic species name."""
    return "*Stachytarpheta* spp." if c == "stachytarpheta" else "*" + c.replace("_", " ").capitalize() + "*"


def pc(x): return f"{100 * x:.2f}"
def sg(x): return f"{'+' if x >= 0 else '−'}{abs(x):.2f}"
def rng(v, f="{:.2f}"): return f.format(min(v)) + " to " + f.format(max(v))
def mean(v): return sum(v) / len(v)
def join(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
def cnt(k): return "all " + NUM[nb] if k == nb else f"{NUM[k]} of the {NUM[nb]}"


# ---------------------------------------------------------------- document helpers (as in the Methodology builder)
doc = Document()
sec = doc.sections[0]; sec.left_margin = sec.right_margin = Cm(2.5)
doc.styles["Normal"].font.name = "Times New Roman"; doc.styles["Normal"].font.size = Pt(12)
doc.styles["Normal"].paragraph_format.line_spacing = 1.5
TN = [6]                                                       # Tables 1-6 are in the Methodology


def runs(p, text, size=None):
    """**bold**, *italic*, ==highlighted==."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|==.+?==)", text):
        if not part: continue
        mark = part[:1] in "*=" and len(part) > 2 and part[-1] == part[0]
        r = p.add_run(part.strip("*=") if mark else part)
        r.bold, r.italic = mark and part.startswith("**"), mark and part.startswith("*") and not part.startswith("**")
        if mark and part.startswith("=="): r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if size: r.font.size = Pt(size)


def P(text, size=None, after=6):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); runs(p, text, size); return p


def H(text, level): doc.add_heading(text, level)


def caption(text):
    TN[0] += 1
    p = P(f"**Table {TN[0]}.** {text}", size=10, after=4)
    p.paragraph_format.keep_with_next = True; p.paragraph_format.line_spacing = 1.15


def table(header, rows, widths, note=None, size=9.5, centre_from=1):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for row in rows:
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""
            if v.startswith("**"):                              # bold cell; a trailing * is the significance mark
                cells[j].paragraphs[0].add_run(v.replace("**", "")).bold = True
            else: runs(cells[j].paragraphs[0], v)               # italic species names; a single * stays as it is
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Cm(widths[j])
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                if j >= centre_from: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs: r.font.size = Pt(size)
    if note:
        p = P(note, size=9, after=10); p.paragraph_format.line_spacing = 1.0
    else: doc.add_paragraph()


# ---------------------------------------------------------------- facts
acc = {b: GW[b]["E2E"]["acc"] for b in done}
f1 = {b: GW[b]["E2E"]["macro_f1"] for b in done}
order = sorted(done, key=acc.get, reverse=True)
top, low = order[0], order[-1]
n_test = GW[top]["n_test"]
ncmp = S["gbif_weeds"]["n_comparisons"]
sig = lambda b, c: GW[b][c]["p_holm"] < ALPHA
up = lambda b, c: sig(b, c) and GW[b][c]["delta"] > 0
down = lambda b, c: sig(b, c) and GW[b][c]["delta"] < 0
delta = {c: [100 * GW[b][c]["delta"] for b in done] for c in H12}
mgain = {c: mean(delta[c]) for c in H12}
rank = sorted(H12, key=mgain.get, reverse=True)
best = {b: max(H12, key=lambda c: GW[b][c]["acc"]) for b in done}
n_up, n_down = sum(up(b, c) for b in done for c in H12), sum(down(b, c) for b in done for c in H12)

status = (f"==Draft status ({datetime.date.today():%d %B %Y}). GBIF-Weeds: results for {NUM[nb]} of the six networks"
          + (f"; {join(todo)} is still training" if todo else "") + ". DeepWeeds-9 (class-weighted): "
          + ("results included" if DW else "training has not finished, so its results and the comparison between the two "
             "datasets (Section 4.4) are pending") + ". All numbers are read from the result files; the text has to be "
          "checked again when the remaining runs finish.==")

# ---------------------------------------------------------------- 4
H("4. Results", 1)
P(status, size=10)
P("This section first defines the evaluation measures (Section 4.1). It then reports the accuracy of the fine-tuned "
  "CNNs when they classify the images themselves (Section 4.2), compares the hybrid models with these end-to-end (E2E) "
  "models (Section 4.3), and examines whether the findings are the same on DeepWeeds-9 and GBIF-Weeds (Section 4.4).")

# ---------------------------------------------------------------- 4.1
H("4.1. Evaluation measures", 2)
P(f"All models of a dataset were evaluated on its test set, which was not used for training or for choosing the best "
  f"epoch: {n_test:,} images for GBIF-Weeds and {N_TEST_DW:,} images for DeepWeeds-9 (Section 3.1.2). Two measures are "
  "reported. Accuracy is the percentage of test images that are assigned to the correct class. The macro-averaged F1 "
  "score (macro-F1) is the unweighted mean of the F1 scores of the classes, where the F1 score of a class is the "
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
gap = [100 * acc[b] - 100 * f1[b] for b in done]
assert min(gap) > 0 and sorted(done, key=f1.get, reverse=True) == order
P(f"Table 7 gives the test accuracy and macro-F1 of the fine-tuned CNNs. On GBIF-Weeds, the accuracy ranged from "
  f"{pc(acc[low])}% ({BB[low]}) to {pc(acc[top])}% ({BB[top]}). From the most to the least accurate, the order was "
  f"{join([BB[b] for b in order])}. The macro-F1 ranged from {f1[low]:.3f} to {f1[top]:.3f} and gave the same order. "
  f"For every network, the macro-F1 was lower than the accuracy (by {rng(gap, '{:.1f}')} points when both are "
  "written as percentages), because the classes were not classified equally well (Table 8).")
if todo: P(f"==Pending: {join(todo)} on GBIF-Weeds; all six networks on DeepWeeds-9.==", size=10)

caption("Test accuracy (%) and macro-F1 of the end-to-end (E2E) models.")
rows = []
for b, name in BB.items():
    g = [pc(GW[b]["E2E"]["acc"]), f"{GW[b]['E2E']['macro_f1']:.3f}"] if b in GW else [PEND, PEND]
    d = [pc(DW[b]["E2E"]["acc"]), f"{DW[b]['E2E']['macro_f1']:.3f}"] if b in DW else [PEND, PEND]
    rows.append([name] + g + d)
table(["Model", "GBIF-Weeds accuracy", "GBIF-Weeds macro-F1", "DeepWeeds-9 accuracy", "DeepWeeds-9 macro-F1"], rows,
      [3.6, 3.1, 3.1, 3.1, 3.1],
      note=f"GBIF-Weeds: 26 classes, {n_test:,} test images. DeepWeeds-9: nine classes, {N_TEST_DW:,} test images. "
           f"{PEND} = training not finished.")

# per-class results of the most accurate E2E model
r = GW[top]; cl, sup, rec = r["classes"], r["support"], r["E2E"]["recall"]
K = len(cl); idx = sorted(range(K), key=lambda i: rec[i])
nlow = 0
while nlow < K and cl[idx[nlow]] in POACEAE: nlow += 1         # how many of the lowest-recall classes are grasses
assert nlow >= 5
# the eight DeepWeeds species, which are also classes of GBIF-Weeds (Methodology, Section 3.1)
DW8 = ["ziziphus_mauritiana", "lantana_camara", "parkinsonia_aculeata", "parthenium_hysterophorus",
       "vachellia_nilotica", "cryptostegia_grandiflora", "chromolaena_odorata", "stachytarpheta"]
assert all(c in cl for c in DW8), [c for c in DW8 if c not in cl]
dw8 = [100 * rec[cl.index(c)] for c in DW8]
cm = r["E2E"]["confusion"]
pairs = sorted(((cm[i][j], i, j) for i in range(K) for j in range(K) if i != j), reverse=True)[:4]
genus = lambda i: cl[i].split("_")[0]
assert all(genus(i) == genus(j) for _, i, j in pairs[:3]), pairs
assert sup[idx[0]] == min(sup)
P(f"Table 8 gives the recall of each species for {BB[top]}, the most accurate E2E model. The recall ranged from "
  f"{100 * rec[idx[0]]:.1f}% for {sp(cl[idx[0]])}, the smallest class ({sup[idx[0]]} test images), to "
  f"{100 * rec[idx[-1]]:.1f}% for {sp(cl[idx[-1]])}. The {NUM[nlow]} species with the lowest recall were all grasses "
  f"({join([sp(cl[i]) for i in idx[:nlow]])}). The most frequent errors were between species of the same genus: "
  + "; ".join(f"{100 * n / sup[i]:.1f}% of the test images of {sp(cl[i])} were classified as {sp(cl[j])}"
              for n, i, j in pairs[:3]) + f". The eight species that are also in DeepWeeds had a recall of "
  f"{rng(dw8, '{:.1f}')}%.")

b_top = best[top]
caption(f"Recall (%) of each GBIF-Weeds species for {BB[top]}: E2E model and hybrid model with the {CN.get(b_top, b_top)} "
        "classifier. The species are ordered by the recall of the E2E model.")
table(["Species", "Test images", "E2E", f"Hybrid ({CN.get(b_top, b_top)})"],
      [[sp(cl[i]), f"{sup[i]:,}", f"{100 * rec[i]:.1f}", f"{100 * r[b_top]['recall'][i]:.1f}"] for i in reversed(idx)],
      [6.0, 2.6, 2.6, 3.2], size=9)

# ---------------------------------------------------------------- 4.3
H("4.3. Hybrid models compared with the end-to-end models", 2)
H("4.3.1. GBIF-Weeds", 3)
bh = max(done, key=lambda b: GW[b][best[b]]["acc"])
assert all(GW[b][best[b]]["acc"] > acc[b] for b in done)
by = {}
for b in done: by.setdefault(best[b], []).append(BB[b])
P(f"Table 9 gives the test accuracy of the {12 * nb} hybrid models on GBIF-Weeds, next to the E2E models. For "
  f"{cnt(nb)} networks, the most accurate model was a hybrid model: "
  + join([f"the {CN.get(c, c)} for {join(v)}" for c, v in by.items()]) + ". The highest accuracy overall was "
  f"{pc(GW[bh][best[bh]]['acc'])}% (macro-F1 {GW[bh][best[bh]]['macro_f1']:.3f}), for {BB[bh]} with the "
  f"{CN.get(best[bh], best[bh])}, compared with {pc(acc[bh])}% (macro-F1 {f1[bh]:.3f}) for the E2E {BB[bh]}.")

always = [c for c in rank if all(d > 0 for d in delta[c])]
assert always[:1] == ["SVM"] and rank[0] == "SVM" and all(up(b, "SVM") for b in done)
others = [c for c in always if c != "SVM"]
mixed = [c for c in rank if c not in always and mgain[c] > 0]
txt = (f"The classifiers differed clearly. The {FULL['SVM']} was more accurate than the E2E model on {cnt(nb)} "
       f"networks, by {rng(delta['SVM'])} percentage points (mean {mgain['SVM']:.2f}), and every one of these "
       "differences was significant. ")
if others:
    txt += (f"The {join([FULL[c] for c in others])} {'was' if len(others) == 1 else 'were'} also more accurate on "
            f"{cnt(nb)} networks ("
            + "; ".join(f"{CN.get(c, c)}: {rng(delta[c])} points, significant on {NUM[sum(up(b, c) for b in done)]}"
                        for c in others) + "). ")
if mixed:
    txt += (f"{join([CN.get(c, c) for c in mixed])} gave a higher accuracy on average (mean gains of "
            f"{rng([mgain[c] for c in mixed])} points), but not on every network. ")
P(txt.strip())

neg = [c for c in rank if mgain[c] <= 0]
assert set(neg) == {"NB", "Bagging", "DT", "AdaBoost"}, neg
assert all(down(b, c) for b in done for c in ("DT", "AdaBoost"))
P(f"Four classifiers did not improve on the E2E models. Naive Bayes was close to them ({sg(min(delta['NB']))} to "
  f"{sg(max(delta['NB']))} points). Bagging was lower on {NUM[sum(d < 0 for d in delta['Bagging'])]} networks "
  f"(mean {sg(mgain['Bagging'])} points; significant on {NUM[sum(down(b, 'Bagging') for b in done)]}). The single "
  f"decision tree and AdaBoost were significantly lower on every network, by {rng([-d for d in delta['DT']])} points "
  f"and by {rng([-d for d in delta['AdaBoost']])} points.")

nsig = {b: sum(up(b, c) for c in H12) for b in done}
bgain = [max(100 * GW[b][c]["delta"] for c in H12) for b in done]
spread = 100 * (acc[top] - acc[low])
assert spread > max(bgain)
P(f"In total, {n_up} of the {ncmp} hybrid models were significantly more accurate than their E2E model, {n_down} were "
  f"significantly less accurate, and {ncmp - n_up - n_down} did not differ significantly. The number of significantly "
  f"better hybrid models ranged from {NUM[nsig[min(nsig, key=nsig.get)]]} ({BB[min(nsig, key=nsig.get)]}) to "
  f"{NUM[nsig[max(nsig, key=nsig.get)]]} ({BB[max(nsig, key=nsig.get)]}). The gains were small compared with the "
  f"differences between networks: the best hybrid model of a network was {rng(bgain)} points above its E2E model, "
  f"whereas the E2E accuracies of the networks differed by up to {spread:.2f} points (Table 7).")

# gains by class size
small = [i for i in range(K) if sup[i] < 300]; large = [i for i in range(K) if sup[i] >= 300]


def rchg(b, c, ids):
    return mean([100 * (GW[b][c]["recall"][i] - GW[b]["E2E"]["recall"][i]) for i in ids])


sv_l, sv_s = [rchg(b, "SVM", large) for b in done], [rchg(b, "SVM", small) for b in done]
rf_l, rf_s = [rchg(b, "RF", large) for b in done], [rchg(b, "RF", small) for b in done]
assert min(sv_l) > 0 and max(sv_s) < 0 and min(rf_l) > 0 and max(rf_s) < 0
f1gain = [GW[b][best[b]]["macro_f1"] - f1[b] for b in done]
assert min(f1gain) > 0
P(f"The gain was not the same for all classes. With the SVM, the mean recall of the {len(large)} classes with at "
  f"least 300 test images rose on every network (by {rng(sv_l)} points), whereas the mean recall of the "
  f"{NUM[len(small)]} smallest classes ({min(sup[i] for i in small)} to {max(sup[i] for i in small)} test images) "
  f"did not rise on any network (it fell by {rng([-x for x in sv_s])} points). With the random forest, the rise for "
  "the larger classes was "
  f"{rng(rf_l)} points and the fall for the smallest classes was {rng([-x for x in rf_s])} points. Table 8 shows "
  f"this for {BB[top]}. The macro-F1 of the best hybrid model was nevertheless higher than that of the E2E model on "
  f"every network (by {rng(f1gain, '{:.3f}')}).")


def matrix(B, label):
    fin = [b for b in BB if b in B]
    caption(f"Test accuracy (%) of the E2E models and the hybrid models on {label}. The classifiers are ordered by "
            "their mean gain over the E2E model.")
    dl = {c: mean([100 * B[b][c]["delta"] for b in fin]) for c in H12}
    bestv = {b: max(f"{100 * B[b][c]['acc']:.2f}" for c in H12 + ["E2E"]) for b in fin}
    rows = [["E2E"] + [(("**%s**" if pc(B[b]["E2E"]["acc"]) == bestv[b] else "%s") % pc(B[b]["E2E"]["acc"])) if b in B
                       else PEND for b in BB] + ["0.00"]]
    for c in sorted(H12, key=dl.get, reverse=True):
        row = [CN.get(c, c)]
        for b in BB:
            if b not in B: row.append(PEND); continue
            v = pc(B[b][c]["acc"]) + ("*" if B[b][c]["p_holm"] < ALPHA else "")
            row.append(f"**{v}**" if pc(B[b][c]["acc"]) == bestv[b] else v)
        rows.append(row + [sg(dl[c])])
    table(["Classifier"] + list(BB.values()) + ["Mean gain"], rows, [2.1] + [1.95] * 6 + [1.9], size=8.5,
          note="Bold = most accurate model of the network. An asterisk marks a significant difference from the E2E model "
               f"of the same network (exact McNemar test, Holm-adjusted p < {ALPHA}). Mean gain = mean difference from "
               f"the E2E model over the finished networks, in percentage points. {PEND} = training not finished. "
               "Abbreviations as in Table 6.")


matrix(GW, "GBIF-Weeds")

H("4.3.2. DeepWeeds-9", 3)
if DW:
    matrix(DW, "DeepWeeds-9")
    P("==Text to be written from the table above.==", size=10)
else:
    P("==Pending. The class-weighted fine-tuning of the six networks on DeepWeeds-9 starts when the GBIF-Weeds "
      "training has finished. This subsection will report the same table and the same comparisons as Section 4.3.1.==",
      size=10)

# ---------------------------------------------------------------- 4.4
H("4.4. Consistency between DeepWeeds-9 and GBIF-Weeds", 2)
P("==Pending, because it needs the DeepWeeds-9 results. This subsection will compare, between the two datasets, the "
  "order of the six networks by E2E accuracy, the classifiers that improve on the E2E models, and the size of the "
  "gains.==", size=10)

# ---------------------------------------------------------------- references cited in this section
H("References", 2)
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
BODY = "\n".join(p.text for p in doc.paragraphs)
for ref in REFS:
    name, year = ref.split(",")[0], re.search(r"(19|20)\d\d", ref).group(0)
    assert re.search(name + r"[^;()]{0,40}?\(?" + year, BODY), "not cited: " + name
    p = P(ref, size=10, after=3); p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.6)
    p.paragraph_format.line_spacing = 1.0

out = f"{ROOT}/paper/Results_Draft_v1.docx"
doc.save(out); print("saved", out, "| tables up to", TN[0])
