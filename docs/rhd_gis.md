# RHD GIS: road lines and matching of RHD works

Server: `https://gis.rhd.gov.bd/server/rest/services/Hosted` (ArcGIS Enterprise 11.1). Surveyed 18–19 December 2026.
Code: `tracker/rhd_gis.py` (collector), `tracker/rhd_match.py` (matcher). Raw responses: `data/raw/rhd/` (82 MB, gitignored).

Matches are leads to check, not established facts: a road number and a chainage in a tender title place the work on RHD's own map, but the title may be wrong and the line may be imperfect.

## 1. The server

- 79 Hosted services, all FeatureServers. The full service list is in `data/raw/rhd/hosted.json`. Metadata for the 25 services looked at is in `data/raw/rhd/survey.json`.
- **No licence or terms.** Every service and layer has an empty `copyrightText`, and the descriptions are empty or repeat the layer name.
- **One layer is publicly writable.** `Proj_Data/FeatureServer/0` ("Proj Data", 4 polygons) advertises `Create,Editing,Uploads,Query,Update,Delete,Sync,Extract`. All other layers surveyed offer `Query` or `Query,Sync`.
  - The collector sends GET requests only, and only for metadata (`?f=json`) or `/query`.
  - `fetch()` refuses any path naming an edit operation, so it cannot reach `applyEdits`, `addFeatures` or the like.
  - Proj_Data was read for metadata and a count only.
- **Coordinate system.** Storage is Web Mercator (EPSG:3857 / 102100), except Road_Category, which is stored in EPSG:4326. Everything was requested with `outSR=4326`.
- **No edit dates.** No layer reports `editingInfo` / `lastEditDate`. Dates come only from layer names (2022-23, 2024, 2025).
- **Paging and pace.** `maxRecordCount` is 2,000 on every layer. Paging used `resultOffset` plus `orderByFields=objectid`. Requests went one at a time, 1.5–2.5 s apart.

### Layers

Road lines (all collected):

| Service / layer | Features | M values | Main fields | Notes |
|---|---|---|---|---|
| `WAB_RHD_LRS_WFL1/8` RoadNetwork | 960 | **yes: chainage in km** | rd_nr, rd_category, maxchainage | RHD's linear referencing (LRS) routes. **Used for cutting.** Agrees with RHD's own chainage-referenced surveys (section 4) |
| `RHD_Road_Single_Line/0` "RHD All Road Single Line" | 977 | yes: chainage in km | rd_nr, roadname, road_category, roadlength, startofroa, endofroad, rmms_id, rmms_link | Source of names, lengths and RMMS ids. Its chainage origin differs from the LRS layer on 28 roads. Used for cutting only where the LRS layer has no stretch |
| `Highway_NRZ_wise/0–3` BBA / National / Regional / Zilla Highways | 6 / 226 / 242 / 989 | field present, values empty | rd_nr, road_name, zone, circle, division, road_id_rm, rmms_link | Pieces split by RHD zone, circle and division. Used for the `rhd_divisions` and `rhd_zones` lists |
| `Centerline/0` | 1,446 | yes | rd_nr, road_name, zone, circle, division, road_id_rmms | Used for division and zone lists only |
| `WAB_RHD_LRS_WFL1/3` Centerline | 1,436 | no | | Not collected; the same data as above without M values |
| `Route_for_Portal/0` | 1,221 | yes | rd_nr, maxchainag, rmms fields | Not collected; covered by the layers above |
| `Road_Category/0` | 5,385 | no | rd_nr, rd_class, lged | Not collected; network segments |
| `Road_Master_Plan_Alignment/0` | 352 | yes | rd_nr, road_name | Planned alignments; not collected |

Condition, roughness, traffic and works:

| Service / layer | Features | Collected | Main fields |
|---|---|---|---|
| `RoadCondition_2022_23_new/0` | 3,780 | yes (`condition_2022_23`) | roadno, start_chai, end_chaina, iriavge, road_condi, maint_ty_1, workname, npvcost, fcost__lak, aadt, year |
| `Roughness_2022_23/0` | 205,738 | **no** (over 50,000) | roadno, startchain, endchainag, interval, iri, road_condi |
| `ADT_2024/0` | 1,158 points | yes (`adt_2024`) | road_no, link__no, chainage, vehicle class counts, aadt |
| `TrafficData_2024_gdb/0` Traffic_AADT_2024 | 1,693 points | yes (`aadt_2024`) | road_no, link_no, chainage__, lat, long, class counts, total_adt |
| `Traffic_Loc_2024/0` | 1,698 points | no (the same locations as above) | |
| `ongoing2025/0` | 1,055 | yes (`ongoing_2025`) | roadno, startchain, endchainag, length, road_class |
| `Ongoing_Road_2022_23/0` | 2,370 | yes (`ongoing_2022_23`) | road_no, st_chain_1, end_chai_1, length_km |
| `PMP_ADP_Works_2025/0` ADP_All | 171 | yes (`adp_works_2025`) | road_no, road_name, start_chai, end_chaina, type |
| `PMP_ADP_Works_2025/1` PMP_All | 677 | yes (`pmp_works_2025`) | **package_no, contractor**, road_no, start_chai, end_chaina, work_type, work_statu |
| `Highway_info_from_field_2025/0` | 3,640 | yes (`highway_info_2025`) | roadno, startchain, end_chaina, lanes, widths, pavement type, right of way |
| `WAB_RHD_LRS_WFL1/7` Other_Roads | 564,834 | no | |

