# Round 3 — `fix-840-stalled-lows` — coordinator — Claude half; one MEDIUM, the five status answers are compared with each other

```yaml
round: 3
fixes_nontrivial: true
subject: fix-840-stalled-lows
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-M1, severity: Medium, aim: deliverable, fix_induced: false, component: capacity-advice, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: true, component: backlog-note, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: instrument, fix_induced: false, component: self-test, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 3 runs one half; round 4 is Codex's).

**Subject:** the code at `b95e1ea7`. Review: `docs/reviews/claude/fix-840-stalled-lows-r3-claude.md` (NOT CONVERGED, no BLOCKER).

- **CL3-M1.** The status read is five queries. They were joined, one copy kept per run, before the comparison, so a run that
  starts between two of them was not in doubt and the line could cancel it. Commit `f80fc68e` gives the same advice.
- **CL3-L1.** Backlog #842's closing note credited the branch with a change of output it did not make.
- **CL3-L2.** One case stayed green when the runs in doubt were named in another order.

FOLD: coordinator — each finding names its fix and the review ran the one for CL3-M1. `gh_heavy_runs` returns the five answers
before they are joined; a run whose copies carry two status words is in doubt, with or without a recent answer. Backlog #926 now
carries the time the review measured. One entry of `check-fixture-variation.py`'s exemption list was no longer needed and is deleted.

**Thrashing or not?** No. CL3-M1 is not caused by a fold. CL3-L1 is in a backlog note, not in the component of round 2's findings,
and CL3-L2 came with round 1's fold. The same component has now had a Medium in three rounds, each a state that base also has.

**Next:** round 4 (Codex). Its findings are filed unless one is a BLOCKER.
