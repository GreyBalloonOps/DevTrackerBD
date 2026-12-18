"""Collect from e-GP, office by office, into the database. The same command does the first full pull and later updates:
tender and award lists are newest first, so reading stops at the first page with nothing new.

  python3 -m tracker.collect --division Barishal --minutes 25      # work through the queue for up to 25 minutes
  python3 -m tracker.collect --district Bhola --lists-only
  python3 -m tracker.collect --offices 278 371
  python3 -m tracker.collect --division Barishal --status          # no requests: what is done and what is left

Steps per office: lists (tenders, live tenders, awards, contract records), then detail pages of new records, then annual
procurement plans. Each finished step is dated on the office, so a stopped run carries on where it left off.
Pass --refresh to revisit offices already collected (oldest first); --plans to re-read the current plan years.
"""
import datetime, json, sys, time
from . import db, egp

TODAY = datetime.date.today().isoformat()
LISTS = f"{egp.RAW}/lists/{TODAY}"
YEARS = [f"{y}-{y + 1}" for y in range(2010, datetime.date.today().year + 2)]
class OutOfTime(Exception): pass

def log(con, kind, tid, oid, info): con.execute("INSERT INTO changes VALUES (?,?,?,?,?)", (TODAY, kind, tid, oid, json.dumps(info, ensure_ascii=False)))

def lists(con, o, check):
    oid, dept = o["office_id"], o["dept_id"]
    n = {"tenders": 0, "awards": 0, "contracts": 0}
    known = con.execute("SELECT 1 FROM tenders WHERE office_id=? UNION SELECT 1 FROM awards WHERE office_id=? LIMIT 1", (oid, oid)).fetchone()
    def take_tenders(s):
        new = 0
        for t in egp.parse_tenders(s):
            old = con.execute("SELECT status, closing_date FROM tenders WHERE tender_id=?", (t["tender_id"],)).fetchone()
            row = dict(t, office_id=oid, publish_date=db.iso(t["publish_date"]), closing_date=db.iso(t["closing_date"]), first_seen=TODAY, last_seen=TODAY)
            if old is None:
                db.upsert(con, "tenders", row, ["tender_id"]); new += 1; n["tenders"] += 1
                if known: log(con, "new_tender", t["tender_id"], oid, {"title": t["description"][:160]})
            elif (old["status"], old["closing_date"]) != (row["status"], row["closing_date"]):
                if old["status"] != row["status"]: log(con, "tender_status", t["tender_id"], oid, {"from": old["status"], "to": row["status"]})
                con.execute("UPDATE tenders SET status=?, closing_date=?, last_seen=? WHERE tender_id=?", (row["status"], row["closing_date"], TODAY, t["tender_id"]))
        con.commit()          # never hold a write open across the next request (CLAUDE.md rule 7)
        return new
    def take_awards(s):
        new = 0
        for a in egp.parse_awards(s):
            row = dict(a, office_id=oid, advertised=db.iso(a["advertised"]), noa_date=db.iso(a["noa_date"]), first_seen=TODAY)
            if con.execute("SELECT 1 FROM awards WHERE tender_id=? AND pkg_lot_id=?", (a["tender_id"], a["pkg_lot_id"])).fetchone() is None:
                db.upsert(con, "awards", row, ["tender_id", "pkg_lot_id"]); new += 1; n["awards"] += 1
                if known: log(con, "new_award", a["tender_id"], oid, {"to": a["awarded_to"], "value_bdt": a["value_bdt"]})
        con.commit()
        return new
    def newest_first(kind, take):
        first = egp.list_page(kind, dept, oid, 1, LISTS)
        for p in range(1, egp.total_pages(first) + 1):
            check()
            if take(first if p == 1 else egp.list_page(kind, dept, oid, p, LISTS)) == 0: break
    newest_first("tall", take_tenders)
    if n["tenders"] == 0 and not known: return n          # never used e-GP and nothing listed: one request is enough
    first = egp.list_page("tlive", dept, oid, 1, LISTS)
    for p in range(1, egp.total_pages(first) + 1): take_tenders(first if p == 1 else egp.list_page("tlive", dept, oid, p, LISTS))
    newest_first("noa", take_awards)
    if con.execute("SELECT 1 FROM awards WHERE office_id=? LIMIT 1", (oid,)).fetchone():
        first = egp.list_page("ecms", dept, oid, 1, LISTS)         # contract records are not sorted: read them all
        for p in range(1, egp.total_pages(first) + 1):
            check()
            for c in egp.parse_contracts(first if p == 1 else egp.list_page("ecms", dept, oid, p, LISTS)):
                row = dict(c, office_id=oid, contract_start=db.iso(c["contract_start"]), contract_end=db.iso(c["contract_end"]), first_seen=TODAY, last_seen=TODAY)
                old = con.execute("SELECT work_status, contract_end FROM contracts WHERE tender_id=? AND contract_no=?", (c["tender_id"], c["contract_no"])).fetchone()
                if old is None:
                    db.upsert(con, "contracts", row, ["tender_id", "contract_no"]); n["contracts"] += 1
                    if known: log(con, "new_contract", c["tender_id"], oid, {"status": c["work_status"], "end": row["contract_end"]})
                elif (old["work_status"], old["contract_end"]) != (row["work_status"], row["contract_end"]):
                    log(con, "contract_change", c["tender_id"], oid, {"status": [old["work_status"], row["work_status"]], "end": [old["contract_end"], row["contract_end"]]})
                    db.upsert(con, "contracts", row, ["tender_id", "contract_no"])
            con.commit()
    return n

