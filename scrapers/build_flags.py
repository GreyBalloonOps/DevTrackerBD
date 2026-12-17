"""Red-flag tags for the map site.

Adds "fl" (a list of flag codes) to each work in site/data/works.json and writes site/data/flags.json
(the thresholds used and the plan packages that were never tendered). Run after build_site_data.py;
update.py does this. Reads data/barishal_app_packages.json and data/barishal_app_links.json (from link_app.py).

Flags are leads to check, not findings. Each one has an innocent explanation as well (see the site's wording).
  sb  single bid on an open (OTM) or limited (LTM) tender
  hi  contract price more than twice the planned estimate (often a typo in the plan or the award)
  lo  contract price less than half the planned estimate
  sd  the same contractor got 5 or more awards from the same office on the same day
  dm  the contractor holds 25% or more of an office's contract value (offices with 20+ priced contracts)
"""
import json, re, datetime, os
from collections import Counter, defaultdict

WORKS = "site/data/works.json"
T = {"hi": 2.0, "lo": 0.5, "sd": 5, "dm_share": 0.25, "dm_min": 20}

d = json.load(open(WORKS))
W = d["works"]
ckey = lambda c: re.sub(r"[^A-Z0-9]+", " ", re.sub(r"\bM/?S\b\.?|MESSRS\.?", "", (c or "").upper())).strip() or None   # same as the site's ckey

flags = defaultdict(list)
for w in W:
    if w.get("br") == 1 and w.get("m") in ("OTM", "LTM"): flags[w["id"]].append("sb")
    if w.get("v") and w.get("es"):
        r = w["v"] / w["es"]
        if r > T["hi"]: flags[w["id"]].append("hi")
        elif r < T["lo"]: flags[w["id"]].append("lo")

day = defaultdict(list)
for w in W:
    if w.get("c") and w.get("aw") and w.get("o"): day[(w["o"], ckey(w["c"]), w["aw"])].append(w["id"])
for ids in day.values():
    if len(ids) >= T["sd"]:
        for i in ids: flags[i].append("sd")

office_v, office_n = defaultdict(Counter), Counter()
for w in W:
    if w.get("v") and w.get("c") and w.get("o"):
        office_v[w["o"]][ckey(w["c"])] += w["v"]; office_n[w["o"]] += 1
dominant = {}
for o, c in office_v.items():
    tot = sum(c.values())
    if office_n[o] >= T["dm_min"]:
        for k, v in c.items():
            if v / tot >= T["dm_share"]: dominant[(o, k)] = round(v / tot, 3)
for w in W:
    s = dominant.get((w.get("o"), ckey(w.get("c"))))
    if s: flags[w["id"]].append("dm"); w["dms"] = s

for w in W:
    w.pop("fl", None)
    if w["id"] in flags: w["fl"] = flags[w["id"]]

# ---- plan packages never tendered: open or limited tender method, financial year ended at least 6 months ago ----
plans_path, links_path = "data/barishal_app_packages.json", "data/barishal_app_links.json"
idle = []
if os.path.exists(plans_path) and os.path.exists(links_path):
    plans, links = json.load(open(plans_path)), json.load(open(links_path))
    pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    used = {(plans[l["plan_idx"]]["office_id"], pk(plans[l["plan_idx"]]["package_no"])) for l in links.values()}
    last = {}
    for i, p in enumerate(plans): last[(p["office_id"], pk(p["package_no"]), p["fy"])] = i   # keep the last revision
    multi = {t["office"] for t in json.load(open("data/barishal_lgd_targets.json")) if t.get("multi")}
    OTHER = r"Bhola|Patuakhali|Pirojpur|Perojpur|Jhalokat|Jhalakat|Barguna|Faridpur|Gopalganj|Madaripur|Shariatpur|Rajbari|Payra|Kuakata"
    HERE = r"Baris[h]?al|Bakerganj|Bakergonj|Babuganj|Babugonj|Banaripara|Gournadi|Gouranadi|Agailjhara|Muladi|Mehendiganj|Mehendigonj|Hizla|Hijla|Wazirpur|Uzirpur"
    def in_district(p):   # same rule as analyse_app.py
        if p["office_id"] not in multi and not (p["agency_type"] == "DPHE" and re.search(r"circle|Project Director", p["office_name"], re.I)): return True
        t = re.sub(r"Baris[h]?al[ -]*(Circle|Division|Zone|Region)", " ", p["description"] + " " + p["package_no"], flags=re.I)
        return not re.search(OTHER, t, re.I) and bool(re.search(HERE, t, re.I))
    cutoff = datetime.date.today() - datetime.timedelta(days=183)
    def finished(fy):
        m = re.match(r"(\d{4})-(\d{4})$", fy or "")
        return bool(m) and datetime.date(int(m.group(2)), 6, 30) <= cutoff
    for i in sorted(set(last.values())):
        p = plans[i]
        if p["method"] in ("OTM", "LTM") and finished(p["fy"]) and in_district(p) and (p["office_id"], pk(p["package_no"])) not in used:
            idle.append({"fy": p["fy"], "a": p["agency_type"], "o": re.sub(r"^Office of the ", "", p["office_name"], flags=re.I),
                         "pk": p["package_no"], "t": p["description"][:220], "es": p["estimated_cost_bdt"], "m": p["method"], "pj": p["project"]})
    idle.sort(key=lambda p: -(p["es"] or 0))

json.dump(d, open(WORKS, "w"), ensure_ascii=False, separators=(",", ":"))
json.dump({"generated": datetime.date.today().isoformat(), "thresholds": T, "idle_plans": idle},
          open("site/data/flags.json", "w"), ensure_ascii=False, separators=(",", ":"))
c = Counter(f for fl in flags.values() for f in fl)
print(f"flagged works {len(flags)} of {len(W)}:", dict(c), "| works with 2+ flags", sum(len(f) >= 2 for f in flags.values()))
print(f"idle plan packages {len(idle)}, est {round(sum(p['es'] or 0 for p in idle) / 1e7)} crore")
