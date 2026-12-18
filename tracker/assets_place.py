"""Place works at physical assets: named ghats, bridges, ports and power plants (data/asset_aliases.json), and LGED bridges
at the chainage their title gives on an LGED road line. Called by tracker/build_works.py after the RHD stretches (place_rhd).

Named assets (precision 'asset')
  data/asset_aliases.json is hand-checked from the asset survey (docs/asset_survey.md): 35 ferry, launch and kheya ghats,
  19 large bridges, 2 river ports, 10 power plants, each with its OpenStreetMap point (one from WRI), title spellings, the
  word that must follow the name ("ferry", "bridge" ...), and notes (closed ferries, OSM naming quirks).
  A title counts only when the asset is its subject: "repair of pontoon at Goma Ferry Ghat". It does not count when the
  name only marks the end of a road ("Goma Ferry Ghat to Balaikati Road", "bridge on Kalaskati Khaya Ghat (UZR) to ..."),
  the mistake behind most wrong matches in the survey. The work must be in the asset's district, except for RHD's ferry
  offices, which file ghats of several districts under their own (note 'ax').
  Offices that sit at an asset (a power plant's own offices, Payra Port Authority, BIWTA's Barisal river port office) place
  their works there: precision 'asset_office'.

LGED bridges by chainage (precision 'lged_bridge')
  "Construction of 24 m RCC Girder Bridge on <road> at Ch. 3850 m, Road ID 506074129": the road's LGED GIS segments carry
  their chainage (from_chain, to_chain in metres). 1,207 of 1,228 joins between consecutive segments run end to start, so a
  segment's line is taken to run in chainage order. The drawn line is often shorter than the chainage says (median 75%),
  so the point is placed by its share of the segment's chainage, not by metres. Segments with chainage exist only where the
  GIS answered: Barishal district so far (data/barishal_road_segments.geojson, table road_segments).

Order of preference: an exact site printed in the title, then a named asset, an LGED road line or bridge chainage, an RHD stretch,
the upazila, the district.
"""
import json, math, os, re
from collections import Counter, defaultdict

ALIASES = "data/asset_aliases.json"
SEGMENTS = "data/barishal_road_segments.geojson"

# --------------------------------------------------------------------------------------------- road segments with chainage
def import_segments(con, path=SEGMENTS):
    """road_segments from the LGED GIS file (from tracker/roads.py, or the first pipeline's Barishal file)."""
    con.execute("CREATE TABLE IF NOT EXISTS road_segments (road_code TEXT, seg INTEGER, from_m REAL, to_m REAL, coords TEXT, PRIMARY KEY (road_code, seg))")
    if not os.path.exists(path) or con.execute("SELECT 1 FROM road_segments LIMIT 1").fetchone(): return 0
    rows = []
    for f in json.load(open(path))["features"]:
        p, g = f["properties"], f["geometry"]
        if not g or p.get("from_chain") is None or p.get("to_chain") is None: continue
        cs = g["coordinates"] if g["type"] == "LineString" else [c for part in g["coordinates"] for c in part]
        rows.append((str(p["rd_code"]), p.get("rd_sec_sl_no") or p.get("rd_seg_id") or len(rows), p["from_chain"], p["to_chain"],
                     json.dumps([[round(x, 6), round(y, 6)] for x, y, *_ in cs], separators=(",", ":"))))
    con.executemany("INSERT OR REPLACE INTO road_segments VALUES (?,?,?,?,?)", rows); con.commit()
    return len(rows)

CH = re.compile(r"\bCh(?:ainage)?\s*[.:\-]*\s*(?:no\.?\s*)?(\d{1,3})\s*\+\s*(\d{1,3}(?:\.\d+)?)|\bCh(?:ainage)?\s*[.:\-]*\s*(?:no\.?\s*)?(\d+(?:\.\d+)?)\s*(km|m)?\b", re.I)
RANGE = re.compile(r"\bCh(?:ainage)?\b\.?[^;]{0,25}?\d\s*(?:m|km)?\s*(?:-|–|to)\s*(?:Ch\.?\s*)?\d", re.I)
BRIDGE_WORK = re.compile(r"\b(?:bridge|culvert|brige|setu)s?\s+(?:on|at|over|in)\b", re.I)    # "... Bridge on <road> at Ch. 1200 m": the bridge is the work

def chainage_m(title):
    """The single chainage (metres) a bridge title gives, or None when it gives none, several, or a range."""
    if RANGE.search(title): return None
    hits = list(CH.finditer(title))
    if len(hits) != 1: return None
    m = hits[0]
    if m.group(1) is not None: return float(m.group(1)) * 1000 + float(m.group(2))
    v, unit = float(m.group(3)), (m.group(4) or "").lower()
    return v * 1000 if unit == "km" else v

def _len(line): return sum(math.dist(a, b) for a, b in zip(line, line[1:]))
def _along(line, frac):
    total, acc = _len(line), 0.0
    if total == 0: return line[0]
    goal = total * min(max(frac, 0), 1)
    for a, b in zip(line, line[1:]):
        d = math.dist(a, b)
        if acc + d >= goal:
            f = (goal - acc) / d if d else 0
            return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]
        acc += d
    return line[-1]

