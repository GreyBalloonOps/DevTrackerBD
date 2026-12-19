"""Derive the `works` table: one row per tender, joined to its award, contract record, detail pages, plan package and roads,
placed in a district and upazila, with contractor keys unified and red flags set.

  python3 -m tracker.build_works            # every office
  python3 -m tracker.build_works 278 371    # only these offices (the contractor and flag passes still cover everything)

A work is a tender. Where a tender has several awarded lots, the last listed award is used (as in the first pipeline).
"""
import json, re, sys
from collections import Counter, defaultdict
from . import db, rules
from .places import Gazetteer

KIND_RE = {"bridge": r"bridge|culvert", "school": r"school|class ?room|\bgps\b|pedp|primary|madrasa|college",
           "health": r"hospital|health complex|clinic|medical|\buhc\b|family welfare|\bfwc\b|nursing|health cent",
           "road": r"\broad\b|\brd\b|\bbc\b|carpeting|pavement|\bhbb\b|footpath",
           "market": r"market|\bhat\b|bazar|growth cent|ghat", "river": r"embankment|bank protect|river bank|revetment|dredg|re-?excavation|\bkhal(?:s|er)?\b|sluice|regulator|polder|erosion|closure|canal",
           "water": r"tube ?well|water|latrine|toilet|sanitation|pipe ?line|wash ?block|drain",
           "building": r"building|complex|office|shelter|bhaban|hall|mosque|temple|wall|\b(?:academic|administrative|admin|planetarium|residential|hospital|office|class ?room|toilet|kitchen|dining|service|science|ict|library|auditorium|new|main) block\b|(?<!head )(?<!head)quarters?\b|dormitor|residen|bungalow|circuit house|\bjail\b|\bcourt\b|barrack|hostel|auditorium|theatre"}
def kind(text, has_road):
    """The category whose keyword appears first in the title wins ("Improvement of X School Road" is a road)."""
    t = re.sub(r"\b(school|college|madrasa|bazar|hat|market|bridge|office|mosque|primary|gps)\b(?=[^,.;()]{0,40}\b(road|rd)\b)", " ", text.lower())
    hits = [(m.start(), k) for k, rx in KIND_RE.items() for m in [re.search(rx, t)] if m]
    return min(hits)[1] if hits else ("road" if has_road else "other")
def method(p):
    t = p.get("procurement_method") or (p.get("type_method") or "").split(",")[-1]
    m = re.search(r"\(([A-Z]{2,7})\)", t) or re.search(r"\b([A-Z]{2,7})\b", t)
    return m.group(1) if m else None
def status(work_status, egp_status):
    if work_status == "Completed": return "completed"
    if work_status == "Ongoing": return "ongoing"
    if egp_status == "Contract Awarded": return "awarded"
    if egp_status in ("Live", "Being processed", "Unknown"): return "tendering"
    return "closed"   # re-tendered, cancelled, rejected, terminated
def num(x): return int(x) if x and str(x).isdigit() else None
ckey = lambda c: re.sub(r"[^A-Z0-9]+", " ", re.sub(r"\bM/?S\b\.?|MESSRS\.?", "", (c or "").upper())).strip() or None
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
NA = ("NA", "Not applicable")
BD = (88.0, 20.5, 92.7, 26.7)   # country bounding box, for coordinates printed in titles

PORTAL_SYNC = "2026-07-20"     # the citizen portal's last sync from e-GP (/public/last-update-status)
NO_RECORD = "No public record"  # egp_status of a portal tender with no award, old enough that one would have shown up

