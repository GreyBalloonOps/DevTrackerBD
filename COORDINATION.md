# Coordination board

Rules are in `CLAUDE.md`. Each session updates its own row. The control session owns everything else in this file.

Last reviewed by control: 2026-12-18

## Sessions and lanes

| Session | Works in | Owns | Current job | Status |
|---|---|---|---|---|
| **Control** | main folder, `main` | `CLAUDE.md`, `COORDINATION.md`, merges, pushes to `main`, starting new sessions | Coordination set up | Active |
| **Due diligence and research** (collector) | main folder, `main` | `tracker/`, `scrapers/`, `site/`, `data/`, `DUE_DILIGENCE.md`, `SCRAPING_FINDINGS.md` (except the RHD GIS files below); server groups A and B; all other database tables | Batch 3 (PWD) done, committed, not pushed; all three agency batches collected; no collection running | Idle; groups A and B idle |
| **Statistical research** | worktree `gifted-bhaskara-532fe1`, branch `claude/gifted-bhaskara-532fe1` | `analysis/` on its own branch; read-only on the database | Single-bid analysis delivered; Kamal Enterprise lookup dropped | Idle |

| **RHD GIS** (collector) | own worktree and branch `claude/rhd-gis-7662b0` | `tracker/rhd_gis.py`, `tracker/rhd_match.py`, `data/raw/rhd/`, `docs/rhd_gis.md`; server group C; database tables starting `rhd_` | Done 2026-12-19: 1,001 roads, 2,904 lines, 14,544 survey features; 3,177 of 7,473 RHD works matched to a road (42.5%), 2,646 to a stretch (35.4%). Merged into `main` (`92b5631`). Wiring into `build_works.py` and the site queued with the collector | Idle; group C idle |
| **Asset survey** | own worktree and branch `claude/asset-survey-b52df0` | `tracker/assets.py`, `data/raw/assets/` (gitignored, 370 MB in the worktree), `docs/asset_survey.md`; server group D; read-only on the database | Done 2026-12-19 (`950a6d5`), merged into `main` in `52726c7`. OSM good for power plants (10), HV lines (630 km), large bridges, ferry ghats (158); poor for substations, distribution, small bridges; no railway. Ghats: 456 works matched, 304 of them district-level today | Idle; group D idle |

Files not listed above belong to the control session until assigned.

## Servers

One process at a time per group (rule 2 in `CLAUDE.md`). Groups that may share hardware count as one.

| Group | Sites | Owner | Pause between requests |
|---|---|---|---|
| A | e-GP `www.eprocure.gov.bd` and the BPPA citizen portal `citizen.bppa.gov.bd` (both BPPA) | Due diligence | e-GP 1.5–2.5 s, portal 2–3.5 s |
| B | `lged.gov.bd`: RSDMS and the LGED GIS portal | Due diligence | as in `SCRAPING_FINDINGS.md` |
| C | RHD GIS `gis.rhd.gov.bd` (ArcGIS REST; read-only queries only, one layer is publicly writable by mistake) | RHD GIS | at least 1.5 s |
| D | Open-data downloads: `data.humdata.org` (HDX, including HOT OpenStreetMap exports), `download.geofabrik.de` (OpenStreetMap extracts), `globalenergymonitor.org` and `datasets.wri.org` (power plant data). Whole-file downloads only; no Overpass API or other live query services | Asset survey | one download at a time |

Any website not listed here: ask the control session to add it before sending a request.

## Portal queue

Lookups other sessions need from a server group they do not own. The group's owner runs them between its own jobs and marks them done.

| # | Requested by | What | Status |
|---|---|---|---|
| 1 | Statistical research | DPHE single-bid packages won by M/S Kamal Enterprise (about 11, mostly Barguna piped water, six advertised 1 Sep 2025): tender documents, dates, bidders | Dropped by user, 19 Dec 2026 |

## Leads to check

| Lead | Found by | Next step |
|---|---|---|
| M/S Kamal Enterprise: 10 single-bid DPHE contracts at 1.096–1.097 × estimate | Statistical research | Portal queue #1 dropped by user for now |
| Education Engineering, Barishal: vertical extension by M/S Munna Enterprise at 2.25 × estimate | Statistical research | Check whether the estimate is an error |

## Waiting to publish

Commits on `main` not yet pushed, and branches ready to merge. The control session clears this list.

| What | From | Status |
|---|---|---|

## Cleanup and update queue

From the project health check on 2026-12-19. Owners pick these up after their current job.

