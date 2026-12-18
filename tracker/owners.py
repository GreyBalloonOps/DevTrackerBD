"""Beneficial ownership from e-GP award pages.

Since the Public Procurement Rules 2025 (rule 49 and Schedule 10), a winning tenderer declares its beneficial owners and e-GP
shows them on the award page under "Beneficial Ownership Information": the firm's name, then one row per owner
(name, designation, share in %, country). It appears on awards from late 2025 on: nearly every 2026 award, a few hundred
from 2025, almost none before.

  python3 -m tracker.owners        # read owners from the award pages already saved, no downloads

Owner names are personal data. They are kept in the local database only; the site gets firm-level facts (disclosed or not,
number of owners, firms that declare the same owners), not the names. See DUE_DILIGENCE.md, section 6.
"""
import gzip, html, json, os, re, sys
from collections import Counter, defaultdict

def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def parse(s):
    """{'company': ..., 'owners': [{'name', 'role', 'share', 'country'}]} or None when the page has no declaration.
    The table has one header row (S. No., Name, Designation, Beneficial Ownership (%), Country; individual consultants have no
    Designation) and one row per owner. Listed companies add an "Others (Each Holding < 10%)" row without a designation: skipped."""
    i = s.find("Beneficial Ownership Information")
    if i < 0: return None
    j = s.find("Business Address of the Economic Operator", i)
    part = s[i:j if j > 0 else i + 20000]
    m = re.search(r"Company Name:\s*</b>(.*?)</div>", part, flags=re.S)
    company = clean(m.group(1)) or None if m else None
    head, owners = None, []
    for tr in re.findall(r"<tr.*?</tr>", part, flags=re.S):
        c = [clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
        if "Name" in c and head is None: head = c; continue
        if not head or not c or not c[0].isdigit() or len(c) != len(head): continue
        r = dict(zip(head, c))
        name = r.get("Name")
        if not name or name.lower().startswith("others"): continue
        share = next((v for k, v in r.items() if "Ownership" in k), None)
        try: share = float(share) if share else None
        except ValueError: share = None
        owners.append({"name": name, "role": r.get("Designation") or None, "share": share, "country": r.get("Country") or None})
    return {"company": company, "owners": owners}

def name_key(n):
    """Owner name for matching: upper case, without honorifics and punctuation."""
    n = re.sub(r"[^A-Z ]+", " ", (n or "").upper())
    n = re.sub(r"\b(MD|MOHAMMAD|MOHAMMED|MUHAMMAD|MOHAMMOD|MST|MOST|MRS|MR|DR|ENGR|ALHAJ|ALHAJJ|HAJI|SHEIKH|SK|SHEKH)\b", " ", n)
    return " ".join(n.split()) or None

def backfill(con, raw):
    """Add 'owners' and 'owner_company' to every saved award page record that has a declaration."""
    n = found = 0
    rows = con.execute("SELECT tender_id, pkg_lot_id, data FROM award_details").fetchall()
    for r in rows:
        f = f"{raw}/egp_award_detail/{r['tender_id']}_{r['pkg_lot_id']}.html.gz"
        if not os.path.exists(f): continue
        d = json.loads(r["data"]); n += 1
        bo = parse(gzip.open(f, "rt", errors="replace").read())
        d.pop("owners", None); d.pop("owner_company", None)
        if bo and bo["owners"]:
            d["owners"], d["owner_company"] = bo["owners"], bo["company"]; found += 1
        con.execute("UPDATE award_details SET data=? WHERE tender_id=? AND pkg_lot_id=?", (json.dumps(d, ensure_ascii=False), r["tender_id"], r["pkg_lot_id"]))
    con.commit()
    return n, found

def shared(con):
    """Firms (contractor keys) that declare two or more of the same owners. One shared name is not enough:
    many Bangladeshi names are common, and two people can share one. Returns {key: [other keys]}."""
    firm_owners = defaultdict(set)
    for tid, key, d in con.execute("SELECT w.tender_id, w.contractor_key, a.data FROM works w JOIN award_details a USING(tender_id) WHERE w.contractor_key IS NOT NULL"):
        for o in json.loads(d).get("owners") or []:
            k = name_key(o["name"])
            if k and len(k) >= 6: firm_owners[key].add(k)
    by_name = defaultdict(set)
    for f, ns in firm_owners.items():
        for k in ns: by_name[k].add(f)
    out = defaultdict(set)
    for f, ns in firm_owners.items():
        common = Counter(g for k in ns for g in by_name[k] if g != f)
        for g, c in common.items():
            if c >= 2: out[f].add(g)
    return {f: sorted(g) for f, g in out.items()}, firm_owners

if __name__ == "__main__":
    from . import db
    from .egp import RAW
    con = db.connect()
    n, found = backfill(con, RAW)
    S, F = shared(con)
    print(f"award pages read {n:,}, with a declaration {found:,}; firms with owners {len(F):,}; firms sharing 2+ owners with another firm {len(S):,}")
