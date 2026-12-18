"""Red-flag tags for the map site.

Adds "fl" (a list of flag codes) to each work in site/data/works.json and writes site/data/flags.json
(the thresholds used and the plan packages that were never tendered). Run after build_site_data.py;
update.py does this. Reads data/barishal_app_packages.json and data/barishal_app_links.json (from link_app.py).

Flags are leads to check, not findings. Each one has an innocent explanation as well (see the site's wording).
Checks that depend on the procurement rules in force (price bands, lotteries) are in tracker/rules.py.
  sb  single bid on an open (OTM) or limited (LTM) tender
  esb several tenders received but only one found responsive
  hi  contract price more than twice the planned estimate, where no price band applied
  lo  contract price less than half the planned estimate, where no price band applied
  sd  the same contractor got 5 or more awards from the same office on the same day (limited tenders left out: their lotteries run in batches)
  dm  the contractor holds 25% or more of an office's contract value (offices with 20+ priced contracts)
  lw  more limited-tender lottery wins at one office in one year than chance allows, even if the contractor entered every lottery
  rt  re-tendered: the latest attempt at a work on its 3rd attempt or later (see tracker/retender.py)
  ra  awarded again: a works contract for an annual-plan package that was already awarded
Data notes ("nt"), not red flags:
  pe  price more than twice or under half the plan estimate inside a price-band regime: the plan estimate cannot have been the official one
  nb  the award page shows no bid count
Also adds "na" (G/S/P for goods, services, physical services; works have none) and "bo" (number of beneficial owners declared,
from data/tracker.sqlite when it exists; names are not exported).

Re-tender links come from e-GP's own "Re-Tendered ID" where it exists and from title matching otherwise (tracker/retender.py).
Each linked work gets "rp" (earlier attempt ids), "rn" (later attempt ids) and "rtn" (attempt number, 2 or more).
"""
import json, re, datetime, os, sys
from collections import Counter, defaultdict

WORKS = "site/data/works.json"
T = {"hi": 2.0, "lo": 0.5, "sd": 5, "dm_share": 0.25, "dm_min": 20}

d = json.load(open(WORKS))
W = d["works"]
ckey = lambda c: re.sub(r"[^A-Z0-9]+", " ", re.sub(r"\bM/?S\b\.?|MESSRS\.?", "", (c or "").upper())).strip() or None   # same as the site's ckey

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tracker import rules
load = lambda p: json.load(open(p)) if os.path.exists(p) else []
nature = {t["tender_id"]: t["nature"] for f in ("data/barishal_tenders_raw.json", "data/barishal_lgd_tenders.json") for t in load(f)}
for f in ("data/barishal_award_details.json", "data/barishal_lgd_award_details.json"):
    for a in load(f): nature.setdefault(a["tender_id"], a.get("nature"))
flags, notes = defaultdict(list), defaultdict(list)
for w in W:
    for k in ("na", "nt", "lw", "bo"): w.pop(k, None)
    nat = nature.get(w["id"])
    if not rules.is_works(nat): w["na"] = nat[0]
    if w.get("br") == 1 and w.get("m") in ("OTM", "LTM"): flags[w["id"]].append("sb")
    if rules.effective_single(w.get("m"), w.get("br"), w.get("bs")): flags[w["id"]].append("esb")
    pc = rules.price_check(w.get("v"), w.get("es"), w.get("m"), nat, w.get("pub"), w.get("dp"), T["hi"], T["lo"])
    if pc: (flags if pc[0] == "flag" else notes)[w["id"]].append(pc[1])
    if rules.no_bid_count(w.get("m"), w.get("br"), w.get("c")): notes[w["id"]].append("nb")

day = defaultdict(list)
for w in W:
    if w.get("c") and w.get("aw") and w.get("o") and w.get("m") != "LTM": day[(w["o"], ckey(w["c"]), w["aw"])].append(w["id"])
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
lot = rules.lottery_excess([{"id": w["id"], "office": w.get("o"), "contractor": ckey(w.get("c")), "date": w.get("aw"), "n": w.get("bs") or w.get("br")}
                            for w in W if w.get("m") == "LTM" and not w.get("na")])
for i, (k, e, p) in lot.items(): flags[i].append("lw")
for w in W:
    if w["id"] in lot: w["lw"] = [lot[w["id"]][0], lot[w["id"]][1], float(f"{lot[w['id']][2]:.1e}")]