Other services seen but not used include: Accident_Report_2026, Axle_Load, Bridge_Culverts (only 25 bridges), Blackspots_Location, District, Upazila and Union boundaries, Tree plantation, and SASEC project layers.

## 2. Tables (written by `tracker/rhd_gis.py import`)

- **`rhd_roads`**: 1,001 roads, one row per road number.
  - Columns: rd_nr, name, category, length_km, start_of_road, end_of_road, rmms_id, rmms_link, lrs_max_chainage_km, rhd_divisions, rhd_zones, line_sources.
  - By class: 117 national, 160 regional, 724 zilla.
  - 15 roads that appear only in the LRS layer have no name.
- **`rhd_road_lines`**: one row per (rd_nr, source). `parts` is a JSON list of paths of `[lon, lat, M]` (M in km), or `[lon, lat]` where the source has no M values.
  - `lrs_network`: 957 roads, 956 with M values.
  - `single_line`: 971 roads, 964 with M values.
  - `nrz`: 976 roads, no M values.
- **`rhd_features`**: 14,544 survey features: (layer, fid, rd_nr, attrs JSON, Esri geometry JSON in WGS84).

Road numbers are normalised to `N8`, `R870`, `Z8033` (no hyphen, no leading zeros).

## 3. Matching (`tracker/rhd_match.py` → `rhd_work_roads`)

For each of the 7,456 works with `agency_type = 'Roads and Highways'`:

1. **Road numbers.**
   - Read from the title in the forms `N8`, `N-8`, `N 8`, `(Z-8033)`, `Z--5472` and `RoadZ-8806`; Bangla digits are converted.
   - A number counts only if the RHD GIS has that road. Seven titles name a number the GIS does not have.
2. **Road names**, only when the title has no usable number.
   - Each "Place-Place-Place Road" phrase is compared with the RHD road names, as sets of place tokens. Spelling is normalised: ganj/gonj, z/j, sh/s, Barisal/Barishal, and so on.
   - Only roads whose line enters the work's district are candidates.
   - A match needs at least two shared places and a Jaccard score of 0.5 or more.
3. **Chainage.** Four forms are read:
   - ranges: `10+750 km to 11+350 km`, `Ch.0+000 (…) to Ch.15+000 (…)`, `LRP014a Ch. 14+000 to LRP022a Ch. 22+300`, and metre ranges `Ch. 0000 to 0650 m`;
   - points: `Ch. 9+980`, `Ch.- 22775m`;
   - kilometre posts: `4th (p) & 5th (p) km`, `3rd km to 15th km`, `186h(p)`, where the nth km is chainage n−1 to n. Adjacent km posts are joined.
   - A km post that overlaps a precise chainage for the same road is dropped.
4. **Several roads in one title.** Each chainage goes to the road named right after it ("at Ch. x **of** … Road (Z-1)"), or else to the road named right before it ("(Z-1) at Ch. x").
5. **Cutting.**
   - The stretch is the part of the road line with M between from and to. It is cut on the LRS layer first, and on the single-line layer if the LRS layer has no M in that range.
   - A point chainage gives a Point.
   - No distance-along-line fallback was needed: every road with a number in a title has M values.
6. **Checks stored with each row.**
   - `in_district`: whether the stretch (or, for road-only rows, the road) enters the work's district polygon (`works.district`).
   - `in_upazila_box`: for works placed at upazila level, whether the stretch touches that upazila's bounding box. This is a box, not a polygon.

**Confidence levels**

- `high`: a precise range or point on a road named by number, alone in the title.
- `medium`: one of these:
  - a kilometre post;
  - a precise chainage when the title names several roads;
  - a road-only row, matched by number, with no chainage.
- `low`: any of these:
  - a name match;
  - a km post in a title with several roads;
  - a stretch that lies outside the work's district;
  - a chainage beyond the end of the line.

