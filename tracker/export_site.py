"""Write the map site's data files from the national database, one folder per district.

  python3 -m tracker.export_site --division Barishal --out preview/site

Copies the site's page and scripts from site/ into the output folder and writes:
  data/districts.js                 the district list for the page's picker
  data/<district>/works.json        works placed in the district (same fields as the first pipeline's file)
  data/<district>/lines.geojson     road lines of those works
  data/<district>/flags.json        plan packages never tendered
  data/<district>/population.json   2022 population per upazila
  data/<district>/areas.geojson     upazila shapes (needs data/boundaries/hdx/bgd_admin3.geojson; skipped without it)
  data/<district>/facilities.json   LGED facility points (Barishal only so far)
Works that could not be placed in one district are left out.
"""
import datetime, glob, json, os, re, shutil, sys
from collections import defaultdict
from . import db
from .places import Gazetteer
from .prices import load as load_prices
from .unitcost import multi_part

slug = lambda name: re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
dump = lambda obj, path: json.dump(obj, open(path, "w"), ensure_ascii=False, separators=(",", ":"))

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
def simp_geom(g, tol=0.0004, min_pts=4):
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    out = []
    for poly in polys:
        rings = [[[round(x, 5), round(y, 5)] for x, y, *_ in simplify(r, tol)] for r in poly]
        rings = [r for r in rings if len(r) >= min_pts]
        if rings and len(rings[0]) >= min_pts: out.append(rings)
    return {"type": "MultiPolygon", "coordinates": out}

def works_of(con, district, road_info, P):
    projects, pidx, works, lines = [], {}, [], []
    for r in con.execute("SELECT w.*, o.office_name FROM works w JOIN offices o USING(office_id) WHERE w.district=? ORDER BY w.value_bdt DESC", (district,)):
        pn = r["project"]
        if pn and pn not in pidx: pidx[pn] = len(projects); projects.append(pn)
        rids = json.loads(r["roads"]) if r["roads"] else []
        w = {"id": r["tender_id"], "t": r["title"], "s": r["status"], "raw": r["egp_status"], "k": r["kind"], "a": r["agency_type"], "ag": r["agency"],
             "u": r["upazila"], "o": re.sub(r"^Office of the ", "", r["office_name"] or "", flags=re.I), "c": r["contractor"], "v": r["value_bdt"], "y": r["year"],
             "pub": r["publish_date"], "aw": r["award_date"], "sg": r["signed_date"], "st": r["start_date"], "en": r["end_date"], "ex": r["expected_date"],
             "p": pidx.get(pn), "f": r["funds"], "dp": r["development_partner"], "m": r["method"], "ps": r["proposed_start"], "d": district,
             "br": r["bids_received"], "bs": r["bids_responsive"], "cid": r["contractor_id"], "loc": r["location"], "pr": r["precision"],
             "r": [[c, *road_info[c]] for c in rids if c in road_info], "es": r["plan_estimate_bdt"], "pf": r["plan_fy"],
             "x": round(r["lon"], 5), "z": round(r["lat"], 5), "url": r["source_url"],
             "fl": r["flags"].split(",") if r["flags"] else None, "dms": r["flag_share"],
             "rp": json.loads(r["retender_prev"]) if r["retender_prev"] else None, "rn": json.loads(r["retender_next"]) if r["retender_next"] else None,
             "rtn": r["attempt"] if (r["attempt"] or 1) >= 2 else None,
             "q": r["quantity"], "qu": r["quantity_unit"], "wt": r["work_type"], "qm": 1 if r["quantity"] and multi_part(r["title"]) else None}
        works.append({k: v for k, v in w.items() if v not in (None, "", [])})
        if r["precision"] == "road":
            for c in rids:
                line = con.execute("SELECT parts FROM road_lines WHERE road_code=?", (c,)).fetchone()
                if line: lines.append({"type": "Feature", "properties": {"id": r["tender_id"]}, "geometry": {"type": "MultiLineString", "coordinates": json.loads(line["parts"])}})
    ids = {w["id"] for w in works}                      # attempt links must stay inside the file
    for w in works:
        for k in ("rp", "rn"):
            if k in w:
                w[k] = [i for i in w[k] if i in ids]
                if not w[k]: del w[k]
    return projects, works, lines

