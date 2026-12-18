# Government Works Tracker · Barishal division

Live site: https://greyballoonops.github.io/DevTrackerBD/

An interactive, mobile-friendly map of public works in Barishal division, Bangladesh (six districts: Barguna, Barishal, Bhola, Jhalokati, Patuakhali, Pirojpur): tenders, contract awards and contract records from LGED, Roads and Highways, the Water Development Board, Education and Health Engineering, DPHE, the city corporation, pourashavas, upazila parishads and zila parishads, with annual procurement plans, LGED road geometry, LGED facility layers and 2022 population. Other divisions are not collected yet.

The site is the `site/` folder: a static page (MapLibre GL, OpenFreeMap tiles) that reads JSON from `site/data/`. It is published to GitHub Pages by `.github/workflows/pages.yml`.

## Sources
- e-GP, the national e-procurement system: https://www.eprocure.gov.bd (tenders, awards, eCMS contract records, annual procurement plans)
- BPPA citizen portal, a copy of e-GP's records: https://citizen.bppa.gov.bd (limited tenders e-GP shows no public page for, and contracts its award search does not list; `tracker/portal.py`). Its last copy is from 20 July 2026. Works known only from it, or whose award comes from it, carry a data note and link to the portal.
- LGED road database (RSDMS) and GIS portal (road geometry, schools, health, markets, shelters)
- Roads and Highways Department GIS: https://gis.rhd.gov.bd (RHD road lines with chainage, read only; `tracker/rhd_gis.py`). RHD works are placed on the stretch of road their tender title names (`tracker/rhd_match.py`, method and limits in `docs/rhd_gis.md`). The server states no licence.
- OpenStreetMap (© OpenStreetMap contributors, ODbL), Geofabrik extract: ferry and launch ghats, large bridges, river ports and power plants, used to place works whose title is about the asset itself (`data/asset_aliases.json`, hand-checked; `tracker/assets_place.py`; survey in `docs/asset_survey.md`).
- Boundaries and 2022 population: Bangladesh Bureau of Statistics via HDX (CC BY-IGO)

All data is compiled from public pages and may contain errors from the sources or from matching. Check the linked e-GP page before relying on any figure. See `SCRAPING_FINDINGS.md` for methods, quirks and known gaps.

## Red flags
Flags are set in `tracker/build_works.py` (national database) and `scrapers/build_flags.py` (first pipeline); checks that depend on the procurement rules in force are in `tracker/rules.py`. They tag works with warning signs used in procurement monitoring:
- single bid on an open or limited tender, and "one responsive bid" (several tenders, all but one rejected);
- a contractor winning more limited-tender lotteries at one office in one year than a fair draw allows, even assuming it entered every one (probability under 1 in 1,000);
- 5+ awards to one contractor from one office on one day (open tenders only: limited-tender lotteries are drawn in batches);
- a contractor holding 25%+ of an office's contract value;
- price over twice or under half the plan estimate, only where no legal price band applied;
- a work on its third tender or later, and a plan package awarded again; plan packages never tendered are listed separately.

The rules matter because prices are fixed by law much of the time: limited tenders for works must be within 5% of a published estimate, with ties drawn by lottery (Public Procurement Act 2006, section 32(1)(a)(iii), since 2009), and open tenders for national works had to be within 10% from December 2016 until the Public Procurement Rules 2025 took effect on 28 September 2025. So prices at exactly 95% or 90% of the estimate are expected, not suspicious, and a price far from the plan estimate inside those periods means the plan figure was not the official estimate. Those cases are shown as a data note, not a flag. A second data note marks awards whose e-GP page shows no bid count (nearly all 2026 awards), which therefore cannot be checked for single bids.

Re-tenders are linked from e-GP's own re-tender record where it exists and by matching office, plan package and title otherwise (`tracker/retender.py`); each work's detail card links to its earlier and later attempts. The site shows flags under the ⚑ Red flags chip, in each work's detail card and in Insights. They are leads to check, not findings; each has innocent explanations. `DUE_DILIGENCE.md` sets the tracker against the law, published research and other public datasets.

## Beneficial owners
Award pages under the Public Procurement Rules 2025 list the winning firm's beneficial owners (nearly every 2026 award). `tracker/owners.py` reads them from the saved pages into the local database. Owner names are personal data and are not exported; the site shows only how many owners were declared and links to the e-GP page.

## Inflation-adjusted values and unit costs
The ⇅ Inflation-adjusted chip shows every contract value in the prices of the latest fiscal year (FY 2025-26), so works from different years can be compared. Values are scaled by the national consumer price index of the fiscal year (July to June) of award: `data/price_index.json`, from the IMF World Economic Outlook, which takes it from the Bangladesh Bureau of Statistics. `tracker/prices.py` does the conversion; the national database stores it as `value_current_bdt`. The CPI tracks consumer prices, not construction costs, which can move differently.

Unit costs compare works with each other: taka per km of road or per metre of bridge, always inflation-adjusted, set against similar works (same kind of job and agency). Lengths are read from tender titles by `tracker/unitcost.py` (chainage ranges for roads, stated lengths for bridges); about 60% of priced road and bridge works have one. They appear in each work's detail card and in an Insights card.

## Contractor profiles
Tapping a contractor's name (in a work's detail card, in search results via the Insights list, or under "Who gets the work") opens a profile above their works: number and value of works, years active, value by year, main office and its share of their works, where and what they build, share of tenders won with no other bidder against the rate for all contractors, works won after failed tender rounds, most contracts held at once, late completions, terminations and red flags. The Insights list can be sorted by value, works, joint-venture contracts, single-bid share, share from one office and re-tender wins. A contractor is every work awarded under the same name once capitals, "M/S" and punctuation are removed; a name seen with several e-GP registration numbers is marked, and joint ventures are listed under their own name.

Joint ventures are split into partners from the name ("A - B (JV)"). A partner is linked to a contractor only when its full name is exactly that contractor's; abbreviated names ("MSE-MYT (JV)") stay unlinked, so about half of joint ventures link to at least one partner. A firm's profile then shows its joint-venture contracts (count and total value, kept apart from its own total because partners' shares are not published), the partners it works with most, and links to each joint venture; a joint venture's profile lists its partners. The Insights list has a "Joint ventures" order that ranks firms by the joint-venture contracts they are part of. `site/contractors.js` computes all of it in the browser from `works.json`. As with red flags, these are leads to check, not findings.

## Updating
The national database (`data/tracker.sqlite`, not in the repository) is built by the `tracker/` package. Each module's first lines list its options.
```bash
python3 -m tracker.collect --division Barishal --minutes 25    # new tenders, awards, contract records from e-GP
python3 -m tracker.build_works                                 # rebuild works, contractors and red flags
python3 -m tracker.check                                       # consistency checks
python3 -m tracker.export_site --division Barishal --out preview/site   # site files, written to a preview folder to check first
python3 -m tracker.backup                                      # compressed snapshot in data/backups/
```
Python 3 standard library only. Requests are sent one at a time with pauses, and cached pages are reused.

The `scrapers/` folder is the first pipeline (Barishal district only, JSON files in `data/`). It is kept for reference; `tracker/import_legacy.py` loaded its output into the database.

## Working on this project
Several Claude sessions work on the tracker in parallel. `CLAUDE.md` holds the rules they follow (one request stream per server, who may write to the database, who publishes) and `COORDINATION.md` is the board of who is doing what.

## Running locally
```bash
python3 -m http.server 8642 --directory site
```
