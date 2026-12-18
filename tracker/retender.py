"""Re-tenders: link tenders that are attempts at the same work, count attempts, and decide the two related flags.

Used by both pipelines (scrapers/build_flags.py for the Barishal site, tracker/build_works.py for the national database).

Links come from two sources:
  1. e-GP's own record: a tender's detail page names the tender it re-tenders ("Re-Tendered ID"). Used whenever present.
  2. Title matching, for the rest: same office, the later one published after the earlier one, the numbers in their titles
     (counts, km, chainage, lengths) agree, they name no different upazilas, 60% of all their words match, and either they share
     an annual-plan package and half their distinctive words (gap up to 4 years), or 80% of their distinctive words (gap up to a year).

Flags:
  rt  re-tendered: the latest attempt at a work on its 3rd attempt or later (two or more earlier rounds ended without a contract).
      A single re-tender is routine (usually no responsive bid), so it is linked and shown but not flagged.
  ra  awarded again: a works contract awarded for an annual-plan package that already had a contract awarded 30+ days earlier.
      Goods and services are left out: supplies and labour are bought again every year under the same package number.

Each item is a dict: id, office, title, pub (ISO date or None), status (e-GP status text), nature (Works / Goods / ...),
plan (any hashable key for the plan package, or None), upazilas (set of names), egp_prev (tender id from e-GP, or None).
"""
import datetime, re
from collections import Counter, defaultdict

FAIL = {"Re-Tendered", "To be Re-Tendered", "Rejected", "Cancelled", "Contract Terminated",
        "No public record"}   # a limited tender known only from the citizen portal, with no award (tracker/build_works.py)
AWARDED = "Contract Awarded"
MARK = r"\bre-?\s?tender(?:ed|ing)?\b|\bre-?t/|\bre-?call(?:ed)?\b|\bre-?invit\w*|\bre-?advertis\w*|\b(?:2nd|3rd|[4-9]th|second|third|fourth|fifth)\s*call\b"
NOISE = re.compile(MARK + r"|\b(?:\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth)\b|\btimes?\b|\bcall\b|\b(?:19|20)\d\d(?:\s*-\s*\d{2,4})?\b|\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b", re.I)
FLAG_FROM = 3          # attempt number from which "rt" is set

def body(t):
    """Title without its leading reference code, dates and re-tender words."""
    t = re.sub(r"^\s*(?:package\s*no\.?|tender\s*no\.?|notice\s*no\.?)?[:\s-]*\S*[\d/][\S]*\s", " ", t or "", flags=re.I)
    return NOISE.sub(" ", t.lower())
def nums(t): return frozenset(str(float(n)).rstrip("0").rstrip(".") for n in re.findall(r"\d+(?:\.\d+)?", t))
def jac(a, b): return len(a & b) / len(a | b) if a and b else 0.0
def day(s):
    try: return datetime.date.fromisoformat(s) if s else None
    except ValueError: return None
def title_attempt(t):
    """Attempt number stated in a title ("2nd call" = 2, "re-tender 2nd time" = 3, plain "re-tender" = 2), else 1."""
    m = re.search(r"\b(\d)(?:st|nd|rd|th)\s*call\b", t or "", re.I) or re.search(r"re-?\s?tender\w*\W{0,3}(\d)(?:st|nd|rd|th)\s*time", t or "", re.I)
    if m: return int(m.group(1)) + (0 if "call" in m.group(0).lower() else 1)
    return 2 if re.search(MARK, t or "", re.I) else 1

def link(items):
    """Returns {id: {"prev": [...], "next": [...], "attempt": n, "rt": bool, "ra": bool, "from_egp": bool}} for every item."""
    BY = {x["id"]: x for x in items}
    words = {i: set(re.findall(r"[a-z]{3,}", body(x["title"]))) for i, x in BY.items()}
    numbers = {i: nums(body(x["title"])) for i, x in BY.items()}
    df = Counter(w for s in words.values() for w in s)
    rare = {i: {w for w in s if df[w] <= 0.01 * len(BY)} for i, s in words.items()}
    by_word = defaultdict(lambda: defaultdict(set))
    for i, x in BY.items():
        for w in rare[i]: by_word[x["office"]][w].add(i)
    prev, egp = defaultdict(dict), set()                # prev[later][earlier] = shares a plan package
    for i, x in BY.items():                             # 1. e-GP's own links
        e = x.get("egp_prev")
        if e and e in BY and e != i and (day(BY[e]["pub"]) or datetime.date.min) <= (day(x["pub"]) or datetime.date.max):
            prev[i][e] = x.get("plan") is not None and x.get("plan") == BY[e].get("plan"); egp.add(i)
    for i, x in BY.items():                             # 2. title matching
        dl = day(x["pub"])
        if not dl or len(rare[i]) < 2: continue
        for e in set().union(*(by_word[x["office"]][w] for w in rare[i])):
            if e == i or e in prev[i]: continue
            de = day(BY[e]["pub"])
            if not de or de >= dl or len(rare[e]) < 2 or numbers[e] != numbers[i] or jac(words[e], words[i]) < 0.6: continue
            if x["upazilas"] and BY[e]["upazilas"] and not x["upazilas"] & BY[e]["upazilas"]: continue
            s, same = jac(rare[e], rare[i]), x.get("plan") is not None and x.get("plan") == BY[e].get("plan")
            if (same and s >= 0.5 and (dl - de).days <= 4 * 365) or (s >= 0.8 and (dl - de).days <= 365): prev[i][e] = same
    out, attempt = {}, {}
    order = sorted(BY, key=lambda i: (BY[i]["pub"] or "", i))
    for i in order:
        failed = [e for e in prev[i] if BY[e]["status"] in FAIL]
        n = 1 + max(attempt.get(e, 1) for e in failed) if failed else 1
        attempt[i] = max(n, title_attempt(BY[i]["title"]))
    nxt = defaultdict(list)
    for i in order:
        x, ra = BY[i], False
        if x["status"] == AWARDED and (x.get("nature") or "Works") == "Works":
            ra = any(same and BY[e]["status"] == AWARDED and day(x["pub"]) and day(BY[e]["pub"]) and (day(x["pub"]) - day(BY[e]["pub"])).days >= 30
                     for e, same in prev[i].items())
        keep = sorted((e for e, same in prev[i].items() if BY[e]["status"] in FAIL or (ra and same and BY[e]["status"] == AWARDED)),
                      key=lambda e: (BY[e]["pub"] or "", e))
        for e in keep: nxt[e].append(i)
        out[i] = {"prev": keep, "next": [], "attempt": attempt[i], "ra": ra, "from_egp": i in egp}
    for e, ls in nxt.items(): out[e]["next"] = sorted(set(ls), key=lambda i: (BY[i]["pub"] or "", i))
    for i, r in out.items():   # flag only the latest round of a work that needed 3 or more tenders
        r["rt"] = r["attempt"] >= FLAG_FROM and not r["next"]
    return out

def egp_check(items, result):
    """How many of e-GP's own links the title matching would have found on its own (a test of the matching)."""
    pairs = [(x["id"], x["egp_prev"]) for x in items if x.get("egp_prev") and x["egp_prev"] in result]
    if not pairs: return None
    plain = link([dict(x, egp_prev=None) for x in items])
    return sum(1 for i, e in pairs if e in plain[i]["prev"]), len(pairs)
