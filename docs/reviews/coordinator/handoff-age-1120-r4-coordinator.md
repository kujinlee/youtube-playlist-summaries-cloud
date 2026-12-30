# The handoff's age and the summary's text (backlog #1120, #1119): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: handoff-age-1120
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: handoff line
    disposition: filed
    summary: "A complete history of origin/master is called a part when another branch of the repository is shallow."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: handoff line
    disposition: filed
    summary: "The 4 s bound covers the git calls and not the parsing of a very large log."
```

REVIEW GAP: claude — alternation

Codex read `ea57312e9`, the tree that merges: NOT CONVERGED, no Blocker, two Majors. This is the fourth bug hunt, so the round cap applies (review-method, section 0, Q4c): a finding that is not a Blocker is FILED. Both are in backlog #1126. No code changes after this round.

**Why neither is a Blocker.** Both make the line say less than it knows ("or more"), never more. Nothing newer than the handoff is hidden. CX4-1 needs a repository in which one branch is shallow and origin/master is whole. CX4-2 was shown with a simulated git and a history of 300,000 commits; the excess was 0.34 s.

**CX4-2's cause** is the redesign of round 2, which took the limit on commits away. That trade was made knowingly: the limit gave wrong statements about ordinary histories, and its absence costs time only on huge ones.

**Thrashing or prose floor?** Not thrashing: round 3 found no Blocker and no Major, and rounds 2 to 4 each found rarer histories, not a defect of ordinary use.

**Codex's question G, "a loosening".** The case and the mutation it names tested the limit on commits, which no longer exists. No gate or check accepts more than before.

The bet in the decision log (no Blocker) is won. The review ends here.