| # | What | Owner | Status |
|---|---|---|---|
| 1 | Split `site/data/barishal-division/works.json` (38 MB) by district, so phones load less and no file nears GitHub's 50 MB warning | Due diligence | Live 2026-12-19 (`71dfd85`): six district files, largest 11.5 MB |
| 2 | Retire or archive the first pipeline: confirm nothing still needs `scrapers/`, `lged_probe.py`, the legacy JSON in `data/` (about 50 MB tracked) and the top-level files in `site/data/`, then remove what is unused | Due diligence | Open |
| 3 | Check the "Updating" section of `README.md` against how the site is really exported and copied into `site/`, and add the citizen-portal step once `tracker/portal.py` is committed | Due diligence | Open |
| 4 | Regular data refresh: nothing runs on a schedule; data last collected 2026-12-17 | Control, needs user decision | Open |
| 5 | Database backup off this Mac | Control | First copy done 2026-12-19 00:25: Google Drive folder "DevTrackerBD database backups" (private), 10 parts plus a restore note. Manual only: the Drive connector takes files up to about 7 MB, so each backup has to be split. Drive for Desktop would make it one command |
| 6 | Licence for the public repository | User decision | Open |
| 8 | Contractor names that are email addresses (8 works, e-GP publishes them that way) are shown on the site; mask them in the export, in line with the earlier fix that stopped publishing contact details | Due diligence | Done `1561754`, live 2026-12-19 |
| 10 | Wire RHD road stretches into the works build and the map (high and medium matches only; data notes for uncertain chainage) | Due diligence | Done `2148a79`, live 2026-12-19: 1,423 division works on a stretch |
| 11 | Cache: returning visitors can get an old `redflags.js` with new data, so new notes don't show until the cache expires; add a version query to script tags | Due diligence | Done `501518c`, live 2026-12-19 |
| 12 | Asset placement, after agency batch 1 (survey merged in `52726c7`; method in `docs/asset_survey.md`): (a) hand-checked alias tables for ferry and launch ghats, about 20 named large bridges, river ports and power plants, using only works whose title is about the asset itself, never one that names it as the end of a road; (b) LGED bridges by road ID and chainage, cutting LGED road lines the way `tracker/rhd_match.py` does (3,328 of 4,535 bridge titles have both). Power plant matching can only be measured once BPDB works are in | Due diligence | Live 2026-12-19 (`5bc52a0`) |
| 13 | RHD map styling, after agency batch 1, alongside item 12: (a) RHD stretches in their own colour (amber or orange), slightly thicker with a thin outline, drawn above LGED lines; (b) RHD's road network (`rhd_roads` / `rhd_road_lines`, 1,001 roads) as a faint background layer; (c) road-number labels (N8, R870) when zoomed in; (d) a small legend: LGED road works, RHD highway works, works without an exact site, in English and Bangla. Keep file sizes under the 45 MB stop line (simplify the network lines; consider a separate file) | Due diligence | Live 2026-12-19 (`5bc52a0`) |
| 9 | Site wording: header still says "Barishal district"; footer credits e-GP and LGED but not the BPPA citizen portal | Due diligence | Done `1561754`, live 2026-12-19 |
| 7 | Statistical research branch: merge `main` again (2 commits behind) | Statistical research | Open |

## Agency expansion queue

Agencies not yet tracked, queued at the user's request on 2026-12-19. All are expected to tender on e-GP (server group A, collector's lane); this is unconfirmed until step 1. Scope: Barishal division first.

Steps for each agency: (1) find its e-GP department ID and its offices that cover Barishal division (registry lookup, no collection yet), (2) report IDs and office counts to control, (3) collect, (4) mark goods and supply tenders so civil-works flags and unit costs skip them, (5) rebuild, export, review, publish.

| # | Agency | Sector | Notes | Status |
|---|---|---|---|---|
| A1 | Public Works Department (PWD) | Buildings | Government offices, housing, court buildings | Live 2026-12-19 (`8b4a3b3`): 9,466 works in the division (1,935 known only from the portal); 6,786 at district level because titles name a town but no upazila |
| A2 | West Zone Power Distribution Company (WZPDCL) | Power distribution | Distributes electricity in Barishal division | Live 2026-12-19 (`d03cb9b`): 159 works |
| A3 | Bangladesh Rural Electrification Board (BREB) and its Palli Bidyut Samitis | Power distribution | Many small offices; mostly goods (poles, cable, meters, transformers) | Live 2026-12-19 (`1dcb683`): 1,916 works in the division, none in Barguna (Barguna PBS has no e-GP office); 239 more in other divisions |
| A4 | Bangladesh Power Development Board (BPDB) | Power generation | Plants in the division include Bhola | Live 2026-12-19 (`d03cb9b`): 401 works |
| A5 | Power Grid Company of Bangladesh (PGCB) | Power transmission | Substations and high-voltage lines | Live 2026-12-19 (`d03cb9b`): 150 in the division export, 89 more not placed (regional office) |
| A6 | Bangladesh Railway | Rail | No railway in Barishal division yet as far as known; check for project offices (Bhanga–Barishal–Payra line) | Not applicable: no office or project covers the division |
| A7 | Bangladesh Bridge Authority | Bridges | Large bridges and expressways | Live 2026-12-19 (`d03cb9b`): 5 works |
| A8 | Bangladesh Inland Water Transport Authority (BIWTA) | Water transport | River ports, launch terminals, dredging | Live 2026-12-19 (`d03cb9b`): 647 in the division export (375 known only from the portal), 42 not placed |
| A9 | Housing and Building Research Institute (HBRI) | Buildings | Small; check whether it tenders works in the division | Not applicable: headquarters offices only |

