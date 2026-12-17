"""Sanity checks on the database after a build. Prints one line per check and exits with 1 if any fails.

  python3 -m tracker.check
"""
import json, os, sys
from . import db

def main():
    con = db.connect(); bad = 0
    def check(name, ok, detail=""):
        nonlocal bad
        bad += not ok; print(("ok   " if ok else "FAIL ") + name + (f": {detail}" if detail else ""))
    one = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    n = one("SELECT count(*) FROM works")
    check("works exist", n > 0, f"{n:,}")
    check("every work has an office", one("SELECT count(*) FROM works w LEFT JOIN offices o USING(office_id) WHERE o.office_id IS NULL") == 0)
    unplaced = one("SELECT count(*) FROM works WHERE district IS NULL")
    check("under 5% of works unplaced", unplaced < 0.05 * max(n, 1), f"{unplaced:,} unplaced")
    check("placed works have coordinates inside Bangladesh",
          one("SELECT count(*) FROM works WHERE district IS NOT NULL AND (lon IS NULL OR lon NOT BETWEEN 88 AND 92.7 OR lat NOT BETWEEN 20.5 AND 26.7)") == 0)
    check("no negative or absurd contract values", one("SELECT count(*) FROM works WHERE value_bdt < 0 OR value_bdt > 5e11") == 0)
    check("awarded works have a contractor", one("SELECT count(*) FROM works WHERE status IN ('awarded','completed','ongoing') AND contractor IS NULL") < 0.01 * max(n, 1))
    check("no contractor addresses stored", one("SELECT count(*) FROM award_details WHERE data LIKE '%\"contractor_address\"%'") == 0, "run python3 -m tracker.db to remove them")
    flagged = one("SELECT count(*) FROM works WHERE flags IS NOT NULL")
    check("red-flag share between 5% and 40%", 0.05 * n <= flagged <= 0.40 * n, f"{flagged:,} of {n:,}")
    linked, priced = one("SELECT count(*) FROM works WHERE plan_id IS NOT NULL"), one("SELECT count(*) FROM works WHERE value_bdt IS NOT NULL")
    check("most works linked to a plan package", linked > 0.6 * n, f"{linked:,} of {n:,}")
    for r in con.execute("""SELECT district, count(*) n, sum(precision='district') d FROM works WHERE district IS NOT NULL AND agency_type<>'Roads and Highways' GROUP BY 1 HAVING n >= 500"""):
        check(f"{r['district']}: under half of works only at district level (Roads and Highways aside)", r["d"] < 0.5 * r["n"], f"{r['d']:,} of {r['n']:,}")
    # the first pipeline's Barishal data, while it is still in the repository
    if os.path.exists("site/data/works.json") and one("SELECT count(*) FROM offices WHERE place_source='legacy'"):
        old = {w["id"]: w for w in json.load(open("site/data/works.json"))["works"]}
        new = {r["tender_id"]: r for r in con.execute("SELECT tender_id, district, value_bdt, contractor FROM works")}
        here = [k for k in old if k in new and new[k]["district"] == "Barishal"]
        check("first pipeline's Barishal works still in Barishal", len(here) >= 0.995 * len(old), f"{len(here):,} of {len(old):,}")
        diff = sum(1 for k in here if old[k].get("v") != new[k]["value_bdt"] or old[k].get("c") != new[k]["contractor"])
        check("their values and contractors unchanged", diff <= 0.01 * len(here), f"{diff:,} differ (new awards since then are expected)")
    print("\nby district:", ", ".join(f"{r[0] or 'unplaced'} {r[1]:,}" for r in con.execute("SELECT district, count(*) FROM works GROUP BY 1 ORDER BY 2 DESC")))
    sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
