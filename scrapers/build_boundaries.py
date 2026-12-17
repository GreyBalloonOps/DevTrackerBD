"""Upazila and district shapes for the site, from the HDX/BBS boundary file (CC BY-IGO).
Source: https://data.humdata.org/dataset/cod-ab-bgd  -> data/boundaries/hdx/bgd_admin{2,3}.geojson
Output: site/data/areas.geojson (upazilas of the districts in DISTRICTS), data/boundaries/districts_simplified.geojson (all 64)."""
import json
DISTRICTS = {"Barishal"}
# HDX upazila name -> the name used in LGED's road database (the tracker's upazila key)
NAMES = {"Agailjhara": "AGAILJHARA", "Babuganj": "BABUGANJ", "Bakerganj": "BAKERGANJ", "Banaripara": "BANARIPARA",
         "Barishal City Corporation": "BARISHAL-S", "Barishal Sadar (Kotwali)": "BARISHAL-S", "Gaurnadi": "GOURANADI",
         "Hijla": "HIZLA", "Mehendiganj": "MEHENDIGANJ", "Muladi": "MULADI", "Ujirpur": "UZIRPUR"}

def simplify(pts, tol):
    """Douglas-Peucker on a ring (iterative)."""
    if len(pts) < 5: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = pts[a][:2], pts[b][:2]; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        best, idx = 0, None
        for i in range(a + 1, b):
            x, y = pts[i][:2]
            d = ((x - x1) ** 2 + (y - y1) ** 2) if L == 0 else (dy * x - dx * y + x2 * y1 - y2 * x1) ** 2 / L
            if d > best: best, idx = d, i
        if idx is not None and best > tol * tol: keep[idx] = True; stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]
def simp_geom(g, tol, min_pts=4):
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    out = []
    for poly in polys:
        rings = [[[round(x, 5), round(y, 5)] for x, y, *_ in simplify(r, tol)] for r in poly]
        rings = [r for r in rings if len(r) >= min_pts]
        if rings and len(rings[0]) >= min_pts: out.append(rings)
    return {"type": "MultiPolygon", "coordinates": out}

adm3 = json.load(open("data/boundaries/hdx/bgd_admin3.geojson"))["features"]
feats = []
for f in adm3:
    p = f["properties"]
    if p["adm2_name"] in DISTRICTS:
        feats.append({"type": "Feature", "properties": {"u": NAMES.get(p["adm3_name"], p["adm3_name"].upper()), "name": p["adm3_name"], "d": p["adm2_name"],
                                                         "pcode": p["adm3_pcode"], "area_sqkm": round(p["area_sqkm"], 1)},
                      "geometry": simp_geom(f["geometry"], 0.0004)})
json.dump({"type": "FeatureCollection", "features": feats}, open("site/data/areas.geojson", "w"), separators=(",", ":"))
adm2 = json.load(open("data/boundaries/hdx/bgd_admin2.geojson"))["features"]
dist = [{"type": "Feature", "properties": {"d": f["properties"]["adm2_name"], "division": f["properties"]["adm1_name"], "pcode": f["properties"]["adm2_pcode"],
                                            "area_sqkm": round(f["properties"]["area_sqkm"], 1)}, "geometry": simp_geom(f["geometry"], 0.002)} for f in adm2]
json.dump({"type": "FeatureCollection", "features": dist}, open("data/boundaries/districts_simplified.geojson", "w"), separators=(",", ":"))
import os
print(len(feats), "upazila shapes,", os.path.getsize("site/data/areas.geojson") // 1024, "KB |", len(dist), "districts,", os.path.getsize("data/boundaries/districts_simplified.geojson") // 1024, "KB")
print(sorted({f["properties"]["u"] for f in feats}))
