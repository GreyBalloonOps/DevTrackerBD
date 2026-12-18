"""Asset survey: open data on physical assets in Barishal division, and a prototype tender-title matcher.

  python3 -I tracker/assets.py fetch URL FOLDER     # one whole-file download into a new empty folder under data/raw/assets/
  python3 -I tracker/assets.py extract PBF          # OSM .pbf -> data/raw/assets/derived/osm_assets.json (Barishal division)
  python3 -I tracker/assets.py count                # counts per asset type and district, completeness signals
  python3 -I tracker/assets.py match [--sample N]   # match work titles to named assets (database read-only)

Survey code only: nothing here writes to the database or to site/. Downloads are untrusted data: run with `python3 -I`
(this file has no imports from the repo, so it works that way), and keep this script outside the download folders.

Reading OSM: a small stdlib-only .osm.pbf reader (zlib + a hand-written protobuf decoder), run over 8 processes:
  pass 1  every block: tagged nodes, ways and relations whose tags are on the asset list (any location)
  pass 2  way blocks: geometry of untagged member ways of the kept relations
  pass 3  dense node blocks: coordinates of the nodes those ways use
Then everything is clipped to the six Barishal districts (data/boundaries/districts_simplified.geojson) and given an
upazila from the HDX admin-3 file when it is present.
"""
import difflib, json, math, os, re, sqlite3, struct, sys, zlib
from collections import Counter, defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, "data", "raw", "assets")
DERIVED = os.path.join(RAW, "derived")
DISTRICTS = os.path.join(HERE, "data", "boundaries", "districts_simplified.geojson")
MAIN = os.environ.get("TRACKER_MAIN", "/Users/apon/Documents/LGED Tracker")
UPAZILAS = os.environ.get("TRACKER_ADM3", os.path.join(MAIN, "data", "boundaries", "hdx", "bgd_admin3.geojson"))
DB = os.environ.get("TRACKER_DB", os.path.join(MAIN, "data", "tracker.sqlite"))
BBOX = (89.75, 21.55, 91.15, 23.25)          # Barishal division plus a margin (lon0, lat0, lon1, lat1)

# ---------------------------------------------------------------- download (server group D only, one at a time)
ALLOWED = ("data.humdata.org", "download.geofabrik.de", "globalenergymonitor.org", "datasets.wri.org")

