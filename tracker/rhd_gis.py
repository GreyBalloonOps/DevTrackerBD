"""RHD road lines and survey layers from the RHD GIS server (gis.rhd.gov.bd, ArcGIS REST), into rhd_* tables.

  python3 -m tracker.rhd_gis survey            # service and layer metadata -> data/raw/rhd/survey.json
  python3 -m tracker.rhd_gis collect           # road lines (+ small survey layers) -> data/raw/rhd/, then import
  python3 -m tracker.rhd_gis import            # import the saved raw files only (no web requests)

Read only. The server has a layer that is publicly writable by mistake: this module sends GET requests only, and only
to service/layer metadata (?f=json) or to .../query. `fetch` refuses any other operation.
One request at a time, 1.5 to 2.5 s apart. Raw responses are saved under data/raw/rhd/ and reused.
Database: writes only to tables named rhd_*, each import in one short transaction after all downloads are done.
"""
import json, os, random, re, sqlite3, sys, time, urllib.parse, urllib.request

BASE = "https://gis.rhd.gov.bd/server/rest/services/Hosted"
RAW = "data/raw/rhd"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
DB = os.environ.get("TRACKER_DB", "data/tracker.sqlite")
WRITE_OPS = re.compile(r"applyEdits|addFeatures|updateFeatures|deleteFeatures|calculate|append|truncate|addToDefinition|"
                       r"updateDefinition|deleteFromDefinition|uploads|replicas?|createReplica|synchronizeReplica", re.I)

# Services that may hold roads, surveys, traffic or works (names from the Hosted listing, 18 Dec 2026)
SURVEY = ["Centerline", "RHD_Road_Single_Line", "Highway_NRZ_wise", "Road_Category", "WAB_RHD_LRS_WFL1", "Route_for_Portal",
          "RoadCondition_2022_23_new", "Roughness_2022_23", "RHD_RUC", "ADT_2024", "TrafficData_2024_gdb", "Traffic_Loc_2024",
          "ongoing2025", "Ongoing_Road_2022_23", "PMP_ADP_Works_2025", "Proj_Data", "Proj_Mgt", "RoadwiseInfo_CSVTable",
          "Highway_info_from_field_2025", "Highway_info_from_field_2025_gdb", "Road_Master_Plan_Alignment", "Bridge_Culverts",
          "RHD_Zone_Poly", "Map", "RHD_Basemap"]

_last = [0.0]
def fetch(path, params=None, cache=None):
    """GET BASE/path?params as JSON. path must be a service, a layer, or a layer's /query."""
    params = dict(params or {}, f=params.get("f", "json") if params else "json")
    if WRITE_OPS.search(path) or not re.fullmatch(r"[A-Za-z0-9_()]*(/FeatureServer|/MapServer)?(/\d+)?(/query)?", path):
        raise ValueError(f"refusing non-read path: {path}")
    if cache and os.path.exists(cache) and os.path.getsize(cache) > 0: return json.load(open(cache))
    url = f"{BASE}/{path}?" + urllib.parse.urlencode(params) if path else f"{BASE}?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        wait = _last[0] + random.uniform(1.5, 2.5) - time.time()
        if wait > 0: time.sleep(wait)
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180).read()
            _last[0] = time.time(); d = json.loads(body.decode("utf-8", "replace"))
            if isinstance(d, dict) and "error" in d: raise RuntimeError(str(d["error"])[:200])
            break
        except Exception as e:
            _last[0] = time.time(); print("  retry", path, str(e)[:120], flush=True); time.sleep(10 * (attempt + 1))
    else: raise RuntimeError(f"{path} failed four times")
    if cache: os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(d, open(cache, "w"))
    return d

def count(svc_path, layer):
    return fetch(f"{svc_path}/{layer}/query", {"where": "1=1", "returnCountOnly": "true"}, f"{RAW}/meta/{svc_path.replace('/', '_')}_{layer}_count.json").get("count")

def survey():
    out = {}
    for name in SURVEY:
        svc = f"{name}/FeatureServer"
        try: s = fetch(svc, cache=f"{RAW}/meta/{name}.json")
        except Exception as e: out[name] = {"error": str(e)}; print(name, "ERROR", e); continue
        info = {"description": s.get("serviceDescription") or s.get("description"), "copyright": s.get("copyrightText"),
                "sr": (s.get("spatialReference") or {}).get("latestWkid") or (s.get("spatialReference") or {}).get("wkid"),
                "capabilities": s.get("capabilities"), "layers": []}
        for L in s.get("layers", []) + s.get("tables", []):
            m = fetch(f"{svc}/{L['id']}", cache=f"{RAW}/meta/{name}_{L['id']}.json")
            try: n = count(svc, L["id"])
            except Exception as e: n = f"error {e}"
            ei = m.get("editingInfo") or {}
            info["layers"].append({"id": L["id"], "name": m.get("name"), "geometry": m.get("geometryType"), "count": n, "hasM": m.get("hasM"),
                                   "hasZ": m.get("hasZ"), "capabilities": m.get("capabilities"), "maxRecordCount": m.get("maxRecordCount"),
                                   "lastEdit": ei.get("lastEditDate") or ei.get("dataLastEditDate"), "copyright": m.get("copyrightText"),
                                   "description": (m.get("description") or "")[:300],
                                   "fields": [(f["name"], f["type"].replace("esriFieldType", ""), f.get("alias")) for f in m.get("fields", [])]})
            print(f"{name}/{L['id']} {m.get('name')!r} {m.get('geometryType')} n={n} M={m.get('hasM')} caps={m.get('capabilities')}", flush=True)
        out[name] = info
    json.dump(out, open(f"{RAW}/survey.json", "w"), indent=1, ensure_ascii=False)

