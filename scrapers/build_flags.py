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
  rt  re-tender: an earlier attempt at the same work ended without a contract (re-tendered, rejected, cancelled) or its
      contract was terminated, or the title says so ("Re-Tender", "2nd Call")
  ra  awarded again: the same annual-plan package was already awarded to a contract and is tendered again

Re-tender links: two works are attempts at the same work when they come from the same office, the later one was published
after the earlier one, the numbers in their titles (counts, km, chainage, lengths) agree, they name no different upazilas, 60% of all their
words match, and either they share an
annual-plan package and half their distinctive words, or 80% of their distinctive words and the gap is under a year.
Each linked work gets "rp" (earlier attempt ids), "rn" (later attempt ids) and "rtn" (attempt number, 2 or more).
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

# ---- re-tenders: link attempts at the same work ----
FAIL = {"Re-Tendered", "To be Re-Tendered", "Rejected", "Cancelled", "Contract Terminated"}
AWARDED = {"Contract Awarded"}
MARK = r"\bre-?\s?tender(?:ed|ing)?\b|\bre-?t/|\bre-?call(?:ed)?\b|\bre-?invit\w*|\bre-?advertis\w*|\b(?:2nd|3rd|[4-9]th|second|third|fourth|fifth)\s*call\b"
NOISE = re.compile(MARK + r"|\b(?:\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth)\b|\btimes?\b|\bcall\b|\b(?:19|20)\d\d(?:\s*-\s*\d{2,4})?\b|\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b", re.I)
pk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
def body(t):   # title without its leading reference code, dates and re-tender words
    t = re.sub(r"^\s*(?:package\s*no\.?|tender\s*no\.?|notice\s*no\.?)?[:\s-]*\S*[\d/][\S]*\s", " ", t, flags=re.I)
    return NOISE.sub(" ", t.lower())
def nums(t):
    out = set()
    for n in re.findall(r"\d+(?:\.\d+)?", t):
        out.add(str(float(n)).rstrip("0").rstrip("."))
    return frozenset(out)
UPZ = {"agailjhara": r"agail?jhara|agoil", "gouranadi": r"gou?ra?n[ao]?di|gaurnadi|gournadi", "hizla": r"hi[zj]la", "mehendiganj": r"mehendig[ao]n[jg]",
       "muladi": r"muladi", "babuganj": r"babug[ao]n[jg]", "bakerganj": r"bakerg[ao]n[jg]", "sadar": r"barish?al\s+sadar|sadar\s+upazila",
       "uzirpur": r"[uw]a?zirpur", "banaripara": r"banaripara"}
upz = {w["id"]: {u for u, rx in UPZ.items() if re.search(rx, w["t"], re.I)} for w in W}   # different upazilas named: different works
words = {w["id"]: set(re.findall(r"[a-z]{3,}", body(w["t"]))) for w in W}
numbers = {w["id"]: nums(body(w["t"])) for w in W}
df = Counter(x for s in words.values() for x in s)
rare = {i: {x for x in s if df[x] <= 0.01 * len(W)} for i, s in words.items()}
jac = lambda a, b: len(a & b) / len(a | b) if a and b else 0.0
plan_of = {}
if os.path.exists("data/barishal_app_links.json") and os.path.exists("data/barishal_app_packages.json"):
    _l, _p = json.load(open("data/barishal_app_links.json")), json.load(open("data/barishal_app_packages.json"))
    plan_of = {i: (_p[l["plan_idx"]]["office_id"], pk(_p[l["plan_idx"]]["package_no"])) for i, l in _l.items()}
BY = {w["id"]: w for w in W}
day = lambda w: datetime.date.fromisoformat(w["pub"]) if w.get("pub") else None
by_word = defaultdict(lambda: defaultdict(set))
for w in W:
    for x in rare[w["id"]]: by_word[w.get("o")][x].add(w["id"])
prev = defaultdict(list)
for w in W:
    l, dl = w["id"], day(w)
    if not dl or len(rare[l]) < 2: continue
    for e in set().union(*(by_word[w.get("o")][x] for x in rare[l])):
        we = BY[e]; de = day(we)
        if not de or de >= dl or len(rare[e]) < 2 or numbers[e] != numbers[l] or jac(words[e], words[l]) < 0.6: continue
        if upz[e] and upz[l] and not upz[e] & upz[l]: continue
        s, same = jac(rare[e], rare[l]), plan_of.get(e) is not None and plan_of.get(e) == plan_of.get(l)
        if (same and s >= 0.5 and (dl - de).days <= 4 * 365) or (s >= 0.8 and (dl - de).days <= 365):
            prev[l].append((de, e, same))
attempt, again = {}, set()
for w in sorted(W, key=lambda w: (w.get("pub") or "", w["id"])):
    l = w["id"]
    failed = [e for _, e, _ in prev[l] if BY[e].get("raw") in FAIL]
    n = 1 + max([attempt.get(e, 1) for e in failed], default=0) if failed else 1
    m = re.search(r"\b(\d)(?:st|nd|rd|th)\s*call\b", w["t"], re.I) or re.search(r"re-?\s?tender\w*\W{0,3}(\d)(?:st|nd|rd|th)\s*time", w["t"], re.I)
    if m: n = max(n, int(m.group(1)) + (0 if "call" in m.group(0).lower() else 1))
    elif re.search(MARK, w["t"], re.I): n = max(n, 2)
    attempt[l] = n
    if any(same and BY[e].get("raw") in AWARDED and (day(w) - d).days >= 30 for d, e, same in prev[l]): again.add(l)
for w in W:
    for k in ("rp", "rn", "rtn"): w.pop(k, None)
nxt = defaultdict(list)
for l, ps in prev.items():
    keep = [e for d, e, same in sorted(ps) if BY[e].get("raw") in FAIL or (l in again and same and BY[e].get("raw") in AWARDED)]
    if keep and (attempt[l] >= 2 or l in again):
        BY[l]["rp"] = keep
        for e in keep: nxt[e].append(l)
for e, ls in nxt.items(): BY[e]["rn"] = sorted(set(ls), key=lambda i: (BY[i].get("pub") or "", i))
for l, n in attempt.items():
    if n >= 2: flags[l].append("rt"); BY[l]["rtn"] = n
for l in again: flags[l].append("ra")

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
print(f"re-tenders: {sum(n >= 2 for n in attempt.values())} works on attempt 2+ ({sum('rp' in w for w in W if 'rt' in w.get('fl', []))} linked to an earlier attempt), "
      f"max attempt {max(attempt.values())}, awarded again {len(again)}")
print(f"idle plan packages {len(idle)}, est {round(sum(p['es'] or 0 for p in idle) / 1e7)} crore")
