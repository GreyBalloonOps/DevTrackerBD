"""The national tracker database (SQLite, data/tracker.sqlite).

One set of tables for the whole country. Collection is by procuring office; every record carries its office_id,
and each work is assigned to a district and upazila afterwards (tracker/build_works.py).
Dates are stored as ISO text (YYYY-MM-DD). Money is BDT.
"""
import json, os, re, sqlite3

PATH = os.environ.get("TRACKER_DB", "data/tracker.sqlite")

SCHEMA = """
CREATE TABLE IF NOT EXISTS offices (
  office_id TEXT PRIMARY KEY, dept_id TEXT, agency TEXT, agency_type TEXT, office_name TEXT,
  district TEXT, division TEXT, upazila TEXT,      -- home place, guessed from the name, then confirmed from its records
  multi INTEGER DEFAULT 0,                         -- 1: covers several districts (zone, circle, division, project office)
  active INTEGER DEFAULT 1, place_source TEXT,
  lists_done TEXT, details_done TEXT, plans_done TEXT   -- date each collection step last finished
);
CREATE TABLE IF NOT EXISTS tenders (
  tender_id TEXT PRIMARY KEY, office_id TEXT, reference TEXT, status TEXT, nature TEXT, description TEXT,
  type_method TEXT, publish_date TEXT, closing_date TEXT, first_seen TEXT, last_seen TEXT
);
CREATE TABLE IF NOT EXISTS awards (
  tender_id TEXT, pkg_lot_id TEXT, office_id TEXT, title TEXT, advertised TEXT, office_method TEXT, pe_district TEXT,
  noa_date TEXT, awarded_to TEXT, value_bdt REAL, first_seen TEXT,
  PRIMARY KEY (tender_id, pkg_lot_id)
);
CREATE TABLE IF NOT EXISTS contracts (
  tender_id TEXT, contract_no TEXT, office_id TEXT, title TEXT, nature_type_method TEXT, awarded_to TEXT, company_id TEXT,
  amount_bdt REAL, contract_start TEXT, contract_end TEXT, work_status TEXT, first_seen TEXT, last_seen TEXT,
  PRIMARY KEY (tender_id, contract_no)
);
CREATE TABLE IF NOT EXISTS tender_details (tender_id TEXT PRIMARY KEY, fetched TEXT, data TEXT);          -- data: parsed fields as JSON
CREATE TABLE IF NOT EXISTS award_details (tender_id TEXT, pkg_lot_id TEXT, fetched TEXT, data TEXT, PRIMARY KEY (tender_id, pkg_lot_id));
CREATE TABLE IF NOT EXISTS plans (
  plan_id INTEGER PRIMARY KEY, app_id TEXT, fy TEXT, office_id TEXT, nature TEXT, project TEXT, package_no TEXT,
  description TEXT, estimated_cost_bdt REAL, method TEXT, pe_district TEXT,
  UNIQUE (app_id, package_no, description)
);
CREATE TABLE IF NOT EXISTS roads (
  road_code TEXT PRIMARY KEY, district TEXT, upazila TEXT, lged_upazila_id INTEGER, name TEXT, type TEXT, length_km REAL, data TEXT
);
CREATE TABLE IF NOT EXISTS contractors (
  contractor_key TEXT PRIMARY KEY, name TEXT, egp_id TEXT, names TEXT, n_awards INTEGER, value_bdt REAL
);
CREATE TABLE IF NOT EXISTS changes (day TEXT, kind TEXT, tender_id TEXT, office_id TEXT, info TEXT);
CREATE TABLE IF NOT EXISTS works (
  tender_id TEXT PRIMARY KEY, office_id TEXT, agency TEXT, agency_type TEXT, title TEXT, status TEXT, egp_status TEXT, kind TEXT,
  method TEXT, contractor TEXT, contractor_key TEXT, contractor_id TEXT, value_bdt REAL, year INTEGER,
  publish_date TEXT, award_date TEXT, signed_date TEXT, start_date TEXT, end_date TEXT, expected_date TEXT, proposed_start TEXT,
  project TEXT, funds TEXT, development_partner TEXT, bids_received INTEGER, bids_responsive INTEGER,
  division TEXT, district TEXT, upazila TEXT, precision TEXT, lon REAL, lat REAL, location TEXT, roads TEXT,
  plan_estimate_bdt REAL, plan_fy TEXT, plan_id INTEGER, plan_method TEXT, flags TEXT, flag_share REAL,
  in_tender_list INTEGER, value_mismatch INTEGER, source_url TEXT,
  attempt INTEGER, retender_prev TEXT, retender_next TEXT, retender_flag TEXT,   -- tracker/retender.py
  value_current_bdt REAL, price_factor REAL,                                       -- tracker/prices.py: value in the base fiscal year's prices
  quantity REAL, quantity_unit TEXT, work_type TEXT, unit_cost_current_bdt REAL,   -- tracker/unitcost.py: km of road or m of bridge; cost per unit, inflation-adjusted
  nature TEXT,                                                                     -- Works / Goods / Services, from the tender or award page
  notes TEXT, lottery TEXT,                                                        -- tracker/rules.py: data notes; lottery wins,expected,p
  portal INTEGER, publish_est TEXT,                                                -- tracker/portal.py: 1 award from the citizen portal, 2 whole record; estimated publication date
  asset TEXT, asset_flags TEXT                                                     -- tracker/assets_place.py: asset id (data/asset_aliases.json); fuzzy, other-district, closed
);
CREATE INDEX IF NOT EXISTS tenders_office ON tenders(office_id);
CREATE INDEX IF NOT EXISTS awards_office ON awards(office_id);
CREATE INDEX IF NOT EXISTS contracts_office ON contracts(office_id);
CREATE INDEX IF NOT EXISTS plans_office ON plans(office_id);
CREATE INDEX IF NOT EXISTS works_district ON works(district, upazila);
CREATE INDEX IF NOT EXISTS works_contractor ON works(contractor_key);
"""

