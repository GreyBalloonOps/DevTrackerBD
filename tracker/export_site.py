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
from . import db, rules
from .places import Gazetteer
from .prices import load as load_prices
from .unitcost import multi_part

con_global = []          # the open database, for write_area
slug = lambda name: re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

EMAIL = re.compile(r"[\w.+&-]+@[\w-]+(?:\.[\w-]+)+")
def mask_emails(text, contractor=False):
    """e-GP lists a few contractors under an email address. The site never shows one: in a contractor name it becomes
    "(name given as an email address #xxxx)", where #xxxx is a short hash of the address, so works of one firm stay together
    in its profile without the address being readable; elsewhere "(email address removed)". The database keeps the original,
    and the tender's e-GP link still shows it."""
    if not isinstance(text, str) or "@" not in text: return text
    import hashlib
    tag = lambda m: f"(name given as an email address #{hashlib.sha1(m.group(0).lower().encode()).hexdigest()[:4]})"
    return EMAIL.sub(tag if contractor else "(email address removed)", text)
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

def simp_line(coords, tol=0.00005):
    """A road stretch for the map: 5 decimals (about 1 m), consecutive repeats dropped, Douglas-Peucker at about 5 m."""
    pts = []
    for x, y, *_ in coords:
        p = [round(x, 5), round(y, 5)]
        if not pts or p != pts[-1]: pts.append(p)
    return simplify(pts, tol) if len(pts) > 2 else pts

def rhd_rows(con):
    """{tender_id: [rows of rhd_work_roads]} (tracker/rhd_match.py), or {} without the table."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='rhd_work_roads'").fetchone(): return {}
    out = defaultdict(list)
    for r in con.execute("SELECT * FROM rhd_work_roads ORDER BY tender_id, rd_nr, ch_from_km"): out[r["tender_id"]].append(dict(r))
    return out

def works_of(con, district, road_info, P, rhd=None):
    projects, pidx, works, lines = [], {}, [], []
    rhd = rhd or {}
    assets = {a["id"]: a for a in json.load(open("data/asset_aliases.json", encoding="utf-8"))["assets"]} if os.path.exists("data/asset_aliases.json") else {}
    owners = {r[0]: r[1] for r in con.execute("""SELECT a.tender_id, json_array_length(json_extract(a.data, '$.owners')) FROM award_details a JOIN works w USING(tender_id)
                                                WHERE w.district=? AND a.data LIKE '%"owners"%'""", (district,))}   # number of beneficial owners declared (names not exported)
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
             "nt": r["notes"].split(",") if r["notes"] else None, "lw": [float(x) for x in r["lottery"].split(",")] if r["lottery"] else None,
             "na": None if not rules.is_goods(r["nature"], r["title"]) else ((r["nature"] or "")[:1] if not rules.is_works(r["nature"]) else "G"),
             "bo": owners.get(r["tender_id"]),
             "rp": json.loads(r["retender_prev"]) if r["retender_prev"] else None, "rn": json.loads(r["retender_next"]) if r["retender_next"] else None,
             "rtn": r["attempt"] if (r["attempt"] or 1) >= 2 else None,
             "q": r["quantity"], "qu": r["quantity_unit"], "wt": r["work_type"], "qm": 1 if r["quantity"] and multi_part(r["title"]) else None,
             # RHD roads named in the title (tracker/rhd_match.py): [road no., name, from km, to km, confidence]; drawn only when placed on them
             "rr": [[x["rd_nr"], x["road_name"], x["ch_from_km"], x["ch_to_km"], x["confidence"][0]] for x in rhd.get(r["tender_id"], [])] or None,
             "an": [assets[r["asset"]]["name"], assets[r["asset"]].get("name_bn")] if r["asset"] in assets else None}   # asset the work is placed at
        w = {k: mask_emails(v, contractor=(k == "c")) for k, v in w.items()}
        works.append({k: v for k, v in w.items() if v not in (None, "", [])})
        if r["precision"] == "rhd_road":
            for x in rhd.get(r["tender_id"], []):
                if x["confidence"] not in ("high", "medium") or not x["geometry"]: continue
                g = json.loads(x["geometry"])
                if g["type"] == "Point": continue                         # the work's own dot marks a point chainage
                parts = [simp_line(c) for c in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]])]
                parts = [c for c in parts if len(c) >= 2]
                if parts: lines.append({"type": "Feature", "properties": {"id": r["tender_id"], "r": 1}, "geometry": {"type": "MultiLineString", "coordinates": parts}})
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

def rhd_network(con, districts, G):
    """RHD's road network as a faint background for the map: one line per road number (the LRS layer, else the single-line
    layer), simplified to about 30 m, kept when it enters the area's bounding box. Properties: n road number."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='rhd_road_lines'").fetchone(): return None
    boxes = [G.districts[d]["bbox"] for d in districts if d in G.districts]
    if not boxes: return None
    x0, y0, x1, y1 = min(b[0] for b in boxes) - .05, min(b[1] for b in boxes) - .05, max(b[2] for b in boxes) + .05, max(b[3] for b in boxes) + .05
    best = {}
    for r in con.execute("SELECT rd_nr, source, parts FROM rhd_road_lines"):
        if r["rd_nr"] not in best or (r["source"] == "lrs_network" and best[r["rd_nr"]][0] != "lrs_network"): best[r["rd_nr"]] = (r["source"], r["parts"])
    feats = []
    for rd, (src, parts) in sorted(best.items()):
        out = []
        for p in json.loads(parts):
            run = []
            for x, y, *_ in p + [[999, 999]]:                       # split into runs inside the box (the sentinel ends the last run)
                if x0 <= x <= x1 and y0 <= y <= y1: run.append([x, y])
                else:
                    if len(run) >= 2: out.append(simp_line(run, 0.0003))
                    run = []
        out = [c for c in out if len(c) >= 2]
        if out: feats.append({"type": "Feature", "properties": {"n": rd}, "geometry": {"type": "MultiLineString", "coordinates": out}})
    return {"type": "FeatureCollection", "features": feats}