def fetch(url, folder):
    import urllib.request, urllib.parse
    host = urllib.parse.urlparse(url).hostname or ""
    if not any(host == h or host.endswith("." + h) for h in ALLOWED):
        sys.exit(f"{host} is not in server group D; ask the control session first")
    folder = os.path.join(RAW, folder)
    if os.path.exists(folder) and os.listdir(folder):
        sys.exit(f"{folder} is not empty; every download goes into a new empty folder")
    os.makedirs(folder, exist_ok=True)
    name = os.path.basename(urllib.parse.urlparse(url).path) or "download.bin"
    req = urllib.request.Request(url, headers={"User-Agent": "DevTrackerBD asset survey (open-data download)"})
    with urllib.request.urlopen(req, timeout=120) as r, open(os.path.join(folder, name), "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)
        print(r.status, r.geturl(), dict(r.headers).get("Last-Modified"))

# ---------------------------------------------------------------- protobuf
def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s
        if c < 0x80: return r, i
        s += 7

def fields(b):
    """Yield (field number, wire type, value) of one message; value is int or memoryview slice."""
    i, n = 0, len(b)
    while i < n:
        k, i = varint(b, i)
        f, w = k >> 3, k & 7
        if w == 0:
            v, i = varint(b, i)
        elif w == 2:
            l, i = varint(b, i); v = b[i:i + l]; i += l
        elif w == 1:
            v = b[i:i + 8]; i += 8
        elif w == 5:
            v = b[i:i + 4]; i += 4
        else:
            raise ValueError(f"wire type {w}")
        yield f, w, v

def packed(b):
    out, i, n = [], 0, len(b)
    ap = out.append
    while i < n:
        c = b[i]; i += 1
        if c < 0x80:
            ap(c); continue
        r, s = c & 0x7F, 7
        while True:
            c = b[i]; i += 1
            r |= (c & 0x7F) << s
            if c < 0x80: break
            s += 7
        ap(r)
    return out

def zz(v): return (v >> 1) ^ -(v & 1)

def delta(vals):
    out, acc = [], 0
    for v in vals:
        acc += (v >> 1) ^ -(v & 1); out.append(acc)
    return out

def blocks(path):
    """[(offset, size)] of OSMData blobs."""
    out = []
    with open(path, "rb") as f:
        while True:
            h = f.read(4)
            if len(h) < 4: break
            hl = struct.unpack(">I", h)[0]
            hdr = memoryview(f.read(hl)); typ, size = None, 0
            for fn, w, v in fields(hdr):
                if fn == 1: typ = bytes(v).decode()
                elif fn == 3: size = v
            off = f.tell(); f.seek(size, 1)
            if typ == "OSMData": out.append((off, size))
    return out

def read_block(path, off, size):
    with open(path, "rb") as f:
        f.seek(off); blob = memoryview(f.read(size))
    raw = None
    for fn, w, v in fields(blob):
        if fn == 1: raw = bytes(v)
        elif fn == 3: raw = zlib.decompress(v)
    if raw is None: raise ValueError("unsupported blob compression")
    st, groups, gran, lato, lono = [], [], 100, 0, 0
    for fn, w, v in fields(memoryview(raw)):
        if fn == 1: st = [bytes(s).decode("utf-8", "replace") for f2, w2, s in fields(v) if f2 == 1]
        elif fn == 2: groups.append(v)
        elif fn == 17: gran = v
        elif fn == 19: lato = v
        elif fn == 20: lono = v
    return st, groups, gran, lato, lono

# ---------------------------------------------------------------- which tags count as an asset
POWER = {"plant", "generator", "substation", "sub_station", "line", "minor_line", "cable", "tower", "pole", "transformer", "portal", "switch"}
MANMADE = {"bridge", "pier", "jetty", "dyke", "embankment", "breakwater", "groyne", "quay"}
WATERWAY = {"dam", "weir", "sluice_gate", "lock_gate", "dock", "boatyard", "fuel"}
GHAT = re.compile(r"ghat|ঘাট|launch|terminal|লঞ্চ|ferry|kheya|খেয়া|jetty|(?<!heli)(?<!air)port\b|বন্দর", re.I)

def wanted(t, is_node):
    if t.get("power") in POWER: return True
    if "railway" in t and t["railway"] not in ("", "no"): return True
    if t.get("bridge", "no") != "no" or t.get("man_made") in MANMADE or "bridge:name" in t: return True
    if t.get("amenity") == "ferry_terminal" or t.get("route") == "ferry": return True
    if t.get("waterway") in WATERWAY or t.get("embankment") == "yes": return True
    if t.get("landuse") == "port" or "harbour" in t or t.get("industrial") == "port" or t.get("leisure") == "slipway": return True
    if t.get("public_transport") == "station" and t.get("ferry") == "yes": return True
    if is_node and "name" in t and GHAT.search(t.get("name", "") + " " + t.get("name:en", "")): return True
    return False

# ---------------------------------------------------------------- passes (worker functions)
_PATH = None
_NEED = None

def _init(path, need_ways=None, need_nodes=None):
    global _PATH, _NEED_W, _NEED_N
    _PATH = path; _NEED_W = need_ways; _NEED_N = need_nodes

def _pass1(job):
    off, size = job
    st, groups, gran, lato, lono = read_block(_PATH, off, size)
    nodes, ways, rels, kinds = [], [], [], set()
    for g in groups:
        for fn, w, v in fields(g):
            if fn == 2:                                   # dense nodes
                kinds.add("dense")
                ids = lat = lon = kv = None
                for f2, w2, x in fields(v):
                    if f2 == 1: ids = x
                    elif f2 == 8: lat = x
                    elif f2 == 9: lon = x
                    elif f2 == 10: kv = x
                if not kv: continue
                kv = packed(kv)
                if not any(kv): continue                  # no tagged node in this block
                ids, lat, lon = delta(packed(ids)), delta(packed(lat)), delta(packed(lon))
                j = 0
                for n in range(len(ids)):
                    t = {}
                    while kv[j] != 0:
                        t[st[kv[j]]] = st[kv[j + 1]]; j += 2
                    j += 1
                    if t and wanted(t, True):
                        nodes.append((ids[n], round(1e-9 * (lono + gran * lon[n]), 7), round(1e-9 * (lato + gran * lat[n]), 7), t))
            elif fn == 1:                                 # plain node (rare)
                kinds.add("node")
                nid = la = lo = 0; keys = vals = []
                for f2, w2, x in fields(v):
                    if f2 == 1: nid = zz(x)
                    elif f2 == 2: keys = packed(x)
                    elif f2 == 3: vals = packed(x)
                    elif f2 == 8: la = zz(x)
                    elif f2 == 9: lo = zz(x)
                t = {st[k]: st[vv] for k, vv in zip(keys, vals)}
                if t and wanted(t, True):
                    nodes.append((nid, round(1e-9 * (lono + gran * lo), 7), round(1e-9 * (lato + gran * la), 7), t))
            elif fn == 3:                                 # way
                kinds.add("way")
                wid = 0; keys = vals = []; refs = None
                for f2, w2, x in fields(v):
                    if f2 == 1: wid = x
                    elif f2 == 2: keys = packed(x)
                    elif f2 == 3: vals = packed(x)
                    elif f2 == 8: refs = x
                if not keys: continue
                t = {st[k]: st[vv] for k, vv in zip(keys, vals)}
                if wanted(t, False):
                    ways.append((wid, t, delta(packed(refs)) if refs is not None else []))
            elif fn == 4:                                 # relation
                kinds.add("rel")
                rid = 0; keys = vals = []; mem = typ = None
                for f2, w2, x in fields(v):
                    if f2 == 1: rid = x
                    elif f2 == 2: keys = packed(x)
                    elif f2 == 3: vals = packed(x)
                    elif f2 == 9: mem = x
                    elif f2 == 10: typ = x
                if not keys: continue
                t = {st[k]: st[vv] for k, vv in zip(keys, vals)}
                if wanted(t, False) and mem is not None:
                    ms = delta(packed(mem)); ts = packed(typ)
                    rels.append((rid, t, [m for m, ty in zip(ms, ts) if ty == 1], [m for m, ty in zip(ms, ts) if ty == 0]))
    return off, size, sorted(kinds), nodes, ways, rels

def _pass2(job):
    off, size = job
    st, groups, gran, lato, lono = read_block(_PATH, off, size)
    out = []
    for g in groups:
        for fn, w, v in fields(g):
            if fn != 3: continue
            wid = 0; refs = None
            for f2, w2, x in fields(v):
                if f2 == 1: wid = x
                elif f2 == 8: refs = x
            if wid in _NEED_W: out.append((wid, delta(packed(refs))))
    return out

def _pass3(job):
    off, size = job
    st, groups, gran, lato, lono = read_block(_PATH, off, size)
    out = []
    for g in groups:
        for fn, w, v in fields(g):
            if fn == 2:
                ids = lat = lon = None
                for f2, w2, x in fields(v):
                    if f2 == 1: ids = x
                    elif f2 == 8: lat = x
                    elif f2 == 9: lon = x
                ids = delta(packed(ids))
                if not any(i in _NEED_N for i in ids): continue
                lat, lon = delta(packed(lat)), delta(packed(lon))
                for n, i in enumerate(ids):
                    if i in _NEED_N:
                        out.append((i, round(1e-9 * (lono + gran * lon[n]), 7), round(1e-9 * (lato + gran * lat[n]), 7)))
            elif fn == 1:
                nid = la = lo = 0
                for f2, w2, x in fields(v):
                    if f2 == 1: nid = zz(x)
                    elif f2 == 8: la = zz(x)
                    elif f2 == 9: lo = zz(x)
                if nid in _NEED_N:
                    out.append((nid, round(1e-9 * (lono + gran * lo), 7), round(1e-9 * (lato + gran * la), 7)))
    return out

# ---------------------------------------------------------------- geometry helpers
def load_polys(path, key):
    """[(name, district, [rings], bbox)] from a GeoJSON of (Multi)Polygons."""
    out = []
    for f in json.load(open(path))["features"]:
        g, p = f["geometry"], f["properties"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings = [r for poly in polys for r in poly]
        xs = [c[0] for r in rings for c in r]; ys = [c[1] for r in rings for c in r]
        out.append((key(p), p, rings, (min(xs), min(ys), max(xs), max(ys))))
    return out

def inside(x, y, rings):
    """Even-odd rule over all rings (holes included)."""
    c = False
    for r in rings:
        j = len(r) - 1
        for i in range(len(r)):
            xi, yi = r[i][0], r[i][1]; xj, yj = r[j][0], r[j][1]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-300) + xi: c = not c
            j = i
    return c

def locate(x, y, polys):
    for name, p, rings, bb in polys:
        if bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3] and inside(x, y, rings): return name, p
    return None, None

