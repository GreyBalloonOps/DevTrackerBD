"""Build data/barishal_tenders.geojson: every Barishal LGED tender/contract found on e-GP, joined to
roads (RSDMS), road lines (GIS), awards, contract records and detail pages (when downloaded)."""
import json, os, re
from collections import Counter, defaultdict
def load(p, default=None): return json.load(open(p)) if os.path.exists(p) else default
tenders = load("data/barishal_tenders_raw.json")
for t in tenders: t.update(agency="LGED", agency_type="LGED")
tenders += load("data/barishal_lgd_tenders.json", [])
lged_awards = load("data/barishal_awards.json", [])
for a in lged_awards: a.update(agency="LGED", agency_type="LGED")
awards = {a["tender_id"]: a for a in lged_awards + load("data/barishal_lgd_awards.json", [])}
contracts = {c["tender_id"]: c for c in load("data/barishal_contracts.json", []) + load("data/barishal_lgd_contracts.json", [])}
tdetail = {d["tender_id"]: d for d in load("data/barishal_tender_details.json", []) + load("data/barishal_lgd_tender_details.json", [])}
adetail = {d["tender_id"]: d for d in load("data/barishal_award_details.json", []) + load("data/barishal_lgd_award_details.json", [])}
offices = dict(load("data/egp_lged_offices.json"))
roads = {r["ROADCODE"]: r for r in load("data/barishal_roads.json")}
segs = load("data/barishal_road_segments.geojson")["features"]
upz = load("data/barishal_upazilas.json")

lines, upz_pts = defaultdict(list), defaultdict(list)
for f in segs:
    g = f["geometry"]
    if not g: continue
    parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
    lines[str(f["properties"]["rd_code"])] += parts
    for p in parts: upz_pts[f["properties"]["upazila_id"]] += p
def mean(pts): return [round(sum(p[0] for p in pts) / len(pts), 6), round(sum(p[1] for p in pts) / len(pts), 6)]
upz_center = {u["id"]: mean(upz_pts[u["id"]]) for u in upz if upz_pts[u["id"]]}
dist_center = mean(list(upz_center.values()))
ALIAS = {"BARISHAL-S": ["BARISHAL SADAR", "BARISAL SADAR"], "MEHENDIGANJ": ["MEHENDIGONJ", "MEHENDIGANJ", "MEHENDIGONG"],
         "BAKERGANJ": ["BAKERGONJ", "BAKERGANJ", "BAKERGONG"], "GOURANADI": ["GOURNADI", "GOURANADI"],
         "UZIRPUR": ["WAZIRPUR", "UZIRPUR", "WZIRPUR"], "AGAILJHARA": ["AGAILJHARA", "AGOILJHARA", "AGAILJARA"],
         "HIZLA": ["HIZLA", "HIJLA"], "MULADI": ["MULADI", "MULADY"], "BABUGANJ": ["BABUGANJ", "BABUGONJ"]}
def find_upazila(text):
    t = (text or "").upper()
    for u in upz:
        if any(n in t for n in ALIAS.get(u["text"], [u["text"]])): return u
    if "SADAR" in t: return next(u for u in upz if u["text"] == "BARISHAL-S")
    return None

# unified list: public tender list + tenders that only appear in the award search (mostly limited-method tenders)
works = {t["tender_id"]: dict(t, in_tender_list=True) for t in tenders}
for tid, a in awards.items():
    if tid not in works:
        works[tid] = {"tender_id": tid, "reference": None, "status": "Contract Awarded", "nature": None, "description": a["title"],
                      "office_id": a["office_id"], "office_name": a.get("office_name") or offices.get(a["office_id"]), "type_method": None,
                      "agency": a["agency"], "agency_type": a["agency_type"], "agency_upazila": a.get("agency_upazila"), "multi": a.get("multi", False),
                      "publish_date": a["advertised"], "closing_date": None, "in_tender_list": False}