def idle_plans(con, G, district):
    """Open and limited-tender plan packages whose financial year ended 6+ months ago, with no tender linked (as in scrapers/build_flags.py)."""
    cutoff = datetime.date.today() - datetime.timedelta(days=183)
    finished = lambda fy: (lambda m: bool(m) and datetime.date(int(m.group(2)), 6, 30) <= cutoff)(re.match(r"(\d{4})-(\d{4})$", fy or ""))
    used = {(r[0], pk(r[1])) for r in con.execute("SELECT p.office_id, p.package_no FROM works w JOIN plans p ON p.plan_id=w.plan_id")}
    last = {}
    rows = con.execute("""SELECT p.*, o.office_name, o.agency_type, o.multi, o.district AS home FROM plans p JOIN offices o USING(office_id)
                          WHERE o.district=? OR o.multi=1 ORDER BY p.plan_id""", (district,)).fetchall()
    for p in rows: last[(p["office_id"], pk(p["package_no"]), p["fy"])] = p          # keep the last revision
    out = []
    for p in last.values():
        if p["method"] not in ("OTM", "LTM") or not finished(p["fy"]) or (p["office_id"], pk(p["package_no"])) in used: continue
        if p["multi"]:
            text = re.sub(r"[A-Za-z']+[ -]*(Circle|Division|Zone|Region)\b", " ", p["description"] + " " + p["package_no"], flags=re.I)
            stated, named = G.stated_districts(text), G.find_districts(text)
            place = next(iter(stated)) if len(stated) == 1 else (next(iter(named)) if len(named) == 1 and not stated else None)
            if place != district: continue
        out.append({"fy": p["fy"], "a": p["agency_type"], "o": re.sub(r"^Office of the ", "", p["office_name"], flags=re.I), "pk": p["package_no"],
                    "t": p["description"][:220], "es": p["estimated_cost_bdt"], "m": p["method"], "pj": p["project"]})
    return sorted(out, key=lambda p: -(p["es"] or 0))

def main(argv):
    out = argv[argv.index("--out") + 1] if "--out" in argv else "preview/site"
    con, G, P = db.connect(), Gazetteer(), load_prices()
    if "--division" in argv: districts = [d for d, v in G.division.items() if v == argv[argv.index("--division") + 1]]
    elif "--district" in argv: districts = [argv[argv.index("--district") + 1]]
    else: raise SystemExit(__doc__)
    os.makedirs(f"{out}/data", exist_ok=True)
    for f in glob.glob("site/*.html") + glob.glob("site/*.js"): shutil.copy(f, out)
    road_info = {r["road_code"]: [r["name"], r["type"], r["length_km"]] for r in con.execute("SELECT road_code, name, type, length_km FROM roads")}
    shapes = defaultdict(list)
    if os.path.exists("data/boundaries/hdx/bgd_admin3.geojson"):
        for f in json.load(open("data/boundaries/hdx/bgd_admin3.geojson"))["features"]:
            p = f["properties"]
            if p["adm2_name"] in districts:
                shapes[p["adm2_name"]].append({"type": "Feature", "properties": {"u": p["adm3_name"], "d": p["adm2_name"], "area_sqkm": round(p["area_sqkm"], 1)},
                                               "geometry": simp_geom(f["geometry"])})
    else: print("no boundary file here: upazila shapes left out")
    fac = json.load(open("site/data/facilities.json")) if os.path.exists("site/data/facilities.json") else None
    today, index = datetime.date.today().isoformat(), []
    for d in sorted(districts, key=lambda d: (d != "Barishal", d)):
        projects, works, lines = works_of(con, d, road_info, P)
        if not works: continue
        folder = f"{out}/data/{slug(d)}"; os.makedirs(folder, exist_ok=True)
        units = [u["name"] for u in G.upazilas.get(d, [])]
        dump({"generated": today, "district": d, "projects": projects, "upazilas": units, "works": works,
              "prices": {"base": P["base"], "label": P["label"], "f": {str(y): f for y, f in P["factor"].items()}}}, f"{folder}/works.json")
        dump({"type": "FeatureCollection", "features": lines}, f"{folder}/lines.geojson")
        dump({"generated": today, "idle_plans": idle_plans(con, G, d)}, f"{folder}/flags.json")
        dump({"year": 2022, "source": "BBS Population and Housing Census 2022 figures as published on HDX (cod-ps-bgd)",
              "upazilas": {u["name"]: {"pop": u["pop"]} for u in G.upazilas.get(d, []) if u["pop"]}}, f"{folder}/population.json")
        if shapes[d]: dump({"type": "FeatureCollection", "features": shapes[d]}, f"{folder}/areas.geojson")
        rows = [[r[0], r[1], r[2], r[3], G.match_unit(r[4], d) or r[4]] for r in fac["rows"]] if fac and d == "Barishal" else []
        dump({"source": fac["source"] if fac else None, "fetched": fac.get("fetched") if fac else None, "rows": rows}, f"{folder}/facilities.json")
        value = sum(w.get("v") or 0 for w in works)
        index.append({"name": d, "slug": slug(d), "works": len(works), "value": value})
        print(f"{d}: {len(works):,} works, {round(value / 1e7):,} crore, {len(lines)} road lines, {os.path.getsize(folder + '/works.json') // 1024:,} KB")
    open(f"{out}/data/districts.js", "w").write("window.TRACKER_DISTRICTS=" + json.dumps(index, ensure_ascii=False) + ";\n")
    print(f"wrote {out} | serve with: python3 -m http.server 8643 --directory {out}")

if __name__ == "__main__": main(sys.argv[1:])
