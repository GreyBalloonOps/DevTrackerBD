"""Incremental e-GP update for every tracked Barishal office (LGED + other agencies).

Fetches only what can have changed since the last run:
  tenders  - newest-first list pages, stopping at the first page with no unseen tender
  live     - the current live-tender list (usually one page)
  awards   - newest-first NOA pages, stopping at the first page with no unseen award
  eCMS     - all contract-record pages (this list is not sorted), only for offices with awards
then the award / tender detail pages of new records only (cached ones are skipped), then rebuilds the map data.

Usage: python3 scrapers/update.py [--lists-only] [--no-build]
Fresh list pages go to data/raw/update/<date>/ (a rerun on the same day resumes from them).
The change log goes to data/updates/<date>.json.
After the first update, the full list scrapers refuse to run without --rebuild, because their caches are older."""
import datetime, json, os, re, subprocess, sys
if os.path.exists("data/tracker.sqlite") and "--old-pipeline" not in sys.argv:
    raise SystemExit("The national database (data/tracker.sqlite) is in use here: update with  python3 -m tracker.collect --refresh\n"
                     "This script belongs to the first, Barishal-only pipeline and would fetch the same pages again. Pass --old-pipeline to run it anyway.")
sys.path.insert(0, os.path.dirname(__file__))
import egp_agency as A
from egp_tenders import parse as parse_tenders

TODAY = datetime.date.today().isoformat()
A.RAW = f"data/raw/update/{TODAY}"
os.makedirs(A.RAW, exist_ok=True); os.makedirs("data/updates", exist_ok=True)
MATCH = r"Barishal|Barisal|Hijla|Hizla"

def load(p): return json.load(open(p)) if os.path.exists(p) else []
def tkey(r): return r["tender_id"]
def akey(r): return (r["tender_id"], r.get("pkg_lot_id"))
def ckey(r): return (r["tender_id"], r.get("contract_no"))

# two record sets that share the same office loop
lged_offices = [{"office": v, "office_name": t, "dept": 5}
                for v, t in json.load(open("data/egp_lged_offices.json")) if v and re.search(MATCH, t, re.I)]
SETS = [
    {"name": "LGED", "offices": lged_offices,
     "files": ("data/barishal_tenders_raw.json", "data/barishal_awards.json", "data/barishal_contracts.json"),
     "tag_t": lambda r, o: r.update(office_id=o["office"], office_name=o["office_name"]) or r,
     "tag_a": lambda r, o: r.update(office_id=o["office"]) or r},
    {"name": "other agencies", "offices": A.targets,
     "files": ("data/barishal_lgd_tenders.json", "data/barishal_lgd_awards.json", "data/barishal_lgd_contracts.json"),
     "tag_t": A.tag, "tag_a": A.tag},
]
log = {"date": TODAY, "new_tenders": [], "new_awards": [], "new_contracts": [], "status_changes": [], "contract_changes": []}
requests = 0

def page(kind, o, p):
    global requests
    if not os.path.exists(f"{A.RAW}/{kind}_o{o['office']}_p{p:03d}.html"): requests += 1
    return A.post(kind, o["dept"], o["office"], p)
def total_pages(s):
    m = re.search(r'id="totalPages" value="(\d+)"', s)
    return int(m.group(1)) if m else 1

def newest_first(kind, o, handle):
    """Walk pages from the newest; stop after a page that brought nothing unseen."""
    first = page(kind, o, 1); last = total_pages(first)
    for p in range(1, last + 1):
        if handle(first if p == 1 else page(kind, o, p)) == 0: break