def write_area(folder, name, level, districts, parts, P, G, shapes, fac, today):
    """One data folder for a district or a whole division. parts: [(district, projects, works, lines, idle)]."""
    os.makedirs(folder, exist_ok=True)
    projects, pidx, works, lines, idle = [], {}, [], [], []
    for d, pr, ws, ls, idl in parts:
        remap = {}
        for i, pn in enumerate(pr):
            if pn not in pidx: pidx[pn] = len(projects); projects.append(pn)
            remap[i] = pidx[pn]
        for w in ws:
            if "p" in w: w["p"] = remap[w["p"]]
        works += ws; lines += ls; idle += [dict(x, d=d) for x in idl]
    units = [(u["name"], d) for d in districts for u in G.upazilas.get(d, [])]
    # works.json is an index; each district's works are in works-<district>.json, loaded by the page as needed
    # (one file of the whole division would pass GitHub's 50 MB file limit). Project numbers ("p") index the index's list.
    by_d = defaultdict(list)
    for w in works: by_d[w.get("d")].append(w)
    for f in glob.glob(f"{folder}/works-*.json"): os.remove(f)
    parts = {}
    for d in districts:
        parts[d] = f"works-{slug(d)}.json"
        dump({"district": d, "works": by_d.get(d, [])}, f"{folder}/{parts[d]}")
    dump({"generated": today, "district": name, "level": level, "districts": districts, "projects": projects,
          "upazilas": [u for u, _ in units], "upazilaDistrict": {u: d for u, d in units}, "parts": parts,
          "counts": {d: len(by_d.get(d, [])) for d in districts},
          "prices": {"base": P["base"], "label": P["label"], "f": {str(y): f for y, f in P["factor"].items()}}}, f"{folder}/works.json")
    dump({"type": "FeatureCollection", "features": lines}, f"{folder}/lines.geojson")
    net = rhd_network(con_global[0], districts, G) if con_global else None
    if net: dump(net, f"{folder}/rhd_network.geojson")
    dump({"generated": today, "idle_plans": sorted(idle, key=lambda p: -(p["es"] or 0))}, f"{folder}/flags.json")
    dump({"year": 2022, "source": "BBS Population and Housing Census 2022 figures as published on HDX (cod-ps-bgd)",
          "upazilas": {u["name"]: {"pop": u["pop"]} for d in districts for u in G.upazilas.get(d, []) if u["pop"]}}, f"{folder}/population.json")
    feats = [f for d in districts for f in shapes.get(d, [])]
    if feats: dump({"type": "FeatureCollection", "features": feats}, f"{folder}/areas.geojson")
    rows = [[r[0], r[1], r[2], r[3], G.match_unit(r[4], "Barishal") or r[4]] for r in fac["rows"]] if fac and "Barishal" in districts else []
    dump({"source": fac["source"] if fac else None, "fetched": fac.get("fetched") if fac else None, "rows": rows}, f"{folder}/facilities.json")
    value = sum(w.get("v") or 0 for w in works)
    big = max(os.path.getsize(f"{folder}/{f}") for f in parts.values())
    print(f"{name} ({level}): {len(works):,} works, {round(value / 1e7):,} crore, {len(lines):,} road lines; largest works file {big // 1024:,} KB")
    return {"name": name + (" division" if level == "division" else ""), "slug": slug(name + ("-division" if level == "division" else "")), "works": len(works), "value": value}

