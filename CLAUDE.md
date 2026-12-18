# DevTrackerBD: rules for every session

Several Claude sessions work on this project at once. One session, the **control session**, coordinates them. Read `COORDINATION.md` before you start work, and follow these rules.

## Rules

1. **Stay in your lane.** `COORDINATION.md` lists which session owns which folders. Edit only files in your lane. If you need a change elsewhere, ask the control session or the owning session; do not make it yourself.
2. **One stream per server.** At most one process sends requests to each server group listed under "Servers" in `COORDINATION.md`, and only the session that the board names as that group's owner. Collecting from different server groups at the same time is fine. If you need data from a group you do not own, add your lookup to the portal queue and wait for the owner to run it. Before using a new website, have the control session add it to the list. Keep each collector's pauses between requests; never run two copies of one collector at once to go faster.
3. **One publisher.** Commit in your own lane, with only your own files staged. Do not push to `main`: a push updates the live site. The control session reviews and pushes.
4. **Keep the board current.** When you start or finish a job, update your own row in `COORDINATION.md`. Put new leads worth checking in the leads list instead of acting on them outside your lane.
5. **Check before you build.** Before starting analysis or a feature, check the board and `git log` to see whether it already exists or another session is doing it.
6. **Work on current code.** Worktree sessions merge `main` into their branch when the control session says `main` has moved.
7. **The database is shared.** `data/tracker.sqlite` (WAL mode; a second writer waits up to 2 minutes, then fails) is written only by sessions the board marks as collectors.
   - Write in short batches; never hold a write open while waiting on a website. A long collection saves raw files first, then imports them in one quick step.
   - Write only to the tables your lane owns. New tables are fine; changes to shared tables (`works`, `offices`) or to `tracker/db.py` go through the owning session.
   - Every other session opens the database read-only (`file:data/tracker.sqlite?mode=ro`).
8. **Rebuild only when every collector is idle.** Check the board first; a rebuild during collection publishes half-updated data.

## Project facts

- Repo: `GreyBalloonOps/DevTrackerBD`, branch `main`. GitHub Pages republishes the live site on a push to `main` that changes `site/` or the workflow file; other pushes do not touch it.
- Sources and tested endpoints are in `SCRAPING_FINDINGS.md`. Use `lged.gov.bd` without `www`, and keep request rates slow.
- Findings are leads to check, not conclusions. Word them that way on the site and in reports.
