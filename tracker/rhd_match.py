"""Match Roads and Highways works to RHD roads and chainage stretches (rhd_work_roads).

  python3 -m tracker.rhd_match            # match all RHD works, write rhd_work_roads
  python3 -m tracker.rhd_match --check    # quality report only (reads rhd_work_roads)

Reads works, rhd_roads and rhd_road_lines (from tracker/rhd_gis.py). No web requests. Writes only rhd_work_roads,
in one short transaction at the end.

How a title is read:
  road numbers   N8, N-8, N 8, (Z-8033), Bangla digits; a number counts only if the RHD GIS has that road
  road names     when a title has no road number: "Rajapur-Kathalia-Amua Road" against RHD road names (place tokens),
                 only roads whose line enters the work's district
  chainage       ranges "10+750 km to 11+350 km", points "Ch. 9+980", and kilometre posts "4th (p) & 5th (p) km",
                 "3rd km to 15th km" (the nth km is chainage n-1 to n)
  several roads  in one title: each chainage goes to the road named right after it ("at Ch. x of ... Road (Z-1)"),
                 or else to the one named right before it ("(Z-1) at Ch. x")
Cutting: the road line's M values are RHD chainage in km (RHD_Road_Single_Line, else the LRS RoadNetwork layer);
the stretch is the part of the line with M between from and to. A point gives a Point.
"""
import json, math, os, re, sqlite3, sys
from collections import Counter, defaultdict
from .places import canon, skel

DB = os.environ.get("TRACKER_DB", "data/tracker.sqlite")
BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

ROAD = re.compile(r"(?<![A-Za-z0-9/])([NRZ])\s*[-–_.]{0,3}\s*(\d{1,4})(?![\d.]*\s*(?:m\b|mm\b|km\b|x\b|%))(?![\d+])", re.I)
NUM = r"(\d{1,4}(?:\.\d+)?)"
RANGE = re.compile(rf"(\d{{1,3}})\s*\+\s*{NUM}\s*(?:km|m)?\.?\s*(?:to|upto|up\s+to|-|–|~)\s*(?:ch(?:ainage)?\s*[.:,\-]*\s*)?(\d{{1,3}})\s*\+\s*{NUM}", re.I)
POINT = re.compile(rf"(\d{{1,3}})\s*\+\s*(\d{{2,4}}(?:\.\d+)?)", re.I)
MRANGE = re.compile(r"\bch(?:ainage)?\s*[.:\-]*\s*(\d{3,6})\s*m?\s*(?:to|-|–)\s*(?:ch(?:ainage)?\s*[.:\-]*\s*)?(\d{3,6})\s*m\b", re.I)   # Ch. 0000 to ch. 0650 m
MPOINT = re.compile(r"\bch(?:ainage)?\s*[.:\-]*\s*(\d{3,6})\s*m\b", re.I)                                                                    # Ch.- 22775m
ORD = r"\d{1,3}\s*(?:(?:st|nd|rd|th|h)\b\.?\s*(?:\(\s*p\s*\))?|\(\s*p\s*\))"     # 4th, 4th (p), 186h(p), 183(P)
KMLIST = re.compile(rf"((?:{ORD}\s*(?:,|&|and|to|-|–)?\s*(?:km\.?\s*(?:,|&|and|to)\s*)?)+)\s*km\b|\bch\s*[.:\-]*\s*((?:{ORD}\s*(?:,|&|and|to|-|–)?\s*)+)", re.I)
NAMED = re.compile(r"((?:[A-Z][\w.'’]*\.?(?:\s*\([^)]{0,40}\))?\s*(?:-|–|—)\s*){1,}[A-Z][\w.'’]*(?:\s*\([^)]{0,40}\))?)\s*(?:\([^)]{0,30}\)\s*)?(?:Road|Highway|Rd\b)")
STOP = {"road", "highway", "rd", "link", "bypass", "by", "pass", "portion", "part", "upazila", "upazilla", "hq", "head", "quarter", "headquarter",
        "zilla", "sadar", "bazar", "ghat", "more", "and", "the", "of", "via", "new", "old", "connecting", "approach", "national", "regional"}