def details(con, o, check):
    """Award pages for awards without one; tender pages for tenders that have no award."""
    oid, n = o["office_id"], {"award_pages": 0, "tender_pages": 0, "failed": 0}
    todo = con.execute("""SELECT a.tender_id, a.pkg_lot_id FROM awards a LEFT JOIN award_details d ON d.tender_id=a.tender_id AND d.pkg_lot_id=a.pkg_lot_id
                          WHERE a.office_id=? AND a.pkg_lot_id<>'' AND d.tender_id IS NULL""", (oid,)).fetchall()
    for i, r in enumerate(todo):
        check()
        d = egp.award_detail(r["tender_id"], r["pkg_lot_id"])
        if d is None: n["failed"] += 1; d = {"tender_id": r["tender_id"], "pkg_lot_id": r["pkg_lot_id"], "missing": True}
        else: n["award_pages"] += 1
        con.execute("INSERT OR REPLACE INTO award_details VALUES (?,?,?,?)", (r["tender_id"], r["pkg_lot_id"], TODAY, json.dumps(d, ensure_ascii=False)))
        con.commit()
    todo = con.execute("""SELECT t.tender_id FROM tenders t LEFT JOIN tender_details d ON d.tender_id=t.tender_id
                          WHERE t.office_id=? AND d.tender_id IS NULL AND NOT EXISTS (SELECT 1 FROM awards a WHERE a.tender_id=t.tender_id)""", (oid,)).fetchall()
    for i, r in enumerate(todo):
        check()
        d = egp.tender_detail(r["tender_id"])
        if d is None: n["failed"] += 1; d = {"tender_id": r["tender_id"], "missing": True}
        else: n["tender_pages"] += 1
        con.execute("INSERT OR REPLACE INTO tender_details VALUES (?,?,?)", (r["tender_id"], TODAY, json.dumps(d, ensure_ascii=False)))
        con.commit()
    return n

