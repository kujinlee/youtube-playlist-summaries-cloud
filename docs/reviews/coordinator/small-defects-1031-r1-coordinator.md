# CI queue advice and sweep markers: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1031
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the case for runs that disagree
    disposition: fixed
    summary: "No case has a success and then a failure created in one second, which the replaced tie case had."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the case for runs that disagree
    disposition: fixed
    summary: "The case counts the lines of the queue rule, so its positive control also passes on a NOT RUN line."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the Result of row 1031
    disposition: fixed
    summary: "The row says that the re-run of the one measured head started last; it started first, and the green run after it."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the growth row
    disposition: fixed
    summary: "The growth row claims 135 s for three mutations; the gate charges 20 s for two."
```

Both halves on 16e686c78: Codex NOT CONVERGED, Claude CONVERGED. Neither found a fault in the code.

**CX1-1, a Major:** the code gives no advice for that pair. But a mutation that lets it through survives, and the case that was replaced killed it. Codex answered "finding" to nine flagged ids for this one reason: 2b2328349bd1, b5b7eec2b60d, 3e5a30bba213, f87c6e435367, e559b3f3448c, 998d005f01fb, 2e09a20ae366, 580e3de4af87, 14d44e4c6dfc. The next review answers them again.

**CL1-1 and the price of the rule:** on that head the old rule was right and the new one gives no advice. The cost is a missing line of advice, never a refusal, on 1 of 999 heads. It stays.

**Thrashing or prose floor?** Neither: this is the first round.