feats, stats = [], Counter()
for tid, w in works.items():
    a, c, td, ad = awards.get(tid), contracts.get(tid), tdetail.get(tid), adetail.get(tid)
    text = " ".join(filter(None, [w["description"], a and a["title"], ad and ad.get("package_name"), td and td.get("package")]))
    # offices that cover several districts (division, circle and project offices): keep only works located in Barishal district
    if w.get("multi") or (w["agency_type"] == "DPHE" and re.search(r"circle|Project Director", w.get("office_name") or "", re.I)):
        loc = " ".join(filter(None, [text, ad and ad.get("location")]))
        loc = re.sub(r"Baris[h]?al[ -]*(Circle|Division|Zone|Region)|HED, Barishal", " ", loc, flags=re.I)
        other = re.search(r"Bhola|Patuakhali|Pirojpur|Perojpur|Jhalokat|Jhalakat|Barguna|Faridpur|Gopalganj|Madaripur|Shariatpur|Rajbari", loc, re.I)
        here = find_upazila(re.sub(r"\bSadar\b", " ", loc, flags=re.I)) or re.search(r"Baris[h]?al", loc, re.I)
        if other or not here:
            stats["dropped: multi-district office, not clearly Barishal district"] += 1; continue
    rids = sorted({r for r in re.findall(r"(?<!\d)\d{9}(?!\d)", text) if r in roads})
    p = {k: v for k, v in w.items() if k not in ("entity_full", "office", "road_ids")}
    p["roads"] = [{"code": r, "name": roads[r]["ROADNAME"], "type": roads[r]["ROADTYPENAME"], "length_km": roads[r]["ROADLENGTH"],
                   "upazila": roads[r]["UPAZILANAME"]} for r in rids]
    if a: p.update(contractor=a["awarded_to"], award_date=a["noa_date"], award_value_bdt=a["value_bdt"])
    if c: p.update(contractor=c["awarded_to"], contractor_id=c["company_id"], contract_no=c["contract_no"],
                   contract_amount_bdt=c["contract_amount_bdt"], contract_start=c["contract_start"], contract_end=c["contract_end"],
                   work_status=c["work_status"])
    if ad:
        for k in ("project_name", "project_code", "budget_and_funds", "development_partner", "package_no", "procurement_method",
                  "contract_signed", "proposed_start", "expected_completion", "contract_price", "contractor_id", "contractor_address", "location", "nature",
                  "tenders_sold", "tenders_received", "tenders_responsive"):
            if ad.get(k) and ad[k] not in ("NA", "Not applicable"): p[k] = ad[k]
    if td:
        for k in ("project_name", "project_code", "budget_type", "source_of_funds", "development_partner", "procurement_method",
                  "retendered_id", "app_id", "lots"):
            if td.get(k) and td[k] not in ("NA", "Not applicable") and k not in p: p[k] = td[k]
    # award figures first: a few eCMS contract amounts look mis-keyed (e.g. a classroom at 113 crore)
    p["value_bdt"] = p.get("contract_price") or p.get("award_value_bdt") or p.get("contract_amount_bdt")
    if p.get("award_value_bdt") and p.get("contract_amount_bdt") and not 0.5 < p["contract_amount_bdt"] / p["award_value_bdt"] < 2:
        p["value_mismatch"] = True
    geom_parts = [x for r in rids for x in lines.get(r, [])]
    if geom_parts:
        geom, p["location_precision"], p["upazila"] = {"type": "MultiLineString", "coordinates": geom_parts}, "road", roads[rids[0]]["UPAZILANAME"]
    elif (ll := re.search(r"Lat\w*[\s:=-]*([0-9]{2}\.[0-9]+).{0,25}?Long\w*[\s:=-]*([0-9]{2}\.[0-9]+)", text + " " + str(p.get("location") or ""), re.I)) \
            and 22.3 < float(ll.group(1)) < 23.2 and 90.0 < float(ll.group(2)) < 90.8:
        # some titles publish the site's own coordinates
        geom, p["location_precision"] = {"type": "Point", "coordinates": [float(ll.group(2)), float(ll.group(1))]}, "site"
        u = find_upazila(text) or (next((x for x in upz if x["text"] == w.get("agency_upazila")), None))
        p["upazila"] = u["text"] if u else None
    else:
        on = w.get("office_name") or ""
        u = (next((x for x in upz if x["id"] == roads[rids[0]]["UPAZILAID"]), None) if rids else None) or find_upazila(text) \
            or find_upazila(p.get("location")) or (find_upazila(on.replace(", Barishal", "")) if re.search("Upazila Engineer|Pourashava", on) else None)
        if not u and w.get("agency_upazila"): u = next((x for x in upz if x["text"] == w["agency_upazila"]), None)
        if u and u["id"] in upz_center:
            geom, p["location_precision"], p["upazila"] = {"type": "Point", "coordinates": upz_center[u["id"]]}, "upazila", u["text"]
        else:
            geom, p["location_precision"], p["upazila"] = {"type": "Point", "coordinates": dist_center}, "district", None
    p["source_url"] = f"https://www.eprocure.gov.bd/resources/common/ViewTender.jsp?id={tid}&h=t" if w["in_tender_list"] else \
        f"https://www.eprocure.gov.bd/resources/common/ViewAwardedContracts.jsp?pkgLotId={a['pkg_lot_id']}&tenderid={tid}"
    stats["location:" + p["location_precision"]] += 1; stats["agency:" + w["agency_type"]] += 1; stats["status:" + str(w["status"])] += 1
    stats["has contractor"] += bool(p.get("contractor")); stats["has value"] += bool(p["value_bdt"])
    stats["has project name"] += bool(p.get("project_name")); stats["has work status"] += bool(p.get("work_status"))
    feats.append({"type": "Feature", "geometry": geom, "properties": p})
json.dump({"type": "FeatureCollection", "features": feats}, open("data/barishal_tenders.geojson", "w"), ensure_ascii=False)
print("Barishal works:", len(feats), "| from tender list:", sum(f["properties"]["in_tender_list"] for f in feats))
for k, v in sorted(stats.items()): print(" ", k, v)
print("total value (crore BDT):", round(sum(f["properties"]["value_bdt"] or 0 for f in feats) / 1e7))
print("by upazila:", Counter(f["properties"]["upazila"] for f in feats).most_common())
print("top contractors:", Counter(f["properties"].get("contractor") for f in feats if f["properties"].get("contractor")).most_common(5))
