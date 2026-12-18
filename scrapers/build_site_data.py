"""Compact data for the map site: site/data/works.json (one record per work) and site/data/lines.geojson (road lines)."""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tracker.export_site import mask_emails
src = json.load(open("data/barishal_tenders.geojson"))["features"]
upz = json.load(open("data/barishal_upazilas.json"))
import os
APP = json.load(open("data/barishal_app_links.json")) if os.path.exists("data/barishal_app_links.json") else {}   # from link_app.py
MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
def iso(d):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", d or "")   # some award pages use dd/mm/yyyy
    if m and 1 <= int(m.group(2)) <= 12: return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.search(r"(\d{2})-([A-Za-z]{3})-(\d{4})", d or "")
    return f"{m.group(3)}-{MON[m.group(2)]:02d}-{m.group(1)}" if m and m.group(2) in MON else None
KIND_RE = {"bridge": r"bridge|culvert", "school": r"school|class ?room|\bgps\b|pedp|primary|madrasa|college",
           "health": r"hospital|health complex|clinic|medical|\buhc\b|family welfare|\bfwc\b|nursing|health cent",
           "road": r"\broad\b|\brd\b|\bbc\b|carpeting|pavement|\bhbb\b|footpath",
           "market": r"market|\bhat\b|bazar|growth cent|ghat", "river": r"embankment|bank protect|river bank|revetment|dredg|re-?excavation|khal|sluice|regulator|polder|erosion|closure|canal",
           "water": r"tube ?well|water|latrine|toilet|sanitation|pipe ?line|wash ?block|drain",
           "building": r"building|complex|office|shelter|bhaban|hall|mosque|temple|wall"}
def kind(text, has_road):
    """The category whose keyword appears first in the title wins ("Improvement of X School Road" is a road)."""
    t = re.sub(r"\b(school|college|madrasa|bazar|hat|market|bridge|office|mosque|primary|gps)\b(?=[^,.;()]{0,40}\b(road|rd)\b)", " ", text.lower())
    hits = [(m.start(), k) for k, rx in KIND_RE.items() for m in [re.search(rx, t)] if m]
    if hits: return min(hits)[1]
    return "road" if has_road else "other"
def num(x):
    return int(x) if x and str(x).isdigit() else None
def method(p):
    """Short procurement method code (OTM, LTM, RFQ...)."""
    t = p.get("procurement_method") or (p.get("type_method") or "").split(",")[-1]
    m = re.search(r"\(([A-Z]{2,7})\)", t) or re.search(r"\b([A-Z]{2,7})\b", t)
    return m.group(1) if m else None
def status(p):
    if p.get("work_status") == "Completed": return "completed"
    if p.get("work_status") == "Ongoing": return "ongoing"
    s = p.get("status")
    if s == "Contract Awarded": return "awarded"
    if s in ("Live", "Being processed"): return "tendering"
    return "closed"   # re-tendered, cancelled, rejected, terminated

projects, works, lines = [], [], []
pidx = {}
for f in src:
    p, g = f["properties"], f["geometry"]
    title = p.get("package_name") or p.get("package") or p.get("description") or ""
    title = re.sub(r"^\s*APP[ -]?ID\s*[:\-]?\s*\d+\s*", "", title).strip()
    if g["type"] == "Point": lon, lat = g["coordinates"]
    else:
        part = max(g["coordinates"], key=len); lon, lat = part[len(part) // 2]
        lines.append({"type": "Feature", "properties": {"id": p["tender_id"]},
                      "geometry": {"type": "MultiLineString", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in pt] for pt in g["coordinates"]]}})
    pn = p.get("project_name")
    if pn and pn not in pidx: pidx[pn] = len(projects); projects.append(pn)
    award, pub = iso(p.get("award_date")), iso(p.get("publish_date"))
    funds = p.get("budget_and_funds") or " ".join(filter(None, [p.get("budget_type"), p.get("source_of_funds")])) or None
    w = {"id": p["tender_id"], "t": title, "s": status(p), "raw": p.get("status"), "k": kind(title, bool(p.get("roads"))),
         "a": p.get("agency_type"), "ag": p.get("agency"), "u": p.get("upazila"), "o": (p.get("office_name") or "").replace("Office of the ", ""), "c": p.get("contractor"),
         "v": p.get("value_bdt"), "y": int((award or pub or "0")[:4]) or None, "pub": pub, "aw": award,
         "sg": iso(p.get("contract_signed")), "st": iso(p.get("contract_start")), "en": iso(p.get("contract_end")),
         "ex": iso(p.get("expected_completion")), "p": pidx.get(pn), "f": funds, "dp": p.get("development_partner"),
         "m": method(p), "ps": iso(p.get("proposed_start")), "d": "Barishal",
         "br": num(p.get("tenders_received")), "bs": num(p.get("tenders_responsive")), "cid": p.get("contractor_id"), "loc": p.get("location"), "pr": p["location_precision"],
         "r": [[r["code"], r["name"], r["type"], r["length_km"]] for r in p.get("roads", [])],
         "es": (APP.get(p["tender_id"]) or {}).get("est"), "pf": (APP.get(p["tender_id"]) or {}).get("plan_fy"),
         "x": round(lon, 5), "z": round(lat, 5), "url": p["source_url"]}
    w = {k: mask_emails(v, contractor=(k == "c")) for k, v in w.items()}     # no email addresses on the site (tracker/export_site.py)
    works.append({k: v for k, v in w.items() if v not in (None, "", [])})
import datetime
json.dump({"generated": datetime.date.today().isoformat(), "district": "Barishal", "projects": projects, "upazilas": [u["text"] for u in upz], "works": works},
          open("site/data/works.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump({"type": "FeatureCollection", "features": lines}, open("site/data/lines.geojson", "w"), separators=(",", ":"))
from collections import Counter
print(len(works), "works,", len(lines), "with lines"); print(Counter(w["k"] for w in works)); print(Counter(w["s"] for w in works))
