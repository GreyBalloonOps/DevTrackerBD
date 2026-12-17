"""Link procurement-plan packages to the tracker's works by office + package number (APP ID as a fallback).
Adds to each matched work: planned estimate, planned method, plan year. Writes data/barishal_app_links.json
and prints how contract prices compare with the plan's estimated cost."""
import json, re, statistics as st, sys
from collections import Counter
APP = sys.argv[1] if len(sys.argv) > 1 else "data/barishal_app_packages.json"
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
plans = json.load(open(APP))
for i, p in enumerate(plans): p["_i"] = i
by_pkg, by_app = {}, {}
for p in plans:
    by_pkg.setdefault((p["office_id"], pk(p["package_no"])), []).append(p)
    by_app.setdefault(p["app_id"], []).append(p)
works = [f["properties"] for f in json.load(open("data/barishal_tenders.geojson"))["features"]]
links, how = {}, Counter()
for w in works:
    office = str(w.get("office_id") or "")
    cands = [p for k in {pk(w.get("package_no"))} - {""} for p in by_pkg.get((office, k), [])]
    if not cands:   # the package number is usually the start of the tender description
        head = pk((w.get("description") or "").split(" ")[0])
        cands = by_pkg.get((office, head), []) if len(head) >= 6 else []
    if not cands:
        m = re.search(r"APP[\s-]*ID\s*[:\-]?\s*(\d+)", " ".join(str(w.get(k) or "") for k in ("description", "reference", "app_id")), re.I)
        app = (m.group(1) if m else None) or (str(w["app_id"]) if w.get("app_id") else None)
        if app and app in by_app:
            words = set(re.findall(r"[a-z]{4,}", (w.get("description") or "").lower()))
            score = lambda p: len(words & set(re.findall(r"[a-z]{4,}", p["description"].lower())))
            best = max(by_app[app], key=score)
            if score(best) >= 4: cands, src = [best], "app_id+title"
    else:
        src = "package_no"
    if not cands: how["unmatched"] += 1; continue
    p = cands[0]; how[src] += 1
    links[w["tender_id"]] = {"est": p["estimated_cost_bdt"], "plan_method": p["method"], "plan_fy": p["fy"], "app_id": p["app_id"], "plan_project": p["project"], "plan_idx": p["_i"]}
json.dump(links, open("data/barishal_app_links.json" if len(sys.argv) == 1 else "data/raw/app/test_links.json", "w"), indent=0)
print("works", len(works), dict(how))
r = [(w.get("value_bdt") or 0) / links[w["tender_id"]]["est"] for w in works if w["tender_id"] in links and links[w["tender_id"]]["est"] and w.get("value_bdt")]
if r:
    print("price / estimate: n", len(r), "median", round(st.median(r), 3), "within ±1%", sum(0.99 <= x <= 1.01 for x in r),
          "below 0.9", sum(x < 0.9 for x in r), "above 1.1", sum(x > 1.1 for x in r))
