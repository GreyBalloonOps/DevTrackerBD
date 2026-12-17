"""Plan-versus-reality analysis of Annual Procurement Plans (data/barishal_app_packages.json + data/barishal_app_links.json)."""
import json, statistics as st
from collections import Counter, defaultdict
plans = json.load(open("data/barishal_app_packages.json"))
links = json.load(open("data/barishal_app_links.json"))
works = {f["properties"]["tender_id"]: f["properties"] for f in json.load(open("data/barishal_tenders.geojson"))["features"]}
import re
cr = lambda x: round(x / 1e7)
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
# a plan package is "used" if any revision of it (same office + package number) was tendered
used_keys = {(plans[l["plan_idx"]]["office_id"], pk(plans[l["plan_idx"]]["package_no"])) for l in links.values()}
used = {i for i, p in enumerate(plans) if (p["office_id"], pk(p["package_no"])) in used_keys}
# drop revised duplicates: keep the last listing of each office + package number + year
last = {}
for i, p in enumerate(plans): last[(p["office_id"], pk(p["package_no"]), p["fy"])] = i
keep = set(last.values())
# offices covering several districts: keep only packages whose text places them in Barishal district
multi = {t["office"] for t in json.load(open("data/barishal_lgd_targets.json")) if t.get("multi")}
OTHER = r"Bhola|Patuakhali|Pirojpur|Perojpur|Jhalokat|Jhalakat|Barguna|Faridpur|Gopalganj|Madaripur|Shariatpur|Rajbari|Payra|Kuakata"
HERE = r"Baris[h]?al|Bakerganj|Bakergonj|Babuganj|Babugonj|Banaripara|Gournadi|Gouranadi|Agailjhara|Muladi|Mehendiganj|Mehendigonj|Hizla|Hijla|Wazirpur|Uzirpur"
def in_district(p):
    if p["office_id"] not in multi and not (p["agency_type"] == "DPHE" and re.search(r"circle|Project Director", p["office_name"], re.I)): return True
    t = re.sub(r"Baris[h]?al[ -]*(Circle|Division|Zone|Region)", " ", p["description"] + " " + p["package_no"], flags=re.I)
    return not re.search(OTHER, t, re.I) and bool(re.search(HERE, t, re.I))
print("plan listings", len(plans), "after removing revisions", len(keep), "in Barishal district", sum(in_district(plans[i]) for i in keep))
plans_all = plans
plans = [p if (i in keep and in_district(p)) else None for i, p in enumerate(plans)]
print("plans", len(plans), "linked plan listings", len(used), "works linked", len(links), "of", len(works))

# 1 price vs estimate
rows = []
for tid, l in links.items():
    w = works[tid]; v = w.get("value_bdt")
    if v and l["est"]: rows.append((v / l["est"], w, l))
r = [x for x, _, _ in rows]
print("\n1. contract price / planned estimate: n", len(r), "median", round(st.median(r), 3))
bins = Counter()
for x in r:
    b = "<0.5" if x < .5 else "0.5-0.8" if x < .8 else "0.8-0.89" if x < .895 else "0.895-0.905" if x <= .905 else "0.905-0.99" if x < .99 else "0.99-1.01" if x <= 1.01 else "1.01-1.1" if x <= 1.1 else "1.1-2" if x <= 2 else ">2"
    bins[b] += 1
for b in ["<0.5", "0.5-0.8", "0.8-0.89", "0.895-0.905", "0.905-0.99", "0.99-1.01", "1.01-1.1", "1.1-2", ">2"]: print("  ", b, bins[b])
# fine histogram around 0.9 and 1.0
fine = Counter(round(x, 3) for x in r if .88 <= x <= 1.02)
print("   most common exact ratios:", fine.most_common(8))
by = defaultdict(list)
for x, w, l in rows: by[(w.get("agency_type"), l["plan_method"])].append(x)
print("   by agency/method (n>=100): median, share within 0.895-0.905, within ±1% of estimate")
for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
    if len(v) >= 100: print("    ", k, len(v), round(st.median(v), 3), f"{sum(.895<=x<=.905 for x in v)/len(v):.0%}", f"{sum(.99<=x<=1.01 for x in v)/len(v):.0%}")
