"""
Self-contained HTML version of the framework diagram (fig_framework_visual.py), built from real data: example weed
photographs, the stratified split, the fine-tuned CNN, one real ResNet-50 feature vector, and decision maps of all 12
classical classifiers (same classifiers and defaults as hd_heads.py) on real ResNet-50 features of three DeepWeeds
classes, projected to 2-D for display. Everything is embedded, so the file opens offline.

    PYTHONPATH=. .venv/bin/python paper/build_framework_html.py   ->  paper/framework_diagram.html
"""
import os, io, base64
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from hd_heads import HEADS      # the same 12 classifiers and default settings as the experiments

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DW = [("chinee_apple", "20160928-140314-0.jpg", "Chinee apple"), ("lantana", "20161207-112141-0.jpg", "Lantana"),
      ("parthenium", "20170906-091113-4.jpg", "Parthenium"), ("negative", "20161207-112417-0.jpg", "Negative")]
GB = [("lantana_camara/lantana_camara_0872.jpg", "Lantana camara"),
      ("pontederia_crassipes/pontederia_crassipes_0652.jpg", "Pontederia crassipes"),
      ("opuntia_stricta/opuntia_stricta_0682.jpg", "Opuntia stricta"),
      ("reynoutria_japonica/reynoutria_japonica_0990.jpg", "Reynoutria japonica")]
CLS = {0: ("Chinee apple", "#E74C3C"), 1: ("Lantana", "#27AE60"), 4: ("Parthenium", "#2E86C1")}
ORDER = [("SVM", "SVM", "kernel", "Finds the widest smooth boundary between classes using a kernel; smooth, curved regions."),
         ("LR", "LR", "linear", "Logistic regression: straight-line boundaries from a weighted sum of the features."),
         ("LDA", "LDA", "linear", "Linear discriminant analysis: straight boundaries assuming each class is a Gaussian cloud."),
         ("kNN", "kNN", "neighbours", "k-nearest neighbours: each point takes the majority class of its 5 nearest "
          "training images, so the boundary follows individual points."),
         ("DT", "DT", "single tree", "A single decision tree: a sequence of yes/no splits on one feature at a time, "
          "giving rectangular blocks."),
         ("RF", "RF", "bagging", "Random forest: 100 trees on random subsets of data and features, combined by vote."),
         ("Bagging", "Bag", "bagging", "Bagging: 10 trees on bootstrap samples of the training images, combined by vote."),
         ("AdaBoost", "Ada", "boosting", "AdaBoost: 50 one-split trees (stumps), each focusing on the images the "
          "previous ones got wrong."),
         ("GradBoost", "GB", "boosting", "Gradient boosting: 100 small trees, each correcting the errors of the ones "
          "before it."),
         ("HGB", "HGB", "boosting", "Histogram gradient boosting: a fast version of gradient boosting that bins the "
          "feature values first."),
         ("XGBoost", "XGB", "boosting", "Extreme gradient boosting: regularised gradient boosting with deeper trees."),
         ("NB", "NB", "probabilistic", "Gaussian naive Bayes: models each feature separately as a bell curve per class; "
          "smooth curved boundaries.")]


def b64(img, fmt="JPEG", q=85):
    buf = io.BytesIO(); img.save(buf, fmt, quality=q) if fmt == "JPEG" else img.save(buf, fmt)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def thumb(path):
    im = Image.open(path).convert("RGB"); w, h = im.size; s = min(w, h)
    return b64(im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((220, 220)))


# ---------------------------------------------------------------- data
f = np.load(f"{ROOT}/results_hd_dw9/feats/resnet50.npz")
Xtr, ytr = f["Xtr"].astype(np.float32), f["ytr"]
z = StandardScaler().fit(Xtr).transform(Xtr[:1])[0][:32]
cmap = plt.get_cmap("Spectral")
stripes = "".join(f'<span style="background:{matplotlib.colors.to_hex(cmap((np.clip(v, -2.5, 2.5) + 2.5) / 5))}" '
                  f'title="value {i + 1}: {v:+.2f}"></span>' for i, v in enumerate(z))
