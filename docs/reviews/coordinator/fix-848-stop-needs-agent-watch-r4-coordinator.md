# Round 4 — `fix-848-stop-needs-agent-watch` — coordinator — one BLOCKER folded; the redesign stands

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 4
fixes_nontrivial: true
subject: fix-848-stop-needs-agent-watch
halves:
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
  codex: ran
findings:
  - {id: R4-1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: fix}
  - {id: R4-2, severity: BLOCKER, aim: instrument, fix_induced: false, component: tests, disposition: rejected}
```

Subject `e2b1aee5..5f9b0e7a` (the Phase 6 redesign: held lock + freshness stamp). Half:
`docs/reviews/codex/fix-848-stop-needs-agent-watch-r4-codex.md`. Round 4 is at the round cap (`docs/review-method.md`
§0 Q4c): only BLOCKERs are fixed.

## The Phase 6 stop condition — did a FAILS-IF fire?

`docs/reviews/architecture-review-2026-12-06-watch-heartbeat.md` §5 says a fired FAILS-IF ends the folding and goes to
the owner. Codex marked F1 FIRED for R4-1. **By F1's own definition it did not:** F1 is "any process that **never
called `hold_beat`** on that `<pid>.lock` is counted as a watchdog". In R4-1 the process holding the lock IS a
watchdog that called `hold_beat`; what is wrong is WHICH worktrees it is credited with (a dead predecessor's `watches`,
left in `<pid>.json` under a reused pid). F2–F4 NOT FIRED (Codex ran a real watchdog for F4). F5 needs two behaviour
defects; there is one. **The redesign stands.**

## R4-1 — BLOCKER, fixed by a fold

`run()` takes the lock (`hold_beat`) and THEN replaces `<pid>.json` (`write_beat`). Under a reused pid whose dead
predecessor left a fresh `<pid>.json`, the reader pairs the new held lock with the old `watches`: between the two
calls, and for as long as `write_beat` keeps failing (its OSError is caught; the lock is kept). Codex reproduced the
failed-write case. A wrong answer from the reader is a BLOCKER. Fix: the stale heartbeat is removed BEFORE the lock is
taken, so a held lock can only ever be paired with a heartbeat its holder wrote — no new identity rule (F2 stays
unfired). A case drives the reused-pid + failed-write path and goes red without the fix; a mutation drops the removal.

## R4-2 — rejected

Codex read the brief's "each mutation names exactly ONE case" as forbidding a LIST `expect`. The brief misstated the
harness: `scripts/check-plan-code.py` (the comment above `want = mut.get("expect")`) accepts a list, every entry of
which must resolve to exactly ONE red case by its full name — "a mutation may legitimately break several behaviours".
The four rows named are of that form, and they are round-1/2 rows, not the Phase 6 build. Not a defect.