def connect(path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path, timeout=120)   # wait for the collector's writes instead of failing
    con.row_factory = sqlite3.Row
    con.executescript("PRAGMA journal_mode=WAL;" + SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(works)")}
    for c, typ in (("attempt", "INTEGER"), ("retender_prev", "TEXT"), ("retender_next", "TEXT"), ("retender_flag", "TEXT"), ("value_current_bdt", "REAL"), ("price_factor", "REAL"),
                   ("quantity", "REAL"), ("quantity_unit", "TEXT"), ("work_type", "TEXT"), ("unit_cost_current_bdt", "REAL"),
                   ("nature", "TEXT"), ("notes", "TEXT"), ("lottery", "TEXT"), ("portal", "INTEGER"), ("publish_est", "TEXT"), ("asset", "TEXT"), ("asset_flags", "TEXT")):
        if c not in cols:                                                          # databases made before re-tender links
            try: con.execute(f"ALTER TABLE works ADD COLUMN {c} {typ}")
            except sqlite3.OperationalError: pass                                  # busy: added by the next build instead
    return con

def upsert(con, table, row, keys):
    """Insert the row, or update the non-key columns that are given. Returns True when the row is new."""
    cols = list(row)
    cur = con.execute(f"INSERT OR IGNORE INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [row[c] for c in cols])
    if cur.rowcount: return True
    rest = [c for c in cols if c not in keys and c != "first_seen"]
    if rest:
        con.execute(f"UPDATE {table} SET {','.join(c + '=?' for c in rest)} WHERE {' AND '.join(k + '=?' for k in keys)}",
                    [row[c] for c in rest] + [row[k] for k in keys])
    return False

MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
def iso(d):
    """'15-Dec-2026 12:30' or '15/12/2026' -> '2026-12-15'. Anything else -> None."""
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", d or "")
    if m and 1 <= int(m.group(2)) <= 12: return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.search(r"(\d{2})-([A-Za-z]{3})-(\d{4})", d or "")
    return f"{m.group(3)}-{MON[m.group(2)]:02d}-{m.group(1)}" if m and m.group(2) in MON else None

def loads(s): return json.loads(s) if s else {}

def scrub(con):
    """Remove contractor business addresses saved by earlier versions (they can hold personal phone numbers and emails)."""
    n = con.execute("UPDATE award_details SET data=json_remove(data, '$.contractor_address') WHERE data LIKE '%\"contractor_address\"%'").rowcount
    con.commit(); return n

if __name__ == "__main__":
    print("addresses removed from", scrub(connect()), "saved award pages")
