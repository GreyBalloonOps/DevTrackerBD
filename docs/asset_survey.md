# Asset survey: open data for placing works on physical assets (Barishal division)

Survey of 19 December 2026 (asset survey session, server group D). Findings are leads to check, not conclusions. Nothing
here is on the site or in the database. Code: `tracker/assets.py`. Raw and derived files: `data/raw/assets/` (gitignored).

## Short answer

| Asset type | In open data for the division? | Title matching | Recommendation | Helps (expansion queue) |
|---|---|---|---|---|
| Power plants | Yes: all 10 OSM plants named, with capacity and fuel; the known large plants are present | Not testable yet (no power-sector works in the database) | **Wire in** once BPDB works are collected; a hand-made list of about 10 plants is enough | A4 BPDB, A5 PGCB |
| Grid substations (132 kV and up) | Partly: 19 OSM substations, 10 named, 8 with voltage | Not testable yet | **Worth it with more work**: hand-check the list against PGCB's published substation list, then match by town name | A5 PGCB, A2 WZPDCL (33/11 kV not mapped) |
| High-voltage lines and towers | Yes: 630 km of `power=line`, 45 of 49 ways with voltage (400, 230, 132 kV); 1,963 towers | Not testable yet; titles name lines by end points ("Barishal–Bhola 230 kV") and 8 OSM lines carry such names | **Worth it with more work**: match by end-point towns and voltage | A5 PGCB |
| Distribution lines and poles | No: 1 minor line, 11 poles, 12 transformers in the whole division | — | **Not usable** | A2 WZPDCL, A3 BREB/PBS stay at upazila level |
| Large bridges (≥200 m) | Yes: every large bridge I could name is present; most carry their own name and the RHD road number | 18 distinct bridges matched as the subject of a work | **Wire in** for named bridges, together with RHD road number | A7 Bridge Authority, RHD |
| Small bridges and culverts | Mapped but anonymous: 2,061 bridge ways, only 140 (7%) with their own name | Low: 66 works matched as subject out of 4,426 bridge titles | **Not usable by name.** Better route: LGED road ID + chainage (see leads) | LGED, local councils |
| Railway lines and stations | None in the division (no line, no station, no proposed line mapped) | — | **Not usable**; place Railway project works at district or upazila | A6 Bangladesh Railway |
| Ferry ghats, launch terminals | Yes: 158 ferry terminals (89 named), 76 ferry routes, 58 other named ghat points | Best result: 456 works matched as subject to 36 ghats, 304 of them now placed only at district level | **Wire in**, with a hand-checked alias list for the about 40 ghats | RHD ferry, A8 BIWTA, Zilla Parishads |
| River ports | 2 (Barisal River Port, Payra Port 1st Terminal) | Not testable (no BIWTA works yet) | **Wire in** as a hand-made list (BIWTA ports are few and well known) | A8 BIWTA |
| Embankments, polders | Sparse: 133 features, 319 km, none in Barishal or Jhalokati districts | Not tried (BWDB titles use polder numbers, not names) | **Not usable from OSM**; BWDB polder outlines are the source to look for | BWDB |
| Sluice gates | 27 features, mostly unnamed | 0 of 388 named sluices found | **Not usable** | BWDB |

## 1. Sources

