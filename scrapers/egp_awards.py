"""Contract awards (NOA search) and contract execution records (eCMS / eExperience search) for one district's LGED offices.
Output: data/barishal_awards.json, data/barishal_contracts.json. Resumable via data/raw/egp_awards."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
RAW, DEPT, SIZE, DELAY = "data/raw/egp_awards", 5, 100, 2.5
MATCH = r"Barishal|Barisal|Hijla|Hizla"
BASE = "https://www.eprocure.gov.bd"
if os.path.isdir("data/updates") and os.listdir("data/updates") and "--rebuild" not in sys.argv:
    raise SystemExit("data/updates exists: update.py has merged newer list rows. Clear the cached list pages and pass --rebuild to rebuild from scratch.")
offices = [(v, t) for v, t in json.load(open("data/egp_lged_offices.json")) if v and re.search(MATCH, t, re.I)]
def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def post(kind, office, page):
    path = f"{RAW}/{kind}_o{office}_p{page:03d}.html"
    if os.path.exists(path): return open(path, encoding="utf-8").read()
    if kind == "noa":   # note: stateName must be a single space and isFrame 0, or the servlet returns nothing
        url, d = "/AdvSearchNOAServlet", {"keyword": "", "officeId": office, "contractAwardTo": "", "noaDt": "", "stateName": " ",
            "departmentId": DEPT, "tenderId": "", "contractNo": "", "contractDtFrom": "", "contractDtTo": "", "tenderRefNo": "",
            "contractAmount": "", "advDt": "", "procurementMethod": "", "isFrame": "0", "budgetType": "", "pageNo": page, "size": SIZE}
    else:
        url, d = "/AdvSearcheCMSServlet", {"action": "geteCMSList", "keyword": "", "expCertNo": "", "officeId": office, "contractAwardTo": "",
            "contractStartDtFrom": "", "contractStartDtTo": "", "contractEndDtFrom": "", "contractEndDtTo": "", "departmentId": DEPT,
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

def rows(s):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        c = [clean(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if c and c[0].isdigit(): yield c, r

def parse_noa(c, r, office):
    m = re.match(r"(\d+)\s*,?\s*(.*?)\s*(\d{2}-[A-Za-z]{3}-\d{4}(?: \d{2}:\d{2})?)?$", c[2])
    link = re.search(r"ViewAwardedContracts\.jsp\?pkgLotId=(\d+)&(?:amp;)?tenderid=(\d+)", r)
    try: value_bdt = round(float(c[7].split()[0].replace(",", "")) * 1e7)
    except Exception: value_bdt = None
    return {"tender_id": link.group(2) if link else (m.group(1) if m else None), "pkg_lot_id": link.group(1) if link else None,
            "title": m.group(2) if m else c[2], "advertised": m.group(3) if m else None, "office_id": office, "office_method": c[3],
            "district": c[4], "noa_date": c[5], "awarded_to": c[6], "value_crore_raw": c[7], "value_bdt": value_bdt}

def parse_ecms(c, r, office):
    m = re.match(r"(\d+)", c[3])
    dates = re.findall(r"\d{2}-[A-Za-z]{3}-\d{4}", c[8])
    try: amount = float(c[7].replace(",", ""))
    except Exception: amount = None
    return {"tender_id": m.group(1) if m else None, "title_raw": c[3], "office_id": office, "nature_type_method": c[2],
            "awarded_to": c[4], "company_id": c[5], "contract_no": c[6], "contract_amount_bdt": amount,
            "contract_start": dates[0] if dates else None, "contract_end": dates[1] if len(dates) > 1 else None, "work_status": c[9]}

for kind, parser, outfile in (("noa", parse_noa, "data/barishal_awards.json"), ("ecms", parse_ecms, "data/barishal_contracts.json")):
    out = []
    for oid, oname in offices:
        first = post(kind, oid, 1)
        m = re.search(r'id="totalPages" value="(\d+)"', first)
        total = int(m.group(1)) if m else 1
        n = 0
        for p in range(1, total + 1):
            for c, r in rows(first if p == 1 else post(kind, oid, p)):
                try: out.append(parser(c, r, oid)); n += 1
                except Exception as e: print("parse error", kind, oid, p, e, c[:4], flush=True)
        print(kind, oname, "pages", total, "rows", n, flush=True)
    json.dump(out, open(outfile, "w"), ensure_ascii=False, indent=0)
    print("==", kind, len(out), "rows ->", outfile, flush=True)
