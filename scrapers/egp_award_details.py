"""Fetch the award detail page for every row in data/barishal_awards.json (project, funds, contract price, dates, contractor).
Resumable (gz cache in data/raw/egp_award_detail). Output: data/barishal_award_details.json"""
import gzip, html, json, os, re, time, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
RAW, DELAY = "data/raw/egp_award_detail", 1.0
FIELDS = {"Procuring Entity District": "pe_district", "Contract Award for": "nature", "Invitation/Proposal Ref. No.": "reference",
          "Procurement Method (National/Internation)": "procurement_method", "Budget and Source of Funds": "budget_and_funds",
          "Development Partner (if applicable)": "development_partner", "Project/Program Code (if applicable)": "project_code",
          "Project/Program Name (if applicable)": "project_name", "Tender/Proposal Package No.": "package_no",
          "Tender/Proposal Package Name": "package_name", "Date of Advertisement": "advertised", "Date of Notification of Award": "noa_date",
          "Date of Contract Signing": "contract_signed", "Expected Date of Contract Completion": "expected_completion",
          "Contract Price": "contract_price_raw",
          "Name of the Economic Operator (Supplier/Contractor/Service Provider/Consultant)": "contractor",
          "Tenderer ID of the Economic Operator (If any)": "contractor_id", "Business Address of the Economic Operator": "contractor_address",
          "Location of Delivery/Works/Service Delivery": "location", "Name of Authorised Officer": "officer_name",
          # older page layout uses different labels
          "Proposed Date of Contract Start": "proposed_start", "Proposed Date of Contract Completion": "expected_completion",
          "No. of Tenders/Proposals Sold": "tenders_sold", "No. of Tenders/Proposals Received": "tenders_received",
          "Tenders/Proposals Responsive": "tenders_responsive", "Contract No": "contract_no",
          "Name of Supplier/Contractor/Consultant": "contractor", "Location of Supplier/Contractor/Consultant": "contractor_address"}
def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def fetch(a):
    path = f"{RAW}/{a['tender_id']}_{a['pkg_lot_id']}.html.gz"
    if os.path.exists(path): return gzip.open(path, "rt", encoding="utf-8").read()
    url = f"https://www.eprocure.gov.bd/resources/common/ViewAwardedContracts.jsp?pkgLotId={a['pkg_lot_id']}&tenderid={a['tender_id']}"
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", a["tender_id"], e, flush=True); time.sleep(15 * (attempt + 1))
    else:
        return None
    if "Contract Price" in s: gzip.open(path, "wt", encoding="utf-8").write(s)
    time.sleep(DELAY)
    return s

def parse(a, s):
    d = {"tender_id": a["tender_id"], "pkg_lot_id": a["pkg_lot_id"]}
    cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", s, flags=re.S)]
    for i, c in enumerate(cells[:-1]):
        key = c.rstrip(": ").strip()
        if c.endswith(":") and key in FIELDS and not cells[i + 1].endswith(":"):
            d.setdefault(FIELDS[key], cells[i + 1])
    m = re.match(r"([\d.,]+)\s*\((\w+)\)", d.get("contract_price_raw", ""))
    if m: d["contract_price"], d["currency"] = float(m.group(1).replace(",", "")), m.group(2)
    return d

if __name__ == "__main__":
    import sys   # optional args: <awards.json> <output.json>
    SRC = sys.argv[1] if len(sys.argv) > 1 else "data/barishal_awards.json"
    OUT = sys.argv[2] if len(sys.argv) > 2 else "data/barishal_award_details.json"
    awards = [a for a in json.load(open(SRC)) if a["pkg_lot_id"]]
    out, bad = [], 0
    for n, a in enumerate(awards, 1):
        s = fetch(a)
        if not s or "Contract Price" not in s: bad += 1; continue
        out.append(parse(a, s))
        if n % 200 == 0: print(n, "of", len(awards), "bad", bad, flush=True)
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=0)
    print("done", len(out), "award details,", bad, "failed")