| Source | URL | Licence and attribution | Data date | Format, size | Used? |
|---|---|---|---|---|---|
| OpenStreetMap, Geofabrik extract for Bangladesh | `https://download.geofabrik.de/asia/bangladesh-latest.osm.pbf` (redirects to `/asia/bangladesh/…`) | ODbL 1.0. Attribution "© OpenStreetMap contributors"; derived databases must stay ODbL (share-alike) | File modified 18 Dec 2026 00:04 GMT, data up to about 21 h earlier. MD5 `39b92b7f52eb507308c4cde3788f992c` matches Geofabrik's | `.osm.pbf`, 340 MB (356,367,150 bytes) | Yes: main source |
| Geofabrik free shapefile | `…/bangladesh-latest-free.shp.zip` | ODbL 1.0 | same day | 977 MB | No: its layers have no power features, and bridges are only a flag on roads. The `.pbf` was smaller and complete |
| WRI Global Power Plant Database v1.3.0 | `https://datasets.wri.org/datasets/global-power-plant-database` (download redirects to WRI's storage on `ckan-prod-storage.s3.amazonaws.com`) | CC BY 4.0. Citation: Global Energy Observatory, Google, KTH Royal Institute of Technology in Stockholm, Enipedia, World Resources Institute. 2019. Global Power Plant Database | Release June 2021; Bangladesh data from BPDB reports about 2018–19 | zip 4.2 MB (CSV 12 MB) | Yes, for comparison |
| Global Energy Monitor, Global Integrated Power Tracker | `https://globalenergymonitor.org/projects/global-integrated-power-tracker/` | Page asks for the citation "Global Integrated Power Tracker, Global Energy Monitor, September 2026 release." | September 2026 release | Download goes through a form script (`gem-download-form.bundle.js` on `api.globalenergymonitor.org`) | **No**: download needs a form; not filled in, per the lane rules |
| HDX (including HOT OpenStreetMap exports for Bangladesh) | `https://data.humdata.org/` | (varies; HOT exports are ODbL) | — | — | **No**: every request gets an AWS WAF bot challenge (HTTP 202, `x-amzn-waf-action: challenge`, empty body). I did not try to get around it. The HOT exports are cut from the same OSM data, so the Geofabrik file covers them |

Note on the WRI download: the link on `datasets.wri.org` redirects to a signed link on WRI's own S3 storage. I treated that
as part of the whole-file download from `datasets.wri.org`. The control session may want to note that host on the board.

## 2. How the OSM data was read

No GIS tools are installed, so `tracker/assets.py` has a small stdlib-only `.osm.pbf` reader (zlib plus a hand-written
protobuf decoder) running on 8 processes. It takes 44 s for the whole country. It keeps nodes, ways and relations
tagged `power=*`, `railway=*`, `bridge=*` / `man_made=bridge`, `amenity=ferry_terminal`, `route=ferry`, piers, jetties,
docks, ports, `man_made=dyke|embankment`, `waterway=dam|weir|sluice_gate|lock_gate`, and named points whose name contains
ghat, ঘাট, launch, ferry, kheya or terminal. It then clips them to Barishal division. District and upazila come from the
same HDX admin-3 polygon (`bgd_admin3.geojson` in the main checkout), or else from `data/boundaries/districts_simplified.geojson`.
A line is assigned to the district holding most of its length inside the division.

Pass counts: 45,550 tagged nodes, 34,137 ways and 27 relations nationally, giving 4,798 features in the division.

## 3. Counts for Barishal division (OSM, 17 Dec 2026)

| Type | Total | Barguna | Barishal | Bhola | Jhalokati | Patuakhali | Pirojpur | Named | km in division |
|---|---|---|---|---|---|---|---|---|---|
| Bridge (ways and areas) | 2,061 | 365 | 490 | 175 | 120 | 634 | 277 | 421 (20%); own bridge name 140 (7%) | 110 |
| HV tower / portal | 1,963 | 269 | 755 | 85 | 378 | 400 | 76 | 1 | — |
| Ferry terminal | 158 | 20 | 56 | 11 | 13 | 23 | 35 | 89 (56%) | — |
| Embankment / dyke | 133 | 55 | 0 | 9 | 0 | 63 | 6 | 60 (45%) | 319 |
| Generator (units inside plants) | 123 | 0 | 3 | 103 | 4 | 13 | 0 | 0 | — |
| Pier, jetty, dock | 95 | 13 | 29 | 7 | 15 | 15 | 16 | 10 (11%) | 10 |
| Ferry route | 76 | 4 | 29 | 4 | 9 | 11 | 19 | 16 (21%) | 1,042 |
| Other named ghat point | 58 | 10 | 6 | 19 | 0 | 21 | 2 | 58 | — |
| HV line or cable | 49 | 7 | 10 | 1 | 4 | 24 | 3 | 8 (16%) | 630 |
| Sluice, lock gate, weir, dam | 27 | 13 | 1 | 1 | 0 | 12 | 0 | 16 (59%, mostly just "Sluice Gate") | — |
| Substation | 19 | 3 | 4 | 4 | 0 | 7 | 1 | 10 (53%) | — |
| Transformer | 12 | 0 | 1 | 6 | 0 | 5 | 0 | 0 | — |
| Pole | 11 | 1 | 0 | 0 | 0 | 10 | 0 | 1 | — |
| Power plant | 10 | 2 | 0 | 4 | 1 | 3 | 0 | 10 (100%) | — |
| Port | 2 | 0 | 1 | 0 | 0 | 1 | 0 | 2 | — |
| Distribution (minor) line | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0.1 |
| Railway line or station | 0 | | | | | | | | 0 |

Completeness signals:
- **Power lines**: 45 of 49 line ways have a voltage (18 at 400 kV, 9 at 230 kV, 11 at 132 kV, 6 at 11 kV); almost none have an operator. Named lines include Barisal–Bhola (230 kV), Barisal–Gopalganj (230 kV), Barisal–Patuakhali, Barisal–Bhandaria and Bhandaria–Bagerhat (132 kV).
- **Substations**: 8 of 19 have a voltage; none has an operator; 9 have no name. 33/11 kV distribution substations (WZPDCL, PBS) are essentially absent.
- **Plants**: 4 of 10 have an operator; 9 have a capacity.
- **Bridges**: most named bridges carry the road's name, not their own. 182 bridges carry an RHD road number (46 N, 49 R, 87 Z). Four "bridges" over 2 km are tagging errors (for example an 8.3 km "Agarpur Road Bridge" in Babuganj).
- **Ferry terminals**: 17 of the named ones have only a Bengali name; the matcher romanises them roughly.
- **Railway**: none. No line, station, or proposed Bhanga–Barishal–Payra alignment is mapped in the division; the only railway tag is one level crossing in Patuakhali, probably a mistake.

### Checked against what I know independently

| Check | Result |
|---|---|
| Payra 1,320 MW coal plant (Kalapara) | Present, 1,244 MW tag, coal, outline |
| Patuakhali 1,320 MW (RPCL–NORINCO, Kalapara) | Present, as "Patuakhali power station", no capacity |
| Barishal 350 MW coal (Taltali, Barguna) | Present |
| Bhola gas plants (BPDB, Nutan Bidyut 220 MW, Aggreko rental) | Present, plus 103 generator units |
| Summit Barisal 110 MW, United Payra 150 MW | Present |
| WRI database | Only 3 plants in the division (Barishal GT 40 MW, Bhola CCPP 227 MW, Summit 110 MW); no Payra, Patuakhali or Barishal coal plants. **Out of date; OSM is better** |
| Payra (Lebukhali) Bridge, Shaheed Abdur Rab Serniabat (Dapdapia) Bridge, Bekutia Bridge, Gabkhan Bridge, Patuakhali Bridge, Khairabad Bridge, Major M.A. Jalil (Shikarpur) Bridge, Kalizira Bridge | All present with their own names |
| Andharmanik, Sonatola, Khaprabhanga bridges (Dhaka–Kuakata highway R881, Kalapara) | Three R881 bridges of 891, 431 and 416 m are in Kalapara and are probably these three, but they carry only the highway's name. **Not verified** |
| Payra Port | First terminal mapped as `landuse=port` |
| No railway in the division | Consistent: nothing mapped |

**What I could not verify**: the full list of PGCB grid substations and lines in the division (PGCB's own list was not
in my lane); how many LGED bridges exist (LGED gives counts per road, not locations, and those counts were not compared);
whether the OSM ferry terminals are still in use (several RHD ferries have been replaced by bridges since 2021);
GEM's plant list (download form); and anything on HDX (bot challenge).

## 4. Title matching test

Method (`python3 -I tracker/assets.py match`): for each Barishal work whose title has a kind word (bridge or setu; ghat,
launch ghat, ferry ghat or kheya; sluice or regulator; sub-station or power plant), take up to three words before the
kind word and drop generic words ("RCC", "girder", "different", "Baily", directions and so on). Compare the result with
OSM names of the right asset types in the same district:
- exact canonical key first, using the gazetteer's spelling rules;
- else a close spelling (difflib ratio ≥ 0.86, or the same consonant skeleton of 4 or more letters), marked `fuzzy`;
- for bridges, only OSM names that are the bridge's own (contain bridge, setu, সেতু, ব্রিজ, pool, or `bridge:name`);
- titles of the RHD ferry sub-divisions search the whole division, marked `other-district`, because those offices file every ghat under their own district.

Each mention is also classed by **role**:
- *subject*: the work is at the asset, as in "repair of pontoon at Goma Ferry Ghat";
- *landmark*: the asset only names one end of a road or stretch, as in "Gabkhan Bridge–Guaton Bazar Road at Ch. 8300m" or "from Ch. 15+389 (Subidkhali Bridge)". Placing such a work at the asset would be wrong.

Database read-only, 52,054 Barishal works.

| Kind | Titles with the kind word | Name found in title | Matched as subject | Matched as landmark | Distinct assets matched (subject) |
|---|---|---|---|---|---|
| Bridge | 4,426 | 1,509 (34%) | 66 (1.5% of titles) | 68 | 18 |
| Ghat (ferry, launch, kheya) | 3,160 | 2,069 (65%) | 456 (14%) | 112 | 36 |
| Sluice / regulator | 550 | 388 | 0 | 0 | 0 |
| Substation / power plant | 47 | 3 | 0 | 0 | 0 |

By agency (all matches, subject and landmark):

| Agency group | Bridge titles: matched (subject) | Ghat titles: matched (subject) |
|---|---|---|
| LGED | 3,151: 50 (8) | 1,348: 101 (18) |
| RHD | 476: 69 (49) | 1,236: 434 (408) |
| BWDB | 35: 0 | 301: 14 (13) |
| Local councils (Zilla and Upazila Parishads, Paurashavas, City Corporation) | 758: 15 (9) | 267: 19 (17) |

Placement gain: of the 456 subject ghat matches, 304 works are now placed at district level and 118 at upazila level.
Of the 66 subject bridge matches, 16 are at district level and 23 at upazila level; 26 are already on an RHD stretch.

Power titles: the database has no power-sector agency yet. The 1,290 "electrification" titles are building wiring
(Education Engineering, Health Engineering), and 44 of the 47 "sub-station" titles are 150–1,000 kVA building
substations at colleges, hospitals and pump houses, not grid assets. **Power matching could not be tested** and has to
be retried after the collector adds BPDB, PGCB and WZPDCL.

### Spot checks by hand

Sample 1: 25 random matches of any role and confidence, seed 19 in `match --sample`.
- 8 correct: the work is at that asset.
- 6 at the right town's riverfront, but OSM's point may be a different ghat, such as the launch ghat when the title says ferry ghat.
- 11 wrong for placement: the asset only named one end of the road the work was on.
- The role tag flagged 9 of those 11 as *landmark*. After the role rule was widened, the other 2 ("…Gabkhan Bridge Guaton Bazar via Sekher Hat Road", "(Fatiker Kheya Ghat) from Ch") would also be caught, at least the first.

Sample 2: 20 random *subject* matches, one per distinct (asset, title name) pair so that the many ferry repair works at one ghat do not dominate.

| Result | Count | Examples |
|---|---|---|
| Correct asset, work at it | 8 | Bekutia Bridge toll operation, Dapdapia Bridge railing paint, Subidkhali Bridge slope protection, Goma and Payra Kunjo ferry ghat pontoon repairs, Ilisha Launch Ghat yard, Major M.A. Jalil Bridge approach |
| Right crossing or riverfront; OSM point may be the other bank or a neighbouring ghat | 8 | Mirganj ferry ghat "Muladi end" matched to the Babuganj-side point; Golachipa, Banaripara and Patuakhali ferry ghats matched to launch terminals |
| Wrong | 3 | "Pairakunja Ferryghat" as the end of an RHD chainage stretch (should have been landmark); "Kathera" and "Bollessor" taken from list items that mention a different place |
| Unsure | 1 | "Jautha Bridge" on Z-8806 matched to "Jouta Bazar Songlogno Bridge": plausible, not confirmed |

So about 16 in 20 subject matches put the work within about 1–2 km of where it is; 3 in 20 are wrong. Fuzzy and
other-district matches were checked as distinct pairs: of about 60 pairs, the clearly wrong ones (Machua→"Mach ghat
bazar", Bondor→Bhandaria, hossen→"Hasan Stores") were removed by requiring a 4-letter skeleton and treating "bondor"
(port) as generic.

### Main failure reasons

1. **No asset name in the title** (bridges 66%, ghats 35%). Most LGED bridge titles read "Construction of 24 m Long RCC Girder Bridge on <road> at Ch. 3850 m, Road ID 504093002". The bridge is identified by road and chainage, not by name.
2. **The asset is a landmark, not the work site** (bridges 855 and ghats 884 titles with a name). Road names are built from end points ("X Kheya Ghat Road", "Gabkhan Bridge–Guaton Bazar Road").
3. **The name is not in OSM.** 1,375 bridge and 1,501 ghat mentions with a name found nothing. Small bridges and kheya ghats are mostly unnamed in OSM (only 7% of bridges have their own name). Several RHD ferries no longer run and their ghats are not mapped: Lebukhali (replaced by the Payra Bridge) accounts for 74 RHD ferry titles under four spellings. Bekutia (replaced by a bridge in 2022) is still mapped and matched, so its older works are placed correctly, but the ghat point may disappear from OSM. Others, such as Nehalganj, Satpakia, Lakhipasha, Kachua–Betagi and Baburhat, are not mapped.
4. **Spelling and script.** Golachipa/Golacipa/Galachipa, Boroitala/Boritala/Boroitola, and Bengali-only OSM names. The rough romaniser keeps the inherent vowel ("আমতলী" becomes "amatali"), so the consonant-skeleton fallback is needed.
5. **The office's district is not the asset's district.** RHD's Barishal and Patuakhali ferry sub-divisions file ghats in Pirojpur and Barguna under their own district. Fixed with a division-wide search for those titles only.
6. **Generic words taken as names**, such as "different ferry ghats" (146 titles), "Slab", "Baily" and "Structure".
7. **Several ghats or bridges in one title** ("Repair of Muribari Sluice … Harta Sluice … Choychalia Sluice"). The matcher takes the first that matches; a multi-asset work needs more than one point or stays at upazila level.

## 5. Recommendations by asset type

- **Ferry and launch ghats: wire in** after one more step. The 36–44 ghats that matched should be hand-checked into a small alias table (asset id, OSM point, spellings), with ferries that have stopped running noted (Lebukhali, Bekutia). Use only *subject* matches. Keep the `fuzzy` and `other-district` labels as data notes. This moves about 300 RHD ferry-division works from district level to a point. It would also serve BIWTA (A8) launch-terminal and pontoon works and Zilla Parishad ghat leases, once collected.
- **Named large bridges: wire in**, also through an alias table: about 20 bridges, including the three R881 bridges once their names are confirmed. For RHD, combining the OSM bridge's road number (182 bridges have one) with chainage from `tracker/rhd_match.py` is a stronger route than names. Helps Bridge Authority (A7) and RHD.
- **Power plants: wire in** as a hand-made list from OSM (10 plants, all named; WRI is out of date) when BPDB (A4) works arrive. Expect titles like "Bhola 225 MW CCPP" or "Payra"; matching by plant name plus upazila should be easy, and can only be measured then.
- **Grid substations and HV lines: worth it with more work** for PGCB (A5). The OSM lines are good (630 km, voltages present), but 9 of 19 substations are unnamed and 33/11 kV ones are missing. Before wiring in, compare with PGCB's published substation list (a source outside group D, so the control session would need to add it). Match line works by end-point towns and voltage.
- **Distribution lines, poles and PBS networks: not usable.** WZPDCL (A2) and BREB/PBS (A3) works should stay at upazila level, or office level where the office is known.
- **Railway: not usable.** Nothing is mapped. Bangladesh Railway (A6) project works for the Bhanga–Barishal–Payra line can only be placed by district or upazila until an alignment is published.
- **River ports: wire in** as a hand-made list: Barisal River Port and Payra Port are mapped; other BIWTA launch terminals are covered by the ghat table.
- **Small bridges and culverts: not usable by name.** See the lead below.
- **Embankments, polders, sluices: not usable from OSM.** BWDB titles use polder numbers and kilometre chainage; a BWDB polder dataset would be needed (HDX may have one, but it could not be reached).

## 6. Leads for other lanes (not acted on)

- **LGED bridges by road and chainage** (collector's lane). 3,328 of 4,535 Barishal bridge titles contain a road ID and a chainage, but only 941 of those works are placed on a road line. Cutting the LGED road line at the chainage, as `rhd_match.py` does for RHD, would place far more bridges than any name matching. The nearest OSM bridge within about 50 m could then confirm the point and give a length check.
- **HDX is behind a bot challenge** for scripted downloads. If the HOT exports or a BWDB polder file are wanted, the user can download them in a browser and drop them into a new folder under `data/raw/assets/`.
- **OSM tagging errors** (roads tagged as bridges over 2 km; "Boroikhali Ferry Terminal" whose Bengali name is Boroitala) are worth reporting upstream to OSM, but that is outside this project.

## 7. Reproduce

```
python3 -I tracker/assets.py fetch https://download.geofabrik.de/asia/bangladesh/bangladesh-latest.osm.pbf geofabrik-YYYYMMDD
python3 -I tracker/assets.py extract "$PWD/data/raw/assets/geofabrik-YYYYMMDD/bangladesh-latest.osm.pbf"   # 45 s, 8 processes
python3 -I tracker/assets.py count
python3 -I tracker/assets.py show power_plant            # or substation, hv_line, bridge, ferry_terminal …
python3 -I tracker/assets.py match --sample 25           # writes data/raw/assets/derived/matches.tsv and misses.tsv
```

`TRACKER_DB` and `TRACKER_ADM3` override the database and admin-3 paths; both default to the main checkout. The database
is opened read-only.
