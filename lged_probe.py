#!/usr/bin/env python3
"""LGED Tracker - scraping probe (standard library only, no installs needed).

Run on your Mac:   python3 lged_probe.py
Optional:          python3 lged_probe.py 840 851     (LGED project IDs to sample)

It checks that a plain Python client can read the three sources, and saves a
small sample into ./probe_output/ :
  projects.csv        one row per sampled LGED project
  schemes.csv         every scheme row of those projects
  roads.geojson       road lines for the scheme Road IDs that match the GIS layer
  egp_awards.csv      first 100 e-GP contract awards
  raw/                the raw pages, so nothing has to be fetched twice
  report.txt          what worked, what did not
"""
import csv, json, os, sys, time, urllib.parse, urllib.request
from html.parser import HTMLParser

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_output")
RAW = os.path.join(OUT, "raw")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) LGED-Tracker-research/0.1"
PAUSE = 1.5  # seconds between requests: be gentle with government servers
LGED = "https://oldweb.lged.gov.bd/"
GIS = "https://gis.lged.gov.bd/"
EGP = "https://www.eprocure.gov.bd/"
report = []


def log(msg):
    print(msg, flush=True)
    report.append(msg)


def fetch(url, data=None, name=None):
    """GET (or POST when data is given). Returns text. Saves the raw body."""
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=90) as r:
        raw = r.read()
        status = r.status
    text = raw.decode("utf-8", errors="replace")
    if name:
        with open(os.path.join(RAW, name), "w", encoding="utf-8") as f:
            f.write(text)
    log("  %s %s  %d bytes  %.1fs" % (status, url[:95], len(raw), time.time() - t0))
    time.sleep(PAUSE)
    return text


