# Small harness defects joined: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: small-defects-1127
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: what a case that no longer races the clock still sees
    disposition: declined
    summary: "The drip case passes a probe whose deadline is 1.5 times longer and whose limits are divided by 1.5."
```

REVIEW GAP: claude — alternation

Codex on 1ff113ba4: NOT CONVERGED, one Major, no Blocker. The bet of round 4 is won.

**CX4-1, declined.** The plant changes the deadline and each of three limits by the same factor, so that the code reports a time that it does not keep. The plain mistake, a deadline 1.5 times longer, turns the case red (Codex's own run), as do a longer one with capped limits and a second ask (round 3 of backlog #906). A clock passed in for this alone would add a parameter to production code to stop a defect that nobody makes by accident. The bound is this: the case believes the limits it is given.

**Held:** the join lost no line of either side in the files Codex compared.

**Not checked by Codex:** the manifests of mutations, the payload trials of compaction-state.py, the folder states of claim D and most flagged places. Before the join, each side's flagged places were gone through by a Claude reader; what is left on HOLD is read line by line before the merge. The mutations are run by CI.