def download(svc_layer, tag, page=None, out_sr=4326, with_m=False):
    """All features of a layer as Esri JSON pages (keeps M values), paged by resultOffset. Returns the page files."""
    svc, layer = svc_layer.rsplit("/", 1)
    meta = fetch(f"{svc}/{layer}", cache=f"{RAW}/meta/{svc.split('/')[0]}_{layer}.json")
    page = page or min(meta.get("maxRecordCount") or 1000, 2000)
    oid = meta.get("objectIdField") or "objectid"
    files, off = [], 0
    while True:
        p = {"where": "1=1", "outFields": "*", "outSR": out_sr, "orderByFields": oid, "resultOffset": off, "resultRecordCount": page,
             "returnGeometry": "true", "geometryPrecision": 6, "f": "json"}
        if with_m: p["returnM"] = "true"
        path = f"{RAW}/{tag}/page_{off:07d}.json"
        d = fetch(f"{svc}/{layer}/query", p, path); files.append(path)
        n = len(d.get("features", []))
        print(f"  {tag} offset {off}: {n}", flush=True)
        if n == 0 or (n < page and not d.get("exceededTransferLimit")): break
        off += n
    return files

# Collection plan, settled from the survey (docs/rhd_gis.md). Layer -> (tag, page size, M values wanted)
LINES = {"RHD_Road_Single_Line/FeatureServer/0": ("single_line", 250, True),     # one feature per road, M = chainage in km
         "WAB_RHD_LRS_WFL1/FeatureServer/8": ("lrs_network", 250, True),         # LRS routes, M = chainage in km
         "Centerline/FeatureServer/0": ("centerline", 500, True),               # split by zone/circle/division
         "Highway_NRZ_wise/FeatureServer/0": ("nrz_bba", 500, False),
         "Highway_NRZ_wise/FeatureServer/1": ("nrz_national", 500, False),      # pieces per RHD division (M empty)
         "Highway_NRZ_wise/FeatureServer/2": ("nrz_regional", 500, False),
         "Highway_NRZ_wise/FeatureServer/3": ("nrz_zilla", 500, False)}
SMALL = {"RoadCondition_2022_23_new/FeatureServer/0": ("condition_2022_23", 1000, False),
         "Ongoing_Road_2022_23/FeatureServer/0": ("ongoing_2022_23", 1000, False),
         "ongoing2025/FeatureServer/0": ("ongoing_2025", 1000, False),
         "PMP_ADP_Works_2025/FeatureServer/0": ("adp_works_2025", 1000, False),
         "PMP_ADP_Works_2025/FeatureServer/1": ("pmp_works_2025", 1000, False),
         "ADT_2024/FeatureServer/0": ("adt_2024", 2000, False),
         "TrafficData_2024_gdb/FeatureServer/0": ("aadt_2024", 2000, False),
         "Highway_info_from_field_2025/FeatureServer/0": ("highway_info_2025", 1000, False)}
SKIPPED = {"Roughness_2022_23/FeatureServer/0": 205738, "WAB_RHD_LRS_WFL1/FeatureServer/7 (Other_Roads)": 564834}

def collect():
    for svc_layer, (tag, page, m) in {**LINES, **SMALL}.items():
        print("collect", svc_layer, flush=True); download(svc_layer, tag, page=page, with_m=m)
    load()

def rdnr(x):
    """'N 8', 'n-8', 'N008' -> 'N8'; None if not a road number."""
    m = re.fullmatch(r"\s*([NRZ])\s*[-_.]?\s*0*(\d{1,4})\s*", str(x or ""), re.I)
    return f"{m.group(1).upper()}{m.group(2)}" if m else None

def features(tag):
    d = f"{RAW}/{tag}"
    for fn in sorted(os.listdir(d)):
        yield from json.load(open(f"{d}/{fn}")).get("features", [])

def lower(a): return {k.lower(): v for k, v in a.items()}