def build_office(con, G, o, roads, division_districts, pub_est=lambda tid: None):
    oid = o["office_id"]
    rows = lambda sql: con.execute(sql, (oid,)).fetchall()
    tenders = {r["tender_id"]: dict(r) for r in rows("SELECT * FROM tenders WHERE office_id=?")}
    awards = {r["tender_id"]: dict(r) for r in rows("SELECT * FROM awards WHERE office_id=? ORDER BY rowid")}          # last listed lot wins
    contracts = {r["tender_id"]: dict(r) for r in rows("SELECT * FROM contracts WHERE office_id=? ORDER BY rowid")}
    # BPPA citizen portal (tracker/portal.py): tenders e-GP shows no public page for, and contracts its award search does not list
    has_portal = o.get("lists_done") and con.execute("SELECT 1 FROM sqlite_master WHERE name='portal_tenders'").fetchone()   # collected offices only
    ptend = {r["tender_id"]: dict(r) for r in rows("SELECT * FROM portal_tenders WHERE office_id=?")} if has_portal else {}
    pcon = {r["tender_id"]: dict(r) for r in rows("SELECT * FROM portal_contracts WHERE office_id=? AND tender_id IS NOT NULL")} if has_portal else {}
    ids = set(tenders) | set(awards)
    ids |= {i for i in set(ptend) | set(pcon) if i not in ids}
    if not ids: return []
    def details(table):
        out = {}
        for chunk in [list(ids)[i:i + 500] for i in range(0, len(ids), 500)]:
            for r in con.execute(f"SELECT tender_id, data FROM {table} WHERE tender_id IN ({','.join('?' * len(chunk))}) ORDER BY rowid", chunk):
                out[r["tender_id"]] = json.loads(r["data"])
        return out
    tdetail, adetail = details("tender_details"), details("award_details")
    plans = [dict(r) for r in rows("SELECT * FROM plans WHERE office_id=? ORDER BY plan_id")]
    by_pkg, by_app = defaultdict(list), defaultdict(list)
    for p in plans: by_pkg[pk(p["package_no"])].append(p); by_app[p["app_id"]].append(p)

    out = []
    for tid in ids:
        t, a, c, td, ad = tenders.get(tid), awards.get(tid), contracts.get(tid), tdetail.get(tid), adetail.get(tid)
        pt, pc, portal, pub_e = ptend.get(tid), pcon.get(tid), None, None
        if not t and not a:                    # known only from the portal
            src = pt or pc
            pub_e = pub_est(tid)
            recent = (pub_e or src["fy"][:4] + "-12-31") > "2026-04-20"   # within 3 months of the portal's last sync: may still be in process
            t = {"description": src["description"], "status": "Contract Awarded" if pc else ("Unknown" if recent else NO_RECORD), "publish_date": None,
                 "type_method": f"{src['type'] or ''}, {src['method'] or ''}", "nature": src["nature"], "reference": src["package_no"]}
            portal = 2
        if pc and not a and t["status"] in ("Contract Awarded", "Being processed", "Live", "Unknown", NO_RECORD):
            a = {"title": pc["description"], "value_bdt": pc["amount_bdt"], "awarded_to": pc["company"], "noa_date": pc["noa_accept_date"],
                 "advertised": None, "pkg_lot_id": None}
            portal = portal or 1
        desc = t["description"] if t else a["title"]
        text = " ".join(filter(None, [desc, a and a["title"], ad and ad.get("package_name"), td and td.get("package")]))
        p = {}
        if ad: p.update({k: ad[k] for k in ("project_name", "budget_and_funds", "development_partner", "package_no", "procurement_method", "contract_signed",
                "proposed_start", "expected_completion", "contract_price", "contractor_id", "location", "tenders_received",
                "tenders_responsive", "package_name") if ad.get(k) and ad[k] not in NA})
        if td:
            for k in ("project_name", "budget_type", "source_of_funds", "development_partner", "procurement_method", "app_id", "package"):
                if td.get(k) and td[k] not in NA and k not in p: p[k] = td[k]
        # ---- place ----
        district, precision = o["district"], None
        if o["multi"]:
            # an office covering several districts: keep the work in a district only when its text names exactly one
            loc = " ".join(filter(None, [text, p.get("location")]))
            loc = re.sub(r"[A-Za-z']+[ -]*(Circle|Division|Zone|Region)\b|HED, ?[A-Za-z]+", " ", loc, flags=re.I)
            loc = re.sub(r"Dhaka[\s-]*(Metro)?[\s-]*[A-Za-z]{1,3}[\s-]*\d", " ", loc, flags=re.I)      # vehicle numbers ("Dhaka Metro-GHA-11-3363")
            stated, named = G.stated_districts(loc), G.find_districts(loc)
            # a rural electricity society named in the title ("... area of Patuakhali PBS") outranks the office's own town in the location field
            pbs = G.find_districts(" ".join(re.findall(r"([A-Za-z]+)[\s-]*(?:PBS|Palli\s+Bidyut\s+Samit[iy])", text, flags=re.I)))
            if len(pbs) == 1: stated = pbs
            if len(stated) == 1: district = next(iter(stated))               # "... in Barishal District"
            elif len(stated) > 1 or len(named) > 1: district = None           # several districts: not placed in any one
            elif named: district = next(iter(named))
            else: district = G.first_upazila_district(loc, division_districts)  # no district named: the first upazila named decides
            if district is None: precision = "unplaced"
        rids = sorted({r for r in re.findall(r"(?<!\d)\d{9}(?!\d)", text) if r in roads})
        if rids and not o["multi"] and roads[rids[0]]["district"]: district = roads[rids[0]]["district"]
        lon = lat = upazila = None
        ll = re.search(r"Lat\w*[\s:=-]*([0-9]{2}\.[0-9]+).{0,25}?Long\w*[\s:=-]*([0-9]{2}\.[0-9]+)", text + " " + str(p.get("location") or ""), re.I)
        line = next((roads[r]["line"] for r in rids if roads[r]["line"]), None)
        if district is None:
            pass
        elif line:
            part = max(line, key=len); lon, lat = part[len(part) // 2]
            precision, upazila = "road", roads[rids[0]]["upazila"]
        elif ll and BD[1] < float(ll.group(1)) < BD[3] and BD[0] < float(ll.group(2)) < BD[2] and \
                (lambda b: b[0] - .05 < float(ll.group(2)) < b[2] + .05 and b[1] - .05 < float(ll.group(1)) < b[3] + .05)(G.districts[district]["bbox"]):
            lon, lat, precision = float(ll.group(2)), float(ll.group(1)), "site"
            upazila = G.find_upazila(text, district) or o["upazila"] or (lambda d, u: u if d == district else None)(*G.at_point(lon, lat))
        else:
            on = o["office_name"] or ""
            upazila = (roads[rids[0]]["upazila"] if rids else None) or G.find_upazila(text, district) or G.find_upazila(p.get("location"), district) \
                or (G.find_upazila(re.sub(r",[^,]*$", "", on), district) if re.search("Upazila Engineer|Pourashava", on) else None) or o["upazila"]
            u = G.unit(district, upazila) if upazila else None
            if u: (lon, lat), precision = u["centroid"], "upazila"
            else: (lon, lat), precision, upazila = G.districts[district]["centroid"], "district", None
        # ---- money, dates, people ----
        award_value, contract_amount = a and a["value_bdt"], c and c["amount_bdt"]
        value = p.get("contract_price") or award_value or contract_amount      # award figures first: a few eCMS amounts look mis-keyed
        title = re.sub(r"^\s*APP[ -]?ID\s*[:\-]?\s*\d+\s*", "", desc or "").strip()
        egp_status = t["status"] if t else "Contract Awarded"
        if portal == 1 and egp_status in ("Being processed", "Live"): egp_status = "Contract Awarded"   # the portal has its contract
        award_date, pub = a and a["noa_date"], (t["publish_date"] if t else a["advertised"])
        contractor = (c and c["awarded_to"]) or (a and a["awarded_to"])
        funds = p.get("budget_and_funds") or " ".join(filter(None, [p.get("budget_type"), p.get("source_of_funds")])) or None
        w = {"tender_id": tid, "office_id": oid, "agency": o["agency"], "agency_type": o["agency_type"], "title": title,
             "nature": (t and t["nature"]) or (ad and ad.get("nature")) or None,
             "status": status(c and c["work_status"], egp_status), "egp_status": egp_status,
             "kind": "other" if rules.is_goods((t and t["nature"]) or (ad and ad.get("nature")), title) else kind(title, bool(rids)),
             "method": method({"procurement_method": p.get("procurement_method"), "type_method": t and t["type_method"]}),
             "contractor": contractor, "contractor_key": ckey(contractor), "contractor_id": (c and c["company_id"]) or p.get("contractor_id"),
             "value_bdt": value, "year": int((award_date or pub or "0")[:4]) or None, "publish_date": pub, "award_date": award_date,
             "signed_date": db.iso(p.get("contract_signed")), "start_date": c and c["contract_start"], "end_date": c and c["contract_end"],
             "expected_date": db.iso(p.get("expected_completion")), "proposed_start": db.iso(p.get("proposed_start")),
             "project": p.get("project_name"), "funds": funds, "development_partner": p.get("development_partner"),
             "bids_received": num(p.get("tenders_received")), "bids_responsive": num(p.get("tenders_responsive")),
             "division": G.division.get(district) or o["division"], "district": district, "upazila": upazila, "precision": precision, "lon": lon, "lat": lat,
             "location": p.get("location"), "roads": json.dumps(rids) if rids else None,
             "in_tender_list": int(bool(t)), "value_mismatch": int(bool(award_value and contract_amount and not 0.5 < contract_amount / award_value < 2)),
             "portal": portal, "publish_est": pub_e,
             "source_url": (f"https://citizen.bppa.gov.bd/api/cz-egp/public/ocds/{pc['noa_issue_id']}" if pc else "https://citizen.bppa.gov.bd/eprocure/tender")
                           if portal == 2 else
                           f"https://www.eprocure.gov.bd/resources/common/ViewTender.jsp?id={tid}&h=t" if tenders.get(tid) else
                           f"https://www.eprocure.gov.bd/resources/common/ViewAwardedContracts.jsp?pkgLotId={a['pkg_lot_id']}&tenderid={tid}"}
        if portal == 2: w["in_tender_list"] = 0
        if portal == 2 and not w["year"] and pub_e: w["year"] = int(pub_e[:4])
        # ---- plan package: office + package number, else the package number at the start of the title, else APP ID + shared title words ----
        if not p.get("package_no") and (pt or pc): p["package_no"] = (pt or pc)["package_no"]
        cands = by_pkg.get(pk(p.get("package_no"))) if pk(p.get("package_no")) else None
        if not cands:
            head = pk((desc or "").split(" ")[0])
            cands = by_pkg.get(head) if len(head) >= 6 else None
        if not cands:
            m = re.search(r"APP[\s-]*ID\s*[:\-]?\s*(\d+)", " ".join(str(x or "") for x in (desc, t and t["reference"], p.get("app_id"))), re.I)
            app = (m.group(1) if m else None) or (str(p["app_id"]) if p.get("app_id") else None)
            if app and app in by_app:
                words = set(re.findall(r"[a-z]{4,}", (desc or "").lower()))
                score = lambda q: len(words & set(re.findall(r"[a-z]{4,}", q["description"].lower())))
                best = max(by_app[app], key=score)
                if score(best) >= 4: cands = [best]
        if cands:
            q = cands[0]
            w.update(plan_estimate_bdt=q["estimated_cost_bdt"], plan_fy=q["fy"], plan_id=q["plan_id"], plan_method=q["method"])
        out.append(w)
    return out

RHD_USE = ("high", "medium")      # confidence levels in rhd_work_roads that may move a work's point (docs/rhd_gis.md)

def rhd_midpoint(geoms):
    """The middle of the longest stretch (by length along the line), or the first point if every stretch is a point."""
    import math
    best, pt = -1, None
    for g in geoms:
        if g["type"] == "Point":
            if pt is None and best < 0: pt = g["coordinates"][:2]
            continue
        for line in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
            seg = [math.dist(a[:2], b[:2]) for a, b in zip(line, line[1:])]
            total = sum(seg)
            if total > best:
                best, half, acc = total, total / 2, 0.0
                pt = line[0][:2]
                for (a, b), d in zip(zip(line, line[1:]), seg):
                    if acc + d >= half:
                        f = (half - acc) / d if d else 0
                        pt = [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]; break
                    acc += d
    return pt

def place_rhd(con, G):
    """RHD works whose title names a road and a chainage that tracker/rhd_match.py could cut from RHD's GIS (high or medium
    confidence) are placed on that stretch: precision 'rhd_road', point at the middle of the longest stretch. Works with an
    exact site from the title keep it. Low-confidence and road-only rows do not move a work. Returns {from precision: count}."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='rhd_work_roads'").fetchone(): return {}
    geoms = defaultdict(list)
    for r in con.execute(f"SELECT tender_id, geometry FROM rhd_work_roads WHERE geometry IS NOT NULL AND confidence IN ({','.join('?' * len(RHD_USE))})", RHD_USE):
        geoms[r["tender_id"]].append(json.loads(r["geometry"]))
    moved, up = Counter(), []
    for r in con.execute("SELECT tender_id, district, upazila, precision FROM works WHERE agency_type='Roads and Highways'").fetchall():
        if r["tender_id"] not in geoms or r["district"] is None or r["precision"] in ("site", "road", "unplaced"): continue
        pt = rhd_midpoint(geoms[r["tender_id"]])
        if not pt: continue
        d, u = G.at_point(*pt) if hasattr(G, "at_point") else (None, None)
        up.append((round(pt[0], 6), round(pt[1], 6), r["upazila"] or (u if d == r["district"] else None), r["tender_id"]))
        moved[r["precision"]] += 1
    con.executemany("UPDATE works SET lon=?, lat=?, precision='rhd_road', upazila=? WHERE tender_id=?", up)
    return dict(moved)

def unify_contractors(con):
    """One key per firm. A name that always appears with the same e-GP tenderer ID takes that ID, so different spellings
    of one firm merge; a name seen with several IDs is left as it is (it may be several firms)."""
    name_ids, id_names = defaultdict(set), defaultdict(Counter)
    for r in con.execute("SELECT contractor, contractor_id FROM works WHERE contractor IS NOT NULL"):
        k = ckey(r["contractor"])
        if k and r["contractor_id"] and str(r["contractor_id"]).strip().isdigit():
            name_ids[k].add(str(r["contractor_id"]).strip()); id_names[str(r["contractor_id"]).strip()][r["contractor"]] += 1
    con.execute("DELETE FROM contractors")
    agg = defaultdict(lambda: {"names": Counter(), "n": 0, "v": 0.0, "id": None})
    updates = []
    for r in con.execute("SELECT tender_id, contractor, contractor_id, value_bdt FROM works WHERE contractor IS NOT NULL"):
        k = ckey(r["contractor"])
        if not k: continue
        cid = str(r["contractor_id"]).strip() if r["contractor_id"] and str(r["contractor_id"]).strip().isdigit() else None
        if cid is None and len(name_ids.get(k, ())) == 1: cid = next(iter(name_ids[k]))
        key = "id:" + cid if cid else k
        updates.append((key, r["tender_id"]))
        g = agg[key]; g["names"][r["contractor"]] += 1; g["n"] += 1; g["v"] += r["value_bdt"] or 0; g["id"] = cid
    con.executemany("UPDATE works SET contractor_key=? WHERE tender_id=?", updates)
    con.executemany("INSERT INTO contractors VALUES (?,?,?,?,?,?)",
                    [(k, g["names"].most_common(1)[0][0], g["id"], json.dumps(sorted(g["names"]), ensure_ascii=False), g["n"], g["v"]) for k, g in agg.items()])
    merged = sum(1 for g in agg.values() if len({ckey(n) for n in g["names"]}) > 1)
    return len(agg), merged, sum(len(v) > 1 for v in name_ids.values())

T = {"hi": 2.0, "lo": 0.5, "sd": 5, "dm_share": 0.25, "dm_min": 20}
def set_retenders(con, G):
    """Link attempts at the same work (tracker/retender.py), district by district; the flags themselves are set in set_flags."""
    from .retender import link
    con.execute("UPDATE works SET attempt=NULL, retender_prev=NULL, retender_next=NULL, retender_flag=NULL")
    nature = dict(con.execute("SELECT tender_id, nature FROM tenders").fetchall())
    for tid, d in con.execute("SELECT tender_id, data FROM award_details"):
        nature.setdefault(tid, json.loads(d).get("nature"))
    egp_prev = {}
    for tid, d in con.execute("SELECT tender_id, data FROM tender_details"):
        r = (json.loads(d).get("retendered_id") or "").strip()
        if r.isdigit() and r != "0": egp_prev[tid] = r
    plan = {r[0]: (r[1], pk(r[2])) for r in con.execute("SELECT plan_id, office_id, package_no FROM plans")}
    groups = defaultdict(list)
    for r in con.execute("SELECT w.tender_id, w.office_id, w.title, coalesce(w.publish_date, w.publish_est) AS publish_date, w.egp_status, w.plan_id, w.district, o.district AS home FROM works w JOIN offices o USING(office_id)"):
        groups[r["home"] or r["district"]].append({"id": r["tender_id"], "office": r["office_id"], "title": r["title"], "pub": r["publish_date"],
            "status": r["egp_status"], "nature": nature.get(r["tender_id"]), "plan": plan.get(r["plan_id"]),
            "upazilas": G.upazilas_in(r["title"], r["district"]) if r["district"] else set(), "egp_prev": egp_prev.get(r["tender_id"])})
    updates, n_rt, n_ra = [], 0, 0
    for items in groups.values():
        for i, r in link(items).items():
            f = ",".join(x for x in ("rt", "ra") if r[x]) or None
            n_rt += r["rt"]; n_ra += r["ra"]
            if r["prev"] or r["next"] or r["attempt"] >= 2:
                updates.append((r["attempt"], json.dumps(r["prev"]) if r["prev"] else None, json.dumps(r["next"]) if r["next"] else None, f, i))
    con.executemany("UPDATE works SET attempt=?, retender_prev=?, retender_next=?, retender_flag=? WHERE tender_id=?", updates)
    return len(updates), n_rt, n_ra

def set_flags(con):
    """Red flags and data notes (wording in scrapers/build_flags.py and site/redflags.js; rule regimes in tracker/rules.py).
    Flags: sb single bid; esb several tenders but one responsive; hi/lo price far from the plan where no price band applied;
    sd 5+ awards to one contractor from one office on one day (limited tenders left out: their lotteries run in batches);
    dm a contractor with 25%+ of an office's contract value; lw more limited-tender lottery wins than chance allows;
    rt / ra re-tender flags from set_retenders.
    Notes (not red flags): pe price far from a plan estimate inside a price-band regime (the plan was not the official estimate);
    nb award page shows no bid count; rc placed on an RHD road whose chainage origin is uncertain; pt record known only from the citizen portal; pa award known only from the citizen portal."""
    from . import rules
    con.execute("UPDATE works SET flags=NULL, flag_share=NULL, notes=NULL, lottery=NULL")
    by_office = defaultdict(list)
    for r in con.execute("""SELECT tender_id, office_id, method, nature, publish_date, development_partner, bids_received, bids_responsive, value_bdt,
                            plan_estimate_bdt, contractor, contractor_key, award_date, retender_flag, portal, asset_flags FROM works"""):
        by_office[r["office_id"]].append(r)
    lot = rules.lottery_excess([{"id": w["tender_id"], "office": w["office_id"], "contractor": w["contractor_key"], "date": w["award_date"],
                                 "n": w["bids_responsive"] or w["bids_received"]}
                                for ws in by_office.values() for w in ws if w["method"] == "LTM" and rules.is_works(w["nature"])])
    rc = set()
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='rhd_work_roads'").fetchone():
        rc = {r[0] for r in con.execute(f"""SELECT DISTINCT r.tender_id FROM rhd_work_roads r JOIN works w USING(tender_id)
              WHERE w.precision='rhd_road' AND r.geometry IS NOT NULL AND r.confidence IN ('high','medium') AND r.note LIKE '%origin differs%'""")}
    updates, count = [], Counter()
    for ws in by_office.values():
        day, val = Counter(), Counter()
        for w in ws:
            if w["contractor_key"] and w["award_date"] and w["method"] != "LTM": day[(w["contractor_key"], w["award_date"])] += 1
            if w["contractor_key"] and w["value_bdt"]: val[w["contractor_key"]] += w["value_bdt"]
        priced, total = sum(1 for w in ws if w["contractor_key"] and w["value_bdt"]), sum(val.values())
        for w in ws:
            f, nt = [], []
            if w["bids_received"] == 1 and w["method"] in ("OTM", "LTM"): f.append("sb")
            if rules.effective_single(w["method"], w["bids_received"], w["bids_responsive"]): f.append("esb")
            pc = rules.price_check(w["value_bdt"], w["plan_estimate_bdt"], w["method"], w["nature"], w["publish_date"], w["development_partner"], T["hi"], T["lo"])
            if pc: (f if pc[0] == "flag" else nt).append(pc[1])
            if w["award_date"] and w["method"] != "LTM" and day.get((w["contractor_key"], w["award_date"]), 0) >= T["sd"]: f.append("sd")
            share = val[w["contractor_key"]] / total if total and w["contractor_key"] in val else 0
            dm = priced >= T["dm_min"] and share >= T["dm_share"]
            if dm: f.append("dm")
            if w["tender_id"] in lot: f.append("lw")
            if w["retender_flag"]: f += w["retender_flag"].split(",")
            if w["tender_id"] in rc: nt.append("rc")             # placed on an RHD road whose chainage origin is uncertain
            for flag, code in (("fuzzy", "af"), ("other-district", "ax"), ("closed", "ac")):   # asset matches (tracker/assets_place.py)
                if flag in (w["asset_flags"] or ""): nt.append(code)
            if w["portal"] == 2: nt.append("pt")                 # known only from the citizen portal
            elif w["portal"] == 1: nt.append("pa")               # award from the citizen portal; e-GP's award search does not list it
            elif rules.no_bid_count(w["method"], w["bids_received"], w["contractor"]): nt.append("nb")
            if f or nt:
                lw = lot.get(w["tender_id"])
                updates.append((",".join(f) or None, round(share, 3) if dm else None, ",".join(nt) or None,
                                f"{lw[0]},{lw[1]},{lw[2]:.1e}" if lw else None, w["tender_id"]))
                count.update(f); count.update("note:" + x for x in nt)
    con.executemany("UPDATE works SET flags=?, flag_share=?, notes=?, lottery=? WHERE tender_id=?", updates)
    return sum(1 for u in updates if u[0]), dict(count)

def main(only=None):
    con, G = db.connect(), Gazetteer()
    roads = {r["road_code"]: {"district": r["district"], "upazila": r["upazila"], "line": None} for r in con.execute("SELECT road_code, district, upazila FROM roads")}
    if con.execute("SELECT name FROM sqlite_master WHERE name='road_lines'").fetchone():
        for r in con.execute("SELECT road_code, parts FROM road_lines"):
            if r["road_code"] in roads: roads[r["road_code"]]["line"] = json.loads(r["parts"])
    by_div = defaultdict(list)
    for d, div in G.division.items(): by_div[div].append(d)
    offices = [dict(r) for r in con.execute("SELECT * FROM offices")]
    if only: offices = [o for o in offices if o["office_id"] in only]
    import bisect                      # tender ids rise over time: date a portal-only tender by its neighbours in e-GP's lists
    known = sorted((int(r[0]), r[1]) for r in con.execute("SELECT tender_id, publish_date FROM tenders WHERE publish_date IS NOT NULL") if r[0].isdigit())
    def pub_est(tid):
        if not known or not str(tid).isdigit(): return None
        i = min(bisect.bisect_left(known, (int(tid), "")), len(known) - 1)
        return known[i][1]
    n = 0
    for o in offices:
        ws = build_office(con, G, o, roads, by_div.get(o["division"], []), pub_est)
        con.execute("DELETE FROM works WHERE office_id=?", (o["office_id"],))
        if ws:
            cols = list(ws[0].keys() | {"plan_estimate_bdt", "plan_fy", "plan_id", "plan_method"})
            con.executemany(f"INSERT OR REPLACE INTO works ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [[w.get(c) for c in cols] for w in ws])
        n += len(ws)
    moved = place_rhd(con, G)
    from . import assets_place                                   # LGED bridges at their chainage, then named assets (ghats, bridges, ports, plants)
    con.execute("UPDATE works SET asset=NULL, asset_flags=NULL")
    assets_place.import_segments(con)
    bridges = assets_place.place_lged_bridges(con)
    assets = assets_place.place_assets(con, G)
    firms, merged, ambiguous = unify_contractors(con)
    from .prices import load as load_prices, factor as price_factor
    P = load_prices()
    con.executemany("UPDATE works SET price_factor=?, value_current_bdt=? WHERE tender_id=?",
                    [(f, round(r["value_bdt"] * f) if f and r["value_bdt"] else None, r["tender_id"])
                     for r in con.execute("SELECT tender_id, value_bdt, coalesce(award_date, publish_date) d FROM works").fetchall()
                     for f in [price_factor(P, r["d"])]])
    from .unitcost import quantity
    rows = []
    for r in con.execute("SELECT tender_id, title, kind, nature, value_current_bdt FROM works").fetchall():
        q = None if rules.is_goods(r["nature"], r["title"]) else quantity(r["title"], r["kind"])     # no unit cost for goods
        rows.append((q[0], q[1], q[2], round(r["value_current_bdt"] / q[0]) if r["value_current_bdt"] else None, r["tender_id"]) if q else (None, None, None, None, r["tender_id"]))
    con.executemany("UPDATE works SET quantity=?, quantity_unit=?, work_type=?, unit_cost_current_bdt=? WHERE tender_id=?", rows)
    linked, n_rt, n_ra = set_retenders(con, G)
    flagged, counts = set_flags(con)
    con.commit()
    print(f"works built {n} from {len(offices)} offices | contractors {firms} ({merged} merged across spellings, {ambiguous} names with several IDs left apart)")
    print(f"re-tenders: {linked} works linked or on attempt 2+, {n_rt} flagged on attempt 3+, {n_ra} awarded again")
    print(f"flagged {flagged}: {counts}")
    v = con.execute("SELECT sum(value_bdt), sum(value_current_bdt), sum(value_bdt IS NOT NULL AND value_current_bdt IS NULL) FROM works").fetchone()
    print(f"contract value {round((v[0] or 0) / 1e7):,} crore as signed, {round((v[1] or 0) / 1e7):,} crore in FY {P['label']} prices ({v[2]} priced works without a usable date)")
    print("unit costs:", {f"{r[0]} {r[1]}": r[2] for r in con.execute("SELECT quantity_unit, work_type, count(*) FROM works WHERE unit_cost_current_bdt IS NOT NULL GROUP BY 1, 2")})
    print("RHD works placed on a road stretch, by earlier placement:", moved)
    print("LGED bridges placed at their chainage:", bridges)
    print("works placed at a named asset:", assets)
    print("by precision:", dict(con.execute("SELECT precision, count(*) FROM works GROUP BY 1").fetchall()))

if __name__ == "__main__": main(set(sys.argv[1:]) or None)
