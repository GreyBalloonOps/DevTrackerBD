"""Polite access to e-GP's public pages (no login) and the parsers for them.

Etiquette, enforced here for every request: one request at a time, a pause of 1.5 to 2.5 seconds after each one,
pages saved to data/raw/ and never fetched twice, retries with growing waits, and a stop (not a workaround) on repeated failure.
"""
import gzip, html, os, random, re, time, urllib.parse, urllib.request

BASE = "https://www.eprocure.gov.bd"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
RAW, SIZE = "data/raw", 100
PAUSE = (1.5, 2.5)
stats = {"requests": 0, "cached": 0}

class Blocked(Exception): pass

def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def request(path, data=None, timeout=180):
    """One GET (or POST when data is given). Raises Blocked after four failed tries."""
    req = urllib.request.Request(BASE + path, data=urllib.parse.urlencode(data).encode() if data is not None else None,
                                 headers={"User-Agent": UA, **({"X-Requested-With": "XMLHttpRequest"} if data is not None else {})})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
            stats["requests"] += 1; time.sleep(random.uniform(*PAUSE)); return s
        except Exception as e:
            print("  retry", path, str(e)[:80], flush=True); time.sleep(15 * (attempt + 1))
    raise Blocked(f"{path} failed four times; stopping")

def cached(path, fetch, ok=lambda s: True, gz=False):
    """Read a saved page, or fetch it and save it when it looks right."""
    opener = (lambda m: gzip.open(path, m, encoding="utf-8")) if gz else (lambda m: open(path, m[0], encoding="utf-8"))
    if os.path.exists(path) and os.path.getsize(path) > 0:
        stats["cached"] += 1
        with opener("rt") as f: return f.read()
    s = fetch()
    if ok(s):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with opener("wt") as f: f.write(s)
    return s

# ---------------------------------------------------------------- offices of a department
def office_list(dept_id):
    s = cached(f"{RAW}/registry/dept_{dept_id}.html", lambda: request("/ComboServlet", {"departmentId": dept_id, "funName": "officeCombo"}))
    return [(v.strip(), clean(t)) for v, t in re.findall(r"<option[^>]*value=[\"']([^\"']*)[\"'][^>]*>(.*?)</option>", s, flags=re.S) if v.strip()]

# ---------------------------------------------------------------- list pages (tenders, awards, contract records)
def list_page(kind, dept, office, page, folder):
    """kind: tall (all tenders), tlive (live tenders), noa (awards), ecms (contract records)."""
    if kind in ("tall", "tlive"):
        url, d = "/TenderDetailsServlet", {"funName": "AllTenders", "viewType": "Live" if kind == "tlive" else "", "departmentId": dept,
            "office": office, "procNature": "", "procType": "", "procMethod": "0", "tenderId": "0", "refNo": "", "pubDtFrm": "", "pubDtTo": "",
            "closeDtFrm": "", "closeDtTo": "", "cpvCategory": "", "isFrame": "", "budgetType": "", "pageNo": page, "size": SIZE, "h": "t"}
    elif kind == "noa":   # stateName must be a single space and isFrame 0, or the servlet returns nothing
        url, d = "/AdvSearchNOAServlet", {"keyword": "", "officeId": office, "contractAwardTo": "", "noaDt": "", "stateName": " ",
            "departmentId": dept, "tenderId": "", "contractNo": "", "contractDtFrom": "", "contractDtTo": "", "tenderRefNo": "",
            "contractAmount": "", "advDt": "", "procurementMethod": "", "isFrame": "0", "budgetType": "", "pageNo": page, "size": SIZE}
    else:
        url, d = "/AdvSearcheCMSServlet", {"action": "geteCMSList", "keyword": "", "expCertNo": "", "officeId": office, "contractAwardTo": "",
            "contractStartDtFrom": "", "contractStartDtTo": "", "contractEndDtFrom": "", "contractEndDtTo": "", "departmentId": dept,
            "tenderId": "", "contractAmount": "", "procurementMethod": "", "procurementNature": "", "contAwrdSearchOpt": "",
            "exCertSearchOpt": "", "exCertificateNo": "", "tendererId": "", "procType": "", "statusTab": "eTenders",
            "pageNo": page, "size": SIZE, "workStatus": "All"}
    return cached(f"{folder}/{kind}_o{office}_p{page:03d}.html", lambda: request(url, d))

