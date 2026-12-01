# Round 1 — `explain-w1-task4` — coordinator — one lost check, fixed; one Low fixed, one filed

Subject: plan Task 4 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the server's suite writes its
own registration, backlog #762), PR #670, branch `explain-w1-s3-task4`. Reviewed head 0e8e5da9; fold 9d216b5e.

- Codex: `docs/reviews/codex/explain-w1-task4-r1-codex.md`. 1 Medium (C1). NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task4-r1-claude.md`. 1 High, 2 Low (H1, L1, L2). NOT CONVERGED.

C1 and H1 are one defect; H1 is the wider statement (it adds `REGEN_TIMEOUTS`), and one fix answers both.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task4
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: Medium, aim: deliverable, fix_induced: false, component: real-table-coverage, disposition: fixed}
  - {id: H1, severity: High, aim: deliverable, fix_induced: false, component: real-table-coverage, disposition: fixed}
  - {id: L1, severity: Low, aim: instrument, fix_induced: false, component: server-suite, disposition: filed}
  - {id: L2, severity: Low, aim: instrument, fix_induced: false, component: server-suite, disposition: fixed}
```

**C1 = H1 (High): the real tables' coverage was lost, not moved.** Re-homing the server's coverage cases onto the
fixture left no suite checking the REAL `PAGE_SOURCES` (keys, sources exist, empty only where exempt) or the REAL
`REGEN_TIMEOUTS`. The Claude half's control: one edit (a nonexistent `goals` source, the `features` sources deleted,
`REGEN_TIMEOUTS = {}`) passed every suite at 0e8e5da9 and turned 5 server cases red at fec86e6f. Fix: the runner's
real-table case in `scripts/regen-pages.py`, now "the real page tables are the runner's own …", also asserts the
`PAGE_SOURCES` keys are the four live pages, every source passes the server's `unwatchable()` rule, the empty-list
pages are exactly the reasoned `STALE_EXEMPT` entries, and `REGEN_TIMEOUTS == {"goal-tree": 60}`. Red per clause in a
`git archive` copy (each of the four edits, then all three together), green after; two controls (an exempt empty list
passes; an empty reason fails). The runner's count stays 128. Four mutations added to
`scripts/mutations/regen-pages.json`, one per clause, each hand-killed by the named case; pin 63 → 67; sweep-growth
row +48 s. The stale `PAGE_SOURCES` comments now name this case. This goes past Task 4's Files line (which allowed
only a rename in `regen-pages.py`), recorded here as a divergence: it keeps the plan's intent that a cut loosens no
existing gate, and puts the check with the table's owner.

**L1 (Low): 11 #631 lifecycle cases still read the install's registration** through a child process; with
`explainer-pages.json` = `not json` the suite scores 406/417. Filed as backlog #776.

**L2 (Low): the re-homed coverage cases' names read as claims about the real install.** Renamed to say they read the
suite's fixture table; no mutation named them, so none re-bound.

**The implementer's four divergences** — both halves ruled 1–3 sound (`_as_script`'s `register_pages` swap is
restored in `finally`; #627/5.4 re-homed because a `wave1_tree` has no live pages or `docs/asks`; `work-lines`
absence is implied by the runner's exact four-key pin) and 4 a defect (C1 = H1 above).

Gates after the fold: both suites rc 0 (regen-pages 128/128, explainer-serve 417/417), check-docs, ratchet-contract,
fixture-variation, reference-namespace, sweep-growth rc 0; all-manifest anchor resolve 0 problems.

Next: round 2, one half by alternation (Codex), the other `REVIEW GAP: claude — alternation`.
