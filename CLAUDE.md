# DevTrackerBD: rules for every session

Several Claude sessions work on this project at once. One session, the **control session**, coordinates them. Read `COORDINATION.md` before you start work, and follow these rules.

## Rules

1. **Stay in your lane.** `COORDINATION.md` lists which session owns which folders. Edit only files in your lane. If you need a change elsewhere, ask the control session or the owning session; do not make it yourself.
2. **One portal stream.** Only the session named as collector in `COORDINATION.md` sends requests to e-GP, RSDMS or the LGED GIS portal. Every other session adds its lookup to the portal queue in `COORDINATION.md` and waits for the collector to run it.
3. **One publisher.** Commit in your own lane, with only your own files staged. Do not push to `main`: a push updates the live site. The control session reviews and pushes.
4. **Keep the board current.** When you start or finish a job, update your own row in `COORDINATION.md`. Put new leads worth checking in the leads list instead of acting on them outside your lane.
5. **Check before you build.** Before starting analysis or a feature, check the board and `git log` to see whether it already exists or another session is doing it.
6. **Work on current code.** Worktree sessions merge `main` into their branch when the control session says `main` has moved.
7. **The database is shared.** `data/tracker.sqlite` has one writer: the collector. Other sessions open it read-only.

## Project facts

- Repo: `GreyBalloonOps/DevTrackerBD`, branch `main`. GitHub Pages publishes `site/` on every push to `main`.
- Sources and tested endpoints are in `SCRAPING_FINDINGS.md`. Use `lged.gov.bd` without `www`, and keep request rates slow.
- Findings are leads to check, not conclusions. Word them that way on the site and in reports.
