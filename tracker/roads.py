"""LGED roads for a district: the road list from RSDMS and the road lines from LGED's GIS portal, into the database.

  python3 -m tracker.roads --district Bhola
  python3 -m tracker.roads --division Barishal

One request at a time with a pause; responses are saved in data/raw/roads/ and reused.
"""
import json, os, random, sys, time, urllib.parse, urllib.request
from . import db
from .places import Gazetteer, canon
from .egp import UA

RSDMS, GIS, RAW = "https://rsdms.lged.gov.bd/LandingPage/", "https://gis.lged.gov.bd/GeoServerGateway/ows?", "data/raw/roads"

class Unavailable(Exception): pass
gis_up = True      # set to False for the rest of the run once the GIS server fails

def get(name, url):
    path = f"{RAW}/{name}.json"
    if os.path.exists(path) and os.path.getsize(path) > 0: return json.load(open(path))
    for attempt in range(4):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180).read().decode("utf-8", "replace")); break
        except Exception as e:
            print("  retry", name, str(e)[:80], flush=True); time.sleep(15 * (attempt + 1))
    else: raise Unavailable(f"{name} failed four times")
    os.makedirs(RAW, exist_ok=True); json.dump(d, open(path, "w")); time.sleep(random.uniform(1.5, 2.5))
    return d

def lged_districts(G):
    """LGED's district ids by gazetteer name (RSDMS groups districts under division ids 1 to 8)."""
    out = {}
    for div in range(1, 9):
        for d in get(f"division_{div}", f"{RSDMS}GetDistrictByDivision?id={div}"):
            name = G.dkey.get(canon(d["text"]))
            if name: out[name] = d["id"]
            else: print("  LGED district not matched to the gazetteer:", d["text"], flush=True)
    return out

def district(con, G, name, lged_id):
    con.execute("CREATE TABLE IF NOT EXISTS road_lines (road_code TEXT PRIMARY KEY, parts TEXT)")
    upz = get(f"upazilas_{lged_id}", f"{RSDMS}GetUpazilaByDistrict?id={lged_id}")
    global gis_up
    n_roads = n_lines = 0; unmatched = []
    for u in upz:
        unit = G.match_unit(u["text"], name)
        if not unit: unmatched.append(u["text"])
        for r in get(f"roads_{u['id']}", f"{RSDMS}GetRoadList?districtID={lged_id}&upazilaID={u['id']}"):
            db.upsert(con, "roads", {"road_code": str(r["ROADCODE"]), "district": name, "upazila": unit, "lged_upazila_id": u["id"], "name": r["ROADNAME"],
                                     "type": r["ROADTYPENAME"], "length_km": r["ROADLENGTH"], "data": json.dumps(r, ensure_ascii=False)}, ["road_code"]); n_roads += 1
        q = urllib.parse.urlencode({"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "outputFormat": "application/json",
                                    "srsName": "EPSG:4326", "typeNames": "vd_rdl_segment", "cql_filter": f"upazila_id={u['id']}"})
        lines = {}
        try: feats = get(f"segments_{u['id']}", GIS + q).get("features", []) if gis_up else []
        except Unavailable:
            gis_up = False; feats = []
            print("  the GIS server is not answering: road lists only this time; run again later for the lines", flush=True)
        segs = []
        for f in feats:
            g = f["geometry"]
            if g: lines.setdefault(str(f["properties"]["rd_code"]), []).extend([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"])
            p = f["properties"]
            if g and p.get("from_chain") is not None and p.get("to_chain") is not None:      # chainage per segment, for bridges (tracker/assets_place.py)
                cs = g["coordinates"] if g["type"] == "LineString" else [c for part in g["coordinates"] for c in part]
                segs.append((str(p["rd_code"]), p.get("rd_sec_sl_no") or p.get("rd_seg_id") or len(segs), p["from_chain"], p["to_chain"],
                             json.dumps([[round(x, 6), round(y, 6)] for x, y, *_ in cs], separators=(",", ":"))))
        if segs:
            con.execute("CREATE TABLE IF NOT EXISTS road_segments (road_code TEXT, seg INTEGER, from_m REAL, to_m REAL, coords TEXT, PRIMARY KEY (road_code, seg))")
            con.executemany("INSERT OR REPLACE INTO road_segments VALUES (?,?,?,?,?)", segs)
        for code, parts in lines.items():
            con.execute("INSERT OR REPLACE INTO road_lines VALUES (?,?)", (code, json.dumps([[[round(x, 5), round(y, 5)] for x, y in p] for p in parts], separators=(",", ":"))))
        n_lines += len(lines); con.commit()
    print(f"{name}: {len(upz)} upazilas, {n_roads} roads, {n_lines} with lines" + (f" | LGED upazilas not matched: {unmatched}" if unmatched else ""), flush=True)

def main(argv):
    con, G = db.connect(), Gazetteer()
    ids = lged_districts(G)
    if "--district" in argv: names = [argv[argv.index("--district") + 1]]
    elif "--division" in argv: names = [d for d, v in G.division.items() if v == argv[argv.index("--division") + 1]]
    else: raise SystemExit(__doc__)
    for name in names:
        if name not in ids: print("no LGED id for", name); continue
        district(con, G, name, ids[name])

if __name__ == "__main__": main(sys.argv[1:])
