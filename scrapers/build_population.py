"""Upazila population (2022) for the site, from HDX "Bangladesh - Subnational Population Statistics"
(source: BBS via UNFPA / US Census Bureau, CC BY-IGO). https://data.humdata.org/dataset/cod-ps-bgd
Output: site/data/population.json  {upazila: {pop, female, male, age5_14}}"""
import csv, json
DISTRICT_PCODES = {"BD1006"}   # Barishal
NAMES = {"Agailjhara": "AGAILJHARA", "Babuganj": "BABUGANJ", "Bakerganj": "BAKERGANJ", "Banari Para": "BANARIPARA", "Gaurnadi": "GOURANADI",
         "Hizla": "HIZLA", "Barisal Sadar (Kotwali)": "BARISHAL-S", "Mehendiganj": "MEHENDIGANJ", "Muladi": "MULADI", "Wazirpur": "UZIRPUR"}
n = lambda x: int(float(x or 0))
out = {}
for r in csv.DictReader(open("data/population/hdx/bgd_admpop_adm3_2022.csv", encoding="utf-8-sig")):
    if r["ADM2_PCODE"] in DISTRICT_PCODES:
        out[NAMES.get(r["ADM3_NAME"], r["ADM3_NAME"].upper())] = {"pop": n(r["T_TL"]), "female": n(r["F_TL"]), "male": n(r["M_TL"]),
                                                                   "age5_14": n(r["T_05_09"]) + n(r["T_10_14"]), "pcode": r["ADM3_PCODE"]}
json.dump({"year": 2022, "source": "BBS Population and Housing Census 2022 figures as published on HDX (cod-ps-bgd)", "upazilas": out},
          open("site/data/population.json", "w"), indent=0)
print(len(out), "upazilas, total", sum(v["pop"] for v in out.values())); print({k: v["pop"] for k, v in out.items()})
