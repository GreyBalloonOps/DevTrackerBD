"""Facility layers (schools, health, markets, shelters...) for one district from LGED's GIS portal (WFS).
Output: data/facilities/<layer>.geojson"""
import json, time, urllib.parse, urllib.request
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
DIST = 540
LAYERS = ["dpe", "hc", "cc", "gc", "sb", "cs", "abasan", "as_", "hq", "pof"]
upz = [u["id"] for u in json.load(open("data/barishal_upazilas.json"))]
base = "https://gis.lged.gov.bd/GeoServerGateway/ows?"
for layer in LAYERS:
    q = urllib.parse.urlencode({"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "outputFormat": "application/json",
                                "srsName": "EPSG:4326", "typeNames": layer, "cql_filter": "upazila_id IN (" + ",".join(map(str, upz)) + ")"})
    try:
        g = json.loads(urllib.request.urlopen(urllib.request.Request(base + q, headers={"User-Agent": UA}), timeout=180).read().decode("utf-8", "replace"))
    except Exception as e:
        print(layer, "FAILED", e); continue
    json.dump(g, open(f"data/facilities/{layer}.geojson", "w"), ensure_ascii=False)
    f = g["features"]
    print(layer, len(f), "| sample:", {k: v for k, v in (f[0]["properties"] if f else {}).items() if v not in (None, "")}, flush=True)
    time.sleep(2)