class Tables(HTMLParser):
    """Collects every <table> as a list of rows of cell text (handles nesting)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack, self.cell, self.skip = [], [], None, 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "table":
            self.stack.append([])
        elif tag == "tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td", "th") and self.stack and self.stack[-1]:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th") and self.cell is not None and self.stack and self.stack[-1]:
            self.stack[-1][-1].append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "table" and self.stack:
            self.tables.append([r for r in self.stack.pop() if r])

    def handle_data(self, data):
        if self.cell is not None and not self.skip:
            self.cell.append(data)


def tables_of(html):
    p = Tables()
    p.feed(html)
    return p.tables


PROJECT_FIELDS = ["Project Code", "Project Name", "Name of PD", "Date of Approval",
                  "Starting Date", "Completion Date", "Cumulative Expenditure",
                  "Physical Progress (%)", "Progress Reporting Date", "Comments"]


def parse_project(html):
    cells = [c for t in tables_of(html) for row in t for c in row]
    out = {}
    for label in PROJECT_FIELDS:
        for i, c in enumerate(cells):
            if c == label:
                nxt = [x for x in cells[i + 1:i + 5] if x and x != ":"]
                out[label] = nxt[0] if nxt else ""
                break
    for i, c in enumerate(cells):  # cost row: header cells then three values
        if c == "PA (Lac)":
            vals = [x for x in cells[i + 1:i + 6] if x and x != ":"][:3]
            for k, v in zip(["Cost Total (Lac)", "Cost GOB (Lac)", "Cost PA (Lac)"], vals):
                out[k] = v.replace("Lac", "").strip()
            break
    return out


def parse_schemes(html):
    for t in tables_of(html):
        for i, row in enumerate(t):
            if "Scheme Name" in row and "Road ID" in row:
                head = row
                return head, [r for r in t[i + 1:] if len(r) == len(head)]
    return [], []


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def step(title, fn):
    log("\n== " + title)
    try:
        return fn()
    except Exception as e:  # keep going: the point is to see what works
        log("  FAILED: %s: %s" % (type(e).__name__, e))
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            log("  (Python cannot verify the site's certificate. If Python came from python.org, "
                "run 'Install Certificates.command' in /Applications/Python 3.x/ and retry.)")
        return None


def main():
    os.makedirs(RAW, exist_ok=True)
    ids = [int(a) for a in sys.argv[1:]] or [840, 851]
    road_ids = []

    def lged():
        proj_rows, scheme_rows, scheme_head = [], [], []
        for pid in ids:
            p = parse_project(fetch(LGED + "ProjectHome.aspx?projectID=%d" % pid, name="project_%d.html" % pid))
            log("    project %d: code=%s  progress=%s%%  reported=%s" % (
                pid, p.get("Project Code"), p.get("Physical Progress (%)"), p.get("Progress Reporting Date")))
            proj_rows.append([pid] + [p.get(k, "") for k in PROJECT_FIELDS + ["Cost Total (Lac)", "Cost GOB (Lac)", "Cost PA (Lac)"]])
            head, rows = parse_schemes(fetch(LGED + "ProjectSchemeDetailsAllView.aspx?projectID=%d" % pid, name="schemes_%d.html" % pid))
            log("    project %d: %d scheme rows" % (pid, len(rows)))
            if head:
                scheme_head = head
                scheme_rows += rows
                ri = head.index("Road ID")
                road_ids.extend(r[ri] for r in rows if r[ri].isdigit())
        write_csv("projects.csv", ["LGED project ID"] + PROJECT_FIELDS + ["Cost Total (Lac)", "Cost GOB (Lac)", "Cost PA (Lac)"], proj_rows)
        if scheme_head:
            write_csv("schemes.csv", scheme_head, scheme_rows)
        return len(scheme_rows)

    def gis():
        d = json.loads(fetch(GIS + "District/GetAllDistricts", name="districts.json"))
        log("    %d districts" % len(d))
        sample = sorted(set(road_ids))[:40]
        if not sample:
            log("    no Road IDs from the scheme step, using one known code")
            sample = ["326185009"]
        q = urllib.parse.urlencode({
            "service": "wfs", "version": "2.0.0", "request": "GetFeature", "outputFormat": "json",
            "srsName": "EPSG:4326", "typeNames": "lged:vd_rdl_segment",
            "cql_filter": "rd_code IN (%s)" % ",".join(sample)})
        gj = json.loads(fetch(GIS + "GeoServerGateway/wfs?" + q, name="roads.geojson"))
        found = {str(f["properties"]["rd_code"]) for f in gj.get("features", [])}
        with open(os.path.join(OUT, "roads.geojson"), "w", encoding="utf-8") as f:
            json.dump(gj, f)
        log("    road join: %d of %d sampled Road IDs have a line on the GIS layer (%d segments)" % (
            len(found), len(sample), len(gj.get("features", []))))
        return len(found)

    def egp():
        html = fetch(EGP + "SearchNoaServlet", data={"keyword": "", "pageNo": 1, "size": 100}, name="egp_awards_p1.html")
        rows = [r for t in tables_of("<table>" + html + "</table>") for r in t if len(r) >= 8]
        write_csv("egp_awards.csv", ["S.No", "Ministry/Division", "Tender ID, Ref, Title, Advert date",
                                     "Procuring entity, Method", "District", "Contract signing date",
                                     "Awarded to", "Value (Cr BDT)"], [r[:8] for r in rows])
        log("    %d award rows; newest signed %s" % (len(rows), rows[0][5] if rows else "?"))
        return len(rows)

    a = step("1. LGED project site (projects + schemes)", lged)
    b = step("2. LGED GIS portal (road lines as GeoJSON)", gis)
    c = step("3. e-GP contract awards", egp)

    log("\n== Summary")
    log("  LGED schemes : %s" % ("OK, %d rows" % a if a else "no data"))
    log("  GIS roads    : %s" % ("OK, %d roads matched" % b if b else "no data"))
    log("  e-GP awards  : %s" % ("OK, %d rows" % c if c else "no data"))
    log("  Output folder: " + OUT)
    with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")


if __name__ == "__main__":
    main()