def plans(con, o, check, years):
    oid, dept, n, seen = o["office_id"], o["dept_id"], 0, 0
    total = egp.plan_pages(egp.plan_page(dept, oid, " ", 1))    # one row a page, so this is the number of packages in all years
    if total == 0: return {"plans": 0}                          # no plan in any year: one request
    full = len(years) > 2
    for fy in reversed(years):                                  # newest year first
        if full and seen >= total: break                        # every package is accounted for: older years are empty
        check()
        first = egp.plan_page(dept, oid, fy, 1)
        for p in range(1, egp.plan_pages(first) + 1):
            for row in egp.parse_plans(first if p == 1 else egp.plan_page(dept, oid, fy, p), fy):
                seen += 1
                cur = con.execute("INSERT OR IGNORE INTO plans (app_id, fy, office_id, nature, project, package_no, description, estimated_cost_bdt, method, pe_district) VALUES (?,?,?,?,?,?,?,?,?,?)",
                                  (row["app_id"], fy, oid, row["nature"], row["project"], row["package_no"], row["description"], row["estimated_cost_bdt"], row["method"], row["pe_district"]))
                n += cur.rowcount
            con.commit()
    return {"plans": n}

def queue(con, argv):
    where, args = ["active=1"], []
    for flag, col in (("--division", "division"), ("--district", "district")):
        if flag in argv: where.append(f"{col}=?"); args.append(argv[argv.index(flag) + 1])
    if "--offices" in argv:
        ids = []
        for a in argv[argv.index("--offices") + 1:]:          # ids run up to the next option
            if a.startswith("--"): break
            ids.append(a)
        where.append(f"office_id IN ({','.join('?' * len(ids))})"); args += ids
    return [dict(r) for r in con.execute(f"SELECT * FROM offices WHERE {' AND '.join(where)} ORDER BY lists_done IS NOT NULL, lists_done, multi, office_id", args)]

def main(argv):
    con = db.connect(); offices = queue(con, argv)
    if "--status" in argv:
        done = lambda col: sum(1 for o in offices if o[col])
        print(f"offices {len(offices)} | lists done {done('lists_done')} | details done {done('details_done')} | plans done {done('plans_done')}")
        ids = [o["office_id"] for o in offices]; q = ",".join("?" * len(ids))
        for t in ("tenders", "awards", "contracts", "plans"): print(f"  {t}: {con.execute(f'SELECT count(*) FROM {t} WHERE office_id IN ({q})', ids).fetchone()[0]}")
        left = con.execute(f"""SELECT count(*) FROM awards a LEFT JOIN award_details d ON d.tender_id=a.tender_id AND d.pkg_lot_id=a.pkg_lot_id
                               WHERE a.office_id IN ({q}) AND a.pkg_lot_id<>'' AND d.tender_id IS NULL""", ids).fetchone()[0]
        print(f"  award pages still to fetch: {left}")
        return
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 1e9
    start = time.time()
    def check():
        if time.time() - start > minutes * 60: raise OutOfTime()
    refresh, steps = "--refresh" in argv, 0
    try:
        for o in offices:
            oid, out = o["office_id"], {}
            if not o["lists_done"] or (refresh and o["lists_done"] != TODAY):
                out.update(lists(con, o, check)); con.execute("UPDATE offices SET lists_done=?, details_done=NULL WHERE office_id=?", (TODAY, oid)); con.commit(); o["details_done"] = None
            if "--lists-only" not in argv:
                if not o["details_done"]:
                    out.update(details(con, o, check)); con.execute("UPDATE offices SET details_done=? WHERE office_id=?", (TODAY, oid)); con.commit()
                if not o["plans_done"] or "--plans" in argv:
                    yrs = YEARS if not o["plans_done"] else YEARS[-2:]
                    out.update(plans(con, o, check, yrs)); con.execute("UPDATE offices SET plans_done=? WHERE office_id=?", (TODAY, oid)); con.commit()
            if any(out.values()):
                steps += 1; print(f"{o['agency_type']} | {o['office_name'][:60]} | {' '.join(f'{k} {v}' for k, v in out.items() if v)}", flush=True)
        print("queue finished", flush=True)
    except OutOfTime:
        con.commit(); print(f"time limit reached after {minutes:g} minutes; run again to carry on", flush=True)
    except egp.Blocked as e:
        con.commit(); print("STOPPED:", e, flush=True)
    print(f"requests {egp.stats['requests']} | pages reused {egp.stats['cached']} | {round((time.time() - start) / 60, 1)} minutes", flush=True)

if __name__ == "__main__": main(sys.argv[1:])
