"""
Download GBIF-Invasive35: GBIF images of the 35 plant species on the IUCN/GISD list of
"100 of the World's Worst Invasive Alien Species" (2013 update; the two marine seaweeds,
Caulerpa taxifolia and Undaria pinnatifida, are excluded as they are not weeds).

Rules (agreed with the user):
  - all image types (living-plant observations and herbarium specimens), all countries incl. Australia;
  - licences CC0, CC-BY 4.0 and CC-BY-NC 4.0 (manifest records each image's licence and rights holder);
  - one photo per occurrence; records drawn from randomly ordered result pages;
  - up to 1,000 images per species; species with fewer than 300 usable images are dropped;
  - images stored at higher resolution than before: shorter side resized to 512 px, aspect ratio kept
    (iNaturalist "large" 1024-px renditions requested instead of "medium" 500-px ones).

Names are matched to GBIF's backbone; synonyms (e.g. Eichhornia crassipes -> Pontederia crassipes)
are covered because the accepted taxon key includes them. Writes weeds/gbif_invasive35/ and a manifest.

Field-photo set (no herbarium sheets), reusing the field photos already in GBIF-Invasive35:
    python gbif_invasive_download.py --basis HUMAN_OBSERVATION --seed-from weeds/gbif_invasive35 \
        --out weeds/gbif_invasive_field
"""
import os, io, csv, json, time, random, shutil, signal, argparse
import concurrent.futures as cf
import requests
from PIL import Image

from gbif_download import API, HEADERS, get

SPECIES = [
    "Ardisia elliptica", "Cecropia peltata", "Cinchona pubescens", "Leucaena leucocephala",
    "Melaleuca quinquenervia", "Miconia calvescens", "Pinus pinaster", "Prosopis glandulosa",
    "Schinus terebinthifolia", "Spathodea campanulata", "Acacia mearnsii", "Hiptage benghalensis",
    "Lantana camara", "Ligustrum robustum", "Miconia crenata", "Mimosa pigra", "Morella faya",
    "Opuntia stricta", "Psidium cattleyanum", "Reynoutria japonica", "Rubus ellipticus",
    "Tamarix ramosissima", "Ulex europaeus", "Chromolaena odorata", "Euphorbia esula",
    "Hedychium gardnerianum", "Lythrum salicaria", "Sphagneticola trilobata", "Arundo donax",
    "Imperata cylindrica", "Sporobolus anglicus", "Mikania micrantha", "Pueraria montana",
    "Pontederia crassipes", "Salvinia molesta",
]
LICENSES = ["CC0_1_0", "CC_BY_4_0", "CC_BY_NC_4_0"]
SHORT = 512
Image.MAX_IMAGE_PIXELS = 250_000_000
MAX_BYTES = 25_000_000
TIME_CAP = 30          # seconds per image

def accepted_key(name):
    m = get(f"{API}/species/match", params={"name": name}).json()
    return m.get("acceptedUsageKey") or m["usageKey"], m.get("scientificName", name)

def _alarm(*_): raise TimeoutError("GBIF API page stalled")

def page(params):
    """One occurrence-search page with a hard wall-clock limit: a stalled API connection otherwise hangs for hours."""
    for attempt in range(3):
        signal.signal(signal.SIGALRM, _alarm); signal.alarm(90)
        try:
            return get(f"{API}/occurrence/search", params=params).json()["results"]
        except TimeoutError:
            time.sleep(10)
        finally:
            signal.alarm(0)
    return []

def candidates(key, want, rng, basis=None, exclude=()):
    base = dict(taxonKey=key, mediaType="StillImage", license=LICENSES)
    if basis: base["basisOfRecord"] = basis
    total = get(f"{API}/occurrence/search", params={**base, "limit": 0}).json()["count"]
    pages = list(range(0, min(total, 100_000), 300)); rng.shuffle(pages)
    seen, out = set(exclude), []
    for off in pages:
        for o in page({**base, "limit": 300, "offset": off}):
            media = [m for m in o.get("media", []) if m.get("type") == "StillImage" and m.get("identifier")]
            if not media or media[0]["identifier"] in seen:
                continue
            seen.add(media[0]["identifier"])
            out.append(dict(occurrence=o["key"], country=o.get("countryCode", ""), basis=o.get("basisOfRecord", ""),
                            license=o.get("license", ""), url=media[0]["identifier"],
                            rights_holder=media[0].get("rightsHolder") or o.get("rightsHolder", ""),
                            dataset=o.get("datasetKey", "")))
        if len(out) >= want:
            break
        time.sleep(0.2)
    rng.shuffle(out)
    return total, out

def fetch(url):
    """Download one image; shorter side resized to 512 px (aspect kept); None if unusable."""
    urls = [url.replace("/original.", "/large."), url] if "/original." in url else [url]
    for u in urls:
        try:
            t0 = time.time(); buf = bytearray()
            r = requests.get(u, headers=HEADERS, timeout=(5, 10), stream=True); r.raise_for_status()
            for chunk in r.iter_content(65536):             # hard cap on total time: slow herbarium servers
                buf += chunk                                  # otherwise hold a worker for minutes
                if len(buf) > MAX_BYTES or time.time() - t0 > TIME_CAP: break
            r.close()
            if len(buf) > MAX_BYTES or time.time() - t0 > TIME_CAP: continue
            data = bytes(buf)
            im = Image.open(io.BytesIO(data)); im.draft("RGB", (2 * SHORT, 2 * SHORT)); im = im.convert("RGB")
            w, h = im.size
            if min(w, h) < 128: continue
            s = SHORT / min(w, h)
            if s < 1: im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
            return im
        except Exception:
            continue
    return None

