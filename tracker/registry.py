"""The office registry: every e-GP procuring office of the tracked agencies, each with a home district guessed from its name.

  python3 -m tracker.registry --division Barishal     # fetch office lists for agencies in (or possibly in) the division
  python3 -m tracker.registry --all                   # every tracked agency (about 900 requests)
  python3 -m tracker.registry --check                 # no requests: compare the guesses with the offices placed by hand

Tracked agencies: LGED, DPHE, Education Engineering, Health Engineering, Roads and Highways, Water Development Board,
and the local government bodies under the Local Government Division (city corporations, pourashavas, upazila and zila parishads).
"""
import json, re, sys
from . import db, egp
from .places import Gazetteer, canon

BIG = {"5": ("LGED", "LGED"), "25": ("DPHE", "DPHE"), "138": ("Education Engineering Department", "Education Engineering"),
       "141": ("Health Engineering Department (HED)", "Health Engineering"), "10": ("Roads & Highways Department (RHD)", "Roads and Highways"),
       "7": ("Bangladesh Water Development Board (BWDB)", "Water Development Board")}

# Agencies added on 19 Dec 2026, collected only where they have offices in the division asked for (python3 -m tracker.registry
# --agencies 1 --division Barishal). Value: (agency name, agency type used on the site, batch). Most of the power agencies'
# tenders are goods; see tracker/rules.py is_goods.
EXPANSION = {"88": ("West Zone Power Distribution Company (WZPDCL)", "WZPDCL", 1), "18": ("Bangladesh Power Development Board (BPDB)", "BPDB", 1),
             "24": ("Power Grid Bangladesh PLC (PGCB)", "PGCB", 1), "23": ("Bangladesh Bridge Authority", "Bridge Authority", 1),
             "171": ("Bangladesh Inland Water Transport Authority (BIWTA)", "BIWTA", 1), "323": ("Payra Port Authority", "Payra Port Authority", 1),
             "13": ("Bangladesh Rural Electrification Board (BREB)", "REB", 2), "21": ("Public Works Department (PWD)", "PWD", 3)}
WHOLE = {"323": ("Patuakhali", "Kalapara")}    # every office of the agency is at one place (Payra Port, Kalapara)
# Expansion offices whose name misleads the placer: power plant and sales "Divisions" work in one place; a project in one upazila.
# office_id: (district, upazila, multi)
FIXED = {"22643": ("Barishal", None, 0), "1935": ("Bhola", None, 0), "1937": ("Bhola", None, 0), "1936": ("Bhola", None, 0), "1934": ("Bhola", None, 0),
         "1933": ("Bhola", None, 0), "2495": ("Bhola", None, 0), "6875": ("Barishal", None, 0), "1998": ("Barishal", None, 0),
         "17519": ("Jhalokati", None, 0), "20228": ("Patuakhali", None, 0), "2136": ("Barishal", None, 0), "2137": ("Barishal", None, 0),
         "18026": ("Bhola", "Manpura", 0)}
DEAD = r"inactive|not ?in use|not ?used|not active|invalid|null office|^test"

def agency_type(name):
    if re.search(r"Paurashava|Pourashava|Municipality", name, re.I): return "Pourashava"
    if re.search(r"City Corporation", name, re.I): return "City Corporation"
    if re.search(r"Upazill?a parishad", name, re.I): return "Upazila Parishad"
    if re.search(r"Zill?a Parishad", name, re.I): return "Zila Parishad"
    return None

MULTI = r"\bCircle\b|\bZone\b|\bRegion\b|Additional Chief|Superintending|Project Director|\(PD\)|\bPD\b|\bHQ\b|Head ?quarter|Mechanical|Ferry|Chief Engineer|Extension Officer"
def is_multi(name):
    return bool(re.search(MULTI, name, re.I) or (re.search(r"\bDivision\b", name, re.I) and not re.search(r"Road Division|WD Division|O ?& ?M Division", name, re.I)))

class Placer:
    def __init__(self, G):
        self.G = G
        self.where = {}                                   # canonical upazila name -> [(district, unit)]
        for d, keys in G.ukey.items():
            for k, unit in keys.items(): self.where.setdefault(k, []).append((d, unit))
    def nationwide(self, text):
        """(district, upazila) when the text names an upazila that exists in only one district."""
        hits = {x for _, key in self.G.tokens(text) for x in self.where.get(key, [])}
        return next(iter(hits)) if len(hits) == 1 else (None, None)
    def place(self, agency, office_name, atype):
        G = self.G
        core = re.sub(r"Upazill?a parishad|Zill?a Parishad|Paurashava|Pourashava|City Corporation|Office of the|Administrator", " ", agency, flags=re.I)
        ds = [G.dkey[k] for _, k in sorted(G.tokens(office_name)) if k in G.dkey]
        district = ds[-1] if ds else None                 # the district is usually the last thing in an office name
        upazila = None
        if not district:
            ads = [G.dkey[k] for _, k in sorted(G.tokens(core)) if k in G.dkey]
            parts = [p.strip() for p in core.split(",") if p.strip()]
            if len(parts) > 1 and ads: district = ads[-1]                      # "Upazila parishad Sreepur, Magura"
            elif ads and atype in ("Zila Parishad", "City Corporation", None): district = ads[-1]
            else:
                district, upazila = self.nationwide(core)
                if not district and ads: district = ads[-1]                    # "Upazila parishad Barisal" = the sadar upazila
        if district and not upazila and atype in ("Upazila Parishad", "Pourashava", "City Corporation", "LGED", "DPHE"):
            name_wo = re.sub(r",[^,]*$", "", office_name) if office_name.count(",") else office_name
            upazila = G.find_upazila(name_wo, district) or G.find_upazila(core, district)
            if not upazila:                                # spelling too far off for the rules: closest name in the district
                m = re.search(r"(?:Upazila Engineer|Pourashava|Paurashava)[^,]*,\s*(?:LGED,\s*)?([^,]+),[^,]*$", office_name, re.I) or re.search(r"PIU Office of ([A-Za-z' ]+?) (?:Pourashava|Paurashava)", office_name, re.I)
                cand = m.group(1) if m else (core.split(",")[0].strip() if atype in ("Upazila Parishad", "Pourashava") else None)
                if cand and len(cand) >= 5: upazila = G.match_unit(cand, district)
            if not upazila and atype == "City Corporation": upazila = G.city.get(district) or G.sadar.get(district)
            if not upazila and atype == "Upazila Parishad" and canon(core.split(",")[0]) == canon(district): upazila = G.sadar.get(district)
        return district, upazila

