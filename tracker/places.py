"""Place names: the national gazetteer (data/places.json) and matching of the many spellings used on e-GP and by LGED.

Names are compared through a canonical key that irons out the usual spelling variation (ganj/gonj/gong, j/z, ou/au/ow,
ee/i/y, doubled letters), then a consonant skeleton within one district, then data/place_aliases.json for the rest.
"""
import json, os, re

def canon(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    for a, b in (("gonj", "ganj"), ("gong", "ganj"), ("gunj", "ganj"), ("z", "j"), ("ow", "o"), ("ou", "o"), ("au", "o"), ("ee", "i"),
                 ("oo", "u"), ("y", "i"), ("ph", "f"), ("chh", "ch"), ("q", "k"), ("w", "o"), ("v", "b")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1", r"\1", w)
def skel(w):
    s = re.sub(r"[aeiou]", "", canon(w))
    return s if len(s) >= 5 else None

DISTRICT_ALIASES = {"Barishal": ["Barisal"], "Chattogram": ["Chittagong", "Chattagram", "Ctg"], "Cumilla": ["Comilla"], "Jashore": ["Jessore"], "Bogura": ["Bogra"],
    "Jhalokati": ["Jhalakathi", "Jhalokathi", "Jhalakati", "Jhalkathi"], "Pirojpur": ["Perojpur", "Pirozpur"], "Chapainababganj": ["Chapainawabganj", "Chapai Nawabganj", "Chapai Nawbaganj", "Chapainawbaganj", "C. Nawabganj", "C Nawabganj"],
    "Cox's Bazar": ["Coxs Bazar", "Coxsbazar", "Cox Bazar"], "Moulvibazar": ["Maulvibazar", "Moulvi Bazar", "Maulavibazar"], "Netrakona": ["Netrokona"],
    "Khagrachhari": ["Khagrachari"], "Lakshmipur": ["Laxmipur", "Luxmipur"], "Brahmanbaria": ["B.Baria", "Bbaria", "Brahmonbaria"], "Kishoreganj": ["Kishorgonj"],
    "Munshiganj": ["Munshigonj"], "Narsingdi": ["Norsingdi", "Narshingdi", "Norsinghdi", "Norshingdi"], "Sirajganj": ["Serajganj"], "Habiganj": ["Hobiganj"], "Jhenaidah": ["Jhenidah", "Jhinaidah"],
    "Chuadanga": ["Chuadanga"], "Patuakhali": ["Potuakhali"], "Barguna": ["Borguna"], "Rangamati": ["Rangamati"], "Thakurgaon": ["Thakurgoan"]}

class Gazetteer:
    def __init__(self, path="data/places.json", alias_path="data/place_aliases.json"):
        d = json.load(open(path))
        self.districts = {x["name"]: x for x in d["districts"]}
        self.division = {x["name"]: x["division"] for x in d["districts"]}
        self.upazilas = {}                                   # district -> [unit, ...]
        for u in d["upazilas"]: self.upazilas.setdefault(u["district"], []).append(u)
        aliases = json.load(open(alias_path)) if os.path.exists(alias_path) else {}
        self.dkey, self.ukey, self.uskel, self.sadar, self.city = {}, {}, {}, {}, {}
        for name in self.districts:
            for n in [name] + DISTRICT_ALIASES.get(name, []): self.dkey[canon(n)] = name
        for dist, units in self.upazilas.items():
            k, s = {}, {}
            for u in units:
                n = u["name"]
                if "City Corporation" in n: self.city[dist] = n; continue
                base = re.sub(r"\(.*?\)", "", n).strip()
                if re.search(r"\bSadar\b", base) or canon(base) == canon(dist): self.sadar[dist] = n
                core = re.sub(r"\bSadar\b", "", base).strip()
                if canon(core) != canon(dist) or not re.search(r"Sadar", base):
                    if canon(core) and canon(core) != canon(dist): k[canon(core)] = n
                for a in aliases.get(dist, {}).get(n, []): k[canon(a)] = n
            for key, n in k.items():
                sk = skel(key)
                if sk: s[sk] = None if sk in s and s[sk] != n else n      # ambiguous skeletons are dropped
            self.ukey[dist], self.uskel[dist] = k, {a: b for a, b in s.items() if b}

    @staticmethod
    def tokens(text):
        """Canonical keys of every word and adjacent word pair, with the word's position."""
        ws = [(m.start(), m.group()) for m in re.finditer(r"[A-Za-z][A-Za-z'.]*", text or "")]
        out = [(p, canon(w)) for p, w in ws]
        out += [(p, canon(w + ws[i + 1][1])) for i, (p, w) in enumerate(ws[:-1])]
        return out

    def find_upazila(self, text, district, sadar_fallback=True):
        """The upazila of `district` named earliest in the text, or None."""
        k, s = self.ukey.get(district, {}), self.uskel.get(district, {})
        best = None
        for pos, key in self.tokens(text):
            n = k.get(key) or (s.get(skel(key)) if len(key) >= 6 else None)
            if n and (best is None or pos < best[0]): best = (pos, n)
        if best: return best[1]
        t = (text or "").lower()
        if district in self.city and re.search(r"city corporation|\b[a-z]cc\b", t): return self.city[district]
        if sadar_fallback and district in self.sadar and re.search(r"\bsadar\b|\bkotwali\b", t): return self.sadar[district]
        return None

    def upazilas_in(self, text, district):
        """Every upazila of `district` the text names (by name, alias or spelling skeleton; "Sadar" counts as the sadar upazila)."""
        k, s = self.ukey.get(district, {}), self.uskel.get(district, {})
        out = {n for _, key in self.tokens(text) for n in [k.get(key) or (s.get(skel(key)) if len(key) >= 6 else None)] if n}
        if district in self.sadar and re.search(r"\bsadar\b|\bkotwali\b", (text or "").lower()): out.add(self.sadar[district])
        return out

    def find_districts(self, text):
        """Districts named in the text (by district name or alias)."""
        return {self.dkey[key] for _, key in self.tokens(text) if key in self.dkey}

    def stated_districts(self, text):
        """Districts the text states outright ("Barishal District", "Dist: Bhola"), as opposed to a bare name,
        which is often a village, union or road that shares a district's name."""
        out = set()
        for m in re.finditer(r"([A-Za-z'.]+(?: [A-Za-z']+)?)\s*,?\s+(?:District|Dist\b|Zila|Zilla)|(?:District|Dist|Zila|Zilla)\s*[.:,-]?\s*([A-Za-z'.]+(?: Bazar)?)", text or "", re.I):
            for g in filter(None, m.groups()):
                for cand in (g, g.split()[-1]):
                    if canon(cand) in self.dkey: out.add(self.dkey[canon(cand)]); break
        return out

    def first_upazila_district(self, text, districts):
        """Among `districts`, the one whose upazila is named earliest in the text."""
        best = None
        for d in districts:
            k, s = self.ukey.get(d, {}), self.uskel.get(d, {})
            for pos, key in self.tokens(text):
                if (k.get(key) or (s.get(skel(key)) if len(key) >= 6 else None)) and (best is None or pos < best[0]): best = (pos, d)
        return best[1] if best else None

    def match_unit(self, name, district):
        """Gazetteer unit of `district` for a name from another source (LGED's 'GOURANADI', 'BARISHAL-S')."""
        n = re.sub(r"-S$", " Sadar", name.strip(), flags=re.I)
        hit = self.find_upazila(n, district)
        if hit: return hit
        import difflib
        cands = {canon(re.sub(r"\(.*?\)|Sadar", "", u["name"])): u["name"] for u in self.upazilas.get(district, []) if "City Corporation" not in u["name"]}
        m = difflib.get_close_matches(canon(re.sub(r"Sadar", "", n, flags=re.I)), list(cands), 1, 0.75)
        return cands[m[0]] if m else None

    def unit(self, district, name):
        return next((u for u in self.upazilas.get(district, []) if u["name"] == name), None)

    def at_point(self, lon, lat):
        """(district, upazila) whose bounding box holds the point, nearest centroid first. Approximate: boxes, not polygons."""
        best = None
        for dist, units in self.upazilas.items():
            for u in units:
                b = u["bbox"]
                if b[0] <= lon <= b[2] and b[1] <= lat <= b[3]:
                    d2 = (u["centroid"][0] - lon) ** 2 + (u["centroid"][1] - lat) ** 2
                    if best is None or d2 < best[0]: best = (d2, dist, u["name"])
        return (best[1], best[2]) if best else (None, None)