def load():
    """Import the saved pages into rhd_* tables in one short transaction (no web requests here)."""
    roads, lines = {}, {}
    def parts_of(f, keep_m):
        g = f.get("geometry") or {}
        out = []
        for p in g.get("paths", []):
            out.append([[round(v[0], 6), round(v[1], 6)] + ([round(v[2], 4)] if keep_m and len(v) > 2 and v[2] is not None and v[2] > -1e4 else []) for v in p])
        return out
    for f in features("single_line"):
        a = lower(f["attributes"]); nr = rdnr(a.get("rd_nr"))
        if not nr: continue
        r = roads.setdefault(nr, {"rd_nr": nr, "divisions": set(), "zones": set()})
        r.update({"name": a.get("roadname"), "category": a.get("road_category"), "length_km": a.get("roadlength"), "start_of_road": a.get("startofroa"),
                  "end_of_road": a.get("endofroad"), "rmms_id": a.get("rmms_id"), "rmms_link": a.get("rmms_link")})
        lines.setdefault((nr, "single_line"), []).extend(parts_of(f, True))
    for f in features("lrs_network"):
        a = lower(f["attributes"]); nr = rdnr(a.get("rd_nr"))
        if not nr: continue
        r = roads.setdefault(nr, {"rd_nr": nr, "divisions": set(), "zones": set()})
        r["lrs_max_chainage_km"] = a.get("maxchainage"); r.setdefault("category", a.get("rd_category"))
        lines.setdefault((nr, "lrs_network"), []).extend(parts_of(f, True))
    for tag in ("nrz_bba", "nrz_national", "nrz_regional", "nrz_zilla", "centerline"):
        for f in features(tag):
            a = lower(f["attributes"]); nr = rdnr(a.get("rd_nr"))
            if not nr: continue
            r = roads.setdefault(nr, {"rd_nr": nr, "divisions": set(), "zones": set()})
            if a.get("division"): r["divisions"].add(a["division"].strip())
            if a.get("zone"): r["zones"].add(a["zone"].strip())
            if not r.get("name"): r["name"] = a.get("road_name")
            if not r.get("category"): r["category"] = a.get("rd_categor")
            if tag.startswith("nrz"): lines.setdefault((nr, "nrz"), []).extend(parts_of(f, False))
    con = sqlite3.connect(DB, timeout=120); con.execute("PRAGMA busy_timeout=120000")
    con.executescript("""
      CREATE TABLE IF NOT EXISTS rhd_roads (rd_nr TEXT PRIMARY KEY, name TEXT, category TEXT, length_km REAL, start_of_road TEXT, end_of_road TEXT,
        rmms_id INTEGER, rmms_link TEXT, lrs_max_chainage_km REAL, rhd_divisions TEXT, rhd_zones TEXT, line_sources TEXT, fetched TEXT);
      CREATE TABLE IF NOT EXISTS rhd_road_lines (rd_nr TEXT, source TEXT, has_m INTEGER, m_min REAL, m_max REAL, parts TEXT, PRIMARY KEY (rd_nr, source));
      CREATE TABLE IF NOT EXISTS rhd_features (layer TEXT, fid INTEGER, rd_nr TEXT, attrs TEXT, geometry TEXT, PRIMARY KEY (layer, fid));
    """)
    day = time.strftime("%Y-%m-%d")
    with con:
        con.execute("DELETE FROM rhd_roads"); con.execute("DELETE FROM rhd_road_lines"); con.execute("DELETE FROM rhd_features")
        for nr, r in roads.items():
            src = sorted(s for (n, s) in lines if n == nr)
            con.execute("INSERT INTO rhd_roads VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (nr, r.get("name"), r.get("category"), r.get("length_km"), r.get("start_of_road"),
                        r.get("end_of_road"), r.get("rmms_id"), r.get("rmms_link"), r.get("lrs_max_chainage_km"), json.dumps(sorted(r["divisions"])),
                        json.dumps(sorted(r["zones"])), json.dumps(src), day))
        for (nr, src), parts in lines.items():
            ms = [v[2] for p in parts for v in p if len(v) > 2]
            con.execute("INSERT INTO rhd_road_lines VALUES (?,?,?,?,?,?)", (nr, src, int(bool(ms)), min(ms) if ms else None, max(ms) if ms else None,
                        json.dumps(parts, separators=(",", ":"))))
        n = 0
        for tag in [t for t, *_ in SMALL.values()]:
            for f in features(tag):
                a = f["attributes"]; la = lower(a)
                fid = la.get("fid") if la.get("fid") is not None else la.get("objectid")
                nr = rdnr(la.get("rd_nr") or la.get("roadno") or la.get("road_no"))
                con.execute("INSERT OR REPLACE INTO rhd_features VALUES (?,?,?,?,?)", (tag, fid, nr, json.dumps(a, ensure_ascii=False),
                            json.dumps(f.get("geometry"), separators=(",", ":")) if f.get("geometry") else None)); n += 1
    print(f"imported {len(roads)} roads, {len(lines)} lines, {n} survey features", flush=True)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "survey": survey()
    elif cmd == "collect": collect()
    elif cmd == "import": load()
    else: raise SystemExit(__doc__)
