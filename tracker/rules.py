"""Procurement-rule regimes and the checks that depend on them. Used by both pipelines
(scrapers/build_flags.py for the Barishal site, tracker/build_works.py for the national database).

Sources and confidence are in DUE_DILIGENCE.md, section 2.

Price bands (a tender outside the band is cancelled, so an award outside it should not exist):
  LTM works   within 5% of the official estimate, which is disclosed; ties drawn by lottery.
              Public Procurement Act 2006, section 32(1)(a)(iii) proviso and section 48 proviso (amendments of 2009).
  OTM works   within 10% of the official estimate, national works only, from the 2016 amendment (Act 37 of 2016, section 31(3))
              until the Public Procurement Rules 2025. The Act is dated 1 Aug 2016; the World Bank dates its use to December 2016,
              and in this data awards at exactly 90% begin with tenders invited in December 2016, so BAND_FROM is 2016-12-01.
              Packages financed by the World Bank or the Asian Development Bank follow the lender's rules and had no band.
  From 28 Sep 2025 (PPR 2025, by invitation date) the OTM band is gone; LTM keeps its 5% band.

The estimate the bands refer to is the official cost estimate set at tender time. e-GP does not publish it on award pages;
the tracker has the annual-plan estimate instead, which is a budgeting figure and is often higher. So a price far from the
plan estimate inside a band regime says the plan and the contract disagree, not that the price broke the rule.
"""
from collections import defaultdict

BAND_FROM = "2016-12-01"    # first invitations under the 10% band for open tenders
PPR2025 = "2025-09-28"      # Public Procurement Rules 2025 in force; tenders invited before this finish under PPR 2008
LENDER_RULES = ("World Bank", "Asian Development Bank")

def regime(pub):
    """'ppr2008' before the open-tender band, 'band' while it applied, 'ppr2025' after. None without a date."""
    if not pub: return None
    return "ppr2008" if pub < BAND_FROM else ("band" if pub < PPR2025 else "ppr2025")

def is_works(nature):
    return (nature or "Works").startswith("Works")

import re as _re
SUPPLY = _re.compile(r"^\W*(?:\S*\d\S*\s+)?(supply|supplying|procurement|purchase|purchasing)\b", _re.I)   # an optional package number first
INSTALL = _re.compile(r"\b(install|installation|erection|construction|commissioning)\b", _re.I)
def is_goods(nature, title):
    """Goods and supply contracts, which civil-works measures (unit costs, type of work) skip: anything e-GP files as goods or
    services, and works whose title starts with supply or purchase without installing or building anything (bitumen,
    tools, spare parts; most of the power agencies' poles, meters and transformers)."""
    return not is_works(nature) or (bool(SUPPLY.search(title or "")) and not INSTALL.search(title or ""))

def band(method, nature, pub, partner=None):
    """(low, high) share of the official estimate a valid award must fall in, or None when no band applied."""
    if not is_works(nature): return None
    if partner and any(x in partner for x in LENDER_RULES): return None
    if method == "LTM": return (0.95, 1.05)
    if method == "OTM" and regime(pub) == "band": return (0.90, 1.10)
    return None

def price_check(value, estimate, method, nature, pub, partner=None, hi=2.0, lo=0.5):
    """Compare the contract price with the plan estimate.
    Returns ('flag', 'hi'|'lo') where no band applied, ('note', 'pe') where a band applied (the plan estimate cannot have been
    the official estimate), or None."""
    if not value or not estimate: return None
    r = value / estimate
    if lo <= r <= hi: return None
    if band(method, nature, pub, partner): return ("note", "pe")
    return ("flag", "hi" if r > hi else "lo")

def effective_single(method, received, responsive):
    """Several tenders came in but only one was found responsive."""
    return method in ("OTM", "LTM") and (received or 0) > 1 and responsive == 1

def no_bid_count(method, received, contractor):
    """An awarded open or limited tender whose award page shows no bid count (e-GP's newer award page dropped it)."""
    return method in ("OTM", "LTM") and contractor and received is None

def fiscal_year(d):
    """'2024-08-03' -> 2024 (FY 2024-25)."""
    return int(d[:4]) - (1 if d[5:7] < "07" else 0) if d and len(d) >= 7 else None

def _tail(ps, k):
    """P(at least k successes) for independent trials with probabilities ps (Poisson binomial)."""
    if k <= 0: return 1.0
    dist = [1.0] + [0.0] * k               # dist[j] = P(j successes), the last cell collects k or more
    for p in ps:
        for j in range(k, 0, -1):
            dist[j] = dist[j] * (1 if j == k else 1 - p) + dist[j - 1] * p
        dist[0] *= 1 - p
    return dist[k]

LOTTERY_P = 1e-3     # flag when a fair lottery would give this many wins less often than 1 in 1,000
LOTTERY_MIN = 3      # and the contractor won at least this many

def lottery_excess(items):
    """Limited tenders for works are decided by lottery among the responsive tenders, all quoting the same 95% of the estimate.
    For each office and fiscal year, a contractor who entered every one of that office's lotteries would expect to win
    sum(1 / responsive tenders). Even under that generous assumption, some contractors win far more often than chance allows.

    items: dicts with id, office, contractor (a key), date (award date), n (responsive tenders, else received).
    Returns {id: (wins, expected, p)} for every work in an office-year where its contractor's win count has p < LOTTERY_P."""
    groups = defaultdict(list)
    for x in items:
        if x.get("office") and x.get("contractor") and x.get("n") and fiscal_year(x.get("date")):
            groups[(x["office"], fiscal_year(x["date"]))].append(x)
    out = {}
    for xs in groups.values():
        ps = [1 / x["n"] for x in xs]
        expected = sum(ps)
        wins = defaultdict(list)
        for x in xs: wins[x["contractor"]].append(x["id"])
        for c, ids in wins.items():
            k = len(ids)
            if k < LOTTERY_MIN or k <= expected: continue
            p = _tail(ps, k)
            if p < LOTTERY_P:
                for i in ids: out[i] = (k, round(expected, 2), p)
    return out
