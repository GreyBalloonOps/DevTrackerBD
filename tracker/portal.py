"""BPPA's citizen portal (citizen.bppa.gov.bd), a second public copy of e-GP's records, used as a completeness check
and for limited tenders that e-GP shows no public page for.

  python3 -m tracker.portal --collected          # every office already collected from e-GP
  python3 -m tracker.portal --offices 278 371
  python3 -m tracker.portal --link               # link contracts to tenders, asking the OCDS record for those still unlinked
  python3 -m tracker.portal --report             # no requests: compare the portal with the tracker
  python3 -m tracker.portal --scan Barishal --sample 20   # offices with no home district: which have work in the division

What the portal offers, checked against the tracker on 18 Dec 2026 (details in SCRAPING_FINDINGS.md):
  tender/search    one row per tender: id, financial year, method, nature, package no. and description, "estcost".
                   estcost is the annual-plan estimate (equal to it for 388 of 394 tenders checked), not the official estimate.
                   It lists limited tenders that never reached an award and that e-GP's public pages do not show at all:
                   failed limited-tender rounds, otherwise invisible.
  contract/search  one row per contract: firm, amount, package no., "contractSignDt", "noaacceptdt", noaIssueId. No tender id:
                   linked by office and package number, else through the contract's OCDS release (/public/ocds/<noaIssueId>),
                   which names the tender. Some are contracts e-GP's public award search never lists.
  tender/completion  a completion date per tender, but it includes dates after the portal's last sync: a planned date, not
                   an actual one, so it is not used.
  Nothing per tender on bid counts. The data is synced from e-GP by a nightly job that last ran on 20 Jul 2026
  ("/public/last-update-status"), so it is not a source for anything newer.

One request per office and list covers every financial year (rows per page 5000). Requests go one at a time with a pause.
The portal needs TLS 1.3, which this Mac's Python (LibreSSL 2.8) cannot do, so requests go through curl, with certificate
checks on. Saved responses: data/raw/portal/<list>/<office>.json.gz.
"""
import datetime, gzip, json, os, random, subprocess, sys, time
from collections import Counter, defaultdict
from . import db

BASE = "https://citizen.bppa.gov.bd/api/cz-egp/public"
RAW = "data/raw/portal"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
PAUSE = (2.0, 3.5)
YEARS = ("2012-2013", f"{datetime.date.today().year}-{datetime.date.today().year + 1}")
PAGE = 5000

def post(path, body, timeout=300):
    for attempt in range(4):
        r = subprocess.run(["curl", "-s", "--proto", "=https", "-m", str(timeout), "-A", UA, "-H", "Content-Type: application/json",
                            "--data-binary", "@-", f"{BASE}/{path}"], input=json.dumps(body).encode(), capture_output=True)
        time.sleep(random.uniform(*PAUSE))
        try:
            out = json.loads(r.stdout)
            if isinstance(out, list): return out
        except ValueError: pass
        print("  retry", path, body.get("officeId"), r.stdout[:80], flush=True); time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"{path} for office {body.get('officeId')} failed four times; stopping")

def fetch(kind, office, refresh=False):
    """Every row of one list ('tender' or 'contract') for one office, all financial years."""
    path = f"{RAW}/{kind}/{office}.json.gz"
    if os.path.exists(path) and not refresh:
        with gzip.open(path, "rt", encoding="utf-8") as f: return json.load(f)
    rows, page = [], 1
    while True:
        body = {"ministryId": -1, "districtId": -1, "divisionId": -1, "procurementNature": -1, "procurementType": -1, "procurementMethod": -1,
                "budgetType": -1, "budgetAmount": -1, "organizationId": -1, "officeId": int(office), "appId": -1, "packageNo": "", "dataType": 1,
                "name": kind, "financialYearFrom": YEARS[0], "financialYearTo": YEARS[1], "tenderValueFrom": -1, "tenderValueTo": -1,
                "rowsPerPage": str(PAGE), "pageNumber": page}
        got = post(f"{kind}/search", body)
        rows += got
        if not got or len(rows) >= (got[0].get("totalRowCount") or 0): break
        page += 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f: json.dump(rows, f, ensure_ascii=False)
    return rows

