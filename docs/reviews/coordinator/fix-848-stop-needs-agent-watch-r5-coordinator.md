# Round 5 — `fix-848-stop-needs-agent-watch` — coordinator — Phase 6 FAILS-IF 5 FIRED: folding stops, the owner decides

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 5
fixes_nontrivial: false
subject: fix-848-stop-needs-agent-watch
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R5-BLOCKER1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: watch-heartbeat, disposition: deferred}
  - {id: R5-L1, severity: LOW, aim: instrument, fix_induced: true, component: tests, disposition: deferred}
  - {id: R5-L2, severity: LOW, aim: instrument, fix_induced: true, component: tests, disposition: deferred}
```

Subject `45731d2d..e5117626` (the fold of R4-1). Half: `docs/reviews/claude/fix-848-stop-needs-agent-watch-r5-claude.md`.
Self-tests 145/145 and 113/113; a real watchdog still covers its worktree after its first poll (C3 held).

## The stop condition fired

`docs/reviews/architecture-review-2026-12-06-watch-heartbeat.md` §5 item 5: "Two or more behaviour findings caused by
this build's own new code in `hold_beat`, `beat_held`, `fresh_watches` or the lock handling in `main`." There are now
two: **R4-1** (`hold_beat` / `main`: the lock taken before the stale heartbeat is replaced) and **R5-BLOCKER1**
(`fresh_watches`: the reader reads `<pid>.json` and only THEN probes the lock, so a reused pid's new watchdog that takes
the lock between the two is paired with the dead predecessor's already-deleted heartbeat — reproduced with the real
`hold_beat`). Both are the same class: the two pieces of evidence are read at different moments. §5 says: "there is no
further fold: the findings are filed and the owner decides." **No fold is dispatched.** The question is put to the owner
in `docs/asks/2026-12-07-848-heartbeat-race.md`.

- **R5-BLOCKER1** — the reviewer's proposed fix (probe the lock by the pid in the file NAME before reading the file,
  keep the pid-match after) was tried on a copy: the race returns nothing, 145/145. Not applied.
- **R5-L1** — the first R4-1 mutation also reddens the EACCES case its `expect` does not list (harmless to the harness).
- **R5-L2** — the EACCES case relies on `chmod 0o500`; run as root the unlink succeeds and the case goes red for that
  reason alone. CI does not run as root today.

The branch is unpushed and the hook is not on master, so nothing in use is affected while this waits.
