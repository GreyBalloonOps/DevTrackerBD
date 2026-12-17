"""Pull every e-GP tender matching keyword LGED (public search), parse to JSON.
Usage: python3 scrapers/egp_tenders.py   (resumable: raw pages cached in data/raw/egp)"""
import html, json, os, re, time, urllib.parse, urllib.request

URL = "https://www.eprocure.gov.bd/TenderDetailsServlet"
RAW = "data/raw/egp"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
SIZE, DELAY = 100, 2.5

def fetch(page):
    path = f"{RAW}/lged_p{page:04d}.html"
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return open(path, encoding="utf-8").read()
    data = urllib.parse.urlencode({"funName": "AllTenders", "keyword": "LGED", "pageNo": page, "size": SIZE,
                                   "homeWSearch": "homeWSearch", "approve": "false", "h": "t"}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": UA, "X-Requested-With": "XMLHttpRequest"})
    for attempt in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=90).read().decode("utf-8", "replace")
            break
        except Exception as e:
            print("retry", page, e, flush=True); time.sleep(10 * (attempt + 1))
    else:
        return ""
    open(path, "w", encoding="utf-8").write(s)
    time.sleep(DELAY)
    return s

def clean(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()

def parse(s):
    out = []
    for r in re.findall(r"<tr.*?</tr>", s, flags=re.S):
        cells = re.findall(r"<td.*?</td>", r, flags=re.S)
        if len(cells) < 6:
            continue
        c = [clean(x) for x in cells]
        m = re.match(r"(\d+)\s*,\s*(.*),\s*([^,]+)$", c[1])  # status may contain a hyphen ("Re-Tendered")
        nature, _, desc = c[2].partition(",")
        ministry_office = c[3]
        dates = [d.strip() for d in c[5].split(",")]
        out.append({
            "tender_id": m.group(1) if m else None,
            "reference": m.group(2).strip() if m else c[1],
            "status": m.group(3).strip() if m else None,
            "nature": nature.strip(),
            "description": desc.strip(),
            "office": ministry_office.split(",", 3)[-1].strip() if ministry_office.count(",") >= 3 else ministry_office,
            "entity_full": ministry_office,
            "type_method": c[4],
            "publish_date": dates[0] if dates else None,
            "closing_date": dates[1] if len(dates) > 1 else None,
            "road_ids": sorted(set(re.findall(r"(?<!\d)\d{9}(?!\d)", desc))),
        })
    return out

if __name__ == "__main__":
    first = fetch(1)
    total = int(re.search(r'id="totalPages" value="(\d+)"', first).group(1))
    print("total pages", total, flush=True)
    rows = parse(first)
    for p in range(2, total + 1):
        rows += parse(fetch(p))
        if p % 10 == 0:
            print("page", p, "rows", len(rows), flush=True)
    seen, uniq = set(), []
    for r in rows:
        if r["tender_id"] not in seen:
            seen.add(r["tender_id"]); uniq.append(r)
    json.dump(uniq, open("data/egp_lged_tenders.json", "w"), ensure_ascii=False, indent=0)
    print("done", len(uniq), "tenders")
