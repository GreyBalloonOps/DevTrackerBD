"""Pull every e-GP tender for the LGED offices of one district (advanced search by procuring office).
Usage: python3 scrapers/egp_by_office.py   -> data/barishal_tenders_raw.json   (resumable via data/raw/egp_office)"""
import json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from egp_tenders import parse, UA, URL
RAW, DEPT, SIZE, DELAY = "data/raw/egp_office", 5, 100, 2.5   # 5 = LGED department id on e-GP
MATCH = r"Barishal|Barisal|Hijla|Hizla"                      # office names for Barishal district
if os.path.isdir("data/updates") and os.listdir("data/updates") and "--rebuild" not in sys.argv:
    raise SystemExit("data/updates exists: update.py has merged newer list rows. Clear the cached list pages and pass --rebuild to rebuild from scratch.")
offices = [(v, t) for v, t in json.load(open("data/egp_lged_offices.json")) if v and re.search(MATCH, t, re.I)]

def fetch(office, view, page):
    path = f"{RAW}/o{office}_{view or 'all'}_p{page:03d}.html"
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return open(path, encoding="utf-8").read()
    data = urllib.parse.urlencode({"funName": "AllTenders", "viewType": view, "departmentId": DEPT, "office": office,
        "procNature": "", "procType": "", "procMethod": "0", "tenderId": "0", "refNo": "", "pubDtFrm": "", "pubDtTo": "",
        "closeDtFrm": "", "closeDtTo": "", "cpvCategory": "", "isFrame": "", "budgetType": "", "pageNo": page, "size": SIZE, "h": "t"}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": UA, "X-Requested-With": "XMLHttpRequest"})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", office, page, e, flush=True); time.sleep(10 * (attempt + 1))
    else:
        raise SystemExit(f"failed office {office} page {page}")
    open(path, "w", encoding="utf-8").write(s); time.sleep(DELAY)
    return s

rows, summary = {}, []
for oid, oname in offices:
    n0 = len(rows); got = 0
    for view in ("", "Live"):
        first = fetch(oid, view, 1)
        m = re.search(r'id="totalPages" value="(\d+)"', first)
        total = int(m.group(1)) if m else 1
        for p in range(1, total + 1):
            for r in parse(first if p == 1 else fetch(oid, view, p)):
                r["office_id"], r["office_name"] = oid, oname
                rows.setdefault(r["tender_id"], r); got += 1
    summary.append((oname, got, len(rows) - n0)); print(oname, "| rows", got, "| new", len(rows) - n0, flush=True)
json.dump(list(rows.values()), open("data/barishal_tenders_raw.json", "w"), ensure_ascii=False, indent=0)
print("done", len(rows), "unique tenders from", len(offices), "offices")