Approved by the user 2026-12-19, in three batches, each reviewed and published separately: (1) WZPDCL, BPDB, PGCB, Bridge Authority, BIWTA and Payra Port Authority (dept 323, added at the checkpoint, 251 tenders); (2) BREB and PBSs; (3) PWD. About 550 offices with no district in their name were not scanned (a portal scan would take about 1 hour).

Payra Port Authority: live 2026-12-19 (`d03cb9b`), 271 works. Open question for the user: 149 batch 1 works from regional offices whose titles name no district are left off the map under the existing rule.

Not on e-GP as one agency, so not queued: projects run directly by ministries or the armed forces.

Placing these works on assets (power plants, substations, transmission lines, bridges, railway) needs separate asset data, such as OpenStreetMap or Global Energy Monitor. Survey done 2026-12-19: see `docs/asset_survey.md` on branch `claude/asset-survey-b52df0`. Recommended to wire in: ferry and launch ghats, named large bridges, power plants (when BPDB arrives), river ports, each through a small hand-checked list. Lead for the collector: LGED bridges by road ID and chainage (3,328 of 4,535 bridge titles have both).

## Log

- 2026-12-18: Board created. Two working sessions plus control. Three merged remote branches deleted on GitHub at the user's request (`claude/keen-pascal-joicqb`, `claude/serene-feynman-oxji02`, `main-0q9fbk`); each had no commits beyond `main`.
- 2026-12-18: Rules changed from one portal stream to one stream per server group, with database write rules and a rebuild rule. RHD GIS session started in its own worktree on server group C.
- 2026-12-19: Health check. README updated for the division and the `tracker/` commands, run logs ignored, repo description and site link set, coordination commits pushed. Cleanup queue added.
- 2026-12-19: Database backed up to Google Drive (snapshot 00:25, 64.3 MB compressed, split in 10 parts, SHA-256 850c54ff…).
- 2026-12-19: RHD GIS collection and matching done; `rhd_*` tables in the shared database. Roughness layer (205,738 sections) skipped for size. 28 roads have uncertain chainage (323 works, noted per row).
- 2026-12-19: RHD GIS branch merged into `main` at the user's request; map wiring assigned to the collector.
- 2026-12-19: Pushed to GitHub and live: citizen portal data (51,846 works), contractor emails masked, header and footer fixed, RHD GIS code merged (not yet on the map).
- 2026-12-19: RHD road stretches live on the map (1,423 RHD works in the division on a stretch; 101 with the uncertain-chainage note).
- 2026-12-19: Agency expansion queue added (PWD, WZPDCL, BREB and PBSs, BPDB, PGCB, Railway, Bridge Authority, BIWTA, HBRI) for the collector, Barishal division first.
- 2026-12-19: Asset survey session started in its own worktree on new server group D (open-data downloads).
- 2026-12-19: Agency checkpoint: 7 of 9 agencies have offices covering the division, about 12,900 tenders; full collection about 13 to 14 hours. Waiting for the user to confirm the order.
- 2026-12-19: User approved agency collection in three batches, Payra Port Authority added to batch 1. Scan of offices with no district in their name not approved.
- 2026-12-19: Asset survey done (branch `claude/asset-survey-b52df0`, not merged). Global Energy Monitor skipped (download form); HDX blocked by a bot challenge, not bypassed.
- 2026-12-19: Asset survey merged into `main`; asset placement queued for the collector after agency batch 1 (queue item 12).
- 2026-12-19: RHD map styling queued for the collector after batch 1 (queue item 13).
- 2026-12-19 02:50: Agency batch 1 reviewed and published (`d03cb9b`): 1,633 works in the division export, 668 of them goods. Division now 53,479 works. File split required before batch 2.
- 2026-12-19 02:55: Items 12 and 13 reviewed and published (`5bc52a0`): 891 works at named assets, 339 at asset offices, 385 LGED bridges at chainage; RHD lines amber with network, labels and legend. Agency batch 2 (BREB) collection running.
- 2026-12-19 03:00: Works split per district reviewed and published (`71dfd85`). Option for the 149 unplaceable works (list them without a map point, 1–2 hours) left for the user.
- 2026-12-19 04:15: Agency batch 2 (BREB) reviewed and published (`1dcb683`); division now 55,395 works. Fixed in passing: river keyword "khal" matched inside "Patuakhali" (about 1,500 works mistyped). Batch 3 (PWD) starting.
- 2026-12-19 09:20: Agency batch 3 (PWD) reviewed and published (`8b4a3b3`); division now 64,861 works. Building keywords widened (about 2,600 works retyped as building). All approved agency batches are live; groups A and B idle.
- 2026-12-19 10:10: User dropped the Kamal Enterprise lookup (portal queue #1) and the N8 Gaurnadi / Momen Sikder leads for now.
