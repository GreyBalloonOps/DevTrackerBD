"""Past contract values in current prices, using the national consumer price index by fiscal year (data/price_index.json).

A value from fiscal year Y is multiplied by index[base] / index[Y]. The base is the latest fiscal year with an index
(FY 2025-26 at the time of writing); values from later dates are left as they are.
The CPI measures consumer prices, not construction costs, which can move differently (bitumen, steel, cement, labour).
"""
import json

def load(path="data/price_index.json"):
    d = json.load(open(path))
    idx = {int(k): v for k, v in d["index"].items()}
    base = d["base"]
    return {"base": base, "label": f"{base - 1}-{str(base)[2:]}", "factor": {y: round(idx[base] / v, 4) for y, v in idx.items() if y <= base},
            "source": d["source"], "series": d["series"]}

def fiscal_year(iso_date):
    """'2023-08-27' -> 2024 (FY 2023-24, July to June), labelled by the year it ends in."""
    if not iso_date or len(iso_date) < 7: return None
    y, m = int(iso_date[:4]), int(iso_date[5:7])
    return y + 1 if m >= 7 else y

def factor(P, iso_date):
    """Multiplier to the base year's prices; 1 for dates after the base year; None when the date is unknown or before the series."""
    fy = fiscal_year(iso_date)
    if fy is None: return None
    if fy > P["base"]: return 1.0
    return P["factor"].get(fy)
