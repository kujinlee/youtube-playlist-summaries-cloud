# Explain wave 4 Task 7 (cut 4), the page names and links only what the project has: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w4-task7
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of cut 4
    disposition: declined
    summary: "No case compares the whole page with the one from before the change."
```

REVIEW GAP: claude — alternation

Codex on 960b20177: NOT CONVERGED, one finding, the same as round 1's CX-2.

**CX2-1, declined, and its worry was tried.** What the finding asks for is a stored rendering from before the change. Such a file is right on the day of the change and wrong at the next change of any wording: from then on it would have to be edited together with the page, so it could no longer say that the page is the same. The comparison belongs to this change and was made once, by the coordinator, on 12-30: one fixture (four nodes, an agenda, an order, a shared thread, a registered runner), built by Task 5's head 397b928d6 and by this branch, clock fixed.

- With all four pages in the page root: the same bytes (40,862 characters, sha256 begins f7c4bb96b3c1).
- With the runner's pages not written yet, which is the state of round 1's Blocker: the same bytes.

The case in the suite keeps the literals of what this change could take away: the refresh line, the archive sentence, the goals and features links, the links of an order and of a shared thread.

**The bet.** No Blocker and one Major, declined: kept.

**Loosening.** Not a loosening, Codex agrees.