def norm(t):
    t = (t or "").translate(BN).replace("Â", " ")
    return re.sub(r"(?i)(road|highway|rd)([NRZ]\s*-?\s*\d)", r"\1 \2", t)       # "RoadZ-8806"

def road_mentions(title, known):
    out = []
    for m in ROAD.finditer(title):
        nr = f"{m.group(1).upper()}{int(m.group(2))}"
        if nr in known: out.append((m.start(), m.end(), nr))
    return out

def chainages(title):
    """[(pos, end, from_km, to_km, kind)]; kind: range | point | kmpost"""
    out, used = [], []
    for m in RANGE.finditer(title):
        a = int(m.group(1)) + float(m.group(2)) / 1000; b = int(m.group(3)) + float(m.group(4)) / 1000
        if float(m.group(2)) >= 1000 or float(m.group(4)) >= 1000: continue
        if b < a: a, b = b, a
        if b - a > 150: continue
        out.append((m.start(), m.end(), round(a, 3), round(b, 3), "range")); used.append(m.span())
    for rx in (MRANGE, MPOINT):
        for m in rx.finditer(title):
            if any(s <= m.start() < e for s, e in used): continue
            a = int(m.group(1)) / 1000; b = int(m.group(2)) / 1000 if rx is MRANGE else a
            if b < a or b - a > 150 or b > 600: continue
            out.append((m.start(), m.end(), round(a, 3), round(b, 3), "range" if rx is MRANGE else "point")); used.append(m.span())
    for m in POINT.finditer(title):
        if any(s <= m.start() < e for s, e in used) or float(m.group(2)) >= 1000: continue
        if re.match(r"\s*(?:mm|x)", title[m.end():]) or (re.match(r"\s*m\b", title[m.end():]) and len(m.group(2).split(".")[0]) < 3) or re.search(r"\d\s*[x×]\s*$", title[:m.start()]): continue
        v = round(int(m.group(1)) + float(m.group(2)) / 1000, 3)
        out.append((m.start(), m.end(), v, v, "point")); used.append(m.span())
    pts = sorted((c for c in out if c[4] == "point"), key=lambda c: c[0])      # "from 1st km (0+000) to 36th km (36+412)"
    for p1, p2 in zip(pts, pts[1:]):
        gap = re.sub(r"\([^()]{0,60}\)|\bLRP\s*[\w+]+", " ", title[p1[1]:p2[0]])
        if len(gap) < 40 and re.fullmatch(r"[\s.)km]*(?:to|upto|-|–)\s*(?:\d{1,3}\s*(?:st|nd|rd|th)\s*(?:\(\s*p\s*\))?\s*km\.?)?[\s(.]*(?:ch(?:ainage)?[.:\s-]*)?", gap, re.I) and p2[2] > p1[2]:
            out.remove(p1); out.remove(p2); out.append((p1[0], p2[1], p1[2], p2[2], "range"))
    for m in KMLIST.finditer(title):
        if any(s <= m.start() < e for s, e in used): continue
        body = m.group(1) or m.group(2)
        seq = [(int(x.group(1)), x.end()) for x in re.finditer(r"(\d{1,3})\s*(?:st|nd|rd|th|h\b|\(\s*p)", body, re.I)]
        if not seq: continue
        i = 0
        while i < len(seq):
            n, end = seq[i]
            if i + 1 < len(seq) and re.match(r"\s*(?:\(\s*p\s*\))?\s*(?:km\.?)?\s*(?:to|-|–)\s*", body[end:], re.I):
                n2 = seq[i + 1][0]
                if n2 > n: out.append((m.start(), m.end(), float(n - 1), float(n2), "kmpost")); i += 2; continue
            if 0 < n < 500: out.append((m.start(), m.end(), float(n - 1), float(n), "kmpost"))
            i += 1
    return sorted(out)

