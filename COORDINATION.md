# Coordination board

Rules are in `CLAUDE.md`. Each session updates its own row. The control session owns everything else in this file.

Last reviewed by control: 2026-12-18

## Sessions and lanes

| Session | Works in | Owns | Current job | Status |
|---|---|---|---|---|
| **Control** | main folder, `main` | `CLAUDE.md`, `COORDINATION.md`, merges, pushes to `main`, starting new sessions | Coordination set up | Active |
| **Due diligence and research** (collector) | main folder, `main` | `tracker/`, `scrapers/`, `site/`, `data/`, `DUE_DILIGENCE.md`, `SCRAPING_FINDINGS.md`, all portal requests, all database writes | Collecting BPPA citizen-portal lists (not e-GP) for the 333 collected offices (175 done at 22:57); then OCDS linking, the project-office test (20 of 718 offices, then all if worth it), rebuild, one data commit (not pushed) | Working |
| **Statistical research** | worktree `gifted-bhaskara-532fe1`, branch `claude/gifted-bhaskara-532fe1` | `analysis/` on its own branch; read-only on the database | Single-bid analysis delivered; waiting on the Kamal Enterprise lookup | Idle |

Files not listed above belong to the control session until assigned.

## Portal queue

Lookups other sessions need from e-GP, RSDMS or the GIS portal. The collector runs them between its own jobs and marks them done.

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
