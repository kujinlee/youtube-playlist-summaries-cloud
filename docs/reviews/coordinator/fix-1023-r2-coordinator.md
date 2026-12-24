# Backlog #1023 and #1027 (stand-in servers that outlive the suite): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1023
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: suite-lifeline
    disposition: fixed
    summary: "the thread that holds the suite lifeline dies when a descriptor number is above the limit of select, and every server that holds it then ends while the suite runs"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: suite-lifeline
    disposition: declined
    summary: "a forked copy of the suite process would share the lifeline of its parent, but nothing in the suite forks its own process"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (2 MAJOR); it ran the suite, 311 of 311.

Rulings:

- CX-1: fixed. The wait uses the standard `selectors` module, which has no such limit. A failure to take one connection
  (no descriptor left) must neither end the thread nor drop a holder it already has. The stand-in's own side gets the same
  wait, so the file has one way of waiting on a lifeline.
- CX-2: declined. The coordinator searched the file: the one `os.fork` is in the text of a fixture script that runs as its
  own program, and there is no `multiprocessing`. Every process the suite starts goes through `subprocess`, which replaces
  the copy and closes these descriptors. The docstring of `suite_lifeline` states the bound in one sentence, so a later
  change that forks the suite itself is warned. No code is added for a caller that does not exist.

Is this thrashing? No. Both findings are in code the round 1 fold wrote, but round 1 reviewed the first draft, so this is
one round with fix-caused findings and not two in a row. A second one in this component arms the design review.