def download_class(slug, cands, cap, out_dir, workers, kept=None):
    os.makedirs(os.path.join(out_dir, slug), exist_ok=True)
    kept = list(kept or [])
    if len(kept) >= cap or not cands: return kept
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fetch, c["url"]): c for c in cands}
        for fut in cf.as_completed(futs):
            im = fut.result()
            if im is None or len(kept) >= cap: continue
            c = futs[fut]; c["file"] = f"{slug}/{slug}_{len(kept):04d}.jpg"
            im.save(os.path.join(out_dir, c["file"]), quality=92); kept.append(c)
            if len(kept) >= cap:
                for f in futs: f.cancel()
                break
    return kept

def main():
    global TIME_CAP, MAX_BYTES
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=1000); ap.add_argument("--min", type=int, default=300)
    ap.add_argument("--out", default="weeds/gbif_invasive35"); ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--redo", default="", help="comma-separated slugs to download again (e.g. with looser limits)")
    ap.add_argument("--time-cap", type=int, default=TIME_CAP); ap.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    ap.add_argument("--basis", default=None, help="GBIF basisOfRecord filter, e.g. HUMAN_OBSERVATION (field photos)")
    ap.add_argument("--seed-from", default=None, help="existing dataset dir: reuse its images of the --basis type and "
                                                       "only download the rest up to --cap")
    a = ap.parse_args()
    TIME_CAP, MAX_BYTES = a.time_cap, a.max_bytes                    # large herbarium scans need more time/bytes
    for slug in filter(None, a.redo.split(",")):
        if os.path.exists(f"{a.out}_parts/{slug}.json"): os.remove(f"{a.out}_parts/{slug}.json")
    seed_rows = {}
    if a.seed_from:
        for r in csv.DictReader(open(os.path.join(a.seed_from, "manifest.csv"))):
            if a.basis is None or r["basis"] == a.basis: seed_rows.setdefault(r["class"], []).append(r)
    rng = random.Random(42); manifest, summary = [], []
    part = a.out + "_parts"; os.makedirs(part, exist_ok=True)       # per-species records, so a rerun resumes
    for name in SPECIES:
        t0 = time.time(); slug = name.lower().replace(" ", "_")
        if os.path.exists(f"{part}/{slug}.json"):
            rec = json.load(open(f"{part}/{slug}.json")); manifest += rec["kept"]; summary.append(rec["summary"])
            print(f"{slug}: already done, skipping", flush=True); continue
        d = os.path.join(a.out, slug)                                  # leftovers of an interrupted species
        if os.path.isdir(d):
            for f in os.listdir(d): os.remove(os.path.join(d, f))
        os.makedirs(d, exist_ok=True); seed = []
        for r in seed_rows.get(slug, [])[:a.cap]:                         # reuse already-downloaded images
            f = f"{slug}/{slug}_{len(seed):04d}.jpg"
            shutil.copy2(os.path.join(a.seed_from, r["file"]), os.path.join(a.out, f)); seed.append({**r, "file": f})
        key, matched = accepted_key(name)
        need = a.cap - len(seed)
        total, cands = candidates(key, int(need * 2.5) + 50 if need > 0 else 0, rng, a.basis, {r["url"] for r in seed})
        kept = download_class(slug, cands, a.cap, a.out, a.workers, kept=seed)
        for c in kept: c["class"] = slug; c["species"] = name
        manifest += kept
        herb = sum(c["basis"] == "PRESERVED_SPECIMEN" for c in kept)
        summary.append(dict(species=name, slug=slug, taxon_key=key, matched=matched, available=total, kept=len(kept),
                            herbarium=herb, reused=len(seed)))
        json.dump(dict(kept=kept, summary=summary[-1]), open(f"{part}/{slug}.json", "w"))
        print(f"{slug:26s} available={total:6d} candidates={len(cands):5d} reused={len(seed):4d} kept={len(kept):4d} "
              f"herbarium={herb:4d} ({time.time()-t0:.0f}s)", flush=True)
    dropped = [s for s in summary if s["kept"] < a.min]
    for s in dropped:
        d = os.path.join(a.out, s["slug"])
        if os.path.isdir(d):
            for f in os.listdir(d): os.remove(os.path.join(d, f))
            os.rmdir(d)
    manifest = [m for m in manifest if m["class"] not in {s["slug"] for s in dropped}]
    with open(os.path.join(a.out, "manifest.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "class", "species", "occurrence", "country", "basis", "license",
                                          "rights_holder", "dataset", "url"])
        w.writeheader(); w.writerows(manifest)
    with open(os.path.join(a.out, "species_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
    print(f"done: {len(summary) - len(dropped)} species kept, {len(dropped)} dropped (<{a.min}): "
          f"{[s['species'] for s in dropped]}; {len(manifest)} images; manifest at {a.out}/manifest.csv")

if __name__ == "__main__":
    main()
