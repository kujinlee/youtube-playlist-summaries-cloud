# Page-build speed (backlog #1045): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-1045-page-speed
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: batch-reader
    disposition: fixed
    summary: "an answer is not checked against the object that was asked for, so an extra line in the output gives later versions to the wrong commits"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Both suites ran (350/350 and 243/243). One finding, accepted.

**CX-1, given BLOCKER by the reviewer, ruled High.** `_batch_blob` takes any line that ends in ` missing` for a clean
answer, whichever object it names. The reviewer showed it with a stand-in for git that prints one line too many; no real
git was shown to do that, so no page is wrong today. It is still accepted, because the function's own docstring says that
nothing is read from an unknown place, and because the binding is cheap. It was there before the round 1 fold, so it is
not fix-caused.

**What the fold must do.** Bind every answer to its request, not only the missing one: a blob answer that belongs to
another request has the same effect and the reviewer's narrower fix would leave it. Git can echo the request in the
header: the input line holds the name twice and the format is `%(rest) %(objecttype) %(objectsize)`. An answer whose
first word is not the name that was asked for is a wrong shape, and the rules for a wrong shape then apply unchanged.

The reviewer's *Not checked* list (each mutation against its case, the page on many repository states, the clean-up of
the child) goes to round 3, which is the Claude half.
