# Round 3 — `explain-w2-seam` — coordinator — Codex half NOT CONVERGED: a `hook` directory swapped for a link makes the next run write outside the world

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w2-seam
halves:
  claude: gap
  codex: ran
findings:
  - {id: X3-H1, severity: High, aim: deliverable, fix_induced: false, component: world-boundary, disposition: fixed}
```

REVIEW GAP: claude — alternation

**Subject:** `27d0a17c`, the round-2 fold. Review: `docs/reviews/codex/explain-w2-seam-r3-codex.md`.

`disposition: fixed` records what the round-3 fold is briefed to do; it is true once that fold lands.

**X3-H1, reproduced by the coordinator.** The reviewer's probe, run on this branch, on `b627205c` (before the round-2
fold) and on `origin/master`, appends to a file outside the world on all three. So the defect is older than this
branch and not caused by a fold. `boundary` compares the world's directory NAMES and never asks what is at them. The
call is refused afterwards, by a probe that has already loaded the linked hook and written.

**What the fold does:** `boundary` refuses a world whose own directories are not real directories in their places,
before anything is launched. The reviewer's fuller design (held descriptors, a verified destination inside the hook)
is not taken: a process that swaps the directory after the check runs as the same OS user and can write outside the
world directly, so it gains nothing from the swap. That remainder is stated as a bound.

**What this round did not cover.** The review took about two minutes and says it did not probe teardown ownership,
pid reuse, a live acceptance run, allow-list necessity or mutations of the new cases. Those are what round 2's fold
changed, so round 4 (Claude) is briefed on them first.

**Phase 6 trigger:** not armed. The one finding is not fold-caused and is in neither `acceptance-kill` nor
`acceptance-driver-records`.

**The cap:** round 4 is next; its findings are filed unless a BLOCKER.