def merge(spans):
    """Join touching or overlapping [from, to] spans of the same kind; drop km posts that overlap a precise chainage."""
    exact = [(a, b) for a, b, k in spans if k != "kmpost"]
    spans = [(a, b, k) for a, b, k in spans if k != "kmpost" or not any(x <= b + 1e-6 and a - 1e-6 <= y for x, y in exact)]
    res = []
    for a, b, k in sorted(spans):
        if res and a <= res[-1][1] + 1e-6 and k == res[-1][2] and a != b and res[-1][0] != res[-1][1]:
            res[-1][1] = max(res[-1][1], b)
        else: res.append([a, b, k])
    return res

def assign(title, roads, chs):
    """Give each chainage to a road mention. Returns {rd_nr: [(from, to, kind)]}"""
    out = defaultdict(list)
    if not roads: return out
    if len({r[2] for r in roads}) == 1:
        for c in chs: out[roads[0][2]].append((c[2], c[3], c[4]))
        return out
    for c in chs:
        nxt = next((r for r in roads if r[0] >= c[1]), None)
        prv = next((r for r in reversed(roads) if r[1] <= c[0]), None)
        pick = None
        if nxt:
            gap = title[c[1]:nxt[0]]
            if re.search(r"\bof\b", gap, re.I) and len(gap) < 220 and not ROAD.search(gap): pick = nxt
        if not pick and prv and len(title[prv[1]:c[0]]) < 120: pick = prv
        if not pick and nxt and len(title[c[1]:nxt[0]]) < 220: pick = nxt
        if pick: out[pick[2]].append((c[2], c[3], c[4]))
    return out

# --- geometry ---------------------------------------------------------------------------------------------------------
def hav(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1]); dl = la2 - la1; dg = math.radians(b[0] - a[0])
    h = math.sin(dl / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dg / 2) ** 2
    return 12742.0 * math.asin(math.sqrt(h))

def cut(parts, a, b):
    """Pieces of an M-valued line with a <= M <= b (km). Point (a == b): the location at M = a."""
    if a == b:
        best = None
        for p in parts:
            for u, v in zip(p, p[1:]):
                if len(u) < 3 or len(v) < 3: continue
                lo, hi = sorted((u[2], v[2]))
                if lo <= a <= hi and hi - lo < 1:
                    t = 0 if hi == lo else (a - u[2]) / (v[2] - u[2])
                    return {"type": "Point", "coordinates": [round(u[0] + t * (v[0] - u[0]), 6), round(u[1] + t * (v[1] - u[1]), 6)]}
                d = min(abs(u[2] - a), abs(v[2] - a))
                if best is None or d < best[0]: best = (d, u)
        return {"type": "Point", "coordinates": best[1][:2]} if best and best[0] <= 0.1 else None
    pieces = []
    for p in parts:
        cur = []
        for u, v in zip(p, p[1:]):
            if len(u) < 3 or len(v) < 3 or abs(v[2] - u[2]) > 1:
                if len(cur) > 1: pieces.append(cur)
                cur = []; continue
            m1, m2 = u[2], v[2]; lo, hi = min(m1, m2), max(m1, m2)
            if hi < a or lo > b:
                if len(cur) > 1: pieces.append(cur)
                cur = []; continue
            def at(m):
                t = 0 if m2 == m1 else (m - m1) / (m2 - m1)
                return [round(u[0] + t * (v[0] - u[0]), 6), round(u[1] + t * (v[1] - u[1]), 6)]
            s = u[:2] if a <= m1 <= b else at(a if m1 < a else b)
            e = v[:2] if a <= m2 <= b else at(a if m2 < a else b)
            if not cur or cur[-1] != s:
                if len(cur) > 1: pieces.append(cur)
                cur = [s]
            cur.append(e)
        if len(cur) > 1: pieces.append(cur)
    if not pieces: return None
    return {"type": "MultiLineString", "coordinates": pieces} if len(pieces) > 1 else {"type": "LineString", "coordinates": pieces[0]}

def length_km(g):
    if not g or g["type"] == "Point": return 0.0
    ps = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
    return sum(hav(u, v) for p in ps for u, v in zip(p, p[1:]))

