"""Pack LGED GIS facility layers into site/data/facilities.json: rows of [kind, lon, lat, name, upazila]."""
import json
from collections import Counter
upz = {u["id"]: u["text"] for u in json.load(open("data/barishal_upazilas.json"))}
def feats(layer): return json.load(open(f"data/facilities/{layer}.geojson"))["features"]
rows = []
def add(kind, f, name=None):
    g = f["geometry"]
    if not g or g["type"] != "Point": return
    x, y = g["coordinates"][:2]
    rows.append([kind, round(x, 5), round(y, 5), (name or "").strip(), upz.get(f["properties"].get("upazila_id"), "")])
for f in feats("dpe"):
    p = f["properties"]; cat = p.get("category")
    kind = "primary_govt" if cat == "A" else "madrasa" if p.get("type") == 225 or cat in ("G", "H") else "primary_other"
    add(kind, f, p.get("institutio"))
for f in feats("pof"):   # general infrastructure layer: take the kinds the school layer lacks; codes without a published name are skipped
    t = f["properties"].get("type")
    if t == 215: add("high_school", f)
    elif t == 210: add("college", f)
    elif t == 130: add("post_office", f)
for f in feats("hc"): add("health_complex" if f["properties"].get("type") == 110 else "fwc", f, f["properties"].get("name"))
for f in feats("cc"): add("clinic", f, f["properties"].get("name"))
for f in feats("gc"): add("growth_centre", f, f["properties"].get("name"))
for f in feats("sb"): add("market", f, f["properties"].get("name"))
for f in feats("cs"): add("shelter", f, f["properties"].get("name"))
for f in feats("as_"): add("housing", f, f["properties"].get("name"))
json.dump({"source": "LGED GIS portal (gis.lged.gov.bd), public map layers", "fetched": "2026-12-16", "rows": rows},
          open("site/data/facilities.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(rows), Counter(r[0] for r in rows)); print("no upazila", sum(not r[4] for r in rows), "| named", sum(bool(r[3]) for r in rows))