def cut(segments, ch):
    """Point at chainage ch (metres) on a road's segments [(from_m, to_m, line)], or None when ch is off the road."""
    segs = sorted(segments, key=lambda s: s[0])
    if not segs or ch > segs[-1][1] * 1.1 + 50: return None
    for f, t, line in segs:
        if f <= ch <= t or (ch > t and (f, t, line) == segs[-1]):
            return _along(line, (ch - f) / (t - f) if t > f else 0)
    return None

def place_lged_bridges(con):
    """LGED bridge and culvert works whose title names one LGED road and one chainage, on a road with chainage segments."""
    segs = defaultdict(list)
    for r in con.execute("SELECT road_code, from_m, to_m, coords FROM road_segments"): segs[r[0]].append((r[1], r[2], json.loads(r[3])))
    up, n = [], Counter()
    for r in con.execute("SELECT tender_id, title, roads, precision FROM works WHERE agency_type='LGED' AND roads IS NOT NULL").fetchall():
        if r["precision"] == "site" or not BRIDGE_WORK.search(r["title"] or ""): continue
        rids = [x for x in json.loads(r["roads"]) if x in segs]
        if len(rids) != 1: continue
        ch = chainage_m(r["title"])
        if ch is None: n["no single chainage"] += 1; continue
        pt = cut(segs[rids[0]], ch)
        if not pt: n["chainage off the line"] += 1; continue
        up.append((round(pt[0], 6), round(pt[1], 6), r["tender_id"])); n["from " + (r["precision"] or "none")] += 1
    con.executemany("UPDATE works SET lon=?, lat=?, precision='lged_bridge' WHERE tender_id=?", up)
    return dict(n)

# --------------------------------------------------------------------------------------------- named assets
LANDMARK_AFTER = re.compile(r"^[^.;]{0,60}?(?:\b(?:to|via)\b|\broad\b|\brd\b|\bfrom\s+ch|^\s*\)?\s*[-–]\s*[A-Za-z])", re.I)
LANDMARK_BEFORE = re.compile(r"(?:\b(?:on|from)\s*\(?\s*|[-–]\s*)$", re.I)
FERRY_OFFICE = re.compile(r"ferry", re.I)
WORKSHOP = re.compile(r"work ?shop", re.I)

def load_aliases(path=ALIASES):
    A = json.load(open(path, encoding="utf-8"))["assets"]
    for a in A:
        a["rx"] = re.compile(r"(?<![A-Za-z])(" + "|".join(a["spellings"]) + r")(?![A-Za-z])", re.I)
        a["after_rx"] = re.compile(r"^[\s.'’\-()/]*(?:[A-Za-z]+[\s.'’\-()/]+){0,2}?(?:" + a["after"] + r")\w*", re.I) if a["after"] else None
    return A

def find(A, title, district, ferry_office=False):
    """(asset, flags) for the first asset that is the subject of the title, else (None, None).
    flags: 'fuzzy' (a spelling far from the OSM name), 'other-district', 'closed'."""
    if WORKSHOP.search(title or ""): return None, None          # done at a workshop for the vessel that serves the ghat
    for a in A:
        if a["kind"] == "plant" and not a["after"] and not a["rx"].search(title or ""): continue
        for m in a["rx"].finditer(title or ""):
            rest = title[m.end():]
            if a["after_rx"]:
                k = a["after_rx"].match(rest)
                if not k: continue
                tail = rest[k.end():]
            else: tail = rest
            if LANDMARK_AFTER.match(tail) or LANDMARK_BEFORE.search(title[max(0, m.start() - 12):m.start()]): continue
            flags = []
            if a["district"] != district:
                if not ferry_office: continue
                flags.append("other-district")
            if any(m.group(1).lower() == s.lower() for s in a["fuzzy"]): flags.append("fuzzy")
            if a.get("status") == "closed": flags.append("closed")
            return a, flags
    return None, None

def place_assets(con, G=None, A=None, write=True):
    """Named assets in titles, and works of offices that sit at an asset. Returns counts by earlier placement
    (and, with write=False, the matches without changing anything)."""
    A = A or load_aliases()
    by_office = {o: a for a in A for o in a.get("offices", [])}
    division = {a["district"] for a in A}
    up, n = [], Counter()
    rows = con.execute("""SELECT w.tender_id, w.title, w.district, w.precision, w.office_id, o.office_name FROM works w JOIN offices o USING(office_id)
                          WHERE w.district IN (%s)""" % ",".join("?" * len(division)), sorted(division)).fetchall()
    for r in rows:
        if r["precision"] == "site": continue
        a, flags = find(A, r["title"], r["district"], bool(FERRY_OFFICE.search(r["office_name"] or "")))
        how = "asset"
        if a and r["precision"] in ("road", "lged_bridge") and a["kind"] != "bridge": a = None     # a ghat named on an LGED road work: the road wins
        if not a and r["office_id"] in by_office: a, flags, how = by_office[r["office_id"]], [], "asset_office"
        if not a: continue
        d, u = G.at_point(*a["point"]) if G else (None, None)         # the gazetteer's upazila at the asset, when in the work's district
        up.append((a["point"][0], a["point"][1], how, a["id"], ",".join(flags) or None, u if d == r["district"] else None, r["tender_id"]))
        n[f"{how} from {r['precision']}"] += 1
    if not write: return dict(n), up
    con.executemany("UPDATE works SET lon=?, lat=?, precision=?, asset=?, asset_flags=?, upazila=coalesce(upazila, ?) WHERE tender_id=?",
                    [(x, y, h, i, f, u, t) for x, y, h, i, f, u, t in up])
    return dict(n)
