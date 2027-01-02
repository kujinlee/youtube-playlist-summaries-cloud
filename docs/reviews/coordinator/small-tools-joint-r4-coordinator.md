# The small-tools branch: round 4 ruling (coordinator)

REVIEW GAP: claude — alternation: round 3 was the Claude half alone, round 4 is the Codex half.

```yaml
round: 4
fixes_nontrivial: false
subject: small-tools-joint
halves:
  claude: gap
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the note of --add
    disposition: filed
    summary: "A parser that ends the program while the note of --add is made gives exit 0 and stores nothing."
```

Codex on ecf7ddd71: NOT CONVERGED, one Major, no Blocker. **Ruled: converged under the round cap:** from the fourth round on only a Blocker is fixed.

**CX4-1, filed as backlog #1151.** True, and seen only with a `raise SystemExit(0)` put into `requests_by_goal`. Neither function that the note calls ends the program today. Backlog #1145 closed the same hole for the loading of the script, not for these calls.

**Flagged lines answered "finding".** The plan marker (4 ids) and the port after teardown (2 ids) are intended and were ruled in the rulings of small-defects-joint; the signal cases (2 ids) in round 2 of small-defects-1146. Nine ids of `scripts/ci-capacity.py` are answered "finding" here for the first time, after "not a loosening" in every earlier round. Read again: they are lines of a case about the advice on which pull request to merge first. Where two runs of one head disagree, origin/master advised by the newer one, and this branch gives no advice. No verdict, refusal or exit code depends on it. **Not a loosening.**

**The bet holds:** no Blocker. The merges lost no line by the reviewer's count, and the suites and checks it ran pass.

**Thrashing or prose floor?** Neither: one edge of an older change, not caused by a fold of round 3.
