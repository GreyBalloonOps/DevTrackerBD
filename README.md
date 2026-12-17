# Government Works Tracker · Barishal

An interactive, mobile-friendly map of public works in Barishal district, Bangladesh: tenders, contract awards and contract records from LGED, Roads and Highways, the Water Development Board, Education and Health Engineering, DPHE, the city corporation, pourashavas, upazila parishads and the zila parishad, with annual procurement plans, LGED road geometry, LGED facility layers and 2022 population.

The site is the `site/` folder: a static page (MapLibre GL, OpenFreeMap tiles) that reads JSON from `site/data/`. It is published to GitHub Pages by `.github/workflows/pages.yml`.

## Sources
- e-GP, the national e-procurement system: https://www.eprocure.gov.bd (tenders, awards, eCMS contract records, annual procurement plans)
- LGED road database (RSDMS) and GIS portal (road geometry, schools, health, markets, shelters)
- Boundaries and 2022 population: Bangladesh Bureau of Statistics via HDX (CC BY-IGO)

All data is compiled from public pages and may contain errors from the sources or from matching. Check the linked e-GP page before relying on any figure. See `SCRAPING_FINDINGS.md` for methods, quirks and known gaps.

## Red flags
`scrapers/build_flags.py` tags works with warning signs used in procurement monitoring (single bid, many awards to one contractor from one office on one day, a contractor holding 25%+ of an office's contract value, price over twice or under half the planned estimate, a work on its third tender or later, a plan package awarded again) and lists plan packages that were never tendered. Re-tenders are linked from e-GP's own re-tender record where it exists and by matching office, plan package and title otherwise (`tracker/retender.py`); each work's detail card links to its earlier and later attempts. The site shows them under the ⚑ Red flags chip, in each work's detail card and in Insights. They are leads to check, not findings; each has innocent explanations.

## Inflation-adjusted values and unit costs
The ⇅ Inflation-adjusted chip shows every contract value in the prices of the latest fiscal year (FY 2025-26), so works from different years can be compared. Values are scaled by the national consumer price index of the fiscal year (July to June) of award: `data/price_index.json`, from the IMF World Economic Outlook, which takes it from the Bangladesh Bureau of Statistics. `tracker/prices.py` does the conversion; the national database stores it as `value_current_bdt`. The CPI tracks consumer prices, not construction costs, which can move differently.

Unit costs compare works with each other: taka per km of road or per metre of bridge, always inflation-adjusted, set against similar works (same kind of job and agency). Lengths are read from tender titles by `tracker/unitcost.py` (chainage ranges for roads, stated lengths for bridges); about 60% of priced road and bridge works have one. They appear in each work's detail card and in an Insights card.

## Contractor profiles
Tapping a contractor's name (in a work's detail card, in search results via the Insights list, or under "Who gets the work") opens a profile above their works: number and value of works, years active, value by year, main office and its share of their works, where and what they build, share of tenders won with no other bidder against the rate for all contractors, works won after failed tender rounds, most contracts held at once, late completions, terminations and red flags. The Insights list can be sorted by value, works, joint-venture contracts, single-bid share, share from one office and re-tender wins. A contractor is every work awarded under the same name once capitals, "M/S" and punctuation are removed; a name seen with several e-GP registration numbers is marked, and joint ventures are listed under their own name.

Joint ventures are split into partners from the name ("A - B (JV)"). A partner is linked to a contractor only when its full name is exactly that contractor's; abbreviated names ("MSE-MYT (JV)") stay unlinked, so about half of joint ventures link to at least one partner. A firm's profile then shows its joint-venture contracts (count and total value, kept apart from its own total because partners' shares are not published), the partners it works with most, and links to each joint venture; a joint venture's profile lists its partners. The Insights list has a "Joint ventures" order that ranks firms by the joint-venture contracts they are part of. `site/contractors.js` computes all of it in the browser from `works.json`. As with red flags, these are leads to check, not findings.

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
