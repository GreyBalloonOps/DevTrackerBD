"""Unit costs: how much road (km) or bridge (m) a work covers, read from its title, and what kind of job it is.

  quantity(title, kind) -> (amount, unit, work_type) or None
    roads    unit "km": the chainage ranges in the title added up ("Ch. 00m - 1945m", RHD's "10+750 km to 11+350 km")
    bridges  unit "m":  the bridge lengths in the title added up ("45.00m long RCC Girder Bridge")
    work_type: "new" (construction, improvement, widening, replacement), "rehab" (rehabilitation), "maint" (maintenance, repair)

Unit cost = contract value / amount, compared within the same unit, work type and agency, in inflation-adjusted taka.
Titles are free text: a package with several parts, or a road work that includes structures, gives a rough figure. Culverts,
buildings and supplies are left out because their titles carry no comparable quantity.
"""
import re

N = r"(\d+(?:\.\d+)?)"
RHD = re.compile(rf"(\d+)\s*\+\s*{N}\s*(?:km|m)?\.?\s*(?:to|-|–)\s*(?:ch[.,:\s]*)?(\d+)\s*\+\s*{N}", re.I)
LGED = re.compile(rf"\bch(?:ainage)?[.,:\s-]*{N}\s*(km|m)?\.?\s*(?:-|–|to)\s*(?:ch[.,:\s]*)?{N}\s*(km|m)?", re.I)
CONT = re.compile(rf"\s*m?\.?\s*(?:&|and|,)\s*(?:ch[.,:\s]*)?{N}\s*m?\s*(?:-|–|to)\s*{N}\s*m\b", re.I)
BRIDGE = re.compile(rf"{N}\s*m(?:eter|etre|tr)?\b\.?\s*(?:\([^)]{{0,40}}\)\s*)?(?:long\s+|span\s+)?(?:[A-Za-z.&/-]+\s+){{0,5}}?bridge", re.I)

def work_type(title):
    t = title.lower()
    first = lambda rx: (lambda m: m.start() if m else 10 ** 9)(re.search(rx, t))
    kinds = {"maint": first(r"maintenance|maintanance|manitenance|repair|pot ?hole|seal ?coat|overlay|re-?surfac"),
             "rehab": first(r"re-?habilitation|rehabilation"),
             "new": first(r"construction|improvement|upgrad|widening|replacement|const\b|const\.|cost\. of|development of")}
    k = min(kinds, key=kinds.get)
    return k if kinds[k] < 10 ** 9 else None

def road_km(title):
    total, spans = 0.0, []
    for m in RHD.finditer(title):
        a, b = int(m.group(1)) * 1000 + float(m.group(2)), int(m.group(3)) * 1000 + float(m.group(4))
        if b > a: total += b - a; spans.append(m.span())
    done = 0
    for m in LGED.finditer(title):
        if m.start() < done or any(s <= m.start() < e for s, e in spans): continue
        a, ua, b, ub = float(m.group(1)), m.group(2), float(m.group(3)), m.group(4)
        unit = (ub or ua or "m").lower()
        if unit == "km" and b < 200: a, b = a * 1000, b * 1000      # "Ch. 1.2 km - 3.4 km"
        if b > a: total += b - a
        pos = m.end()                                               # further sections of the same road: "& 1000m - 3100m"
        while True:
            c = CONT.match(title, pos)
            if not c: break
            a2, b2 = float(c.group(1)), float(c.group(2))
            if b2 > a2: total += b2 - a2
            pos = c.end()
        done = pos
    return round(total / 1000, 3) if 20 <= total <= 60000 else None

def bridge_m(title):
    t = re.sub(r"\b\d+(?:\.\d+)?\s*m\s*[x×]\s*\d+(?:\.\d+)?\s*m?\b", " ", title, flags=re.I)     # culvert openings "4.00m x 4.00m"
    total = sum(float(m.group(1)) for m in BRIDGE.finditer(t))
    return round(total, 2) if 3 <= total <= 8000 else None

def quantity(title, kind):
    title = title or ""
    wt = work_type(title)
    if kind == "bridge":
        q = bridge_m(title)
        return (q, "m", "new" if wt == "new" else "repair") if q and wt else None
    if kind == "road":
        if re.search(r"\bsupply|\bsupplying|materials?\b", title, re.I): return None
        q = road_km(title)
        return (q, "km", wt) if q and wt else None
    return None

MULTI = re.compile(r"\bpart\s*[-:]?\s*(?:\d|[a-d]\b|i+\b)|\(\s*[a-d]\s*\)|\b[a-d]\)\s|(?:^|\s)[1-4][.)]\s*(?:const|improv|rehab|maint|repair)|\b\d+\s*nos?\.?\s+(?:road|bridge)", re.I)
def multi_part(title):
    """True when the title looks like a package of several works; its unit cost is rougher and is kept out of outlier lists."""
    return bool(MULTI.search(title or ""))