def sync(con, P, dept, agency, atype, offices, counts):
    for oid, name in offices:
        old = con.execute("SELECT place_source FROM offices WHERE office_id=?", (oid,)).fetchone()
        if old and old["place_source"] in ("legacy", "records", "manual"): counts["kept"] += 1; continue
        district, upazila = P.place(agency, name, atype)
        multi = is_multi(name) and atype not in ("Pourashava", "City Corporation", "Zila Parishad", "Upazila Parishad")
        db.upsert(con, "offices", {"office_id": oid, "dept_id": dept, "agency": agency, "agency_type": atype, "office_name": name,
                                   "district": district, "division": P.G.division.get(district), "upazila": None if multi else upazila, "multi": int(multi),
                                   "active": int(not re.search(DEAD, name, re.I)), "place_source": "name"}, ["office_id"])
        counts["placed" if district else "unplaced"] += 1

def main(argv):
    con, G = db.connect(), Gazetteer(); P = Placer(G)
    if "--check" in argv:
        bad = 0
        for o in con.execute("SELECT * FROM offices WHERE place_source='legacy' AND active=1"):
            d, u = P.place(o["agency"], o["office_name"], o["agency_type"]); m = int(is_multi(o["office_name"]) and o["agency_type"] not in ("Pourashava", "City Corporation", "Zila Parishad", "Upazila Parishad"))
            if (d, u, m) != (o["district"], o["upazila"], o["multi"]):
                bad += 1; print(f"  {o['office_name'][:70]:70} hand: {o['district']}/{o['upazila']}/{o['multi']}  guess: {d}/{u}/{m}")
        print("offices placed by hand:", con.execute("SELECT count(*) FROM offices WHERE place_source='legacy' AND active=1").fetchone()[0], "| guesses that differ:", bad)
        return
    division = argv[argv.index("--division") + 1] if "--division" in argv else None
    counts = {"kept": 0, "placed": 0, "unplaced": 0}
    if "--agencies" in argv:                       # expansion agencies of one batch: only their offices in the division
        batch = int(argv[argv.index("--agencies") + 1])
        here = {d for d, v in G.division.items() if v == division}
        for dept, (agency, atype, b) in EXPANSION.items():
            if b != batch: continue
            offices = [(v, t) for v, t in egp.office_list(dept) if not re.search(DEAD, t, re.I)]
            if dept in WHOLE:
                d, u = WHOLE[dept]
                keep = offices if d in here else []
                for oid, name in keep:
                    db.upsert(con, "offices", {"office_id": oid, "dept_id": dept, "agency": agency, "agency_type": atype, "office_name": name, "district": d,
                              "division": G.division.get(d), "upazila": u, "multi": 0, "active": 1, "place_source": "manual"}, ["office_id"])
                counts["placed"] += len(keep)
            else:
                keep = [(oid, name) for oid, name in offices if P.place(name, name, None)[0] in here or oid in FIXED]
                sync(con, P, dept, agency, atype, keep, counts)
            for oid, _ in keep:
                if oid in FIXED:
                    d, u, m = FIXED[oid]
                    con.execute("UPDATE offices SET district=?, division=?, upazila=?, multi=?, place_source='manual' WHERE office_id=?", (d, G.division.get(d), u, m, oid))
            con.commit()
            print(f"{agency}: {len(keep)} of {len(offices)} offices in {division} division", flush=True)
        print("offices:", counts)
        return
    for dept, (agency, atype) in BIG.items():
        offices = [(v, t) for v, t in json.load(open("data/egp_lged_offices.json")) if v.strip()] if dept == "5" else egp.office_list(dept)
        sync(con, P, dept, agency, atype, offices, counts); con.commit()
        print(f"{agency}: {len(offices)} offices", flush=True)
    todo = []
    for dept, agency in json.load(open("data/egp_lgd_agencies.json")):
        atype = agency_type(agency)
        if not atype: continue
        d, _ = P.place(agency, "", atype)
        if "--all" in argv or (division and (d is None or G.division.get(d) == division)): todo.append((dept, agency, atype))
    print(f"local government bodies to list: {len(todo)}", flush=True)
    for i, (dept, agency, atype) in enumerate(todo, 1):
        sync(con, P, dept, agency, atype, egp.office_list(dept), counts); con.commit()
        if i % 50 == 0: print(f"  {i} of {len(todo)} | requests {egp.stats['requests']}", flush=True)
    print("offices:", counts, "| requests", egp.stats["requests"], "cached", egp.stats["cached"])
    for r in con.execute("SELECT coalesce(division,'(not placed)') d, count(*) n, sum(multi) m FROM offices WHERE active=1 GROUP BY 1 ORDER BY 2 DESC"):
        print(f"  {r['d']}: {r['n']} offices ({r['m']} covering several districts)")

if __name__ == "__main__": main(sys.argv[1:])
