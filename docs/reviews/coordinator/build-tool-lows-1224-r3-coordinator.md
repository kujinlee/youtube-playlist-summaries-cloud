# Four small tool fixes (backlog #938, #893, #927, #928): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: build-tool-lows-1224
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - id: CL-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: fixed
    summary: "a str or bytes subclass whose methods lie is recorded as another directory"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: fixed
    summary: "an exception raised by the program's own signal handler while the hook resolves a listing is swallowed"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: fixed
    summary: "an interrupt at the wrong moment leaves a thread marked busy, and all its later listings count as foreign"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: listing-record
    disposition: fixed
    summary: "the case named after asking a value only once stays green when the hook asks twice and drops the answer"
```

REVIEW GAP: codex — alternation

The Claude half ran the five changed suites green.

**This is thrashing, and Phase 6 is convened.** Round 2's three findings were caused by round 1's fold and round 3's
CL-4 by round 2's, all in `listing-record`. That is the rule's own condition, two consecutive rounds in one component.
That CL-4 is about a test and not about the product does not change it: the rule makes no such exception. The other
findings support it. CL-1, CL-2 and CL-3 all come from round 1's fold as well, and CL-1 is round 2's CX-1 in another type.

**Prose floor or structure?** Structure. Each round finds one more kind of value, or one more moment, at which resolving a
path INSIDE the audit hook goes wrong. The question for the review is whether the hook needs to resolve anything itself.

**Nothing is folded before that review.** The four findings are marked fixed because the redesign must answer each of
them; if it does not, the round after it says so. The other three rows (backlog #938, #927, #928) held in every claim and
are not part of the redesign.
