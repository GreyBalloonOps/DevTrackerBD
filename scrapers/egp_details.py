"""Fetch the e-GP detail page of every tender in data/barishal_tenders_raw.json.
Resumable (raw pages cached gzipped in data/raw/egp_detail). Output: data/barishal_tender_details.json"""
import gzip, html, json, os, re, sys, time, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
RAW, DELAY = "data/raw/egp_detail", 2.0
FIELDS = {"Procuring Entity District": "pe_district", "Procurement Type": "procurement_type", "Invitation for": "invitation_for",
          "App ID": "app_id", "Re-Tendered ID": "retendered_id", "Procurement Method": "procurement_method", "Budget Type": "budget_type",
          "Source of Funds": "source_of_funds", "Development Partners": "development_partner", "Project Code": "project_code",
          "Project Name": "project_name", "Tender/Proposal Package No. and Description": "package",
          "Tender/Proposal Opening Date and Time": "opening_date", "Tender/Proposal Document Price (In BDT)": "document_price_bdt",
          "Name of Official Inviting Tender/Proposal": "official_name", "Designation of Official Inviting Tender/Proposal": "official_designation"}
def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def fetch(tid):
    path = f"{RAW}/{tid}.html.gz"
    if os.path.exists(path): return gzip.open(path, "rt", encoding="utf-8").read()
    req = urllib.request.Request(f"https://www.eprocure.gov.bd/resources/common/ViewTender.jsp?id={tid}&h=t", headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", tid, e, flush=True); time.sleep(15 * (attempt + 1))
    else:
        return None
    if "Tender/Proposal ID" in s: gzip.open(path, "wt", encoding="utf-8").write(s)
    time.sleep(DELAY)
    return s

def parse(tid, s):
    d = {"tender_id": tid}
    cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", s, flags=re.S)]
    for i, c in enumerate(cells[:-1]):
        key = c.rstrip(": ").strip()
        if c.endswith(":") and key in FIELDS and not cells[i + 1].endswith(":"):
            d.setdefault(FIELDS[key], cells[i + 1])
    lots = []
    m = re.search(r"Identification of Lot.*?</table>", s, flags=re.S)
    if m:
        for r in re.findall(r"<tr.*?</tr>", m.group(0), flags=re.S):
            c = [clean(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
            if len(c) >= 6 and c[0].strip().isdigit():
                lots.append({"lot_no": c[0], "identification": c[1], "location": c[2], "security_bdt": c[3],
                             "start_date": c[-2], "completion_date": c[-1]})
    d["lots"] = lots
    return d

if __name__ == "__main__":
    # optional args: <tenders.json> <awards.json> <output.json>
    TSRC = sys.argv[1] if len(sys.argv) > 1 else "data/barishal_tenders_raw.json"
    ASRC = sys.argv[2] if len(sys.argv) > 2 else "data/barishal_awards.json"
    OUT = sys.argv[3] if len(sys.argv) > 3 else "data/barishal_tender_details.json"
    # awarded tenders get richer data from the award detail page (egp_award_details.py), so skip them here
    awarded = {a["tender_id"] for a in json.load(open(ASRC))} if os.path.exists(ASRC) else set()
    ids = [t["tender_id"] for t in json.load(open(TSRC))
           if t["tender_id"] not in awarded or os.path.exists(f"{RAW}/{t['tender_id']}.html.gz")]
    out, bad = [], 0
    for n, tid in enumerate(ids, 1):
        s = fetch(tid)
        if not s or "Tender/Proposal ID" not in s: bad += 1; continue
        out.append(parse(tid, s))
        if n % 100 == 0: print(n, "of", len(ids), "bad", bad, flush=True)
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=0)
    print("done", len(out), "details,", bad, "failed")