rng = np.random.default_rng(0)
idx = np.concatenate([rng.choice(np.where(ytr == k)[0], 70, replace=False) for k in CLS])
Z = PCA(2, random_state=0).fit_transform(StandardScaler().fit_transform(Xtr[idx]))
keys = list(CLS); yy = np.array([keys.index(k) for k in ytr[idx]])
gx, gy = np.meshgrid(np.linspace(Z[:, 0].min() - 3, Z[:, 0].max() + 3, 220),
                     np.linspace(Z[:, 1].min() - 3, Z[:, 1].max() + 3, 220))
maps = []
for name, short, fam, desc in ORDER:
    G = HEADS[name]().fit(Z, yy).predict(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape)
    fig, ax = plt.subplots(figsize=(2.4, 1.8), dpi=120)
    ax.contourf(gx, gy, G, levels=[-0.5, 0.5, 1.5, 2.5], colors=[CLS[k][1] for k in keys], alpha=0.18)
    ax.contour(gx, gy, G, levels=[0.5, 1.5], colors="#1F618D", linewidths=1.0)
    for j, k in enumerate(keys):
        m = yy == j; ax.scatter(Z[m, 0], Z[m, 1], s=4, color=CLS[k][1], lw=0)
    ax.set_xticks([]); ax.set_yticks([]); fig.subplots_adjust(0, 0, 1, 1)
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    maps.append((short, fam, desc, "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()))

dw_imgs = "".join(f'<figure><img src="{thumb(f"{ROOT}/weeds/dw9/{c}/{fn}")}" alt="DeepWeeds {lab}">'
                  f'<figcaption>{lab}</figcaption></figure>' for c, fn, lab in DW)
gb_imgs = "".join(f'<figure><img src="{thumb(f"{ROOT}/weeds/gbif_invasive_field/{fn}")}" alt="GBIF {lab}">'
                  f'<figcaption><i>{lab}</i></figcaption></figure>' for fn, lab in GB)
map_html = "".join(f'<div class="map" data-desc="{desc}"><div class="mt">{s} <span>({fam})</span></div>'
                   f'<img src="{src}" alt="{s} decision map"></div>' for s, fam, desc, src in maps)
out_html = "".join(f'<div class="out" style="--c:{c}"><b>{n}</b><span class="arr"></span></div>' for n, c in CLS.values())


# ---------------------------------------------------------------- network SVG
def network_svg():
    X, Y, cols = [40, 120, 200, 280], [30, 75, 120, 165, 210], ["#AED6F1", "#F9E79F", "#D7BDE2", "#AEB6BF"]
    s = ['<svg viewBox="0 0 520 245" class="net" role="img" aria-label="Fine-tuned CNN with new output head">',
         '<rect x="8" y="8" width="312" height="228" rx="18" class="frame"/>']
    for i in range(3):
        for a in Y:
            for b in Y: s.append(f'<line x1="{X[i]}" y1="{a}" x2="{X[i + 1]}" y2="{b}" class="edge"/>')
    for y in Y: s.append(f'<line x1="280" y1="{y}" x2="365" y2="120" class="edge2"/>')
    for y, c in zip((75, 120, 165), ("#2E86C1", "#27AE60", "#E74C3C")):
        s.append(f'<line x1="365" y1="120" x2="430" y2="{y}" class="edge2"/><line x1="430" y1="{y}" x2="495" y2="120" class="edge2"/>')
    for x, c in zip(X, cols):
        for y in Y: s.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{c}" class="node"/>')
    s.append('<circle cx="365" cy="120" r="12" fill="#BBBBBB" class="node"/><text x="365" y="125" class="x">×</text>')
    for y, c in zip((75, 120, 165), ("#2E86C1", "#27AE60", "#E74C3C")):
        s.append(f'<circle cx="430" cy="{y}" r="11" fill="{c}" class="node"/>')
    s.append('<circle cx="495" cy="120" r="12" fill="#5D6D7E" class="node" id="softmax"/>')
    s.append('<circle cx="280" cy="210" r="12" fill="none" id="penult"/>')
    for x, t in ((365, "dropout"), (430, "K outputs"), (495, "softmax")):
        s.append(f'<text x="{x}" y="200" class="lab">{t}</text>')
    s.append('</svg>')
    return "".join(s)


HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hybrid Weed Classification Framework</title>
<style>
:root {{ --ink:#222; --muted:#5b5b5b; --line:#333; --bg:#fff; --card:#fbfbfb; --blue:#E8EEF7; --orange:#FCEBD7;
        --green:#DFF0E1; --grey:#F3F3F3; --purple:#EDE3F3; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.4 "Segoe UI", system-ui, -apple-system, sans-serif; }}
main {{ max-width:1400px; margin:0 auto; padding:24px 16px 40px; position:relative; }}
h1 {{ font-size:22px; margin:0 0 4px; }} .sub {{ color:var(--muted); margin:0 0 22px; }}
.row {{ display:grid; gap:18px; align-items:center; position:relative; z-index:1; }}
.top {{ grid-template-columns: 1.25fr 28px .55fr 28px 1.7fr 28px .9fr; }}
.bottom {{ grid-template-columns: .9fr 28px 1.9fr 28px .75fr .95fr; margin-top:110px; }}
.block h3 {{ font-size:15px; text-align:center; margin:10px 0 2px; }} .block p.note {{ text-align:center; color:var(--muted); font-size:12.5px; margin:0; }}
.arrow {{ height:2px; border-top:2.5px dotted var(--line); position:relative; }}
.arrow::after {{ content:""; position:absolute; right:-2px; top:-7px; border:6px solid transparent; border-left:9px solid var(--line); }}
.imgs {{ display:grid; grid-template-columns:repeat(4,1fr); gap:5px; }}
.imgs figure {{ margin:0; position:relative; }} .imgs img {{ width:100%; display:block; border-radius:3px; }}
.imgs figcaption {{ position:absolute; bottom:0; left:0; right:0; font-size:10px; color:#fff; background:rgba(0,0,0,.45);
                    padding:1px 4px; opacity:0; transition:opacity .2s; }}
.imgs figure:hover figcaption {{ opacity:1; }}
.tag {{ font-size:11px; color:var(--muted); margin:6px 0 2px; }}
.split div {{ border:1.5px solid #000; text-align:center; font-weight:700; padding:16px 4px; }}
.split div + div {{ border-top:none; }} .split small {{ display:block; font-weight:400; font-size:11.5px; color:var(--muted); }}
.tr {{ background:var(--blue); }} .va {{ background:var(--orange); }} .te {{ background:var(--green); }}
.net {{ width:100%; height:auto; display:block; }}
.net .frame {{ fill:none; stroke:#000; stroke-width:3.5; stroke-dasharray:14 5 3 5; }}
.net .edge {{ stroke:#666; stroke-width:.5; stroke-dasharray:1.5 2; }} .net .edge2 {{ stroke:#999; stroke-width:.8; stroke-dasharray:2 2; }}
.net .node {{ stroke:#333; stroke-width:1.3; }} .net .x {{ text-anchor:middle; fill:#C0392B; font-size:14px; }}
.net .lab {{ text-anchor:middle; font-size:11px; fill:#333; }}
.arrlabels {{ display:flex; flex-direction:column; gap:52px; font-size:11px; }}
.arrlabels .a2 {{ color:#E67E22; }} .arrlabels .a2 .arrow {{ border-top:2.5px dashed #E67E22; }}
.arrlabels .a2 .arrow::after {{ border-left-color:#E67E22; }}
.box {{ border:1.5px solid var(--line); border-radius:12px; padding:14px; text-align:center; }}
.e2e {{ background:var(--grey); font-weight:700; }} .e2e span {{ display:block; font-weight:400; font-size:13px; margin-top:4px; }}
.stripes {{ display:flex; height:210px; border:2.5px solid #000; }} .stripes span {{ flex:1; }}
.maps {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px 10px; }}
.map {{ cursor:help; border-radius:4px; transition:transform .15s, box-shadow .15s; }}
.map:hover, .map.active {{ transform:scale(1.06); box-shadow:0 2px 10px rgba(0,0,0,.25); }}
.map img {{ width:100%; display:block; border:1px solid #444; }}
.mt {{ font-size:12px; text-align:center; font-weight:700; }} .mt span {{ font-weight:400; color:var(--muted); }}
#desc {{ min-height:40px; margin-top:10px; font-size:13px; background:#F4F8FB; border-left:4px solid #1F618D; padding:6px 10px; }}
.out {{ color:var(--c); font-weight:700; font-size:17px; text-align:center; margin:18px 0; }}
.out .arr {{ display:block; height:2px; border-top:2.5px dotted var(--c); position:relative; margin-top:6px; }}
.out .arr::after {{ content:""; position:absolute; right:-2px; top:-7px; border:6px solid transparent; border-left:9px solid var(--c); }}
.more {{ color:var(--muted); text-align:center; font-size:12.5px; }}
.eval {{ background:var(--purple); text-align:center; }} .eval h4 {{ margin:2px 0 10px; font-size:16px; }}
.eval p {{ margin:8px 0; font-size:13.5px; }}
#wires {{ position:absolute; inset:0; width:100%; height:100%; pointer-events:none; z-index:0; }}
#wires path {{ fill:none; stroke-width:2.2; stroke-dasharray:2 4; stroke-linecap:round; }}
.wlabel {{ font-size:11.5px; }}
@media (max-width: 900px) {{
  .top, .bottom {{ grid-template-columns:1fr; }} .arrow, .arrlabels {{ display:none; }} .bottom {{ margin-top:28px; }}
  #wires {{ display:none; }} .maps {{ grid-template-columns:repeat(3,1fr); }}
}}
</style></head><body><main>
<h1>Proposed hybrid weed-classification framework</h1>
<p class="sub">Fine-tuned CNN features combined with classical machine-learning classifiers, applied to an Australian
(DeepWeeds) and a global (GBIF-Invasive-Field) weed dataset. Hover over the images and the classifier maps for details.</p>
<svg id="wires" aria-hidden="true"></svg>

<section class="row top">
  <div class="block"><div class="tag">DeepWeeds (Australia)</div><div class="imgs">{dw_imgs}</div>
    <div class="tag">GBIF-Invasive-Field (global)</div><div class="imgs">{gb_imgs}</div>
    <h3>Weed image datasets</h3><p class="note">17,509 and 32,490 images</p></div>
  <div class="arrow"></div>
  <div class="block"><div class="split"><div class="tr" id="train">Training<small>60%</small></div>
    <div class="va" id="val">Validation<small>20%</small></div><div class="te" id="test">Testing<small>20%</small></div></div>
    <h3>Stratified split</h3><p class="note">seed 42, same split for every model</p></div>
  <div></div>
  <div class="block" id="cnn"><h3 style="margin-top:0">Pre-trained CNN and transfer learning</h3>
    <p class="note" style="margin-bottom:6px">ImageNet weights, all layers fine-tuned · MobileNetV2 · ResNet-50 · DenseNet-201 · VGG16 · VGG19 · RegNetY-32GF</p>
    <div id="netwrap">{network_svg()}</div></div>
  <div class="arrow"></div>
  <div class="box e2e">CNN alone (E2E)<span>prediction from the network's own softmax: baseline accuracy</span></div>
</section>

<section class="row bottom">
  <div class="block" id="feat"><p class="note">first 32 of 2,048 values (ResNet-50, one DeepWeeds image)</p>
    <div class="stripes">{stripes}</div><h3>Extracted deep features (1-D)</h3>
    <p class="note">1,280–4,096 values per image, standardised</p></div>
  <div class="arrow"></div>
  <div class="block" id="clf"><div class="maps">{map_html}</div>
    <div id="desc">Each map shows how one classifier divides the same CNN features into classes. Hover over a map.</div>
    <h3>Final classical classifier: 12 alternatives</h3>
    <p class="note">real ResNet-50 features of three DeepWeeds classes, shown in 2-D for display; the experiments use all features</p></div>
  <div class="arrow"></div>
  <div class="block">{out_html}<p class="more">… one of 9 (DeepWeeds) or 33 (GBIF) weed classes</p>
    <h3>Output: predicted weed species</h3></div>
  <div class="box eval"><h4>Evaluation</h4><p>Does the classical classifier beat the CNN alone on the same test images?</p>
    <p>Do the results hold on both the Australian and the global dataset?</p></div>
</section>
</main>
<script>
const desc = document.getElementById("desc"), def = desc.textContent;
document.querySelectorAll(".map").forEach(m => {{
  m.addEventListener("mouseenter", () => {{ desc.textContent = m.querySelector(".mt").textContent + ": " + m.dataset.desc; }});
  m.addEventListener("mouseleave", () => {{ desc.textContent = def; }});
  m.addEventListener("click", () => {{ document.querySelectorAll(".map").forEach(x => x.classList.toggle("active", x === m));
                                       desc.textContent = m.querySelector(".mt").textContent + ": " + m.dataset.desc; }});
}});
function wires() {{
  const svg = document.getElementById("wires"), main = document.querySelector("main"), M = main.getBoundingClientRect();
  if (getComputedStyle(svg).display === "none") return;
  const r = id => {{ const b = document.getElementById(id).getBoundingClientRect();
                    return {{ l:b.left-M.left, r:b.right-M.left, t:b.top-M.top, b:b.bottom-M.top, cx:(b.left+b.right)/2-M.left, cy:(b.top+b.bottom)/2-M.top }}; }};
  const p = r("penult"), f = r("feat"), te = r("test"), c = r("clf"), cnn = r("cnn"), tr = r("train"), va = r("val"),
        nw = r("netwrap");
  const top = Math.max(cnn.b, te.b + 40), mid = (top + f.t) / 2 - 10, low = mid + 22;
  const head = (x, y, col) => `<path d="M${{x-6}},${{y-9}} L${{x}},${{y}} L${{x+6}},${{y-9}}" style="stroke:${{col}};stroke-dasharray:none"/>`;
  const headR = (x, y, col) => `<path d="M${{x-9}},${{y-6}} L${{x}},${{y}} L${{x-9}},${{y+6}}" style="stroke:${{col}};stroke-dasharray:none"/>`;
  const tx = te.r + 14, ty = te.cy, cy = c.t + 60;
  const nl = nw.l + 0.01 * (nw.r - nw.l);
  svg.innerHTML =
    `<path d="M${{tr.r}},${{tr.cy}} H${{nl - 4}}" style="stroke:#333"/>` + headR(nl - 4, tr.cy, "#333") +
    `<text x="${{(tr.r + nl) / 2}}" y="${{tr.cy - 7}}" class="wlabel" fill="#333" text-anchor="middle">fine-tune</text>` +
    `<path d="M${{va.r}},${{va.cy}} H${{nl - 4}}" style="stroke:#E67E22;stroke-dasharray:6 4"/>` + headR(nl - 4, va.cy, "#E67E22") +
    `<text x="${{(va.r + nl) / 2}}" y="${{va.cy - 7}}" class="wlabel" fill="#E67E22" text-anchor="middle">early stop</text>` +
    `<path d="M${{p.cx}},${{p.b}} V${{mid}} H${{f.cx}} V${{f.t - 4}}" style="stroke:#333"/>` + head(f.cx, f.t - 4, "#333") +
    `<text x="${{p.cx + 8}}" y="${{mid - 6}}" class="wlabel" fill="#333">penultimate-layer features</text>` +
    `<path d="M${{te.r}},${{te.cy}} H${{te.r + 12}} V${{low}} H${{c.l - 30}} V${{cy}} H${{c.l - 4}}" style="stroke:#2E7D32"/>` + headR(c.l - 4, cy, "#2E7D32") +
    `<text x="${{te.r + 18}}" y="${{low - 6}}" class="wlabel" fill="#2E7D32">test images</text>`;
}}
window.addEventListener("load", wires); window.addEventListener("resize", wires);
</script>
</body></html>"""
out = f"{ROOT}/paper/framework_diagram.html"
open(out, "w").write(HTML); print("saved", out, f"{os.path.getsize(out) / 1e6:.2f} MB")