def km(a, b):
    la = math.radians((a[1] + b[1]) / 2)
    return 6371.0 * math.hypot(math.radians(b[0] - a[0]) * math.cos(la), math.radians(b[1] - a[1]))

# ---------------------------------------------------------------- extract
def classify(t):
    p = t.get("power")
    if p in ("plant",): return "power_plant"
    if p == "generator": return "power_generator"
    if p in ("substation", "sub_station"): return "substation"
    if p in ("line", "cable"): return "hv_line"
    if p == "minor_line": return "distribution_line"
    if p in ("tower", "portal"): return "hv_tower"
    if p == "pole": return "pole"
    if p in ("transformer", "switch"): return "transformer"
    r = t.get("railway")
    if r:
        if r in ("station", "halt", "stop"): return "railway_station"
        if r in ("rail", "construction", "proposed", "abandoned", "disused", "light_rail", "narrow_gauge", "preserved"): return "railway_line"
        if t.get("bridge", "no") == "no": return "railway_other"
    if t.get("bridge", "no") != "no" or t.get("man_made") == "bridge" or "bridge:name" in t:
        return "rail_bridge" if t.get("railway") else "bridge"
    if t.get("amenity") == "ferry_terminal" or (t.get("public_transport") == "station" and t.get("ferry") == "yes"): return "ferry_terminal"
    if t.get("route") == "ferry": return "ferry_route"
    if t.get("man_made") in ("pier", "jetty", "quay") or t.get("waterway") == "dock" or t.get("leisure") == "slipway": return "pier_jetty"
    if t.get("landuse") == "port" or "harbour" in t or t.get("industrial") == "port": return "port"
    if t.get("man_made") in ("dyke", "embankment", "breakwater", "groyne") or t.get("embankment") == "yes": return "embankment"
    if t.get("waterway") in ("sluice_gate", "lock_gate", "weir", "dam"): return "sluice_dam"
    if t.get("waterway") in ("boatyard", "fuel"): return "pier_jetty"
    return "named_ghat_point"

