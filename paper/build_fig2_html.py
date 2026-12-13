"""
Fig. 2 (construction of GBIF-Weeds, 3,000-image cap) as a self-contained, editable HTML file: same content as
paper/fig_paper_gbif_weeds3k_flow.png; the CC0 example photographs are embedded as base64, so the file works on its own.

    .venv/bin/python paper/build_fig2_html.py   ->  paper/fig_paper_gbif_weeds3k_flow.html
"""
import os, csv, json, base64, collections, io
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = f"{ROOT}/weeds/gbif_weeds3k"
summ = list(csv.DictReader(open(f"{DATA}/species_summary.csv")))
kept = [s for s in summ if int(s["kept"]) >= 300]
dropped = [(s["species"], int(s["kept"])) for s in summ if int(s["kept"]) < 300]
man = list(csv.DictReader(open(f"{DATA}/manifest.csv")))
inat = collections.Counter(m["dataset"] for m in man)["50c9509d-22c7-4a22-a47d-8c48425ef4a7"]
n_cty = len({m["country"] for m in man if m["country"]})
n_avail = sum(int(s["available"]) for s in kept)
keys = json.load(open(f"{ROOT}/paper/fig_paper_gbif_weeds3k_flow.keys.json"))   # the same photos as the PNG figure
by_key = {m["occurrence"]: m for m in man}


def thumb(path, side=300):
    im = Image.open(path).convert("RGB"); s = min(im.size)
    l, t = (im.size[0] - s) // 2, (im.size[1] - s) // 2
    buf = io.BytesIO(); im.crop((l, t, l + s, t + s)).resize((side, side), Image.LANCZOS).save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()


def img_tag(k):
    m = by_key[k]; name = m["class"].replace("_", " ").capitalize()
    return (f'        <img src="data:image/jpeg;base64,{thumb(os.path.join(DATA, m["file"]))}" '
            f'alt="{name} (GBIF occurrence {k}, CC0)">')


imgs = "\n".join(img_tag(k) for k in keys)
removed = "; ".join(f"{n} ({k})" for n, k in dropped) if dropped else "none"

html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fig. 2 GBIF-Weeds construction</title>
<style>
  :root {{ --ink: #222; --line: #333; --blue: #E8EEF7; --orange: #FCEBD7; --green: #DFF0E1; --muted: #555; }}
  body {{ margin: 0; background: #fff; color: var(--ink); font-family: "DejaVu Sans", "Helvetica Neue", Arial, sans-serif; }}
  .fig {{ max-width: 1600px; margin: 24px auto; padding: 0 16px; }}
  .row {{ display: flex; align-items: stretch; gap: 0; }}
  .card {{ flex: 1 1 0; border: 1.5px solid var(--line); border-radius: 12px; padding: 18px 18px 22px; min-height: 330px; }}
  .card h3 {{ margin: 6px 0 26px; text-align: center; font-size: 19px; }}
  .card p {{ margin: 0 0 14px; font-size: 16px; line-height: 1.35; }}
  .blue {{ background: var(--blue); }} .orange {{ background: var(--orange); }} .green {{ background: var(--green); flex: 1.1 1 0; }}
  .arrow {{ flex: 0 0 46px; display: flex; align-items: center; justify-content: center; }}
  .arrow svg {{ width: 38px; height: 14px; }}
  .thumbs {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 5px; margin: 58px 0 18px; }}
  .thumbs img {{ width: 100%; aspect-ratio: 1; object-fit: cover; display: block; }}
  .green p {{ text-align: center; margin-bottom: 10px; font-size: 15.5px; }}
  .note {{ text-align: center; font-style: italic; color: var(--muted); font-size: 15px; margin-top: 18px; }}
  @media (max-width: 900px) {{ .row {{ flex-direction: column; }} .arrow {{ flex-basis: 34px; transform: rotate(90deg); }}
                              .card, .green {{ flex: none; min-height: 0; }} .thumbs {{ margin-top: 10px; }} }}
</style>
</head>
<body>
<div class="fig">
  <div class="row">
    <div class="card blue">
      <h3>1. Target weeds</h3>
      <p>18 world's worst weeds<br>(Holm et al., 1977)</p>
      <p>+ 8 weed species of DeepWeeds</p>
      <p>&rarr; {len(kept)} weed species</p>
    </div>
    <div class="arrow"><svg viewBox="0 0 38 14"><line x1="0" y1="7" x2="28" y2="7" stroke="#333" stroke-width="2" stroke-dasharray="2 3"/><path d="M27 1 L37 7 L27 13 Z" fill="#333"/></svg></div>
    <div class="card orange">
      <h3>2. GBIF occurrence API</h3>
      <p>Records with photographs</p>
      <p>Basis of record:<br>HUMAN_OBSERVATION<br>(no herbarium sheets)</p>
      <p>Licence: CC0, CC BY 4.0<br>or CC BY-NC 4.0</p>
    </div>
    <div class="arrow"><svg viewBox="0 0 38 14"><line x1="0" y1="7" x2="28" y2="7" stroke="#333" stroke-width="2" stroke-dasharray="2 3"/><path d="M27 1 L37 7 L27 13 Z" fill="#333"/></svg></div>
    <div class="card orange">
      <h3>3. Download and filter</h3>
      <p>First image of each record</p>
      <p>Shorter side &le; 512 px</p>
      <p>Removed: &lt; 128 px, &gt; 25 MB,<br>&gt; 30 s download or unreadable file</p>
    </div>
    <div class="arrow"><svg viewBox="0 0 38 14"><line x1="0" y1="7" x2="28" y2="7" stroke="#333" stroke-width="2" stroke-dasharray="2 3"/><path d="M27 1 L37 7 L27 13 Z" fill="#333"/></svg></div>
    <div class="card orange">
      <h3>4. Class size</h3>
      <p>At most 3,000 images per species</p>
      <p>Species with &lt; 300 images removed: {removed}</p>
    </div>
    <div class="arrow"><svg viewBox="0 0 38 14"><line x1="0" y1="7" x2="28" y2="7" stroke="#333" stroke-width="2" stroke-dasharray="2 3"/><path d="M27 1 L37 7 L27 13 Z" fill="#333"/></svg></div>
    <div class="card green">
      <h3>GBIF-Weeds</h3>
      <div class="thumbs">
{imgs}
      </div>
      <p><b>{len(kept)} species &middot; {len(man):,} images</b></p>
      <p>{n_cty} countries and territories</p>
      <p>{100 * inat / len(man):.1f}% iNaturalist research grade</p>
      <p>from {n_avail:,} eligible records</p>
    </div>
  </div>
  <div class="note">Each image is linked to its GBIF occurrence key, licence and rights holder in the dataset manifest</div>
</div>
</body>
</html>
"""
out = f"{ROOT}/paper/fig_paper_gbif_weeds3k_flow.html"
open(out, "w").write(html)
print(f"saved {out} ({os.path.getsize(out) / 1024:.0f} KB) | {len(kept)} spp, {len(man):,} imgs, {n_cty} countries, keys {keys}")
