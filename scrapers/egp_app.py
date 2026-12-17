"""Annual Procurement Plan packages (estimated cost, method, project) for every Barishal office in the tracker.
e-GP advanced APP search: POST /SearchServlet action=Search, per office and financial year, 100 rows a page.
Output: data/barishal_app_packages.json. Resumable via data/raw/app."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
RAW, SIZE, DELAY = "data/raw/app", 100, 2.5
YEARS = [f"{y}-{y + 1}" for y in range(2010, 2028)]
def clean(x): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

# offices: LGED's Barishal offices + every other agency office already in the tracker
lged = [{"dept": "5", "office": v, "office_name": t, "agency": "LGED", "agency_type": "LGED"}
        for v, t in json.load(open("data/egp_lged_offices.json")) if v and re.search(r"Barishal|Barisal|Hijla|Hizla", t, re.I)]
others = [t for t in json.load(open("data/barishal_lgd_targets.json")) if t["office"].strip() and not re.search(r"inactive|not in use", t["office_name"], re.I)]
offices = lged + others
if len(sys.argv) > 1: offices = [o for o in offices if o["office"] in sys.argv[1:]]

def post(o, fy, page):
    path = f"{RAW}/o{o['office']}_{fy.strip() or 'all'}_p{page:03d}.html"
    if os.path.exists(path): return open(path, encoding="utf-8").read()
    d = {"action": "Search", "departmentId": o["dept"], "office": o["office"], "project": " ", "financialYear": fy, "budgetType": "",
         "procNature": "", "procType": "", "appId": "", "appCode": "", "pkgNo": "", "operation": "", "value": "", "value2": "",
         "pageNo": page, "size": SIZE if fy.strip() else 1, "cpvCat": ""}
    req = urllib.request.Request("https://www.eprocure.gov.bd/SearchServlet", data=urllib.parse.urlencode(d).encode(),
                                 headers={"User-Agent": UA, "X-Requested-With": "XMLHttpRequest"})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=180).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", o["office"], fy, page, e, flush=True); time.sleep(15 * (attempt + 1))
    else:
        raise SystemExit(f"failed {o['office']} {fy} {page}")
    open(path, "w", encoding="utf-8").write(s); time.sleep(DELAY)
    return s
def total_pages(s):
    m = re.search(r'id="totalPages" value="(\d+)"', s); return int(m.group(1)) if m else 0
def parse(s, o, fy):
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        c = [clean(x) for x in re.findall(r"<td.*?</td>", r, flags=re.S)]
        if len(c) < 7 or not c[0].isdigit(): continue
        nature, _, project = c[4].partition(",")
        pkg, _, desc = c[5].partition(",")
        cost, _, method = c[6].rpartition(",")
        try: cost = float(cost.replace(",", ""))
        except ValueError: cost = None
        yield {"app_id": c[1], "fy": fy, "office_id": o["office"], "office_name": o["office_name"], "agency": o["agency"],
               "agency_type": o["agency_type"], "pe_district": c[3], "nature": nature.strip(), "project": project.strip() or None,
               "package_no": pkg.strip(), "description": desc.strip(), "estimated_cost_bdt": cost, "method": method.strip()}

out, seen = [], set()
for o in offices:
    probe = post(o, " ", 1)            # all years, 1 row: does this office have any plan at all?
    if total_pages(probe) == 0:
        continue
    n = 0
    for fy in YEARS:
        first = post(o, fy, 1)
        for p in range(1, total_pages(first) + 1):
            for row in parse(first if p == 1 else post(o, fy, p), o, fy):
                key = (row["app_id"], row["package_no"], row["description"][:80])
                if key not in seen: seen.add(key); out.append(row); n += 1
    print(f"{o['agency_type']} | {o['office_name']} | {total_pages(probe)} packages listed, {n} kept", flush=True)
json.dump(out, open("data/barishal_app_packages.json" if len(sys.argv) == 1 else "data/raw/app/test.json", "w"), ensure_ascii=False, indent=0)
print("done", len(out), "packages")