def extract(pbf):
    jobs = blocks(pbf)
    print(f"{len(jobs)} data blocks", flush=True)
    with Pool(8, _init, (pbf,)) as pool:
        res = pool.map(_pass1, jobs, chunksize=8)
    nodes, ways, rels, kinds = {}, {}, {}, {}
    for off, size, k, ns, ws, rs in res:
        kinds[(off, size)] = k
        for n in ns: nodes[n[0]] = n
        for w in ws: ways[w[0]] = w
        for r in rs: rels[r[0]] = r
    print(f"pass 1: {len(nodes)} tagged nodes, {len(ways)} ways, {len(rels)} relations", flush=True)
    need_w = {m for r in rels.values() for m in r[2] if m not in ways}
    member_refs = {}
    if need_w:
        wjobs = [j for j in jobs if "way" in kinds[j]]
        with Pool(8, _init, (pbf, need_w, None)) as pool:
            for out in pool.map(_pass2, wjobs, chunksize=8):
                member_refs.update(dict(out))
    print(f"pass 2: {len(member_refs)} of {len(need_w)} member ways", flush=True)
    need_n = {i for w in ways.values() for i in w[2]} | {i for refs in member_refs.values() for i in refs}
    need_n -= set(nodes)
    coords = {i: (n[1], n[2]) for i, n in nodes.items()}
    njobs = [j for j in jobs if "dense" in kinds[j] or "node" in kinds[j]]
    with Pool(8, _init, (pbf, None, need_n)) as pool:
        for out in pool.map(_pass3, njobs, chunksize=8):
            for i, x, y in out: coords[i] = (x, y)
    print(f"pass 3: {len(coords)} coordinates", flush=True)

    dists = load_polys(DISTRICTS, lambda p: p["d"])
    barishal = [d for d in dists if d[1].get("division") == "Barishal"]
    upas = []
    if os.path.exists(UPAZILAS):
        upas = [u for u in load_polys(UPAZILAS, lambda p: p.get("adm3_name") or p.get("ADM3_EN") or p.get("name"))
                if u[3][2] >= BBOX[0] and u[3][0] <= BBOX[2] and u[3][3] >= BBOX[1] and u[3][1] <= BBOX[3]]
    def place(x, y):
        if not (BBOX[0] <= x <= BBOX[2] and BBOX[1] <= y <= BBOX[3]): return None, None
        if upas:                                         # district and upazila from the same HDX admin-3 polygon
            u, p = locate(x, y, upas)
            if u and p.get("adm1_name") == "Barishal": return p["adm2_name"], u
            if u: return None, None
        d, _ = locate(x, y, barishal)                    # gaps between admin-3 polygons (rivers): simplified districts
        return (d, None) if d else (None, None)

    feats = []
    def add(osm, t, geom):
        if not geom: return
        pts = geom if isinstance(geom[0], tuple) else [geom]
        # length inside the division (segments whose midpoint is inside), district of the inside part with most length
        if len(pts) == 1:
            d, u = place(*pts[0])
            if not d: return
            feats.append({"osm": osm, "type": classify(t), "tags": t, "lon": pts[0][0], "lat": pts[0][1], "district": d, "upazila": u, "km": 0})
            return
        by_d, by_u, total = Counter(), Counter(), 0.0
        step = max(1, len(pts) // 400)                   # long lines: test every k-th segment, weight by k
        for i in range(0, len(pts) - 1, step):
            a, b = pts[i], pts[min(i + step, len(pts) - 1)]
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            d, u = place(*m)
            if d:
                L = km(a, b); total += L; by_d[d] += L; by_u[(d, u)] += L
        if total == 0:                                   # very short way: test its first point
            d, u = place(*pts[0])
            if not d: return
            by_d[d] = 0.001; by_u[(d, u)] = 0.001
        d = by_d.most_common(1)[0][0]; u = max((k for k in by_u if k[0] == d), key=lambda k: by_u[k])[1]
        mid = pts[len(pts) // 2]
        feats.append({"osm": osm, "type": classify(t), "tags": t, "lon": mid[0], "lat": mid[1], "district": d, "upazila": u,
                      "km": round(total, 3), "districts": {k: round(v, 3) for k, v in by_d.items()},
                      "line": [list(p) for p in pts[::max(1, len(pts) // 50)]] + [list(pts[-1])]})

    for i, x, y, t in nodes.values():
        add(f"n{i}", t, (x, y))
    for wid, t, refs in ways.values():
        add(f"w{wid}", t, [coords[r] for r in refs if r in coords])
    for rid, t, mw, mn in rels.values():
        pts = [coords[r] for m in mw for r in (ways[m][2] if m in ways else member_refs.get(m, [])) if r in coords]
        pts += [coords[m] for m in mn if m in coords]
        if not pts: continue
        if t.get("route") == "ferry" or t.get("power") in ("line", "minor_line", "cable"):
            add(f"r{rid}", t, pts)                       # treat as a line (order may be rough; length is approximate)
        else:
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            add(f"r{rid}", t, (cx, cy))
    os.makedirs(DERIVED, exist_ok=True)
    out = os.path.join(DERIVED, "osm_assets.json")
    json.dump({"source": os.path.basename(pbf), "features": feats}, open(out, "w"), ensure_ascii=False)
    print(f"{len(feats)} features in Barishal division -> {out}")

# ---------------------------------------------------------------- count
def count():
    feats = json.load(open(os.path.join(DERIVED, "osm_assets.json")))["features"]
    by_type = defaultdict(list)
    for f in feats: by_type[f["type"]].append(f)
    dnames = ["Barguna", "Barishal", "Bhola", "Jhalokati", "Patuakhali", "Pirojpur"]
    print("type | total | " + " | ".join(dnames) + " | named | km in division")
    for ty in sorted(by_type, key=lambda k: -len(by_type[k])):
        fs = by_type[ty]; c = Counter(f["district"] for f in fs)
        named = sum(1 for f in fs if f["tags"].get("name") or f["tags"].get("name:en") or f["tags"].get("bridge:name"))
        kms = sum(f.get("km", 0) for f in fs)
        print(f"{ty} | {len(fs)} | " + " | ".join(str(c.get(d, 0)) for d in dnames) + f" | {named} ({100*named/len(fs):.0f}%) | {kms:.1f}")
    print()
    for ty in ("hv_line", "distribution_line", "substation", "power_plant", "power_generator"):
        fs = by_type.get(ty, [])
        if not fs: continue
        volt = Counter(f["tags"].get("voltage", "-") for f in fs)
        op = Counter(f["tags"].get("operator", "-") for f in fs)
        print(f"{ty}: voltage {volt.most_common(8)}\n   operator {op.most_common(8)}")
    for ty in ("bridge",):
        fs = by_type.get(ty, [])
        hw = Counter(f["tags"].get("highway", f["tags"].get("man_made", "-")) for f in fs)
        L = [f.get("km", 0) * 1000 for f in fs]
        print(f"bridge: by highway class {hw.most_common(12)}")
        print(f"   length >=100 m: {sum(1 for x in L if x >= 100)}, >=500 m: {sum(1 for x in L if x >= 500)}; "
              f"bridge:name {sum(1 for f in fs if 'bridge:name' in f['tags'])}; name {sum(1 for f in fs if 'name' in f['tags'])}")

def show(ty, n=60, key=None):
    feats = json.load(open(os.path.join(DERIVED, "osm_assets.json")))["features"]
    fs = [f for f in feats if f["type"] == ty]
    fs.sort(key=key or (lambda f: -f.get("km", 0)))
    for f in fs[:n]:
        t = f["tags"]
        print(f'{f["osm"]} {f["district"]}/{f["upazila"]} {f.get("km",0)*1000:.0f}m {f["lat"]:.4f},{f["lon"]:.4f} '
              + " ".join(f"{k}={v}" for k, v in t.items() if k in ("name", "name:en", "bridge:name", "highway", "voltage", "operator", "plant:output:electricity", "plant:source", "generator:source", "railway", "ref", "start_date", "amenity", "man_made", "waterway", "power")))

# ---------------------------------------------------------------- match (see section below)
# Titles name an asset as "<name> <kind word>": "Kalijira Bridge", "Ilisha Launch Ghat", "Shapleza sluice". The matcher
# takes up to three words before the kind word, drops generic words, and compares a canonical key (the gazetteer's
# spelling rules, copied here so the file runs with -I) against OSM names in the same district. Bengali-script OSM
# names are romanised with a rough letter table first. A match needs the same district; the same upazila raises it
# to "high". Names that are also upazila or district names ("Bhola Launch Ghat") are kept but marked "town-name".
def canon(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    for a, b in (("gonj", "ganj"), ("gong", "ganj"), ("gunj", "ganj"), ("z", "j"), ("ow", "o"), ("ou", "o"), ("au", "o"), ("ee", "i"),
                 ("oo", "u"), ("y", "i"), ("ph", "f"), ("chh", "ch"), ("q", "k"), ("w", "o"), ("v", "b"), ("kh", "k"), ("th", "t"),
                 ("dh", "d"), ("bh", "b"), ("sh", "s"), ("gh", "g")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1", r"\1", w)

def skel(w):
    return re.sub(r"[aeiou]", "", canon(w))

BN_V = {"অ": "o", "আ": "a", "ই": "i", "ঈ": "i", "উ": "u", "ঊ": "u", "ঋ": "ri", "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou"}
BN_M = {"া": "a", "ি": "i", "ী": "i", "ু": "u", "ূ": "u", "ৃ": "ri", "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou", "্": "", "ং": "ng", "ঃ": "", "ঁ": "", "়": ""}
BN_C = {"ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng", "চ": "ch", "ছ": "chh", "জ": "j", "ঝ": "jh", "ঞ": "n", "ট": "t", "ঠ": "th", "ড": "d",
        "ঢ": "dh", "ণ": "n", "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n", "প": "p", "ফ": "f", "ব": "b", "ভ": "bh", "ম": "m", "য": "j",
        "র": "r", "ল": "l", "শ": "sh", "ষ": "sh", "স": "s", "হ": "h", "ড়": "r", "ঢ়": "rh", "য়": "y", "ৎ": "t", "ক্ষ": "kkh"}

def romanise(s):
    """Rough Bengali -> Latin: consonant + inherent 'a' unless a vowel sign, virama or word end follows."""
    out, i = [], 0
    s = s.replace("ড়", "ড়").replace("ঢ়", "ঢ়").replace("য়", "য়")
    while i < len(s):
        c = s[i]; nx = s[i + 1] if i + 1 < len(s) else ""
        if c in BN_C:
            out.append(BN_C[c])
            if nx and (nx in BN_M or nx in BN_C) and nx not in ("ং", "ঁ", "ঃ"):
                if nx in BN_C: out.append("a")
            elif nx and nx not in BN_M: pass                  # word end: no inherent vowel
        elif c in BN_M: out.append(BN_M[c])
        elif c in BN_V: out.append(BN_V[c])
        else: out.append(c)
        i += 1
    return "".join(out)

KIND = {
    "bridge": r"(?:bridge|brigde|setu|sethu|shetu)",
    "ghat": r"(?:launch\s*-?\s*ghat|launch\s+terminal|ferry\s*-?\s*ghat|kheya\s*-?\s*ghat|kheyaghat|khaya\s*ghat|kheya|ghat)",
    "sluice": r"(?:sluice(?:\s*gate)?|regulator)",
    "substation": r"(?:sub-?\s*station|grid\s+station|power\s+(?:plant|station))",
}
GENERIC = {"construction", "of", "the", "and", "at", "on", "in", "over", "from", "to", "repair", "repairing", "maintenance", "rcc", "r.c.c",
           "girder", "box", "long", "m", "mtr", "meter", "nos", "no", "new", "old", "steel", "iron", "bailey", "pc", "psc", "foot", "food",
           "approach", "road", "near", "adjacent", "via", "by", "with", "including", "incl", "&", "a", "b", "c", "d", "e", "under", "for",
           "bridge", "setu", "ghat", "launch", "ferry", "kheya", "terminal", "sluice", "gate", "station", "sub", "khal", "river", "nadi",
           "canal", "bazar", "hat", "kv", "33/11", "132/33", "230/132", "11", "33", "132", "electric", "power", "existing", "proposed",
           "improvement", "development", "work", "works", "protection", "chattar", "chattor", "jetty", "pontoon", "point", "area",
           "landing", "rehabilitation", "reconstruction", "named", "name", "upazila", "union", "ward", "pourashava", "paurashava",
           "connecting", "side", "both", "end", "culvert", "cum", "flushing", "drainage", "vent", "v", "x", "u", "up", "gps", "office", "school",
           "madrasha", "college", "mosque", "house", "h/o", "h/0", "more", "mor", "chowrasta", "chourasta", "project", "polder", "&amp;",
           "char", "lanch", "lunch", "puratan", "purano", "notun", "badh", "bus", "boat", "steamer", "steemer", "khea", "kheyaghat", "ferighat",
           "bondor", "bandar", "bondar", "different", "diffierent", "differents", "various", "slab", "baily", "bailey", "structure", "wooden", "deck", "iron", "jeeable",
           "gider", "lged", "rhd", "thana", "gc", "upc", "up", "kva", "mw", "thermal", "electrical", "2nd", "1st", "3rd", "s", "h", "pipe",
           "north", "south", "east", "west", "uttar", "dakshin", "dakhin", "purba", "paschim", "moddho", "middle", "big", "small", "boro", "choto"}
OSM_GENERIC = GENERIC | {"setu", "shetu", "sethu", "bridj", "seto", "ghat", "launchghat", "ferryghat", "kheyaghat", "terminal"}

LANDMARK = re.compile(r"\s*\)?\s*(?:(?:-|–|to\b|via\b|road\b|rd\b|bazar\s+road|more\b|chowrasta)|(?:[\w.&/'-]+\s+){0,7}(?:road|rd)\b|\)?\s*from\s+ch)", re.I)

def title_names(title, kind):
    """Candidate name keys for one kind of asset in a title: [(key, raw words, role)]. role is "landmark" when the asset
    only names one end of a road ("X Kheya Ghat Road", "(Gabkhan Bridge)-Guaton Bazar"), else "subject"."""
    out = []
    for m in re.finditer(r"((?:[\w'.()/-]+\s+){1,4})" + KIND[kind] + r"\b", title, re.I):
        role = "landmark" if LANDMARK.match(title[m.end():m.end() + 60]) or re.search(r"\b(?:from|road\s+from)\s+$", title[:m.start()], re.I) else "subject"
        words = [w.strip("().,'/-") for w in m.group(1).split()]
        words = [w for w in words if w]
        while words and (words[0].lower() in GENERIC or re.fullmatch(r"[\d.]+m?", words[0].lower())):
            words.pop(0)
        core = []
        for w in reversed(words):
            if w.lower() in GENERIC or re.fullmatch(r"[\d.:]+m?", w.lower()): break
            core.insert(0, w)
        core = core[-3:]
        if core:
            out.append((canon("".join(core)), " ".join(core), role))
            if len(core) > 1 and len(core[-1]) >= 4: out.append((canon(core[-1]), core[-1], role))
    return out

BRIDGE_WORD = re.compile(r"bridge|brige|brigde|setu|shetu|সেতু|ব্রিজ|পুল|\bpool\b", re.I)

def osm_names(t, kind=None):
    """Name keys of one OSM feature. A bridge counts only names that are a bridge's own ("Kalizira Bridge", bridge:name);
    most bridge ways carry the road's name, which would match every work on that road."""
    names = set()
    for k in ("name", "name:en", "bridge:name", "official_name", "alt_name", "old_name", "name:bn"):
        v = t.get(k)
        if not v: continue
        if kind == "bridge" and k != "bridge:name" and not BRIDGE_WORD.search(v): continue
        for part in re.split(r"[;/|]", v):
            if re.search(r"[\u0980-\u09FF]", part): part = romanise(part)
            if re.search(r"\bbus\b|mosque|mosjid|masjid|school|bazar\b.*\bmosque", part, re.I): continue   # not the ghat itself
            words = [w for w in re.split(r"[\s\-–,()]+", part) if w and w.lower() not in OSM_GENERIC and canon(w) not in {canon(x) for x in OSM_GENERIC}]
            if words:
                names.add(canon("".join(words)))
                if len(words) > 1 and len(words[0]) >= 5 and words[0].lower() not in GENERIC:
                    names.add(canon(words[0]))                     # "Kalijira" from "Kalijira Bridge Approach"
    return {n for n in names if len(n) >= 3}

ASSET_FOR = {"bridge": {"bridge", "rail_bridge"}, "ghat": {"ferry_terminal", "pier_jetty", "named_ghat_point", "port", "ferry_route"},
             "sluice": {"sluice_dam"}, "substation": {"substation", "power_plant", "power_generator"}}

DIVISION = ["Barguna", "Barishal", "Bhola", "Jhalokati", "Patuakhali", "Pirojpur"]

def norm_district(d):
    return {"Barisal": "Barishal", "Jhalakathi": "Jhalokati", "Jhalokathi": "Jhalokati"}.get(d, d)

def match(sample=0):
    feats = json.load(open(os.path.join(DERIVED, "osm_assets.json")))["features"]
    index = defaultdict(list)                     # (kind, district, key) -> features
    for f in feats:
        for kind, types in ASSET_FOR.items():
            if f["type"] in types:
                for k in osm_names(f["tags"], kind): index[(kind, f["district"], k)].append(f)
    by_kd = defaultdict(list)
    for k3 in index: by_kd[k3[:2]].append(k3)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("select tender_id, agency, district, upazila, title from works where division='Barishal'").fetchall()
    towns = {canon(x) for (x,) in con.execute("select distinct upazila from works where upazila is not null")} | \
            {canon(x) for (x,) in con.execute("select distinct district from works where district is not null")}
    stats = defaultdict(Counter); results = []; misses = []
    for tid, agency, district, upazila, title in rows:
        for kind in KIND:
            if not re.search(KIND[kind] + r"\b", title or "", re.I): continue
            group = "LGED" if agency == "LGED" else "RHD" if "RHD" in agency else "BWDB" if "BWDB" in agency else \
                    "local council" if re.search(r"parishad|paurashava|pourashava|city corporation", agency, re.I) else "other"
            stats[kind]["titles"] += 1; stats[(kind, group)]["titles"] += 1
            cands = title_names(title, kind)
            if not cands:
                stats[kind]["no name in title"] += 1; continue
            stats[kind]["name found"] += 1; stats[(kind, group)]["name found"] += 1
            hit = None
            role = "subject" if any(c[2] == "subject" for c in cands) else "landmark"
            cands = sorted(cands, key=lambda c: c[2] != "subject")
            stats[kind]["name role " + role] += 1
            # RHD ferry sub-divisions file every ghat under their own district (Barishal or Patuakhali): search the division
            wide = bool(re.search(r"ferry\s*(?:sub-?\s*)?division|\b[BP]FD\b|FDPAT", title, re.I))
            dlist = [district] + ([d for d in DIVISION if d != district] if wide else [])
            for key, raw, crole in cands:
                fs, fuzzy, far = [], False, False
                for dd in dlist:
                    fs = index.get((kind, dd, key), [])
                    if not fs and len(key) >= 5:      # spelling variants ("Golachipa" ~ "Golacipa"; "Amtoli" ~ romanised "amatali")
                        sk = skel(raw)
                        near = [(difflib.SequenceMatcher(None, k, key).ratio(), k) for (kd, d2, k) in by_kd.get((kind, dd), ())
                                if abs(len(k) - len(key)) <= 3]
                        near = [x for x in near if x[0] >= 0.86 or (len(sk) >= 4 and skel(x[1]) == sk)]
                        if near: fs = index[(kind, dd, max(near)[1])]; fuzzy = True
                    if fs:
                        far = dd != district; break
                if fs:
                    same_u = [f for f in fs if f["upazila"] and upazila and canon(f["upazila"])[:5] == canon(upazila)[:5]]
                    conf = "high" if same_u else "medium"
                    if key in towns: conf += ",town-name"
                    if fuzzy: conf = "fuzzy"
                    if far: conf += ",other-district"
                    conf += "," + crole
                    hit = (key, raw, (same_u or fs)[0], len(fs), conf); break
            if hit:
                stats[kind]["matched"] += 1; stats[(kind, group)]["matched"] += 1
                stats[kind][hit[4].split(",")[0]] += 1
                stats[kind]["matched " + hit[4].split(",")[-1]] += 1
                stats[(kind, group)]["matched " + hit[4].split(",")[-1]] += 1
                results.append((kind, tid, agency, district, upazila, title, hit))
            else:
                stats[kind]["name not in OSM"] += 1
                misses.append((kind, district, upazila, agency, cands, title))
    for kind in KIND:
        s = stats[kind]
        print(f"{kind}: {dict(s)}")
        for g in ("LGED", "RHD", "BWDB", "local council", "other"):
            sg = stats[(kind, g)]
            if sg["titles"]: print(f"   {g}: titles {sg['titles']}, name found {sg['name found']}, matched {sg['matched']} "
                                   f"(as subject {sg['matched subject']}, as landmark {sg['matched landmark']})")
    distinct = Counter((r[0], r[6][2]["osm"]) for r in results)
    print(f"distinct assets matched: {Counter(k for k, _ in distinct)}")
    os.makedirs(DERIVED, exist_ok=True)
    with open(os.path.join(DERIVED, "matches.tsv"), "w") as fo:
        fo.write("kind\ttender_id\tagency\tdistrict\tupazila\tconfidence\ttitle_name\tosm\tosm_name\tosm_upazila\tcandidates\ttitle\n")
        for kind, tid, agency, district, upazila, title, (key, raw, f, n, conf) in results:
            nm = f["tags"].get("name:en") or f["tags"].get("name") or f["tags"].get("bridge:name")
            fo.write(f"{kind}\t{tid}\t{agency}\t{district}\t{upazila}\t{conf}\t{raw}\t{f['osm']}\t{nm}\t{f['upazila']}\t{n}\t{title}\n")
    with open(os.path.join(DERIVED, "misses.tsv"), "w") as fo:
        for kind, district, upazila, agency, cands, title in misses:
            fo.write(f"{kind}\t{district}\t{upazila}\t{agency}\t{'; '.join(c[1] + '/' + c[2] for c in cands)}\t{title}\n")
    if sample:
        import random
        random.seed(19)
        for r in random.sample(results, min(sample, len(results))):
            kind, tid, agency, district, upazila, title, (key, raw, f, n, conf) = r
            print(f"\n[{kind} {conf}] {tid} {agency} {district}/{upazila}\n  title: {title[:220]}\n  name: {raw!r} -> {f['osm']} "
                  f"{f['tags'].get('name')} / {f['tags'].get('name:en')} ({f['upazila']}, {f['lat']:.4f},{f['lon']:.4f}, {n} candidates)")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "fetch": fetch(a[1], a[2])
    elif a[0] == "extract": extract(a[1])
    elif a[0] == "count": count()
    elif a[0] == "show": show(a[1], int(a[2]) if len(a) > 2 else 60)
    elif a[0] == "match": match(int(a[a.index("--sample") + 1]) if "--sample" in a else 0)
    else: sys.exit(__doc__)