if os.path.exists("data/tracker.sqlite"):       # beneficial owners declared (count only), from the national database
    import sqlite3
    _c = sqlite3.connect("data/tracker.sqlite")
    _bo = dict(_c.execute("SELECT tender_id, json_array_length(json_extract(data, '$.owners')) FROM award_details WHERE data LIKE '%\"owners\"%'").fetchall())
    for w in W:
        if w["id"] in _bo: w["bo"] = _bo[w["id"]]

# ---- re-tenders: link attempts at the same work (tracker/retender.py) ----
from tracker.retender import link, egp_check, FLAG_FROM
from tracker.places import Gazetteer
G = Gazetteer()
egp_prev = {t["tender_id"]: t["retendered_id"] for f in ("data/barishal_tender_details.json", "data/barishal_lgd_tender_details.json")
            for t in load(f) if (t.get("retendered_id") or "").strip().isdigit() and t["retendered_id"].strip() != "0"}
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
plan_of = {}
if os.path.exists("data/barishal_app_links.json") and os.path.exists("data/barishal_app_packages.json"):
    _l, _p = json.load(open("data/barishal_app_links.json")), json.load(open("data/barishal_app_packages.json"))
    plan_of = {i: (_p[l["plan_idx"]]["office_id"], pk(_p[l["plan_idx"]]["package_no"])) for i, l in _l.items()}
items = [{"id": w["id"], "office": w.get("o"), "title": w["t"], "pub": w.get("pub"), "status": w.get("raw"), "nature": nature.get(w["id"]),
          "plan": plan_of.get(w["id"]), "upazilas": G.upazilas_in(w["t"], "Barishal"), "egp_prev": egp_prev.get(w["id"])} for w in W]
R = link(items)
for w in W:
    for k in ("rp", "rn", "rtn"): w.pop(k, None)
    r = R[w["id"]]
    if r["prev"]: w["rp"] = r["prev"]
    if r["next"]: w["rn"] = r["next"]
    if r["attempt"] >= 2: w["rtn"] = r["attempt"]
    if r["rt"]: flags[w["id"]].append("rt")
    if r["ra"]: flags[w["id"]].append("ra")
check = egp_check(items, R)

for w in W:
    w.pop("fl", None)
    if w["id"] in flags: w["fl"] = flags[w["id"]]
    if w["id"] in notes: w["nt"] = notes[w["id"]]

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

# unit-cost quantities (tracker/unitcost.py): "q" amount, "qu" unit (km of road, m of bridge), "wt" work type
from tracker.unitcost import quantity, multi_part
n_q = Counter()
for w in W:
    for k in ("q", "qu", "wt", "qm"): w.pop(k, None)
    r = quantity(w["t"], w["k"])
    if r:
        w["q"], w["qu"], w["wt"] = r; n_q[r[1]] += 1
        if multi_part(w["t"]): w["qm"] = 1; n_q["several parts"] += 1
print("unit-cost quantities:", dict(n_q))
# price index for the site's "today's prices" switch (tracker/prices.py)
from tracker.prices import load as load_prices
_P = load_prices()
d["prices"] = {"base": _P["base"], "label": _P["label"], "f": {str(y): f for y, f in _P["factor"].items()}}
json.dump(d, open(WORKS, "w"), ensure_ascii=False, separators=(",", ":"))
json.dump({"generated": datetime.date.today().isoformat(), "thresholds": T, "idle_plans": idle},
          open("site/data/flags.json", "w"), ensure_ascii=False, separators=(",", ":"))
c = Counter(f for fl in flags.values() for f in fl); c.update("note:" + x for nt in notes.values() for x in nt)
print(f"flagged works {len(flags)} of {len(W)}:", dict(c), "| works with 2+ flags", sum(len(f) >= 2 for f in flags.values()))
print(f"re-tenders: {sum(r['attempt'] >= 2 for r in R.values())} works on attempt 2+, {sum(r['rt'] for r in R.values())} flagged (latest round, attempt {FLAG_FROM}+), "
      f"max attempt {max(r['attempt'] for r in R.values())}, awarded again {sum(r['ra'] for r in R.values())}"
      + (f" | title matching alone finds {check[0]} of e-GP's {check[1]} own links" if check else ""))
print(f"idle plan packages {len(idle)}, est {round(sum(p['es'] or 0 for p in idle) / 1e7)} crore")
