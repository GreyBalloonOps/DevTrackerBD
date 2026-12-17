"""Load the Barishal district files made by the first pipeline (scrapers/*.py, data/barishal_*.json) into the national database.
Run once: python3 -m tracker.import_legacy"""
import json, os, re, sys
from . import db
from .places import Gazetteer

def load(p): return json.load(open(p)) if os.path.exists(p) else []

def main():
    con, G, today = db.connect(), Gazetteer(), "2026-12-17"
    D = "Barishal"
    lged = [{"dept": "5", "office": v, "office_name": t, "agency": "LGED", "agency_type": "LGED", "upazila": None}
            for v, t in load("data/egp_lged_offices.json") if v and re.search(r"Barishal|Barisal|Hijla|Hizla", t, re.I)]
    targets = [t for t in load("data/barishal_lgd_targets.json") if t["office"].strip()]
    for o in lged + targets:
        name = o["office_name"]
        up = G.match_unit(o["upazila"], D) if o.get("upazila") else None
        if not up and re.search(r"Upazila Engineer|Pourashava", name): up = G.find_upazila(name.replace(", Barishal", ""), D)
        multi = bool(o.get("multi")) or (o["agency_type"] == "DPHE" and bool(re.search(r"circle|Project Director", name, re.I)))
        db.upsert(con, "offices", {"office_id": o["office"], "dept_id": str(o["dept"]), "agency": o["agency"], "agency_type": o["agency_type"],
                                   "office_name": name, "district": D, "division": G.division[D], "upazila": up, "multi": int(multi),
                                   "active": int(not re.search(r"inactive|not in use", name, re.I)), "place_source": "legacy",
                                   "lists_done": today, "details_done": today, "plans_done": today}, ["office_id"])
    n = {}
    for f in ("data/barishal_tenders_raw.json", "data/barishal_lgd_tenders.json"):
        for t in load(f):
            if not t["tender_id"]: continue
            db.upsert(con, "tenders", {"tender_id": t["tender_id"], "office_id": t["office_id"], "reference": t["reference"], "status": t["status"],
                "nature": t["nature"], "description": t["description"], "type_method": t["type_method"], "publish_date": db.iso(t["publish_date"]),
                "closing_date": db.iso(t["closing_date"]), "first_seen": today, "last_seen": today}, ["tender_id"]); n["tenders"] = n.get("tenders", 0) + 1
    for f in ("data/barishal_awards.json", "data/barishal_lgd_awards.json"):
        for a in load(f):
            if not a["tender_id"]: continue
            db.upsert(con, "awards", {"tender_id": a["tender_id"], "pkg_lot_id": a["pkg_lot_id"] or "", "office_id": a["office_id"], "title": a["title"],
                "advertised": db.iso(a["advertised"]), "office_method": a["office_method"], "pe_district": a["district"], "noa_date": db.iso(a["noa_date"]),
                "awarded_to": a["awarded_to"], "value_bdt": a["value_bdt"], "first_seen": today}, ["tender_id", "pkg_lot_id"]); n["awards"] = n.get("awards", 0) + 1
    for f in ("data/barishal_contracts.json", "data/barishal_lgd_contracts.json"):
        for c in load(f):
            if not c["tender_id"]: continue
            db.upsert(con, "contracts", {"tender_id": c["tender_id"], "contract_no": c["contract_no"] or "", "office_id": c["office_id"], "title": c["title_raw"],
                "nature_type_method": c["nature_type_method"], "awarded_to": c["awarded_to"], "company_id": c["company_id"], "amount_bdt": c["contract_amount_bdt"],
                "contract_start": db.iso(c["contract_start"]), "contract_end": db.iso(c["contract_end"]), "work_status": c["work_status"],
                "first_seen": today, "last_seen": today}, ["tender_id", "contract_no"]); n["contracts"] = n.get("contracts", 0) + 1
    for f in ("data/barishal_tender_details.json", "data/barishal_lgd_tender_details.json"):
        for d in load(f):
            db.upsert(con, "tender_details", {"tender_id": d["tender_id"], "fetched": today, "data": json.dumps(d, ensure_ascii=False)}, ["tender_id"]); n["tender_details"] = n.get("tender_details", 0) + 1
    for f in ("data/barishal_award_details.json", "data/barishal_lgd_award_details.json"):
        for d in load(f):
            db.upsert(con, "award_details", {"tender_id": d["tender_id"], "pkg_lot_id": d["pkg_lot_id"] or "", "fetched": today, "data": json.dumps(d, ensure_ascii=False)},
                      ["tender_id", "pkg_lot_id"]); n["award_details"] = n.get("award_details", 0) + 1
    for p in load("data/barishal_app_packages.json"):
        con.execute("INSERT OR IGNORE INTO plans (app_id, fy, office_id, nature, project, package_no, description, estimated_cost_bdt, method, pe_district) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (p["app_id"], p["fy"], p["office_id"], p["nature"], p["project"], p["package_no"], p["description"], p["estimated_cost_bdt"], p["method"], p["pe_district"]))
    n["plans"] = con.execute("SELECT count(*) FROM plans").fetchone()[0]
    # LGED roads and their lines
    for r in load("data/barishal_roads.json"):
        db.upsert(con, "roads", {"road_code": str(r["ROADCODE"]), "district": D, "upazila": G.match_unit(r["UPAZILANAME"], D), "lged_upazila_id": r["UPAZILAID"],
                                 "name": r["ROADNAME"], "type": r["ROADTYPENAME"], "length_km": r["ROADLENGTH"], "data": json.dumps(r, ensure_ascii=False)}, ["road_code"])
    con.execute("CREATE TABLE IF NOT EXISTS road_lines (road_code TEXT PRIMARY KEY, parts TEXT)")
    lines = {}
    if os.path.exists("data/barishal_road_segments.geojson"):
        for f in json.load(open("data/barishal_road_segments.geojson"))["features"]:
            g = f["geometry"]
            if g: lines.setdefault(str(f["properties"]["rd_code"]), []).extend([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"])
    for code, parts in lines.items():
        con.execute("INSERT OR REPLACE INTO road_lines VALUES (?,?)", (code, json.dumps([[[round(x, 5), round(y, 5)] for x, y in p] for p in parts], separators=(",", ":"))))
    n["roads"], n["road_lines"] = con.execute("SELECT count(*) FROM roads").fetchone()[0], len(lines)
    n["offices"] = con.execute("SELECT count(*) FROM offices").fetchone()[0]
    con.commit(); print("imported", n)

if __name__ == "__main__": main()