def pip(pt, poly):
    x, y = pt; inside = False
    for ring in poly:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: inside = not inside
    return inside

class Districts:
    def __init__(self, path="data/boundaries/districts_simplified.geojson", places="data/places.json"):
        self.polys = {}
        for f in json.load(open(path))["features"]:
            g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            xs = [c[0] for p in polys for c in p[0]]; ys = [c[1] for p in polys for c in p[0]]
            self.polys[f["properties"]["d"]] = (polys, (min(xs), min(ys), max(xs), max(ys)))
        self.ubox = {(u["district"], u["name"]): u["bbox"] for u in json.load(open(places))["upazilas"]}
    def has(self, district, pt):
        if district not in self.polys: return None
        polys, (x0, y0, x1, y1) = self.polys[district]
        if not (x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1): return False
        return any(pip(pt, p) for p in polys)
    def touches(self, district, coords, step=1):
        if district not in self.polys: return None
        return any(self.has(district, c[:2]) for c in coords[::step])
    def in_ubox(self, district, upazila, coords):
        b = self.ubox.get((district, upazila))
        if not b: return None
        return any(b[0] <= c[0] <= b[2] and b[1] <= c[1] <= b[3] for c in coords)

def coords_of(g):
    if not g: return []
    if g["type"] == "Point": return [g["coordinates"]]
    if g["type"] == "LineString": return g["coordinates"]
    return [c for p in g["coordinates"] for c in p]

# --- names -------------------------------------------------------------------------------------------------------------
def name_tokens(s):
    s = re.sub(r"\([^)]*\)", " ", s or "")
    return {canon(w).replace("sh", "s") for w in re.split(r"[^A-Za-z]+", s) if len(w) > 2 and canon(w) not in STOP and w.lower() not in STOP}

def name_mentions(title, cands):
    """RHD roads named as 'Place-Place-Place Road' in the title: [(start, end, rd_nr, score)]. cands: {rd_nr: tokens}"""
    out = []
    for m in NAMED.finditer(title):
        tt = name_tokens(m.group(1))
        if len(tt) < 2: continue
        tsk = {skel(t) or t for t in tt}
        best = None
        for nr, rt in cands.items():
            rsk = {skel(t) or t for t in rt}
            inter = len(tsk & rsk)
            if inter < 2: continue
            score = inter / len(tsk | rsk)
            if best is None or score > best[0]: best = (score, nr)
        if best and best[0] >= 0.5: out.append((m.start(), m.end(), best[1], round(best[0], 2)))
    return out

# --- main --------------------------------------------------------------------------------------------------------------
def load_roads(con):
    roads = {r[0]: {"name": r[1], "length_km": r[2], "lrs_max": r[3]} for r in con.execute("SELECT rd_nr, name, length_km, lrs_max_chainage_km FROM rhd_roads")}
    lines = defaultdict(dict)
    for nr, src, has_m, mmin, mmax, parts in con.execute("SELECT rd_nr, source, has_m, m_min, m_max, parts FROM rhd_road_lines"):
        lines[nr][src] = {"has_m": has_m, "m_min": mmin, "m_max": mmax, "parts": json.loads(parts)}
    return roads, lines

def best_line(L):
    for src in ("lrs_network", "single_line"):
        if src in L and L[src]["has_m"]: return src, L[src]
    for src in ("nrz", "single_line", "lrs_network"):
        if src in L: return src, L[src]
    return None, None

def cut_any(L, a, b):
    """Cut on the LRS network layer, else on the single-line layer (both carry chainage as M). The LRS layer agrees with
    RHD's own chainage-referenced condition survey; the single-line layer disagrees by over 1 km on 10% of sections."""
    for src in ("lrs_network", "single_line"):
        x = L.get(src)
        if x and x["has_m"]:
            g = cut(x["parts"], a, b)
            if g: return src, g
    return None, None

def m0(x): return min((v for p in x["parts"] for v in p if len(v) > 2), key=lambda v: v[2])