def stamp(out):
    """Version the page's own files so a browser never mixes new data with cached old code (or the reverse).
    The version is a short hash of every local script and data file; index.html gets it on each local script tag (?v=)
    and in window.TRACKER_VERSION, which the page appends to every data file it fetches. CDN links are left alone."""
    import hashlib
    h = hashlib.sha1()
    for f in sorted(glob.glob(f"{out}/*.js") + glob.glob(f"{out}/*.css") + glob.glob(f"{out}/data/**/*", recursive=True)):
        if os.path.isfile(f):
            h.update(os.path.relpath(f, out).encode()); h.update(open(f, "rb").read())
    v = h.hexdigest()[:10]
    path = f"{out}/index.html"
    s = open(path, encoding="utf-8").read()
    s = re.sub(r'(<script src="(?!https?:|//)[^"?]+)(\?v=[^"]*)?"', lambda m: f'{m.group(1)}?v={v}"', s)
    s = re.sub(r'(<link rel="stylesheet" href="(?!https?:|//)[^"?]+)(\?v=[^"]*)?"', lambda m: f'{m.group(1)}?v={v}"', s)
    s = re.sub(r"window\.TRACKER_VERSION='[^']*'", f"window.TRACKER_VERSION='{v}'", s)
    open(path, "w", encoding="utf-8").write(s)
    return v

def main(argv):
    """--division Barishal   one folder with every district of the division (the site's district filter picks one)
       --district Bhola      one folder for one district
       --out site            write into the repository's site/ folder (for publishing); default preview/site"""
    out = argv[argv.index("--out") + 1] if "--out" in argv else "preview/site"
    con, G, P = db.connect(), Gazetteer(), load_prices()
    con_global[:] = [con]
    if "--division" in argv:
        name = argv[argv.index("--division") + 1]; level = "division"
        districts = sorted((d for d, v in G.division.items() if v == name), key=lambda d: (d != name, d))
    elif "--district" in argv:
        name = argv[argv.index("--district") + 1]; level = "district"; districts = [name]
    else: raise SystemExit(__doc__)
    os.makedirs(f"{out}/data", exist_ok=True)
    if os.path.abspath(out) != os.path.abspath("site"):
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
    src = "data/sources/facilities_barishal.json" if os.path.exists("data/sources/facilities_barishal.json") else "site/data/facilities.json"
    fac = json.load(open(src)) if os.path.exists(src) else None
    today = datetime.date.today().isoformat()
    parts, rhd = [], rhd_rows(con)
    for d in districts:
        projects, works, lines = works_of(con, d, road_info, P, rhd)
        if works: parts.append((d, projects, works, lines, idle_plans(con, G, d)))
    entry = write_area(f"{out}/data/{slug(name + ('-division' if level == 'division' else ''))}", name, level, [p[0] for p in parts], parts, P, G, shapes, fac, today)
    open(f"{out}/data/districts.js", "w").write("window.TRACKER_DISTRICTS=" + json.dumps([entry], ensure_ascii=False) + ";\n")
    print("version", stamp(out))
    print(f"wrote {out}" + ("" if out == "site" else f" | serve with: python3 -m http.server 8643 --directory {out}"))

if __name__ == "__main__": main(sys.argv[1:])