print("   ratio > 2 examples:")
for x, w, l in sorted(rows, key=lambda t: -t[0])[:6]: print("    ", round(x, 1), cr(w["value_bdt"]), "cr vs est", round(l["est"] / 1e7, 2), "|", (w.get("description") or "")[:80])

# 2 planned, never tendered (FY ended)
done_fy = {"2012-2013","2013-2014","2014-2015","2015-2016","2016-2017","2017-2018","2018-2019","2019-2020","2020-2021","2021-2022","2022-2023","2023-2024","2024-2025"}
idle = [p for i, p in enumerate(plans) if p and i not in used and p["fy"] in done_fy]
past = [p for p in plans if p and p["fy"] in done_fy]
print("\n2. packages in finished years with no tender found:", len(idle), "of", len(past), "est", cr(sum(p["estimated_cost_bdt"] or 0 for p in idle)), "crore")
c = defaultdict(lambda: [0, 0, 0, 0])
for i, p in enumerate(plans):
    if p and p["fy"] in done_fy:
        c[p["agency_type"]][0] += 1; c[p["agency_type"]][2] += p["estimated_cost_bdt"] or 0
        if i not in used: c[p["agency_type"]][1] += 1; c[p["agency_type"]][3] += p["estimated_cost_bdt"] or 0
for k, (n, u, e, ue) in sorted(c.items(), key=lambda kv: -kv[1][0]): print("   ", k, f"{u}/{n} = {u/n:.0%} of packages, {cr(ue)}/{cr(e)} crore")
print("   by nature:", Counter(p["nature"] for p in idle).most_common(), "of", Counter(p["nature"] for p in past).most_common())
print("   by method:", Counter(p["method"] for p in idle).most_common(6))

# 3 method changes
mc = Counter()
for tid, l in links.items():
    am = (works[tid].get("type_method") or "").split(",")[-1].strip() or None; pm = l["plan_method"]
    if am and pm and am != pm: mc[(pm, am)] += 1
n_m = sum(1 for tid, l in links.items() if works[tid].get("type_method") and l["plan_method"])
print("\n3. method differs from plan:", sum(mc.values()), "of", n_m, mc.most_common(10))

# 4 forward plan
for fy in ("2025-2026", "2026-2027"):
    ps = [(i, p) for i, p in enumerate(plans) if p and p["fy"] == fy]
    nt = [p for i, p in ps if i not in used]
    print(f"\n4. FY {fy}: {len(ps)} packages, est {cr(sum(p['estimated_cost_bdt'] or 0 for _, p in ps))} crore; not yet tendered {len(nt)}, est {cr(sum(p['estimated_cost_bdt'] or 0 for p in nt))} crore")
    a = defaultdict(float)
    for p in nt: a[p["agency_type"]] += p["estimated_cost_bdt"] or 0
    print("   ", [(k, cr(v)) for k, v in sorted(a.items(), key=lambda kv: -kv[1])])
    for p in sorted(nt, key=lambda p: -(p["estimated_cost_bdt"] or 0))[:5]: print("    ", round((p["estimated_cost_bdt"] or 0)/1e7, 1), p["agency_type"], "|", p["description"][:90])

# 5 open/limited tenders only (quotation and direct methods often never appear in the public lists)
ot = [p for p in idle if p["method"] in ("OTM", "LTM")]
pt = [p for p in past if p["method"] in ("OTM", "LTM")]
print(f"\n5. OTM/LTM packages in finished years never tendered: {len(ot)} of {len(pt)} ({len(ot)/len(pt):.0%}), est {cr(sum(p['estimated_cost_bdt'] or 0 for p in ot))} crore")
for p in sorted(ot, key=lambda p: -(p["estimated_cost_bdt"] or 0))[:8]:
    print("    ", round((p["estimated_cost_bdt"] or 0) / 1e7, 1), p["fy"], p["agency_type"], p["method"], "|", p["description"][:85])