SCHEMA = """
CREATE TABLE IF NOT EXISTS portal_tenders (
  tender_id TEXT PRIMARY KEY, office_id TEXT, fy TEXT, nature TEXT, type TEXT, method TEXT, budget TEXT,
  estimate_bdt REAL, package_no TEXT, description TEXT, status TEXT, fetched TEXT
);
CREATE TABLE IF NOT EXISTS portal_contracts (
  office_id TEXT, noa_issue_id TEXT, fy TEXT, nature TEXT, type TEXT, method TEXT, budget TEXT, package_no TEXT, description TEXT,
  company TEXT, amount_bdt REAL, sign_date TEXT, noa_accept_date TEXT, tender_id TEXT, fetched TEXT,
  PRIMARY KEY (office_id, noa_issue_id)
);
"""

def store(con, office, kind, rows, today):
    if kind == "tender":
        con.executemany("INSERT OR REPLACE INTO portal_tenders VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [(str(r["tenderId"]), str(office), r.get("financialYear"), r.get("procurementnature"), r.get("procurementtype"), r.get("procurementmethod"),
              r.get("budgettype"), r.get("estcost"), (r.get("packageNo") or "").strip(), (r.get("packageDesc") or "").strip(), r.get("tenderStatus"), today) for r in rows])
    else:
        con.execute("DELETE FROM portal_contracts WHERE office_id=?", (str(office),))
        con.executemany("INSERT OR REPLACE INTO portal_contracts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(str(office), str(r.get("noaIssueId") or f"row{i}"), r.get("financialYear"), r.get("procurementnature"), r.get("procurementtype"),
              r.get("procurementmethod"), r.get("budgettype"), (r.get("packageNo") or "").strip(), (r.get("packageDesc") or "").strip(),
              r.get("companyname"), r.get("contractAmt"), r.get("contractSignDt"), r.get("noaacceptdt"), None, today) for i, r in enumerate(rows)])

pk = lambda s: "".join(ch for ch in (s or "").lower() if ch.isalnum())

