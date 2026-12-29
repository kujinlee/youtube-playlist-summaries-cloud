# The nightly sweep's one slow mutation and two prices: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: sweep-red-reap
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: sweep-costs notes
    disposition: fixed
    summary: "Two medians in the price notes are 0.1 s off: 27.0 for 26.9 and 52.5 for 52.6."
```

REVIEW GAP: claude — alternation

Codex read `09361eed8`: NOT CONVERGED, for one finding.

**CX-1 holds.** The Claude half of round 1 had given the same two medians, and the coordinator kept the figures of their own script instead. That was wrong.
The script drops the fractions of a second from the log's timestamps, which moves a median by up to 0.1 s here.
The notes now say 26.9 s and 52.6 s. The prices of 27 s and 57 s do not change, as Codex says too. The severity stays as Codex gave it.

**Not caused by the fold:** both medians were in the notes before round 1.

Codex did not check the logs of PR #817, on which the price of 57 s rests, and says so. Nor did round 1's Claude half: it compared the two medians with the review of that pull request. The nightly run's 52.6 s is the measured support, and 57 s lies above it.

FOLD: coordinator — the finding names its fix, and the change is two figures in two notes of `scripts/sweep-costs.json`

Thrashing or prose floor? Prose floor: two rounds, each on figures in the same two notes, no code, no price. The figures now agree with two independent scripts.

**Header corrected after round 3, 12-29.** `fixes_nontrivial` said true, because the coordinator's helper script sets it for every fixed finding.
`docs/review-method.md` calls a fix non-trivial when it is more than a reworded line. This one is two digits in two notes, and round 3 has read it and recomputed both.