for S in SETS:
    tf, af, cf = S["files"]
    tenders = {tkey(r): r for r in load(tf)}
    awards = {akey(r): r for r in load(af)}
    contracts = {ckey(r): r for r in load(cf)}
    seen_offices = {r.get("office_id") for r in [*tenders.values(), *awards.values()]}
    for o in S["offices"]:
        n = {"t": 0, "a": 0, "c": 0}

        def take_tenders(s, live=False):
            new = 0
            for r in parse_tenders(s):
                if not r["tender_id"]: continue
                old = tenders.get(r["tender_id"])
                if old is None:
                    tenders[r["tender_id"]] = S["tag_t"](r, o); new += 1; n["t"] += 1
                    log["new_tenders"].append({"id": r["tender_id"], "office": o["office_name"], "title": r["description"][:160]})
                elif old.get("status") != r["status"] or old.get("closing_date") != r["closing_date"]:
                    if old.get("status") != r["status"]:
                        log["status_changes"].append({"id": r["tender_id"], "from": old.get("status"), "to": r["status"]})
                    old.update(status=r["status"], closing_date=r["closing_date"])
            return new

        def take_awards(s):
            new = 0
            for c, r in A.rows(s):
                a = A.parse_noa(c, r)
                if a["tender_id"] and akey(a) not in awards:
                    awards[akey(a)] = S["tag_a"](a, o); new += 1; n["a"] += 1
                    log["new_awards"].append({"id": a["tender_id"], "office": o["office_name"], "to": a["awarded_to"], "value_bdt": a["value_bdt"]})
            return new

        newest_first("tall", o, take_tenders)
        if n["t"] == 0 and o["office"] not in seen_offices:
            continue   # never used e-GP and still nothing listed: one request is enough
        first = page("tlive", o, 1)
        for p in range(1, total_pages(first) + 1): take_tenders(first if p == 1 else page("tlive", o, p))
        newest_first("noa", o, take_awards)
        if any(k[0] and v.get("office_id") == o["office"] for k, v in awards.items()):
            first = page("ecms", o, 1)
            for p in range(1, total_pages(first) + 1):
                for c, r in A.rows(first if p == 1 else page("ecms", o, p)):
                    e = A.parse_ecms(c, r)
                    if not e["tender_id"]: continue
                    old = contracts.get(ckey(e))
                    if old is None:
                        contracts[ckey(e)] = S["tag_a"](e, o); n["c"] += 1
                        log["new_contracts"].append({"id": e["tender_id"], "status": e["work_status"], "end": e["contract_end"]})
                    elif (old.get("work_status"), old.get("contract_end")) != (e["work_status"], e["contract_end"]):
                        log["contract_changes"].append({"id": e["tender_id"], "status": [old.get("work_status"), e["work_status"]],
                                                        "end": [old.get("contract_end"), e["contract_end"]]})
                        old.update(work_status=e["work_status"], contract_end=e["contract_end"], contract_start=e["contract_start"])
        if any(n.values()): print(f"{S['name']} | {o['office_name']} | new tenders {n['t']} awards {n['a']} contracts {n['c']}", flush=True)
    for f, d in ((tf, tenders), (af, awards), (cf, contracts)):
        json.dump(list(d.values()), open(f, "w"), ensure_ascii=False, indent=0)

json.dump(log, open(f"data/updates/{TODAY}.json", "w"), ensure_ascii=False, indent=1)
print(f"lists: {requests} requests | new tenders {len(log['new_tenders'])}, awards {len(log['new_awards'])}, "
      f"contracts {len(log['new_contracts'])} | tender status changes {len(log['status_changes'])}, "
      f"contract changes {len(log['contract_changes'])}", flush=True)

if "--lists-only" not in sys.argv:
    py = sys.executable
    for cmd in (["scrapers/egp_award_details.py"], ["scrapers/egp_details.py"],
                ["scrapers/egp_award_details.py", "data/barishal_lgd_awards.json", "data/barishal_lgd_award_details.json"],
                ["scrapers/egp_details.py", "data/barishal_lgd_tenders.json", "data/barishal_lgd_awards.json", "data/barishal_lgd_tender_details.json"]):
        subprocess.run([py, *cmd], check=True)
if "--lists-only" not in sys.argv and "--no-build" not in sys.argv:
    for cmd in ("scrapers/join_barishal.py", "scrapers/link_app.py", "scrapers/build_site_data.py", "scrapers/build_flags.py"):
        subprocess.run([py, cmd], check=True)
print("update finished", TODAY)
