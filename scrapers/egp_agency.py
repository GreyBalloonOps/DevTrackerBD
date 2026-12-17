"""Tenders, awards and contract records for any list of e-GP offices (data/barishal_lgd_targets.json).
Output: data/barishal_lgd_tenders.json, data/barishal_lgd_awards.json, data/barishal_lgd_contracts.json. Resumable."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from egp_tenders import parse as parse_tenders, UA
RAW, SIZE, DELAY, BASE = "data/raw/lgd", 100, 2.0, "https://www.eprocure.gov.bd"
targets = [t for t in json.load(open("data/barishal_lgd_targets.json")) if t["office"].strip() and t["office"] != "16521"]
def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def post(kind, dept, office, page):
    path = f"{RAW}/{kind}_o{office}_p{page:03d}.html"
    if os.path.exists(path): return open(path, encoding="utf-8").read()
    if kind in ("tall", "tlive"):
        url, d = "/TenderDetailsServlet", {"funName": "AllTenders", "viewType": "Live" if kind == "tlive" else "", "departmentId": dept,
            "office": office, "procNature": "", "procType": "", "procMethod": "0", "tenderId": "0", "refNo": "", "pubDtFrm": "", "pubDtTo": "",
            "closeDtFrm": "", "closeDtTo": "", "cpvCategory": "", "isFrame": "", "budgetType": "", "pageNo": page, "size": SIZE, "h": "t"}
    elif kind == "noa":
        url, d = "/AdvSearchNOAServlet", {"keyword": "", "officeId": office, "contractAwardTo": "", "noaDt": "", "stateName": " ",
            "departmentId": dept, "tenderId": "", "contractNo": "", "contractDtFrom": "", "contractDtTo": "", "tenderRefNo": "",
            "contractAmount": "", "advDt": "", "procurementMethod": "", "isFrame": "0", "budgetType": "", "pageNo": page, "size": SIZE}
    else:
        url, d = "/AdvSearcheCMSServlet", {"action": "geteCMSList", "keyword": "", "expCertNo": "", "officeId": office, "contractAwardTo": "",
            "contractStartDtFrom": "", "contractStartDtTo": "", "contractEndDtFrom": "", "contractEndDtTo": "", "departmentId": dept,
            "tenderId": "", "contractAmount": "", "procurementMethod": "", "procurementNature": "", "contAwrdSearchOpt": "",
            "exCertSearchOpt": "", "exCertificateNo": "", "tendererId": "", "procType": "", "statusTab": "eTenders",
            "pageNo": page, "size": SIZE, "workStatus": "All"}
    req = urllib.request.Request(BASE + url, data=urllib.parse.urlencode(d).encode(), headers={"User-Agent": UA, "X-Requested-With": "XMLHttpRequest"})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=180).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", kind, office, page, e, flush=True); time.sleep(10 * (attempt + 1))
    else:
        raise SystemExit(f"failed {kind} {office} {page}")
    open(path, "w", encoding="utf-8").write(s); time.sleep(DELAY)
    return s

def pages(kind, t):
    first = post(kind, t["dept"], t["office"], 1)
    m = re.search(r'id="totalPages" value="(\d+)"', first)
    yield first
    for p in range(2, (int(m.group(1)) if m else 1) + 1): yield post(kind, t["dept"], t["office"], p)
def rows(s):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        c = [clean(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if c and c[0].isdigit(): yield c, r
def parse_noa(c, r):
    m = re.match(r"(\d+)\s*,?\s*(.*?)\s*(\d{2}-[A-Za-z]{3}-\d{4}(?: \d{2}:\d{2})?)?$", c[2])
    link = re.search(r"ViewAwardedContracts\.jsp\?pkgLotId=(\d+)&(?:amp;)?tenderid=(\d+)", r)
    try: value_bdt = round(float(c[7].split()[0].replace(",", "")) * 1e7)
    except Exception: value_bdt = None
    return {"tender_id": link.group(2) if link else (m.group(1) if m else None), "pkg_lot_id": link.group(1) if link else None,
            "title": m.group(2) if m else c[2], "advertised": m.group(3) if m else None, "office_method": c[3], "district": c[4],
            "noa_date": c[5], "awarded_to": c[6], "value_crore_raw": c[7], "value_bdt": value_bdt}
def parse_ecms(c, r):
    m = re.match(r"(\d+)", c[3]); dates = re.findall(r"\d{2}-[A-Za-z]{3}-\d{4}", c[8])
    try: amount = float(c[7].replace(",", ""))
    except Exception: amount = None
    return {"tender_id": m.group(1) if m else None, "title_raw": c[3], "nature_type_method": c[2], "awarded_to": c[4], "company_id": c[5],
            "contract_no": c[6], "contract_amount_bdt": amount, "contract_start": dates[0] if dates else None,
            "contract_end": dates[1] if len(dates) > 1 else None, "work_status": c[9]}
def tag(rec, t):
    rec.update(office_id=t["office"], office_name=t["office_name"], agency=t["agency"], agency_type=t["agency_type"], agency_upazila=t["upazila"], multi=t.get("multi", False))
    return rec

if __name__ == "__main__":
    if os.listdir("data/updates") if os.path.isdir("data/updates") else False:
        if "--rebuild" not in sys.argv: raise SystemExit("data/updates exists: update.py has merged newer list rows. Clear data/raw/lgd list pages and pass --rebuild to rebuild from scratch.")
    tenders, awards, contracts = {}, {}, {}
    for t in targets:
        n = [0, 0, 0]
        for kind in ("tall", "tlive"):
            for s in pages(kind, t):
                for r in parse_tenders(s):
                    if r["tender_id"] and r["tender_id"] not in tenders: tenders[r["tender_id"]] = tag(r, t); n[0] += 1
        for s in pages("noa", t):
            for c, r in rows(s):
                a = parse_noa(c, r)
                if a["tender_id"]: awards[a["tender_id"]] = tag(a, t); n[1] += 1
        for s in pages("ecms", t):
            for c, r in rows(s):
                e = parse_ecms(c, r)
                if e["tender_id"]: contracts[e["tender_id"]] = tag(e, t); n[2] += 1
        print(f"{t['agency']} | {t['office_name']} | tenders {n[0]} awards {n[1]} contracts {n[2]}", flush=True)
    for name, d in (("tenders", tenders), ("awards", awards), ("contracts", contracts)):
        json.dump(list(d.values()), open(f"data/barishal_lgd_{name}.json", "w"), ensure_ascii=False, indent=0)
    print("done: tenders", len(tenders), "awards", len(awards), "contracts", len(contracts))
