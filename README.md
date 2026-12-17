# Government Works Tracker · Barishal

An interactive, mobile-friendly map of public works in Barishal district, Bangladesh: tenders, contract awards and contract records from LGED, Roads and Highways, the Water Development Board, Education and Health Engineering, DPHE, the city corporation, pourashavas, upazila parishads and the zila parishad, with annual procurement plans, LGED road geometry, LGED facility layers and 2022 population.

The site is the `site/` folder: a static page (MapLibre GL, OpenFreeMap tiles) that reads JSON from `site/data/`. It is published to GitHub Pages by `.github/workflows/pages.yml`.

## Sources
- e-GP, the national e-procurement system: https://www.eprocure.gov.bd (tenders, awards, eCMS contract records, annual procurement plans)
- LGED road database (RSDMS) and GIS portal (road geometry, schools, health, markets, shelters)
- Boundaries and 2022 population: Bangladesh Bureau of Statistics via HDX (CC BY-IGO)

All data is compiled from public pages and may contain errors from the sources or from matching. Check the linked e-GP page before relying on any figure. See `SCRAPING_FINDINGS.md` for methods, quirks and known gaps.

## Updating
```bash
python3 scrapers/update.py        # new tenders, awards, contract status; rebuilds site/data
git add -A && git commit -m "Data update" && git push
```
Python 3 standard library only. Requests are sent one at a time with pauses, and cached pages are reused.

## Running locally
```bash
python3 -m http.server 8642 --directory site
```