def ocds_tender(noa_issue_id, fetch=True):
    """The tender id in the portal's OCDS release for a contract (one request, saved; with fetch=False only a saved one)."""
    path = f"{RAW}/ocds/{noa_issue_id}.json.gz"
    if os.path.exists(path):
        with gzip.open(path, "rt", encoding="utf-8") as f: d = json.load(f)
    elif not fetch: return None
    else:
        r = subprocess.run(["curl", "-s", "--proto", "=https", "-m", "90", "-A", UA, f"{BASE}/ocds/{noa_issue_id}"], capture_output=True)
        time.sleep(random.uniform(*PAUSE))
        try: d = json.loads(r.stdout)
        except ValueError: return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with gzip.open(path, "wt", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    try: return str(d["releases"][0]["tender"]["id"])
    except (KeyError, IndexError, TypeError): return None

def link_contracts(con, ocds=False):
    """Give each portal contract a tender id:
      1. the tracker work with the same office, package number and price (within 1 taka);
      2. the only tracker work, or else the only portal tender, with the same office and package number;
      3. with ocds=True, the tender id in the contract's OCDS release (one request per contract still unlinked)."""
    work_pkg, ptend_pkg = defaultdict(list), defaultdict(set)
    for r in con.execute("""SELECT w.tender_id, w.office_id, w.value_bdt, coalesce(json_extract(a.data, '$.package_no'), json_extract(d.data, '$.package')) p
                            FROM works w LEFT JOIN award_details a USING(tender_id) LEFT JOIN tender_details d ON d.tender_id=w.tender_id"""):
        if r["p"]: work_pkg[(r["office_id"], pk(r["p"]))].append((r["tender_id"], r["value_bdt"]))
    for r in con.execute("SELECT tender_id, office_id, package_no FROM portal_tenders"):
        ptend_pkg[(r["office_id"], pk(r["package_no"]))].add(r["tender_id"])
    rows = con.execute("SELECT office_id, noa_issue_id, package_no, amount_bdt FROM portal_contracts").fetchall()
    taken, up, how = set(), {}, Counter()
    for r in rows:                                              # 1. package and price
        hit = [t for t, v in work_pkg.get((r["office_id"], pk(r["package_no"])), []) if v and r["amount_bdt"] and abs(v - r["amount_bdt"]) < 1]
        if len(hit) == 1: up[(r["office_id"], r["noa_issue_id"])] = hit[0]; taken.add(hit[0]); how["package and price"] += 1
    for r in rows:                                              # 2. package alone
        k = (r["office_id"], r["noa_issue_id"])
        if k in up or not pk(r["package_no"]): continue
        ws = {t for t, v in work_pkg.get((r["office_id"], pk(r["package_no"])), [])} - taken
        ps = ptend_pkg.get((r["office_id"], pk(r["package_no"])), set()) - taken
        hit = ws if ws else ps
        if len(hit) == 1: t = next(iter(hit)); up[k] = t; taken.add(t); how["package"] += 1
    if True:                                                    # 3. the OCDS release: saved ones always, new requests only with ocds=True
        collected = {r[0] for r in con.execute("SELECT office_id FROM offices WHERE lists_done IS NOT NULL")}
        left = [r for r in rows if (r["office_id"], r["noa_issue_id"]) not in up and not r["noa_issue_id"].startswith("row") and r["office_id"] in collected]
        for i, r in enumerate(left, 1):
            t = ocds_tender(r["noa_issue_id"], fetch=ocds)
            if t and t not in taken: up[(r["office_id"], r["noa_issue_id"])] = t; taken.add(t); how["ocds"] += 1
            if ocds and i % 100 == 0: print(f"  ocds {i}/{len(left)}", flush=True)
    # reads and web requests above, writes only here, in one short transaction (CLAUDE.md rule 7)
    con.execute("UPDATE portal_contracts SET tender_id=NULL")
    con.executemany("UPDATE portal_contracts SET tender_id=? WHERE office_id=? AND noa_issue_id=?", [(t, o, n) for (o, n), t in up.items()])
    con.commit()
    return dict(how)

def hidden(con):
    """Portal tenders the tracker has no record of at all (no tender list entry, no award). Nearly all are limited tenders."""
    return con.execute("""SELECT p.* FROM portal_tenders p LEFT JOIN works w USING(tender_id)
                          WHERE w.tender_id IS NULL AND p.office_id IN (SELECT office_id FROM offices WHERE lists_done IS NOT NULL)""").fetchall()

def report(con):
    n_t = con.execute("SELECT count(*) FROM portal_tenders").fetchone()[0]
    n_c = con.execute("SELECT count(*), sum(tender_id IS NOT NULL) FROM portal_contracts").fetchone()
    h = hidden(con)
    print(f"portal tenders {n_t:,}; contracts {n_c[0]:,}, {n_c[1] or 0:,} matched to a tracker work")
    print(f"portal tenders the tracker has no record of: {len(h):,}", dict(Counter(r["method"] for r in h).most_common(5)), dict(sorted(Counter(r["fy"] for r in h).items())))
    # tracker awards up to the portal's sync that the portal has no contract for
    w = con.execute("""SELECT count(*), sum(tender_id NOT IN (SELECT tender_id FROM portal_contracts WHERE tender_id IS NOT NULL)) FROM works
                       WHERE contractor IS NOT NULL AND award_date < '2026-07-01' AND office_id IN (SELECT DISTINCT office_id FROM portal_contracts)""").fetchone()
    print(f"tracker awards before Jul 2026 at those offices {w[0]:,}; without a matching portal contract {w[1] or 0:,}")
    u = con.execute("SELECT count(*), group_concat(DISTINCT method) FROM portal_contracts WHERE tender_id IS NULL").fetchone()
    print(f"portal contracts with no tracker work {u[0]:,} (methods {u[1]})")

def place(G, text, everywhere):
    """District a portal row's work is in, read from its description the way tracker/build_works.py places works of
    offices that cover several districts: a stated district ("... District: Bhola"), else the only district named,
    else the first upazila named. None when the text names several districts or none."""
    import re
    loc = re.sub(r"[A-Za-z']+[ -]*(Circle|Division|Zone|Region)\b", " ", text or "", flags=re.I)
    stated, named = G.stated_districts(loc), G.find_districts(loc)
    if len(stated) == 1: return next(iter(stated))
    if len(stated) > 1 or len(named) > 1: return None
    if named: return next(iter(named))
    return G.first_upazila_district(loc, everywhere)

def scan(con, offices, division):
    """For offices with no home district (project offices and the like): how much of each one's work lies in the division.
    Fills portal_office_places (office, district, tenders, contracts, contract value) from the portal lists."""
    from .places import Gazetteer
    G = Gazetteer()
    everywhere, here = list(G.districts), {d for d, v in G.division.items() if v == division}
    con.execute("CREATE TABLE IF NOT EXISTS portal_office_places (office_id TEXT, district TEXT, tenders INTEGER, contracts INTEGER, value_bdt REAL, PRIMARY KEY (office_id, district))")
    today = datetime.date.today().isoformat()
    for i, o in enumerate(offices, 1):
        rows = {k: fetch(k, o) for k in ("tender", "contract")}
        store(con, o, "tender", rows["tender"], today); store(con, o, "contract", rows["contract"], today)
        agg = defaultdict(lambda: [0, 0, 0.0])
        for r in rows["tender"]: agg[place(G, r.get("packageDesc"), everywhere) or "(not placed)"][0] += 1
        for r in rows["contract"]:
            g = agg[place(G, r.get("packageDesc"), everywhere) or "(not placed)"]; g[1] += 1; g[2] += r.get("contractAmt") or 0
        con.execute("DELETE FROM portal_office_places WHERE office_id=?", (o,))
        con.executemany("INSERT INTO portal_office_places VALUES (?,?,?,?,?)", [(o, d, *v) for d, v in agg.items()])
        con.commit()
        if i % 25 == 0: print(f"  {i}/{len(offices)} offices", flush=True)
    q = f"SELECT office_id, sum(tenders), sum(contracts), sum(value_bdt) FROM portal_office_places WHERE office_id IN ({','.join('?' * len(offices))})"
    tot = {r[0]: r[1:] for r in con.execute(q + " GROUP BY 1", offices)}
    hit = {r[0]: r[1:] for r in con.execute(q + f" AND district IN ({','.join('?' * len(here))}) GROUP BY 1", [*offices, *sorted(here)])}
    names = dict(con.execute("SELECT office_id, office_name FROM offices"))
    print(f"offices scanned {len(offices)}; with any tender {sum(1 for t in tot.values() if t[0] or t[1])}; with work in {division} division {len(hit)}")
    for o, (t, c, v) in sorted(hit.items(), key=lambda x: -(x[1][2] or 0))[:25]:
        T = tot[o]
        print(f"  {o:>6} {(names.get(o) or '')[:60]:60} {t:>5} of {T[0]:>5} tenders, {c:>5} of {T[1]:>5} contracts, {round((v or 0) / 1e7):>5} crore")
    total = con.execute(f"SELECT sum(tenders), sum(contracts), sum(value_bdt) FROM portal_office_places WHERE district IN ({','.join('?' * len(here))}) AND office_id IN ({','.join('?' * len(offices))})", [*sorted(here), *offices]).fetchone()
    print(f"in {division} division: {total[0] or 0:,} tenders, {total[1] or 0:,} contracts, {round((total[2] or 0) / 1e7):,} crore")

def main(argv):
    con = db.connect(); con.executescript(SCHEMA)
    if "--scan" in argv:     # offices with no home district: --scan Barishal [--sample N | --offices ...]
        division = argv[argv.index("--scan") + 1]
        offices = [r[0] for r in con.execute("SELECT office_id FROM offices WHERE district IS NULL AND active=1 ORDER BY office_id")]
        if "--offices" in argv: offices = [a for a in argv[argv.index("--offices") + 1:] if a.isdigit()]
        if "--sample" in argv:
            random.seed(1); offices = random.sample(offices, int(argv[argv.index("--sample") + 1]))
        scan(con, offices, division); return
    if "--report" in argv or "--link" in argv:
        print("contracts linked:", link_contracts(con, ocds="--link" in argv)); con.commit(); report(con); return
    if "--offices" in argv: offices = [a for a in argv[argv.index("--offices") + 1:] if a.isdigit()]
    elif "--collected" in argv: offices = [r[0] for r in con.execute("SELECT office_id FROM offices WHERE lists_done IS NOT NULL ORDER BY office_id")]
    else: raise SystemExit(__doc__)
    today, refresh = datetime.date.today().isoformat(), "--refresh" in argv
    for i, o in enumerate(offices, 1):
        rows = {kind: fetch(kind, o, refresh) for kind in ("tender", "contract")}   # requests first, then one short write
        for kind in ("tender", "contract"): store(con, o, kind, rows[kind], today)
        con.commit()
        if i % 25 == 0: print(f"  {i}/{len(offices)} offices", flush=True)
    print("contracts linked:", link_contracts(con)); con.commit()
    report(con)

if __name__ == "__main__": main(sys.argv[1:])