def total_pages(s):
    m = re.search(r'id="totalPages" value="(\d+)"', s)
    return int(m.group(1)) if m else 1

def parse_tenders(s):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        cells = re.findall(r"<td.*?</td>", r, flags=re.S)
        if len(cells) < 6: continue
        c = [clean(x) for x in cells]
        m = re.match(r"(\d+)\s*,\s*(.*),\s*([^,]+)$", c[1])   # the status may contain a hyphen ("Re-Tendered")
        if not m: continue
        nature, _, desc = c[2].partition(",")
        dates = [d.strip() for d in c[5].split(",")]
        yield {"tender_id": m.group(1), "reference": m.group(2).strip(), "status": m.group(3).strip(), "nature": nature.strip(),
               "description": desc.strip(), "type_method": c[4], "publish_date": dates[0] if dates else None,
               "closing_date": dates[1] if len(dates) > 1 else None}

def rows(s):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        c = [clean(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if c and c[0].isdigit(): yield c, r

def parse_awards(s):
    for c, r in rows(s):
        m = re.match(r"(\d+)\s*,?\s*(.*?)\s*(\d{2}-[A-Za-z]{3}-\d{4}(?: \d{2}:\d{2})?)?$", c[2])
        link = re.search(r"ViewAwardedContracts\.jsp\?pkgLotId=(\d+)&(?:amp;)?tenderid=(\d+)", r)
        try: value = round(float(c[7].split()[0].replace(",", "")) * 1e7)
        except Exception: value = None
        tid = link.group(2) if link else (m.group(1) if m else None)
        if tid: yield {"tender_id": tid, "pkg_lot_id": link.group(1) if link else "", "title": m.group(2) if m else c[2],
                       "advertised": m.group(3) if m else None, "office_method": c[3], "pe_district": c[4], "noa_date": c[5],
                       "awarded_to": c[6], "value_bdt": value}

def parse_contracts(s):
    for c, r in rows(s):
        m = re.match(r"(\d+)", c[3]); dates = re.findall(r"\d{2}-[A-Za-z]{3}-\d{4}", c[8])
        try: amount = float(c[7].replace(",", ""))
        except Exception: amount = None
        if m: yield {"tender_id": m.group(1), "title": c[3], "nature_type_method": c[2], "awarded_to": c[4], "company_id": c[5],
                     "contract_no": c[6] or "", "amount_bdt": amount, "contract_start": dates[0] if dates else None,
                     "contract_end": dates[1] if len(dates) > 1 else None, "work_status": c[9]}

# ---------------------------------------------------------------- detail pages
AWARD_FIELDS = {"Procuring Entity District": "pe_district", "Contract Award for": "nature", "Invitation/Proposal Ref. No.": "reference",
    "Procurement Method (National/Internation)": "procurement_method", "Budget and Source of Funds": "budget_and_funds",
    "Development Partner (if applicable)": "development_partner", "Project/Program Code (if applicable)": "project_code",
    "Project/Program Name (if applicable)": "project_name", "Tender/Proposal Package No.": "package_no",
    "Tender/Proposal Package Name": "package_name", "Date of Advertisement": "advertised", "Date of Notification of Award": "noa_date",
    "Date of Contract Signing": "contract_signed", "Expected Date of Contract Completion": "expected_completion", "Contract Price": "contract_price_raw",
    "Name of the Economic Operator (Supplier/Contractor/Service Provider/Consultant)": "contractor",
    "Tenderer ID of the Economic Operator (If any)": "contractor_id",
    # the contractor's business address is not kept: it often holds personal phone numbers and emails
    "Location of Delivery/Works/Service Delivery": "location", "Name of Authorised Officer": "officer_name",
    # the older page layout uses different labels
    "Proposed Date of Contract Start": "proposed_start", "Proposed Date of Contract Completion": "expected_completion",
    "No. of Tenders/Proposals Sold": "tenders_sold", "No. of Tenders/Proposals Received": "tenders_received",
    "Tenders/Proposals Responsive": "tenders_responsive", "Contract No": "contract_no",
    "Name of Supplier/Contractor/Consultant": "contractor"}
TENDER_FIELDS = {"Procuring Entity District": "pe_district", "Procurement Type": "procurement_type", "Invitation for": "invitation_for",
    "App ID": "app_id", "Re-Tendered ID": "retendered_id", "Procurement Method": "procurement_method", "Budget Type": "budget_type",
    "Source of Funds": "source_of_funds", "Development Partners": "development_partner", "Project Code": "project_code",
    "Project Name": "project_name", "Tender/Proposal Package No. and Description": "package",
    "Tender/Proposal Opening Date and Time": "opening_date", "Tender/Proposal Document Price (In BDT)": "document_price_bdt",
    "Name of Official Inviting Tender/Proposal": "official_name", "Designation of Official Inviting Tender/Proposal": "official_designation"}

def _fields(s, fields, d):
    cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", s, flags=re.S)]
    for i, c in enumerate(cells[:-1]):
        key = c.rstrip(": ").strip()
        if c.endswith(":") and key in fields and not cells[i + 1].endswith(":"): d.setdefault(fields[key], cells[i + 1])
    return d

def award_detail(tender_id, pkg_lot_id):
    """Parsed award page, or None when the page is not the expected one."""
    s = cached(f"{RAW}/egp_award_detail/{tender_id}_{pkg_lot_id}.html.gz", gz=True, ok=lambda s: "Contract Price" in s,
               fetch=lambda: request(f"/resources/common/ViewAwardedContracts.jsp?pkgLotId={pkg_lot_id}&tenderid={tender_id}", timeout=90))
    if "Contract Price" not in s: return None
    d = _fields(s, AWARD_FIELDS, {"tender_id": tender_id, "pkg_lot_id": pkg_lot_id})
    from .owners import parse as owners          # beneficial owners (award pages under PPR 2025); names stay in the local database
    bo = owners(s)
    if bo and bo["owners"]: d["owners"], d["owner_company"] = bo["owners"], bo["company"]
    m = re.match(r"([\d.,]+)\s*\((\w+)\)", d.get("contract_price_raw", ""))
    if m: d["contract_price"], d["currency"] = float(m.group(1).replace(",", "")), m.group(2)
    return d

def tender_detail(tender_id):
    s = cached(f"{RAW}/egp_detail/{tender_id}.html.gz", gz=True, ok=lambda s: "Tender/Proposal ID" in s,
               fetch=lambda: request(f"/resources/common/ViewTender.jsp?id={tender_id}&h=t", timeout=90))
    if "Tender/Proposal ID" not in s: return None
    d = _fields(s, TENDER_FIELDS, {"tender_id": tender_id})
    d["lots"] = []
    m = re.search(r"Identification of Lot.*?</table>", s, flags=re.S)
    for r in re.findall(r"<tr.*?</tr>", m.group(0), flags=re.S) if m else []:
        c = [clean(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
        if len(c) >= 6 and c[0].strip().isdigit():
            d["lots"].append({"lot_no": c[0], "identification": c[1], "location": c[2], "security_bdt": c[3], "start_date": c[-2], "completion_date": c[-1]})
    return d

# ---------------------------------------------------------------- annual procurement plans
def plan_page(dept, office, fy, page):
    """fy ' ' with page 1 asks for one row across all years: a cheap test of whether the office has any plan."""
    d = {"action": "Search", "departmentId": dept, "office": office, "project": " ", "financialYear": fy, "budgetType": "",
         "procNature": "", "procType": "", "appId": "", "appCode": "", "pkgNo": "", "operation": "", "value": "", "value2": "",
         "pageNo": page, "size": SIZE if fy.strip() else 1, "cpvCat": ""}
    return cached(f"{RAW}/app/o{office}_{fy.strip() or 'all'}_p{page:03d}.html", lambda: request("/SearchServlet", d))

def plan_pages(s):
    m = re.search(r'id="totalPages" value="(\d+)"', s)
    return int(m.group(1)) if m else 0

def parse_plans(s, fy):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        c = [clean(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if len(c) < 7 or not c[0].isdigit(): continue
        nature, _, project = c[4].partition(",")
        pkg, _, desc = c[5].partition(",")
        cost, _, method = c[6].rpartition(",")
        try: cost = float(cost.replace(",", ""))
        except ValueError: cost = None
        yield {"app_id": c[1], "fy": fy, "pe_district": c[3], "nature": nature.strip(), "project": project.strip() or None,
               "package_no": pkg.strip(), "description": desc.strip(), "estimated_cost_bdt": cost, "method": method.strip()}
