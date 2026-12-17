"""Barishal district (id 540): road list from RSDMS + road geometry from LGED GIS portal."""
import json, time, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
DIST = 540
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.loads(urllib.request.urlopen(req, timeout=180).read().decode("utf-8", "replace"))

upz = get(f"https://rsdms.lged.gov.bd/LandingPage/GetUpazilaByDistrict?id={DIST}")
json.dump(upz, open("data/barishal_upazilas.json", "w"), indent=1)
roads = []
for u in upz:
    r = get(f"https://rsdms.lged.gov.bd/LandingPage/GetRoadList?districtID={DIST}&upazilaID={u['id']}")
    for x in r: x["UPAZILAID"] = u["id"]
    roads += r; print(u["text"], len(r), flush=True); time.sleep(1.5)
json.dump(roads, open("data/barishal_roads.json", "w"), ensure_ascii=False, indent=0)
print("roads", len(roads))

base = "https://gis.lged.gov.bd/GeoServerGateway/ows?"
feats = []
for u in upz:
    q = urllib.parse.urlencode({"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "outputFormat": "application/json",
                                "srsName": "EPSG:4326", "typeNames": "vd_rdl_segment", "cql_filter": f"upazila_id={u['id']}"})
    g = get(base + q)
    print("geom", u["text"], len(g["features"]), g.get("totalFeatures"), flush=True)
    feats += g["features"]; time.sleep(1.5)
json.dump({"type": "FeatureCollection", "features": feats}, open("data/barishal_road_segments.geojson", "w"))
print("segments", len(feats))
