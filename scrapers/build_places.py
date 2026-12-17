"""National gazetteer: data/places.json with every district and upazila-level unit (BBS boundaries from HDX, 2022 population).
Reads data/boundaries/hdx/bgd_admin{2,3}.geojson and data/population/hdx/bgd_admpop_adm{2,3}_2022.csv (not in git; see SCRAPING_FINDINGS.md).
Each place: HDX pcode, BBS geocode, name, parent names, centroid of its largest polygon, bounding box, area, population."""
import csv, json, re

def shape(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    best, box = None, [180, 90, -180, -90]
    for poly in polys:
        r = poly[0]; A = cx = cy = 0
        for (x0, y0), (x1, y1) in zip(r, r[1:]):
            k = x0 * y1 - x1 * y0; A += k; cx += (x0 + x1) * k; cy += (y0 + y1) * k
            box = [min(box[0], x0), min(box[1], y0), max(box[2], x0), max(box[3], y0)]
        if A and (best is None or abs(A) > best[0]): best = (abs(A), [round(cx / (3 * A), 5), round(cy / (3 * A), 5)])
    return best[1], [round(v, 4) for v in box]

def pop_table(path, col):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        out[r[col]] = {"pop": int(r["T_TL"]), "name": r[col.replace("PCODE", "NAME")], "parent": r.get("ADM2_NAME")}
    return out
norm = lambda s: re.sub(r"[^a-z]", "", s.lower().replace("sadar", ""))

pop2, pop3 = pop_table("data/population/hdx/bgd_admpop_adm2_2022.csv", "ADM2_PCODE"), pop_table("data/population/hdx/bgd_admpop_adm3_2022.csv", "ADM3_PCODE")
districts, upazilas, used = [], [], set()
for f in json.load(open("data/boundaries/hdx/bgd_admin2.geojson"))["features"]:
    p = f["properties"]; c, box = shape(f["geometry"])
    districts.append({"pcode": p["adm2_pcode"], "bbs": p["adm2_srcid"], "name": p["adm2_name"], "division": p["adm1_name"],
                      "centroid": c, "bbox": box, "area_sqkm": round(p["area_sqkm"], 1), "pop": (pop2.get(p["adm2_srcid"]) or {}).get("pop")})
for f in json.load(open("data/boundaries/hdx/bgd_admin3.geojson"))["features"]:
    p = f["properties"]; c, box = shape(f["geometry"]); s = p["adm3_srcid"]
    code = s[:6] + s[-2:] if len(s) == 10 else s          # boundary BD10040009 -> population BD100409
    hit = pop3.get(code)
    if not hit:                                           # fall back to the name within the same district
        cands = [k for k, v in pop3.items() if k[:6] == s[:6] and norm(v["name"]) == norm(p["adm3_name"])]
        code, hit = (cands[0], pop3[cands[0]]) if len(cands) == 1 else (None, None)
    if code: used.add(code)
    upazilas.append({"pcode": p["adm3_pcode"], "bbs": s, "name": p["adm3_name"], "district": p["adm2_name"], "division": p["adm1_name"],
                     "centroid": c, "bbox": box, "area_sqkm": round(p["area_sqkm"], 1), "pop": hit["pop"] if hit else None,
                     "pop_name": hit["name"] if hit and hit["name"] != p["adm3_name"] else None})
extra = [{"bbs": k, "name": v["name"], "district": v["parent"], "pop": v["pop"]} for k, v in pop3.items() if k not in used]
json.dump({"source": "BBS boundaries and 2022 population via OCHA HDX (CC BY-IGO)", "districts": districts, "upazilas": upazilas,
           "population_rows_without_boundary": extra}, open("data/places.json", "w"), ensure_ascii=False, indent=0)
print("districts", len(districts), "with pop", sum(d["pop"] is not None for d in districts))
print("upazilas", len(upazilas), "with pop", sum(u["pop"] is not None for u in upazilas), "| population rows without a boundary:", len(extra))
print("population covered:", sum(u["pop"] or 0 for u in upazilas), "of", sum(v["pop"] for v in pop3.values()))
