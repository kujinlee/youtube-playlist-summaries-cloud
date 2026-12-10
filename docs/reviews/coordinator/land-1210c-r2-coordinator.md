# Round 2 — `land-1210c` — coordinator — Codex NOT CONVERGED on one MEDIUM, fixed

```yaml
round: 2
fixes_nontrivial: true
subject: land-1210c
halves:
  claude: gap
  codex: ran
findings:
  - {id: X2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: mkt-isolate, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 1's Claude half ran; its Codex half did not finish).

**Subject:** `4c4d2a30`. Review: `docs/reviews/codex/land-1210c-r2-codex.md`.

- **X2-M1.** A Python distribution lying in the isolated world's root passed the boundary, and a program run there could import it.
  Master refused it. The joined branch `explain-w2-seam` lost the check when its probe moved out of the root. This is round 1's CL1-L3,
  which round 1 only wrote down as a bound. That was the wrong answer: a stated gap does not restore the check.

FOLD: coordinator — the finding names the lost refusal, and the fold restores it. The probe still runs in `hook`, so nothing in the root
is imported; it is now also given the root as a folder to LIST. One new case, which failed before the fix, and one new mutation.

**Checked after the fold:** the self-test of `mkt_isolate.py` gives 103/103 on Python 3.14 and 3.12, and that of
`check-explain-wave1.py` 176/176. The new mutation and the one that guards the probe's folder both turn their named case red. Every
anchor resolves once (115 manifests, 8,669 entries).

**Loosening answers.** All 61 are answered. Three are "finding": `b84f461b0ce6` is X2-M1; `a178456bcaec` and `2084ccd15b0d` are the
change backlog #914 asked for.

**Thrashing or not?** No: the gap came with a joined branch, not from round 1's fold, which changed only comments and backlog rows.

**Next:** round 3, Codex again, because the coordinator wrote this fold.
