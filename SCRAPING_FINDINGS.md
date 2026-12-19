# LGED Tracker: scraping test results (15 Dec 2026)

All tests were read-only requests to public pages, no login.

## The working chain

tender (e-GP) → Road ID → road details (RSDMS) → road line with coordinates (GIS portal)

Verified end to end with tender 1387005 (Road ID 419814061, Muradnagar, Cumilla).

## Sources

### 1. e-GP tender search: works
- `POST https://www.eprocure.gov.bd/TenderDetailsServlet`
- Form data: `funName=AllTenders&keyword=LGED&pageNo=1&size=10&homeWSearch=homeWSearch&approve=false&h=t`
- Returns HTML table rows; hidden input `totalPages` was 1303 (10 per page, about 13,000 tenders).
- Each row: tender ID, reference no. and date, status, description (often with Road ID, upazila, district), procuring office, method, closing dates.
- In a 60-tender sample, 54 had a 9-digit number that looks like a Road ID.
- Detail page: `https://www.eprocure.gov.bd/resources/common/ViewTender.jsp?id=<tenderId>&h=t`
  gives budget type, source of funds, project code/name, package description, re-tender ID.
- `robots.txt` returns 401, so there is no published crawl policy. Keep requests slow.
- Not tested yet: contract award pages (contractor name, contract value).

### 2. RSDMS road database: works, JSON
- `GET https://rsdms.lged.gov.bd/LandingPage/GetRoadList?districtID=480&upazilaID=48005` (499 roads for Muradnagar)
- `GET .../LandingPage/GetRoadList?roadCode=419814061` (single road)
- `GET .../LandingPage/GetUpazilaByDistrict?id=480`, `GetDistrictByDivision?id=<divisionId>`
- `GET .../LandingPage/GetSummaryTable?divisionID=&districtID=&upazilaID=&rdTypeCode=` (national totals)
- Also present, not tested: `GetGrowthCenterMarketList`.
- Fields: district, upazila, road type, road code, name, length, surface breakdown, bridge/culvert count, gaps.

### 3. LGED GIS portal: works, GeoJSON with coordinates
- `GET https://gis.lged.gov.bd/GeoServerGateway/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&outputFormat=application/json&srsName=EPSG:4326&typeNames=vd_rdl_segment&cql_filter=rd_code='419814061'`
- Layer list: `GET https://gis.lged.gov.bd/Project/GetPublicMapInfo?publicId=published-map`
  Useful layers: `vd_rdl_segment` (LGED roads, has `rd_code`), `adb` (admin boundaries), `hq`, `gc` (growth centers), `sb` (rural markets), `cs` (cyclone shelters), `dpe` (institutions).
- `GET https://gis.lged.gov.bd/LgedProject/GetProject?districtId=361&upazilaIds=36101` returns LGED project codes and names for an area.
- GIS and RSDMS use the same district/upazila IDs (Barishal 540, Cumilla 480, Dhaka 361).

### 4. lged.gov.bd: little use
- `https://www.lged.gov.bd` has a broken TLS certificate; `https://lged.gov.bd` (no www) works.
- `/pages/projects` exists but shows "no data found".
- `/pages/tenders` and `/pages/notices` exist (not explored).

### 5. Not reachable or login-only
- `mapgis.lged.gov.bd`, `gissurvey.lged.gov.bd`: no response.
- `pmis.lged.gov.bd`, `rubims.lged.gov.bd`: login pages.
- `oldweb.lged.gov.bd/ProjectHome.aspx`: server error.

## Barishal district run (15 Dec 2026)
- Scripts: `scrapers/egp_tenders.py`, `scrapers/barishal_roads.py`, `scrapers/join_barishal.py`.
- e-GP accepts `size=100` (131 pages, about 11 s per page). Keyword LGED gave 13,000 rows, 11,063 unique tender IDs.
- Barishal: 5,125 roads (RSDMS), 3,858 line segments covering 2,553 of those roads (GIS), 178 tenders.
- Tender locations: 129 on road lines, 40 at upazila level, 9 at district level.
- The keyword search is incomplete (it only found 178 Barishal tenders). Use search by procuring office instead (below).

## e-GP search by procuring office (the complete route)
- LGED's department ID on e-GP is 5 (found by walking `GET /getDataForTree?id=<deptId>&showPrNd=false`: ministry 3 → division 4 → LGED 5).
- Office list: `POST /ComboServlet` with `departmentId=5&funName=officeCombo` → 1,348 LGED offices (saved in `data/egp_lged_offices.json`).
- Tenders per office: `POST /TenderDetailsServlet` with
  `funName=AllTenders&viewType=&departmentId=5&office=<officeId>&procMethod=0&tenderId=0&pageNo=1&size=100&h=t` (other fields empty).
  Run again with `viewType=Live` to be sure live tenders are included.
- Script: `scrapers/egp_by_office.py`. Barishal district = 22 offices → 2,446 unique tenders, 2013 to 2026.
- Join result (`data/barishal_tenders.geojson`): 1,061 on road lines, 1,304 at upazila level, 81 at district level.
- Parser note: status text can contain a hyphen ("Re-Tendered").

