# Guard fixes (backlog #909, #911, #991): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-guard-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: true
    component: sweep-growth-row
    disposition: fixed
    summary: "the r1 fold added three mutations and the branch's growth allowance still counted eight, so CI would refuse the branch"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: typed-span
    disposition: fixed
    summary: "a dated line read on the last day datetime holds raises OverflowError instead of being refused"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: ended-early-bound
    disposition: fixed
    summary: "the bound says a decorated body not so named is always located in the wrapper, and a deeper frame that is so named wins"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — each finding names its own fix, and the fold makes no choice the review did not make. Round 3 goes to
Codex, the half that did not write it, so round 3 has a second Codex half in a row instead of the Claude one.

**Levels.** Codex gave CX-1 MAJOR: Medium here, since CI refuses it loudly and nothing wrong could merge. CX-2 needs a
clock on 9999-12-30 or later, so it is Low; it is the sibling of r1's CL-4, in the same function, that the r1 fold missed.

**What the fold did.**

1. **CX-1.** A second row of 4 s: three for the r1 fold's mutations, one for this fold's.
2. **CX-2.** `b - now <= END_SLACK`, as the backwards test already reads. `END_SLACK` has no third use and no other
   line adds to `now`. One case, red with the OverflowError before the change, and one mutation. The r1 CL-H1 mutation is
   re-bound to the changed line.
3. **CX-3.** The bound now says the deepest frame that is so named wins.

**Not thrashing.** The two fix-caused findings are in different components, and round 1 had none.

**Not checked by this half, for round 3:** the push layouts of the hook (its lines are unchanged), every manifest entry's
attribution, and two ways of breaking each case.