Columns of `rhd_work_roads`: tender_id, rd_nr, road_name, ch_from_km, ch_to_km, chainage_kind (range / point / kmpost / null), method, confidence, line_source, stretch_km, in_district, in_upazila_box, title_district, title_upazila, note, geometry (GeoJSON in WGS84; null for road-only rows, which can be drawn from `rhd_road_lines`).

A work can have several rows: several roads, or several separate stretches of one road.

## 4. Results (run of 19 December 2026)

The tables below come from a test run on a copy of the database, which then held 7,456 RHD works. The run on the shared database a few minutes later found 7,473 works:

- 3,177 matched to a road (42.5%);
- 2,646 with a stretch cut (35.4%);
- 4,631 rows: 1,263 high, 2,604 medium and 764 low confidence;
- 323 works with stretches on the 28 uncertain-chainage roads.

The quality checks gave the same results on both.

| | Works | Share of 7,456 |
|---|---|---|
| Matched to at least one RHD road | 3,160 | 42.4% |
| … by road number | 2,970 | 39.8% |
| … by road name only | 190 | 2.5% |
| With a chainage read from the title | 2,667 | 35.8% |
| With at least one stretch cut | 2,632 | 35.3% |
| Not matched | 4,296 | 57.6% |

Rows: 4,613. By kind of location:

| Kind | Rows |
|---|---|
| Chainage range | 1,087 |
| Point | 566 |
| Kilometre post | 2,196 |
| Road only | 764 |

By confidence (works counted once per level):

| Confidence | Rows | Works |
|---|---|---|
| High | 1,259 | 963 |
| Medium | 2,593 | 1,822 |
| Low | 761 | 468 |

Cut stretches came from the LRS layer in 3,646 rows and from the single-line layer in 143.

**Why works were not matched** (4,296):

- 4,199: no road number, and no road-name phrase.
  - Most are not road works: 2,907 ferry, pontoon and engine supplies or repairs; 622 other supplies; 257 office, residence and building works; 151 others.
  - About 385 of these mention a road. Typical cases:
    - "different roads";
    - a road whose name is not in the GIS under that form, such as Barisal (Bairagirpool)-Tumchar-Bauphal;
    - road names written as "Dhaka-Mawa-…-Patuakhai" with a typo that drops the score below 0.5.
- 90: a road-name phrase that matched no RHD road with enough overlap.
- 7: a road number the GIS does not have.

**Chainage not cut** (60 rows): the chainage lies beyond the line's M range. The usual causes are a typo in the title, or a line that does not cover the whole road (for example R516's line covers M 41.8 to 51.4 km).

### Quality checks

1. **Line chainage against RHD's own surveys.**
   - The 2022-23 condition survey has its own start and end chainage and its own geometry for 3,734 sections on roads we have.
   - Cutting the LRS line at the survey's chainage lands on the survey's own line: median distance 0 m, 90th percentile 0 m, and only 2 sections more than 1 km off (Z1006).
   - The same test on the single-line layer gives 353 sections (10%) more than 1 km off, which is why the LRS layer is used first.
   - Caveat: the survey was probably built on the LRS layer, so this check shows that the matcher uses RHD's own chainage system consistently. It does not show that the system is right on the ground.
2. **Roads whose chainage is uncertain.**
   - On 28 roads, the two RHD line layers put chainage 0 more than 1 km apart: one layer runs the other way, or starts at a different place. For example, R870's single line starts at Rajapur (34 km long), while the LRS route starts at Barishal (64 km), and titles use the Barishal origin. Z3704 runs in opposite directions in the two layers.
   - The 28 roads: N201, N405, N521, N715, R221, R545, R546, R712, R812, R870, Z1022, Z1088, Z1098, Z1413, Z2811, Z2816, Z2834, Z3704, Z3711, Z4105, Z4617, Z5072, Z5508, Z6802, Z7553, Z7710, Z7712, Z8913.
   - 322 works have stretches on these roads; their rows carry the note "chainage origin differs between RHD's two line layers".
   - 140 of the 992 lines used for cutting have an M range that does not fit the stated length: M ending more than 10% (or 1 km) away from `maxchainage` or `roadlength`, or not starting at 0. The list is printed by `python3 -m tracker.rhd_match --check`. For the LRS layer, `maxchainage` often disagrees with the line's own M (Z8043: M to 41.9 km, maxchainage 10.3), so this mostly shows a stale attribute, not a bad line.