def origin_disagree(lines):
    """Roads whose chainage 0 is over 1 km apart between the LRS and single-line layers: chainage there is uncertain."""
    out = set()
    for nr, L in lines.items():
        a, b = L.get("lrs_network"), L.get("single_line")
        if a and b and a["has_m"] and b["has_m"] and hav(m0(a), m0(b)) > 1: out.add(nr)
    return out

def match(con_ro):
    D = Districts()
    roads, lines = load_roads(con_ro)
    shaky = origin_disagree(lines)
    all_coords = {nr: [c for src in L.values() for p in src["parts"] for c in p] for nr, L in lines.items()}
    in_dist = {}                                  # (nr, district) -> bool, cached
    def touches(nr, d):
        if (nr, d) not in in_dist: in_dist[(nr, d)] = D.touches(d, all_coords.get(nr, []), step=3)
        return in_dist[(nr, d)]
    toks = {nr: name_tokens(r["name"]) for nr, r in roads.items()}
    rows, stats = [], Counter()
    works = con_ro.execute("SELECT tender_id, title, district, upazila, precision FROM works WHERE agency_type = 'Roads and Highways'").fetchall()
    for tid, title, district, upazila, prec in works:
        t = norm(title)
        ments = road_mentions(t, roads)
        raw_nums = {f"{m.group(1).upper()}{int(m.group(2))}" for m in ROAD.finditer(t)}
        chs = chainages(t)
        method = "road_number"
        if not ments:
            cands = {nr: tk for nr, tk in toks.items() if district and touches(nr, district)} if district else {}
            nm = name_mentions(t, cands) if cands else []
            if not nm:
                stats["unmatched:" + ("road number not in RHD GIS" if raw_nums else "no road named" if not NAMED.search(t) else "road name not matched")] += 1
                continue
            ments = [x[:3] for x in nm]; method = "road_name"
        multi = len({m[2] for m in ments}) > 1
        given = assign(t, ments, chs)
        for nr in dict.fromkeys(m[2] for m in ments):
            src, L = best_line(lines.get(nr, {}))
            ind = touches(nr, district) if district else None
            base = {"tender_id": tid, "rd_nr": nr, "road_name": roads[nr]["name"], "line_source": src, "in_district": ind,
                    "in_upazila_box": None, "title_district": district, "title_upazila": upazila}
            spans = merge(given.get(nr, []))
            if not spans:
                conf = "medium" if method == "road_number" else "low"
                if ind is False: conf = "low"
                rows.append({**base, "ch_from_km": None, "ch_to_km": None, "chainage_kind": None, "method": method + (" (one of several)" if multi else ""),
                             "confidence": conf, "geometry": None, "stretch_km": None, "note": "road only: no chainage in the title"})
                stats["road only"] += 1; continue
            for a, b, kind in spans:
                src2, g = cut_any(lines.get(nr, {}), a, b) if L and L["has_m"] else (None, None)
                note = None
                if not L: note = "no line for this road"
                elif not L["has_m"]: note = "line has no chainage (M) values"
                elif g is None: note = f"chainage outside the line (M {L['m_min']:.1f} to {L['m_max']:.1f} km)"
                if kind == "range": conf = "high"
                elif kind == "point": conf = "high"
                else: conf = "medium"
                if multi: conf = {"high": "medium", "medium": "low"}.get(conf, conf)
                if method == "road_name": conf = "low"
                gc = coords_of(g)
                if g is not None and district:
                    ind2 = any(D.has(district, c[:2]) for c in gc[::max(1, len(gc) // 50)]) or (D.has(district, gc[0][:2]) if gc else False)
                    base_ind = ind2
                    if not ind2: conf = "low"; note = "stretch lies outside the work's district"
                else: base_ind = ind
                if g is None and conf != "low": conf = "low" if note else conf
                if g is not None and nr in shaky:
                    note = ((note + "; ") if note else "") + "chainage origin differs between RHD's two line layers"
                    if src2 == "single_line" and conf == "high": conf = "medium"
                ub = D.in_ubox(district, upazila, gc) if g is not None and upazila and prec == "upazila" else None
                rows.append({**base, "line_source": src2 or src, "in_district": base_ind, "in_upazila_box": ub, "ch_from_km": a, "ch_to_km": b, "chainage_kind": kind,
                             "method": method + (" (one of several)" if multi else "") + f" + {kind}", "confidence": conf,
                             "geometry": json.dumps(g, separators=(",", ":")) if g else None, "stretch_km": round(length_km(g), 3) if g else None, "note": note})
                stats["stretch cut" if g else "stretch not cut: " + re.sub(r" \(M .*", "", note or "?")] += 1
    return rows, stats, len(works)

COLS = ["tender_id", "rd_nr", "road_name", "ch_from_km", "ch_to_km", "chainage_kind", "method", "confidence", "line_source", "stretch_km",
        "in_district", "in_upazila_box", "title_district", "title_upazila", "note", "geometry"]

def write(rows):
    con = sqlite3.connect(DB, timeout=120); con.execute("PRAGMA busy_timeout=120000")
    with con:
        con.execute("DROP TABLE IF EXISTS rhd_work_roads")
        con.execute("""CREATE TABLE rhd_work_roads (tender_id TEXT, rd_nr TEXT, road_name TEXT, ch_from_km REAL, ch_to_km REAL, chainage_kind TEXT,
            method TEXT, confidence TEXT, line_source TEXT, stretch_km REAL, in_district INTEGER, in_upazila_box INTEGER, title_district TEXT,
            title_upazila TEXT, note TEXT, geometry TEXT)""")
        con.executemany(f"INSERT INTO rhd_work_roads VALUES ({','.join('?' * len(COLS))})", [[r[c] if not isinstance(r[c], bool) else int(r[c]) for c in COLS] for r in rows])
        con.execute("CREATE INDEX IF NOT EXISTS rhd_work_roads_tid ON rhd_work_roads (tender_id)")
    con.close()

def where(D, pt):
    for d in D.polys:
        if D.has(d, pt): return d
    return None

def nearest_km(pt, coords):
    return min(hav(pt, c) for c in coords) if coords else None

def check(con):
    """Quality report: line chainage (M) reliability, agreement with RHD's own chainage-referenced condition survey, spot checks."""
    import random, statistics
    D = Districts(); roads, lines = load_roads(con)
    print("== Lines whose chainage (M) looks unreliable (the line used for cutting: LRS network, else single line;")
    print("   stated length: the LRS layer's maxchainage, else the single-line layer's road length)")
    bad = []
    for nr, L in sorted(lines.items()):
        src, x = best_line(L)
        if not x or not x["has_m"]: continue
        stated = roads[nr]["lrs_max"] if src == "lrs_network" else roads[nr]["length_km"]
        steps = back = 0
        for p in x["parts"]:
            ms = [v[2] for v in p if len(v) > 2]
            d = [b - a for a, b in zip(ms, ms[1:]) if b != a]
            if d:
                sign = 1 if sum(1 for v in d if v > 0) >= len(d) / 2 else -1
                steps += len(d); back += sum(1 for v in d if v * sign < 0)
        why = []
        if x["m_min"] > 0.5: why.append(f"M starts at {x['m_min']:.1f} km")
        if stated and abs(x["m_max"] - stated) > max(1.0, 0.1 * stated): why.append(f"M ends at {x['m_max']:.1f} km, stated length {stated:.1f} km")
        if steps and back / steps > 0.02: why.append(f"M runs backwards in {100 * back / steps:.0f}% of steps")
        if why: bad.append((nr, src, "; ".join(why)))
    for nr, src, w in bad: print(f"  {nr} ({src}): {w}")
    print(f"  {len(bad)} of {sum(1 for L in lines.values() if best_line(L)[1] and best_line(L)[1]['has_m'])} roads with chainage flagged")
    sh = sorted(origin_disagree(lines))
    print(f"== Roads whose chainage 0 is over 1 km apart between the LRS and single-line layers ({len(sh)}): {', '.join(sh)}")
    n_aff = con.execute(f"SELECT count(DISTINCT tender_id) FROM rhd_work_roads WHERE geometry IS NOT NULL AND rd_nr IN ({','.join('?' * len(sh))})", sh).fetchone()[0]
    print(f"   works with a cut stretch on these roads: {n_aff}")
    print("== Agreement with the 2022-23 road condition survey (its own chainage and geometry), per section: distance from the")
    print("   middle of our cut to the survey's line")
    offs, per = [], defaultdict(list)
    for nr, attrs, geom in con.execute("SELECT rd_nr, attrs, geometry FROM rhd_features WHERE layer = 'condition_2022_23' AND rd_nr IS NOT NULL AND geometry IS NOT NULL"):
        a = json.loads(attrs); g = json.loads(geom)
        try: s0, e0 = float(a["start_chai"]), float(a["end_chaina"])
        except (TypeError, ValueError, KeyError): continue
        _, ours = cut_any(lines.get(nr, {}), s0, e0)
        if not ours: continue
        oc = coords_of(ours); mid = oc[len(oc) // 2]
        theirs = [c for p in g.get("paths", []) for c in p]
        d = nearest_km(mid, theirs)
        if d is not None: offs.append(d); per[nr].append(d)
    if offs:
        q = statistics.quantiles(offs, n=20)
        print(f"  {len(offs)} sections compared: median {statistics.median(offs) * 1000:.0f} m, 90th percentile {q[17]:.2f} km, over 1 km: {sum(o > 1 for o in offs)}")
        far = sorted(((statistics.median(v), nr, len(v)) for nr, v in per.items() if statistics.median(v) > 1), reverse=True)
        print(f"  roads whose median disagreement exceeds 1 km ({len(far)}):", ", ".join(f"{nr} {m:.1f} km (n={n})" for m, nr, n in far[:25]))
    rows = con.execute("SELECT r.tender_id, w.title, w.district, w.upazila, w.precision, r.rd_nr, r.road_name, r.ch_from_km, r.ch_to_km, r.method, r.confidence, r.in_district, r.in_upazila_box, r.geometry, r.stretch_km FROM rhd_work_roads r JOIN works w USING (tender_id) WHERE r.geometry IS NOT NULL").fetchall()
    random.seed(20261219); sample = random.sample(rows, 20)
    print("== Spot check: 20 random cut stretches")
    for tid, title, dist, upz, prec, nr, name, a, b, meth, conf, ind, inu, g, km in sample:
        c = coords_of(json.loads(g)); mid = c[len(c) // 2]
        print(f"  {tid} | {dist} / {upz or '-'} ({prec}) | {nr} {a}-{b} km | {meth} | {conf} | stretch in {where(D, mid[:2])} | in district {ind} | upazila box {inu}")
        print(f"      {title[:230]}")
    print("== Ten sample rows")
    for r in con.execute("SELECT tender_id, rd_nr, ch_from_km, ch_to_km, chainage_kind, method, confidence, line_source, stretch_km, in_district, substr(geometry, 1, 60) FROM rhd_work_roads ORDER BY random() LIMIT 10"):
        print("  ", r)

def main(argv):
    if "--check" in argv: return check(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
    ro = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows, stats, n = match(ro)
    works_hit = {r["tender_id"] for r in rows}
    works_cut = {r["tender_id"] for r in rows if r["geometry"]}
    print(f"RHD works {n}: matched to a road {len(works_hit)} ({100 * len(works_hit) / n:.1f}%), with a cut stretch {len(works_cut)} ({100 * len(works_cut) / n:.1f}%); rows {len(rows)}")
    for k, v in sorted(stats.items(), key=lambda x: -x[1]): print(f"  {v:6d}  {k}")
    print("confidence:", Counter(r["confidence"] for r in rows))
    if "--dry" not in argv: write(rows); print("written rhd_work_roads")

if __name__ == "__main__": main(sys.argv[1:])
