# Round 1 — `fix-721-lock-bound` — coordinator — both halves CONVERGED

```yaml
round: 1
fixes_nontrivial: false
subject: fix-721-lock-bound
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-L1
    severity: LOW
    disposition: accepted
  - id: R1-CL-L1
    severity: LOW
    disposition: accepted
  - id: R1-CL-L2
    severity: LOW
    disposition: accepted
```

Subject `6329aec9` (sweep-red issue #721). Halves: `docs/reviews/codex/fix-721-lock-bound-r1-codex.md`,
`docs/reviews/claude/fix-721-lock-bound-r1-claude.md`.

Both halves independently re-measured the claim: on a copy with the mutant 'T4: LOCK_NB is dropped', the self-test
exits 1 in 94.8 s (Codex) and 97.4 s (Claude), well inside the 246 s bound master's shard 37 ran under, with T4 row 17
red by its exact `expect` name. The clean self-test is 775/775; 371 `ci-capacity.py` anchors resolve once each. Both
traced the remaining `flock` sites: only rows 26 and 34 hold the lock in-process, and both are now bounded; the
self-test's parts run as child processes on their own main thread, so the alarm is always available.

**Three LOW findings, accepted unfixed.** All three are in the code the commit MOVED, unchanged, out of row 26's
closure into `_alarm_bounded`:

- R1-CX-L1 / R1-CL-L1 (the same race, found by both): an alarm that rings after `fn()` returns but before the
  `finally` disarms the timer escapes as `_Unbounded` with the handler still installed. Codex forced it with a trace
  that paused at that line; neither half saw it unforced. Its failure direction is a RED case (the part fails), not
  a hang and not a false green, so it cannot reproduce issue #721.
- R1-CL-L2: an outer timer shorter than `secs` cannot ring while `fn()` runs, and an outer repeat interval is
  dropped. No caller sets one; the harness bounds a suite from the parent process, not with an alarm.

Folding them would be new guarded code owing a second round, for windows of a few bytecodes in a test helper.
They are recorded here; a later change to `_alarm_bounded` should close the race by disarming inside the `try`.