3. **District and upazila.**
   - Of 3,617 cut stretches on works with a known district, 3,363 (93%) enter that district and 254 do not.
   - The out-of-district cases cluster on roads that RHD road divisions maintain across a district border. Examples:
     - Z5401 (43 rows): Bogura Road Division works on the Sirajganj part of Sirajganj-Kazipur-Dhunat-Sherpur Road;
     - Z8810 (34 rows): Barguna Road Division works at km 12–29 of Bakerganj-Padrishibpur-Barguna Road, which lies in Patuakhali;
     - N5 (21), R872 (19), R870 (12), N8 (11 + 9), Z8806 (11).
   - In these cases the work's district in `works` (taken from the office) is probably the weaker of the two locations. The road line is likely the better location, but this is still a lead to check.
   - Of 2,287 stretches on works placed at upazila level, 1,526 (67%) touch the upazila's bounding box. Titles often name an upazila at one end of a long road.
4. **Hand spot check of 20 random cut stretches** (seed 20261219, printed by `--check`):
   - All 18 with a known district lie inside it. The other 2 are unplaced works, and their stretches fall in the districts their titles name (Barishal, Pirojpur).
   - Of the 11 placed at upazila level, 7 touch the upazila box.
   - Parsing was right in 18 of 20. The two misses led to fixes:
     - metre chainage `Ch.- 22775m` had been read as km posts;
     - `LRPSb+135 (Ch. 0+500) to LRP022 (Ch. 22+000)` had been read as two points instead of one range.

### Sample rows

| tender_id | rd_nr | from–to km | kind | method | confidence | line | stretch km | in district |
|---|---|---|---|---|---|---|---|---|
| 1358481 | Z8806 | 69–70 | kmpost | road_number + kmpost | medium | lrs_network | 1.00 | yes |
| 1177403 | Z5072 | 23.652 | point | road_number + point | high | lrs_network | 0 | yes |
| 153300 | Z8034 | 33.9 | point | road_number + point | high | lrs_network | 0 | yes |
| 154230 | Z8803 | 15–18 | kmpost | road_number + kmpost | medium | lrs_network | 3.05 | yes |
| 773464 | Z5032 | 4.7 | point | road_number + point | high | lrs_network | 0 | yes |
| 289519 | Z8708 | 46–47 | kmpost | road_number (one of several) + kmpost | low | lrs_network | 1.02 | yes |
| 83782 | R870 | – | road only | road_name | low | lrs_network | – | yes |
| 1322845 | R880 | 16.892–29.2 | range | road_number + range | low | lrs_network | 12.32 | no |
| 486554 | Z8713 | – | road only | road_number (one of several) | medium | lrs_network | – | yes |
| 949941 | Z5039 | 9.57–9.73 | range | road_number + range | high | lrs_network | 0.16 | yes |

## 5. Known limits

- **Km posts are coarse.** "5th (p) km" means somewhere in that kilometre; the whole kilometre is drawn.
- **Road-only rows** (764) have no stretch. Drawing the whole road overstates where the work was done.
- **Name matching is fuzzy.** It is restricted to roads entering the work's district, but a road with similar place names can still win. All name matches are `low`.
- **Packages with several parts.** Every stretch is kept, but the contract value cannot be split among them.
- **No distance-along-line fallback.** It was not needed, so there is no handling for a line without M values.
- **RHD layers are undated.** Roads renumbered or realigned since a work was tendered (titles from 2012 on) may sit on today's alignment.
- **Out-of-district stretches** (254) need a decision: trust the road, or trust the office's district. See section 4.

## 6. Leads for later (outside this lane)

- **PMP works 2025** (677 features) carry an e-GP-style `package_no` and the contractor's name, with chainage and geometry.
  - Joining by package number would give exact locations for those packages, and would check the title parsing independently.
  - The tracker would need the package number of each work; `works` does not store it.
- **Roughness 2022-23** (205,738 sections of IRI by chainage) and the condition survey could show road condition before and after a work on the same stretch. Collecting roughness means about 103 requests at 2,000 rows each.
- **Traffic counts (AADT 2024)** have chainage and points; they could weight works by traffic.

## 7. Re-running

```
TRACKER_DB=".../data/tracker.sqlite" python3 -m tracker.rhd_gis survey    # metadata only
TRACKER_DB=".../data/tracker.sqlite" python3 -m tracker.rhd_gis collect   # downloads (cached), then import
TRACKER_DB=".../data/tracker.sqlite" python3 -m tracker.rhd_gis import    # import from data/raw/rhd only
TRACKER_DB=".../data/tracker.sqlite" python3 -m tracker.rhd_match         # rebuild rhd_work_roads
TRACKER_DB=".../data/tracker.sqlite" python3 -m tracker.rhd_match --check # quality report
```

Each import and match writes in a single short transaction, after all downloading is done, and touches only `rhd_*` tables.
