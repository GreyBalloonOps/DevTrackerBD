# Coordination board

Rules are in `CLAUDE.md`. Each session updates its own row. The control session owns everything else in this file.

Last reviewed by control: 2026-12-18

## Sessions and lanes

| Session | Works in | Owns | Current job | Status |
|---|---|---|---|---|
| **Control** | main folder, `main` | `CLAUDE.md`, `COORDINATION.md`, merges, pushes to `main`, starting new sessions | Coordination set up | Active |
| **Due diligence and research** (collector) | main folder, `main` | `tracker/`, `scrapers/`, `site/`, `data/`, `DUE_DILIGENCE.md`, `SCRAPING_FINDINGS.md` (except the RHD GIS files below); server groups A and B; all other database tables | Item 11 done: page scripts and data files versioned from a hash at export; committed on main, not pushed (hash sent to control) | Idle |
| **Statistical research** | worktree `gifted-bhaskara-532fe1`, branch `claude/gifted-bhaskara-532fe1` | `analysis/` on its own branch; read-only on the database | Single-bid analysis delivered; waiting on the Kamal Enterprise lookup | Idle |

| **RHD GIS** (collector) | own worktree and branch `claude/rhd-gis-7662b0` | `tracker/rhd_gis.py`, `tracker/rhd_match.py`, `data/raw/rhd/`, `docs/rhd_gis.md`; server group C; database tables starting `rhd_` | Done 2026-12-19: 1,001 roads, 2,904 lines, 14,544 survey features; 3,177 of 7,473 RHD works matched to a road (42.5%), 2,646 to a stretch (35.4%). Merged into `main` (`92b5631`). Wiring into `build_works.py` and the site queued with the collector | Idle; group C idle |

Files not listed above belong to the control session until assigned.

## Servers

One process at a time per group (rule 2 in `CLAUDE.md`). Groups that may share hardware count as one.

| Group | Sites | Owner | Pause between requests |
|---|---|---|---|
| A | e-GP `www.eprocure.gov.bd` and the BPPA citizen portal `citizen.bppa.gov.bd` (both BPPA) | Due diligence | e-GP 1.5–2.5 s, portal 2–3.5 s |
| B | `lged.gov.bd`: RSDMS and the LGED GIS portal | Due diligence | as in `SCRAPING_FINDINGS.md` |
| C | RHD GIS `gis.rhd.gov.bd` (ArcGIS REST; read-only queries only, one layer is publicly writable by mistake) | RHD GIS | at least 1.5 s |

Any website not listed here: ask the control session to add it before sending a request.

## Portal queue

Lookups other sessions need from a server group they do not own. The group's owner runs them between its own jobs and marks them done.

| # | Requested by | What | Status |
|---|---|---|---|
| 1 | Statistical research | DPHE single-bid packages won by M/S Kamal Enterprise (about 11, mostly Barguna piped water, six advertised 1 Sep 2025): tender documents, dates, bidders | Waiting for user go-ahead |

## Leads to check

| Lead | Found by | Next step |
|---|---|---|
| M/S Kamal Enterprise: 10 single-bid DPHE contracts at 1.096–1.097 × estimate | Statistical research | Portal queue #1 |
| Education Engineering, Barishal: vertical extension by M/S Munna Enterprise at 2.25 × estimate | Statistical research | Check whether the estimate is an error |

## Waiting to publish

Commits on `main` not yet pushed, and branches ready to merge. The control session clears this list.

| What | From | Status |
|---|---|---|

## Cleanup and update queue

From the project health check on 2026-12-19. Owners pick these up after their current job.

| # | What | Owner | Status |
|---|---|---|---|
| 1 | Split `site/data/barishal-division/works.json` (38 MB) by district, so phones load less and no file nears GitHub's 50 MB warning | Due diligence | Open |
| 2 | Retire or archive the first pipeline: confirm nothing still needs `scrapers/`, `lged_probe.py`, the legacy JSON in `data/` (about 50 MB tracked) and the top-level files in `site/data/`, then remove what is unused | Due diligence | Open |
| 3 | Check the "Updating" section of `README.md` against how the site is really exported and copied into `site/`, and add the citizen-portal step once `tracker/portal.py` is committed | Due diligence | Open |
| 4 | Regular data refresh: nothing runs on a schedule; data last collected 2026-12-17 | Control, needs user decision | Open |
| 5 | Database backup off this Mac | Control | First copy done 2026-12-19 00:25: Google Drive folder "DevTrackerBD database backups" (private), 10 parts plus a restore note. Manual only: the Drive connector takes files up to about 7 MB, so each backup has to be split. Drive for Desktop would make it one command |
| 6 | Licence for the public repository | User decision | Open |
| 8 | Contractor names that are email addresses (8 works, e-GP publishes them that way) are shown on the site; mask them in the export, in line with the earlier fix that stopped publishing contact details | Due diligence | Done `1561754`, live 2026-12-19 |
| 10 | Wire RHD road stretches into the works build and the map (high and medium matches only; data notes for uncertain chainage) | Due diligence | Done `2148a79`, live 2026-12-19: 1,423 division works on a stretch |
| 11 | Cache: returning visitors can get an old `redflags.js` with new data, so new notes don't show until the cache expires; add a version query to script tags | Due diligence | Done `501518c`, live 2026-12-19 |
| 9 | Site wording: header still says "Barishal district"; footer credits e-GP and LGED but not the BPPA citizen portal | Due diligence | Done `1561754`, live 2026-12-19 |
| 7 | Statistical research branch: merge `main` again (2 commits behind) | Statistical research | Open |

## Log

- 2026-12-18: Board created. Two working sessions plus control. Three merged remote branches deleted on GitHub at the user's request (`claude/keen-pascal-joicqb`, `claude/serene-feynman-oxji02`, `main-0q9fbk`); each had no commits beyond `main`.
- 2026-12-18: Rules changed from one portal stream to one stream per server group, with database write rules and a rebuild rule. RHD GIS session started in its own worktree on server group C.
- 2026-12-19: Health check. README updated for the division and the `tracker/` commands, run logs ignored, repo description and site link set, coordination commits pushed. Cleanup queue added.
- 2026-12-19: Database backed up to Google Drive (snapshot 00:25, 64.3 MB compressed, split in 10 parts, SHA-256 850c54ff…).
- 2026-12-19: RHD GIS collection and matching done; `rhd_*` tables in the shared database. Roughness layer (205,738 sections) skipped for size. 28 roads have uncertain chainage (323 works, noted per row).
- 2026-12-19: RHD GIS branch merged into `main` at the user's request; map wiring assigned to the collector.
- 2026-12-19: Pushed to GitHub and live: citizen portal data (51,846 works), contractor emails masked, header and footer fixed, RHD GIS code merged (not yet on the map).
- 2026-12-19: RHD road stretches live on the map (1,423 RHD works in the division on a stretch; 101 with the uncertain-chainage note).