## e-GP awards and contracts (15 Dec 2026)
- Award search: `POST /AdvSearchNOAServlet`. It returns nothing unless `stateName` is a single space and `isFrame=0` (the page's defaults). Use `officeId=<id>&departmentId=5&pageNo=1&size=100`, other fields empty, and omit `cpvCode`.
  Rows: tender ID, title, advertised date, office and method, district, award date, contractor, value in crore BDT, link to the award detail page.
- Award detail: `GET /resources/common/ViewAwardedContracts.jsp?pkgLotId=<id>&tenderid=<id>`: project name and code, budget and funds, development partner, package no., signing and expected completion dates, exact contract price, contractor ID and address, beneficial owners, works location.
- Contract records: `POST /AdvSearcheCMSServlet` with `action=geteCMSList&officeId=<id>&departmentId=5&statusTab=eTenders&workStatus=All&pageNo=1&size=100`: contractor, company ID, contract no., amount, start and end dates, work status (Completed/Ongoing).
- Barishal: 4,848 awards, 1,880 contract records. 2,868 awarded tenders do not appear in the public tender list (they are mostly limited-method tenders, and `ViewTender.jsp` has no public page for them). Union = 5,314 works.
- A few eCMS contract amounts look mis-keyed; the join prefers award values and flags `value_mismatch`.
- Scripts: `scrapers/egp_awards.py`, `scrapers/egp_award_details.py`, `scrapers/egp_details.py` (un-awarded tenders only), `scrapers/join_barishal.py`.
- After detail pages (4,848 award pages + 608 tender pages, 0 failed): 5,314 Barishal works, 66 named projects, 4,433 works with a project name.
  Locations: 2,313 on road lines, 2,975 at upazila level, 26 at district level (district-wide maintenance and material supply).

## Map site
- `site/index.html` (single page, MapLibre + OpenFreeMap tiles) reads `site/data/works.json` and `site/data/lines.geojson`.
- Rebuild data: `python3 scrapers/join_barishal.py && python3 scrapers/build_site_data.py`.
- Preview: `python3 -m http.server 8642 --directory site`, then open http://localhost:8642.

## Other LGD agencies and DPHE (16 Dec 2026)
- Every agency under the Local Government Division has its own e-GP department ID (list in `data/egp_lgd_agencies.json`, 909 agencies; LGD itself is 4, LGED 5, DPHE 25). The tender, award and contract searches take `departmentId` + `office` the same way as for LGED.
- Barishal targets: `data/barishal_lgd_targets.json` (city corporation, zila parishad, 10 upazila parishads, 6 pourashavas, DPHE's Barishal offices).
- Script: `scrapers/egp_agency.py` (tenders + awards + contracts for any office list). Detail scrapers now take file arguments:
  `python3 scrapers/egp_award_details.py data/barishal_lgd_awards.json data/barishal_lgd_award_details.json`
  `python3 scrapers/egp_details.py data/barishal_lgd_tenders.json data/barishal_lgd_awards.json data/barishal_lgd_tender_details.json`
- Result: 1,824 more works (DPHE 742, upazila parishads 477, pourashavas 276, zila parishad 226, city corporation 103). Barishal total 7,138 works, about 5,681 crore BDT.
- Some titles include `[Latitude: .. Longitude: ..]`; the join uses these as exact sites (701 works, `location_precision = "site"`).
- Non-LGED works have no Road IDs, so nearly all sit at upazila or district level.

## Insights view (16 Dec 2026)
- `site/insights.js` computes everything in the browser from `works.json`, for whatever filters are active.
- Award detail pages have two layouts. The older one uses "Proposed Date of Contract Start/Completion", "No. of Tenders/Proposals Sold/Received", "Tenders/Proposals Responsive" and "Name of Supplier/Contractor/Consultant"; dates may be dd/mm/yyyy. The parser now reads both.
- New fields in `works.json`: `ex` planned completion, `ps` planned start, `br` bids received, `bs` bids responsive, `m` method code, `cid` contractor ID, `d` district.
- Delay signals: ongoing past planned date; completed with eCMS end date more than 30 days after planned date; awarded and over a year past planned date with no completion record (mostly missing records).

## Boundaries (16 Dec 2026)
- Source: HDX "Bangladesh - Subnational Administrative Boundaries" (BBS, CC BY-IGO), https://data.humdata.org/dataset/cod-ab-bgd. GeoJSON zip, 25 MB; layers admin0 to admin3 (64 districts, 507 upazila-level units).
- Kept in `data/boundaries/hdx/` (admin2 and admin3 only). `scrapers/build_boundaries.py` writes `site/data/areas.geojson` (Barishal upazilas, 50 KB) and `data/boundaries/districts_simplified.geojson` (all 64 districts, 427 KB).
- HDX upazila names differ from LGED's (Gaurnadi/GOURANADI, Hijla/HIZLA, Ujirpur/UZIRPUR); the name map is in the script. Barishal City Corporation is a separate HDX unit and is merged into BARISHAL-S.

## Facility layers (16 Dec 2026)
- `scrapers/gis_facilities.py` pulls LGED GIS layers by `upazila_id IN (...)`: dpe (primary-level institutions), hc (health), cc (community clinics), gc (growth centres), sb (rural markets), cs (cyclone shelters), as_ (Asrayan), hq, pof (general infrastructure). Raw files in `data/facilities/`.
- `scrapers/build_facilities.py` writes `site/data/facilities.json` (2,823 points for Barishal). `site/facilities.js` adds the Layers panel and the Insights table.
- Type codes (from the portal's map config): 105 police station, 120 family welfare centre, 130 post office, 210 college, 215 high school, 220 primary school, 225 madrasa. Code 110 in the health layer has no published name; treated as hospital / health complex. pof codes 305, 405, 510, 125, 335 have no published name and are skipped.
- Quirks: schools carry no names; `abasan` is empty for Barishal; Babuganj shows 0 high schools and 23 colleges, Barishal Sadar 0 colleges, which looks like a coding error in the source.

## Population (16 Dec 2026)
- Source: HDX "Bangladesh - Subnational Population Statistics" (cod-ps-bgd), 2022, BBS figures published by UNFPA / US Census Bureau, CC BY-IGO. CSVs for admin 0 to 3 with sex and 5-year age bands; 544 upazila-level rows; national total 165,650,475.
- Files: `data/population/hdx/bgd_admpop_adm{2,3}_2022.csv`. `scrapers/build_population.py` writes `site/data/population.json` (Barishal: 10 upazilas, 2,192,962 people).
- Its pcodes (BD100602...) differ from the boundary file's (BGD.001...), so the join is by name. Names differ from both LGED and the boundary file (Banari Para, Gaurnadi, Wazirpur, Barisal Sadar (Kotwali)); map is in the script.
- Not verified against BBS's own published tables. Adjusted census totals published later are higher than the enumerated count.
- Site: per-person toggle in Insights regional bars, in the Totals map legend, and "per 10,000 people" in the facilities table.

## Education, Health Engineering, Roads and Highways, Water Development Board (17 Dec 2026)
- Department IDs: EED 138, HED 141, RHD 10, BWDB 7. Offices added to `data/barishal_lgd_targets.json`; same `scrapers/egp_agency.py` run.
- Raw counts (tenders / awards / contracts): EED Barishal district 732 / 1,738 / 463; HED Barishal division 302 / 618 / 15; RHD Barisal Road Division 583 / 482 / 31, Barisal Circle 123 / 85 / 0, Barisal Zone 195 / 134 / 0, Ferry Division 1,250 / 1,118 / 173; BWDB Barishal WD Division 627 / 644 / 7, Mechanical WD Division 89 / 118 / 8. Circle, zone and mechanical-circle offices of EED, HED and BWDB returned nothing.
- Division, zone and circle offices cover several districts; a work is kept only when its text names Barishal district or one of its upazilas and no other district. 668 works dropped this way in total.
- After merge: 12,314 works, 11,144 crore. RHD 1,938 works (1,085 crore, mostly district-level location); BWDB 832 works (2,969 crore, mostly river protection, upazila-level).
- RHD Ferry Division (1,240 works, 58 crore) is mostly fuel, spare parts and ferry overhauls, not construction. Kept, type "other".

## Annual Procurement Plans (17 Dec 2026)
- Endpoint: POST `/SearchServlet` (action=Search) per office and financial year, size 100. `/SearchAPPServlet` only lists offices, not packages. Scraper `scrapers/egp_app.py`, cache `data/raw/app/`, output `data/barishal_app_packages.json`.
- 15,259 package listings from 63 offices, FY 2012-13 to 2026-27. After dropping revised duplicates (same office, package number and year) 14,943; after dropping multi-district offices' packages placed elsewhere 14,164.
- `scrapers/link_app.py` links works to packages by office + package number (11,189), else APP ID + 4 shared title words (1,034); 91 of 12,314 works unmatched. Output `data/barishal_app_links.json`; site field `es` (estimate) and `pf` (plan year).
- `scrapers/analyse_app.py` prints the plan-versus-reality figures:
  - Contract price / estimate, median 0.95 (n 10,813). 3,498 contracts at exactly 0.95 and 630 at exactly 0.90. Limited tenders (LTM) cluster at 0.95; open tenders (OTM) at 0.90 for LGED, BWDB, DPHE, EED. RHD open tenders have a median of 0.79, a sign of real price competition.
  - 71 contracts are over twice their estimate; the extreme ones (e.g. 90x) look like estimate entry errors in the plan.
  - Finished years: 1,628 of 11,974 packages never found as tenders (785 crore). Most are quotation (RFQ) and direct (DPM) purchases, which often never appear in the public lists. Open and limited packages only: 1,151 of 11,135 (10%), 738 crore. Largest: an RHD 42.6 crore road package (2018-19) and BWDB Charbaria river protection packages (2017-18) that may have been retendered under new package numbers. Leads, not conclusions.
  - Method changes: 138 packages planned as LTM were tendered as OTM.
  - FY 2026-27: 755 packages, 567 crore planned; 398 (131 crore) not tendered yet.

## Incremental updates (17 Dec 2026)
- `python3 scrapers/update.py` refreshes every tracked office. Tender and award (NOA) lists are sorted newest first, so it stops at the first page with nothing unseen; the live list is read in full; contract (eCMS) lists are not sorted, so they are read in full, only for offices with awards. Offices that never used e-GP cost one request.
- Then fetches detail pages for new records only, and rebuilds `data/barishal_tenders.geojson` and the site data. Flags: `--lists-only`, `--no-build`.
- Fresh list pages: `data/raw/update/<date>/` (a same-day rerun resumes). Change log: `data/updates/<date>.json` (new tenders, awards, contracts; tender status changes; contract status / end-date changes).
- First run: 282 requests, about 11 minutes, no changes (lists had been scraped a day or two before). A full list rescrape would be about 580 requests plus every detail page.
- The full list scrapers (`egp_by_office.py`, `egp_awards.py`, `egp_agency.py`) now refuse to run once `data/updates/` exists, because their cached lists are older than the merged data. To rebuild from scratch, clear their list caches and pass `--rebuild`.
- Plans: rerun `egp_app.py` (clear `data/raw/app/` for the current year first), then `link_app.py` and `build_site_data.py`.

## National pipeline (17 Dec 2026)
- `tracker/` is the national version of the pipeline. Everything goes into one SQLite database, `data/tracker.sqlite` (not in git). Collection is by procuring office; each work is placed in a district and upazila afterwards.
- `data/places.json` (from `scrapers/build_places.py`): 64 districts and 507 upazila-level units with BBS codes, centroids, bounding boxes and 2022 population. 482 units have a population figure; city corporations and upazilas created after the census coding do not (the census lists city thanas instead). District population is complete.
- Place names: `tracker/places.py` compares names through a canonical key (ganj/gonj, j/z, ou/au, ee/i, doubled letters), then a consonant skeleton within one district, then `data/place_aliases.json` for the rest (Wazirpur = Ujirpur, Zianagar = Indurkani, Swarupkathi = Nesarabad).
- Steps: `python3 -m tracker.import_legacy` (once, loads the Barishal files), `tracker.registry` (office lists per agency, home district guessed from the name), `tracker.roads` (LGED roads and lines per district), `tracker.collect` (lists, detail pages, plans; also the incremental update), `tracker.build_works` (join, place, link plans, contractor keys, red flags).
- Checked against the first pipeline: 12,322 of its 12,326 Barishal works land in Barishal with identical title, value, dates, contractor, type and status. Upazila differs for about 350 works, mostly because the new matcher reads more spellings (Ujirpur, Mahendigonj) and takes the place named first in the title.
- Offices covering several districts (zones, circles, divisions, project directors): a work is placed in a district when its text states one ("... in Barishal District"), or names only one, or else by the first upazila named. A bare district name is often a union or village (Nazirpur, Chandpur, Magura), so stated districts take priority. 506 works the first pipeline dropped are now placed in the five neighbouring districts; 167 stay unplaced.
- Contractors: e-GP uses the registered name, so no tenderer ID appears under two spellings in Barishal. The opposite happens: 69 names carry several IDs (different firms with the same name, or re-registrations). A name seen with one ID takes it; names with several are left apart. Only about a third of works carry an ID.
- RSDMS groups districts under division ids 1 to 8 (`GetDistrictByDivision?id=5` is Chattogram division).
- A tender with several awarded lots keeps only the last listed award as its work (same as the first pipeline). All lots are in the `awards` table.

## Values in today's prices (17 Dec 2026)
- `data/price_index.json`: Bangladesh CPI (all items, period average) by fiscal year, FY 2007-08 to FY 2025-26, from the IMF World Economic Outlook, October 2026 edition (source: BBS; base FY 2021-22). The IMF labels a fiscal year by the year it ends in and marks FY 2025-26 as an estimate. Update the file when a new edition comes out (subject code PCPI, country BGD) and set `base` to the latest year.
- A work's fiscal year comes from its award date, or its publication date when there is no award. Factor = index of the base year / index of that year: 2.41 for FY 2012-13, 1.69 for FY 2018-19, 1.31 for FY 2022-23. Works dated after the base year keep their value.
- Barishal: 11,147 crore as signed is 15,538 crore in FY 2025-26 prices.
- Site: the ⇅ chip scales contract values and plan estimates together, so price-to-estimate ratios and red flags do not change. Database: `works.value_current_bdt` and `works.price_factor`.
- Limits: the CPI is a consumer basket, not a construction cost index; LGED's schedule of rates or a BBS building-materials index would be closer for works, if a usable series can be found. Multi-year contracts are all priced at their award year.

## Unit costs (17 Dec 2026)
- `tracker/unitcost.py` reads a length from the title: for roads the chainage ranges added up ("Ch. 00m - 1945m", "& 1000m - 3100m", RHD's "10+750 km to 11+350 km"); for bridges the stated lengths ("45.00m long RCC Girder Bridge"). Culvert openings ("4.00m x 4.00m") and supply contracts are skipped. Work type from the first matching word: new (construction, improvement, widening, replacement), rehab, maint.
- Barishal: 1,764 road works and 435 bridge works get a length (about 60% of priced ones); 369 look like packages of several works (`qm`) and are kept out of the outlier list.
- Medians in FY 2025-26 prices: LGED road improvement 1.18 crore per km (middle half 0.91 to 1.44, 911 works), rehabilitation 70 lakh, maintenance 41 lakh; RHD road construction 6.4 crore per km (17 works); LGED new bridges 14.5 lakh per metre (141 works), bridge repair 3.1 lakh per metre.
- Site fields: `q` amount, `qu` unit (km or m), `wt` work type. Database: `quantity`, `quantity_unit`, `work_type`, `unit_cost_current_bdt`.
- Limits: titles are free text; width, surface (BC, RCC, HBB), structures included and site conditions are not controlled for. A high unit cost is a reason to read the tender, not a finding.

## Site data from the national database (17 Dec 2026)
- `python3 -m tracker.export_site --division Barishal --out preview/site` copies the page from `site/` and writes one data folder per district (`data/<district>/works.json`, lines, flags, population, areas, facilities) plus `data/districts.js`, the list for the page's district picker.
- The page reads `data/districts.js`. In the repository it is a stub (`null`), so the live site keeps reading the single Barishal files in `site/data/`. With a list, the page shows a picker and loads `data/<slug>/`; `?d=<slug>` selects a district and switching reloads the page.
- Upazila names in exported data are the gazetteer's (Gaurnadi, Barishal Sadar (Kotwali)), not LGED's upper-case ones. Works not placed in one district are left out. Facility points exist only for Barishal. Upazila shapes need the HDX boundary file.
- `preview/` is not in git.

## Pilot complete and division view (18 Dec 2026)
- The Barishal division pilot finished at 16:14 on 18 Dec 2026: all 321 offices (lists, detail pages, plans), 49,224 works in the database, 47,683 placed in the division, 47,678 crore as signed. About 28 pages a minute throughout; one network drop (01:00) and one e-GP 502, both recovered.
- `python3 -m tracker.export_site --division Barishal --out site` writes one data folder, `site/data/barishal-division/`, with every district's works (`d` on each work), `districts` and `upazilaDistrict` lists, and `level: "division"`. The page then shows a district picker; with no district picked, Insights groups by district, and tapping a district row filters to it.

## Procurement rules checked against the data (18 Dec 2026)
- Limited tendering, works: Public Procurement Act 2006, section 19(1A) (added by Act 36 of 2010): official estimate stated, tenders more than 5% below or above it rejected; section 49(1)(a) proviso (Act 65 of 2009, value limit from Act 36 of 2010): ties may be decided by lottery. Data: 46 to 91% of limited-tender contracts each year since 2015 are at exactly 95% of the plan estimate (73% after 28 Sep 2025). No limited-tender works contract exceeds 3 crore in any year (largest about 2.88 crore, 95% of 3 crore); none exceeded 2 crore before 2017.
- Open tendering, national works: 10% band around the official estimate from a 2016 amendment of PPR 2008 (date from secondary sources, not yet checked in the gazette). Data: contracts at exactly 90% of the plan estimate are 0 to 4% for tenders published to the end of 2016, 30% in the first quarter of 2017, about 16% to Sep 2025, then 2% for tenders from 28 Sep 2025, when PPR 2025 removed the band (81% now below 90%, median 0.873).
- Not explained by limited tendering: "many awards on one day" (61% open tenders) and "dominant contractor" (82% open tenders).
- Publication: e-GP lists awards far below PPR 2025's Tk 10 lakh publication threshold (49% of 2026 awards are under 10 lakh), so the threshold does not hide awards from the tracker.
- The tracker compares prices with the annual plan's estimate, not the official estimate at tender time (not published). Half of open-tender contracts 2017 to 2025 are below 90% of the plan estimate, which the band would not allow against the official estimate, so plan-based price flags are weak signals.
- Bid counts: e-GP's new award layout (tenders under PPR 2025, from Oct 2025, all awards from May 2026) has no tenders sold/received/responsive. BPPA's website publishes some contract award pages that still carry them (e.g. bangla.bppa.gov.bd/contract-award-details/contract-awards-15419.html, a Jan 2026 tender: 9 sold, 5 received); coverage not yet measured.

## Rule-aware flags and beneficial owners (18 Dec 2026)
- Background and sources: `DUE_DILIGENCE.md`. Rule regimes and the checks that depend on them: `tracker/rules.py`, used by both pipelines.
- Price bands: LTM works within 5% of a published estimate (since 2009); OTM national works within 10% for tenders invited from 1 Dec 2016 (the Act is dated Aug 2016, but exact-90% awards start with December 2016 invitations in this data) until 27 Sep 2025; World Bank and ADB financed packages exempt. Regime is decided by publication (invitation) date.
- `hi` / `lo` now only fire where no band applied (124 in the division). Inside a band the same ratio becomes the data note `pe` (258): the plan estimate cannot have been the official estimate.
- New flags: `esb` one responsive bid of several (1,841 in the division); `lw` lottery wins above chance (22). `sd` no longer counts limited tenders (1,514, down from 2,438).
- Lottery test: per office and fiscal year, expected wins for a contractor that entered every LTM lottery = sum of 1 / responsive tenders (received when responsive is missing). Flag when P(at least that many wins) < 0.001 and wins >= 3. About 300 contractor-office-years are tested in the division, so about 0.3 false positives are expected. Bid counts that are too low only make the test more lenient.
- Data note `nb`: awarded OTM/LTM with no bid count on the award page (4,197 in the division, nearly all 2026). The new award layout has no bid count fields at all.
- New `works` columns: `nature`, `notes`, `lottery` ("wins,expected,p"). Site fields: `nt` notes, `lw` [wins, expected, p], `na` (G/S/P for non-works; works have none), `bo` number of beneficial owners declared.
- Beneficial owners: the award page block "Beneficial Ownership Information" (firm name, then S. No., Name, Designation, Beneficial Ownership (%), Country; listed companies add an "Others (Each Holding < 10%)" row, skipped). `python3 -m tracker.owners` re-reads saved pages (no downloads): 5,061 of 40,789 pages have one, 4,724 of them 2026 awards; 2,142 firms. Most firms are sole proprietorships (one owner).
- Firms declaring two or more of the same owners: 18, all joint ventures and their own partners (e.g. an abbreviated "MECL- GGEL JV" and its partner firm). Useful later for linking abbreviated JV names; no hidden common ownership between separate firms found yet. One shared name is not used: common names would give false links.
- The browser preview cannot start a server inside Documents (macOS blocks it); run `python3 -m http.server 8642 --directory site` from a terminal and attach.

## BPPA citizen portal (18 Dec 2026)
- `tracker/portal.py`. API base `https://citizen.bppa.gov.bd/api/cz-egp/public/`, JSON, no login. Office ids are e-GP's. POST `tender/search` and `contract/search` with the body in the script; one request per office covers every financial year (rows per page 5000). This Mac's Python (LibreSSL 2.8) cannot do the TLS 1.3 the server needs, so requests go through curl with certificate checks on.
- Synced from e-GP by a nightly job that last ran on 20 Jul 2026 (`/public/last-update-status`). Nothing newer is there.
- Checked against the tracker (LGED Barishal, office 278): `estcost` equals the annual-plan estimate for 388 of 394 tenders, so it is not the official estimate. `tender/completion` dates are planned dates (some are after the sync date). No per-tender bid counts anywhere (`bidsummary` is a district card; `topbids` and `noa/search` return 404). Contract rows have no tender id; `contractSignDt` is about 12 days before e-GP's award date and `noaacceptdt` about the same as it, so the meaning of e-GP's dates is still open.
- Collected offices (333): 51,924 portal tenders and 47,893 contracts. All but 296 of 40,400 tracker awards before July 2026 have a portal contract. Contracts link to tenders by office + package number + price (39,364), then office + package number (7,353), then the tender id in the contract's OCDS release, `/public/ocds/<noaIssueId>` (826 of the 1,176 left; one request each). After linking, 11 of 40,400 tracker awards before July 2026 have no portal contract.
- 3,798 portal tenders are unknown to the tracker: 3,290 limited tenders and 508 quotation (RFQ) purchases. e-GP gives them no public page ("This tender is not exists or You are un-authorized"). Some have a portal contract that e-GP's public award search never lists; the rest are rounds that ended without a contract.
- In `works`: `portal` = 2 for records known only from the portal, 1 where the portal supplies an award for a tender e-GP still shows as "Being processed". A portal tender with no contract is `egp_status` "No public record" (counted as a failed round for re-tender links) when its estimated publication date is more than three months before the sync, else "Unknown". Publication dates of portal-only tenders are estimated from the nearest e-GP tender id (`publish_est`). Data notes `pt` and `pa`.
- Result of the rebuild (19 Dec 2026), Barishal division: 51,846 works (was 47,476), 48,891 crore (was 45,348).
  - 4,370 works known only from the portal (`pt`): 3,450 with a contract (771 crore) that e-GP's award search does not list, 858 rounds with no contract ("No public record"), 65 too recent to tell.
  - 3,256 works (2,784 crore) whose tender e-GP still lists as "Being processed", some since 2013, now carry the portal's contract (`pa`). Two checked by hand: the portal's per-tender record (`/public/tender/<id>`) names the same firm and amount, and e-GP's award search returns nothing.
  - Re-tender links: 377 flagged on attempt 3+ (was 319); "awarded again" 37 (was 4), because earlier rounds now have their contracts. One checked: the portal has two contracts for one school building (July and October 2019).
  - Division file 40.6 MB, 7.1 MB gzipped (was 6.3 MB).
- Project offices with no home district (718 active): three tests of 20, 20 and 22 offices (random, project directors, names suggesting coastal or southern work) found 8 small contracts in Barishal division in total. These offices mostly buy for their own headquarters; field works are tendered by district and upazila offices, which are already collected. e-GP agrees for the two offices checked (CEIP-1: 1 award; CCRIP: none). A full scan (`python3 -m tracker.portal --scan Barishal`, about 80 minutes) is not worth it for this division. Results stay in `portal_office_places`.

## RHD works on RHD road stretches (19 Dec 2026)
- Source tables from the RHD GIS session (`docs/rhd_gis.md`): `rhd_work_roads` gives, per tender, the RHD road and chainage read from the title and the stretch cut from RHD's GIS, with a confidence level.
- `tracker/build_works.py` `place_rhd()`: an RHD work with a high- or medium-confidence row that has a stretch gets `precision = 'rhd_road'` and a point at the middle of its longest stretch. Works with coordinates in the title (`site`) keep them; low-confidence and road-only rows never move a work. Upazila: the one named in the title, else the one whose box holds the point when it is in the same district.
- Result: 2,229 works moved onto a stretch, 833 from district level and 1,396 from upazila level (all offices; 4,217 lines in the Barishal division export, was 2,660).
- Data note `rc` (262 works): placed on one of the 28 roads whose two RHD line layers count chainage from different origins, so the stretch may be at the other end of the road.
- Export (`tracker/export_site.py`): the stretches go into `lines.geojson` (5 decimals, repeats dropped, Douglas-Peucker at about 5 m; point chainages are not drawn, the work's own dot marks them). Each work also gets `rr`: [road no., name, from km, to km, confidence letter] for every matched row, shown in the detail card's Road row; low-confidence rows are labelled as not used for the map.
- Sizes, Barishal division: works.json 41.8 MB (7.2 MB gzipped), lines.geojson 4.0 MB (0.9 MB gzipped), was 41.6 MB and 3.3 MB.

## New agencies, batch 1 (19 Dec 2026)
- e-GP department ids, from the department tree under each ministry (`/getDataForTree?id=<ministry>`; ministry ids from the citizen portal's `/public/ministries`): PWD 21, WZPDCL 88, REB 13, BPDB 18, PGCB (Power Grid Bangladesh PLC) 24, Bangladesh Railway 163, Bridge Authority 23, BIWTA 171, HBRI 1040, Payra Port Authority 323. Railway and HBRI have no office covering Barishal division.
- `python3 -m tracker.registry --agencies 1 --division Barishal` registers only offices placed in the division (`EXPANSION`, `FIXED` placement overrides for power-plant and sales "Divisions" that work in one place, `WHOLE` for Payra Port's offices, all in Kalapara). 58 offices.
- Collected with `tracker.collect --offices` (1,995 requests, 72 minutes) and `tracker.portal --offices`: 1,797 works. BIWTA 721 (375 known only from the portal, mostly limited tenders), BPDB 401, Payra Port Authority 271, PGCB 240, WZPDCL 159, Bridge Authority 5.
- 149 works are not placed: regional offices whose titles name no district (PGCB Grid Maintenance Division Barishal 89, BIWTA Barisal Division 42 and others). They stay off the map under the existing rule.
- Goods (`tracker/rules.py` `is_goods`): anything e-GP files as goods or services, plus works whose title starts with supply or purchase without installing or building anything (also applies to the existing agencies: about 470 works such as bitumen and spare-part supplies). Goods get type "other", no unit cost, and `na` on the site; competition and price flags still apply. 668 of the 1,633 batch 1 works in the export are goods.
- Portal linking reuses saved OCDS records on every run (a run without `--link` had dropped them).
- Division file: works.json 42.9 MB (7.4 MB gzipped). Batches 2 and 3 would pass the 45 MB limit: the file needs splitting or trimming first.

## Assets and LGED bridges on the map; RHD styling (19 Dec 2026)
- `data/asset_aliases.json` (hand-checked from `docs/asset_survey.md`): 35 ghats, 19 large bridges, 2 river ports, 10 power plants, with OSM points (© OpenStreetMap contributors, ODbL, extract of 17 Dec 2026; Barishal GT from WRI, approximate), title spellings, the word that must follow a name, closed ferries (Bekutia; Lebukhali, shown at the Payra Bridge) and OSM quirks (Boroitala is mapped as Boroikhali).
- `tracker/assets_place.py`, run by `build_works.py` after the RHD stretches:
  - a title counts only when the asset is its subject; a name followed by "to", "via", "road" or "from Ch", or preceded by "on"/"from", is a landmark (the end of a road) and is skipped. Titles mentioning a workshop are skipped (vessel overhauls done away from the ghat).
  - the work must be in the asset's district, except for RHD ferry offices (note `ax`); `af` marks a spelling far from the OSM name, `ac` a ferry that no longer runs.
  - offices that sit at an asset place all their works there (`asset_office`): the Bhola 225 MW plant and Barisal GT station offices, Payra Port Authority, BIWTA's Barisal river port office.
  - LGED bridges and culverts ("… Bridge on <road> at Ch. 1250 m", one road ID, one chainage): cut on the road's LGED segments by chainage share (`lged_bridge`). Segments with chainage exist for Barishal district only (`road_segments`, from `data/barishal_road_segments.geojson`); `tracker/roads.py` now stores them whenever the LGED GIS answers (it returned 503 on 19 Dec).
- Spot check of 20 random asset matches (one per asset): 18 at the asset; 2 were ferry-engine overhauls at the workshop, now excluded.
- Result (all offices): 891 works at a named asset (445 from district, 389 from upazila, 57 from an RHD stretch), 339 at their office's asset (155 from district, 184 from upazila), 385 LGED bridges at their chainage (from the middle of the road line). 304 bridge titles have no single chainage, 22 a chainage off the line; 3,254 are on roads without segments yet.
- Map: RHD stretches amber with a white casing above the LGED lines (`r` on their features in `lines.geojson`); RHD's network as a faint layer under the works (`rhd_network.geojson`, about 30 m simplification, 108 KB) with road-number labels from zoom 10.5; a legend; placement and data notes in English and Bangla.
- Sizes: works.json 43.1 MB (7.5 MB gzipped), lines.geojson 3.5 MB, rhd_network.geojson 0.1 MB.

## Site data split by district (19 Dec 2026)
- `works.json` in a data folder is now an index: projects, upazilas, prices, a count per district and `parts`, the file of each district's works (`works-<district>.json`). Project numbers index the index's list.
- The page loads every district file in parallel by default. A link with `&dist=<District>` loads that district first, shows it, and loads the rest in the background. Choosing a district in the picker loads it if needed. Caches built from the works (contractor and joint-venture indexes, area centres, unit costs) are reset when more works arrive. Each file is fetched with the version query and retried once; a district that still fails is left out rather than blanking the page.
- Barishal division: largest district file 11.5 MB (Barishal), index 39 KB; the files add up to the same 43 MB as before, so each stays far below GitHub's limit as batches 2 and 3 arrive.
- Python's local http.server occasionally breaks one of six parallel downloads (ERR_CONTENT_LENGTH_MISMATCH); GitHub Pages does not. The retry covers it.

## Agency batch 2: BREB and its Palli Bidyut Samitis (19 Dec 2026)
- 14 offices (e-GP department 13): six PBSs, the Barisal Zone superintending engineer (office 1011, covers nine districts including Bagerhat, Gopalganj, Madaripur and Shariatpur), three SOD/SPD offices and two project directors. Collected with `tracker.collect --offices` (1,946 requests, 70 minutes) and `tracker.portal --offices`, then `--link`: 2,219 works, 1,916 of them in the division.
- Most REB works are line construction ("Construction of 22.2 km new OHD line under … PBS"), filed as works; 244 are filed as goods. Line works get type "other" and no unit cost.
- Multi-district offices: a PBS named in the title ("… area of Patuakhali PBS") now decides the district before the location field, which for Barisal Zone holds only the office's own town. Barisal Zone works with no place fell from 299 to 8 (transport contracts for the whole zone, and one spelling, "Jalakati PBS", that the gazetteer does not know). No other office changed.
- Fixed in passing: the river keyword `khal` (canal) matched inside "Patuakhali", so about 1,500 works whose title names the district first were typed as river works (LGED 272, RHD 283, Education Engineering 160, REB 440 and others). It now needs a whole word. About 570 more Patuakhali road works get a unit cost.
- Barishal division after batch 2: 55,395 works, largest district file 11.5 MB, 48 MB in all.

## Agency batch 3: Public Works Department (19 Dec 2026)
- 8 offices (e-GP department 21): one PWD division per district, plus Barisal PWD Circle and Zone (several districts; the Zone has no tenders). Collected in two stretches with `tracker.collect --minutes 180 --offices …` (7,809 requests, 4 h 40 min), then `tracker.portal --offices` and `--link`: 9,471 works, 9,466 in the division; 1,935 known only from the portal (mostly limited tenders and quotations). 225 are filed as goods.
- Most PWD titles name a town but no upazila, so 7,786 works sit at the district centre.
- Building keywords widened for PWD's work: named blocks (academic, administrative, planetarium and similar; "Uni-Block" paving and CC blocks are not buildings), quarters (not "head quarter"), residences, bungalows, circuit houses, jails, courts, barracks, hostels, auditoriums and theatres. About 2,600 works across agencies became "building", 1,968 of them from "other"; spot checks of each move were right apart from rare titles that name a residence next to a tube well.
- Barishal division after batch 3: 64,861 works, largest district file 13.5 MB, 54 MB in all.
