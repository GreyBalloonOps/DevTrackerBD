# Coordination board

Rules are in `CLAUDE.md`. Each session updates its own row. The control session owns everything else in this file.

Last reviewed by control: 2026-12-18

## Sessions and lanes

| Session | Works in | Owns | Current job | Status |
|---|---|---|---|---|
| **Control** | main folder, `main` | `CLAUDE.md`, `COORDINATION.md`, merges, pushes to `main`, starting new sessions | Coordination set up | Active |
| **Due diligence and research** (collector) | main folder, `main` | `tracker/`, `scrapers/`, `site/`, `data/`, `DUE_DILIGENCE.md`, `SCRAPING_FINDINGS.md` (except the RHD GIS files below); server groups A and B; all other database tables | Portal lists for 333 offices done; project-office test done (not worth a full scan: see SCRAPING_FINDINGS.md); OCDS lookups for 1,176 contracts running (about 1 hour), then rebuild, site check, one data commit (not pushed) | Working |
| **Statistical research** | worktree `gifted-bhaskara-532fe1`, branch `claude/gifted-bhaskara-532fe1` | `analysis/` on its own branch; read-only on the database | Single-bid analysis delivered; waiting on the Kamal Enterprise lookup | Idle |

| **RHD GIS** (collector) | own worktree and branch | new files only: `tracker/rhd_gis.py`, `tracker/rhd_match.py`, `data/raw/rhd/`, `docs/rhd_gis.md`; server group C; database tables starting `rhd_` | Collect RHD road lines from the RHD GIS and match RHD works to roads and chainage | Starting |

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
| Coordination files (`CLAUDE.md`, `COORDINATION.md`) | Control | Committed locally; goes out with the next push |
| Collector's uncommitted work: `tracker/portal.py` and edits to 6 files | Due diligence | In progress; one data commit planned |

## Log

- 2026-12-18: Board created. Two working sessions plus control. Three merged remote branches deleted on GitHub at the user's request (`claude/keen-pascal-joicqb`, `claude/serene-feynman-oxji02`, `main-0q9fbk`); each had no commits beyond `main`.
- 2026-12-18: Rules changed from one portal stream to one stream per server group, with database write rules and a rebuild rule. RHD GIS session started in its own worktree on server group C.
