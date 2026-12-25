# Backlog #998, the owner stop inside the gate: redesign round 4 ruling (coordinator)

Round 4 alternates, so only the Codex half ran, on head `421c029bc`, scoped to the round 3 fold: NOT CONVERGED, one Major
and two Minors. All three were reproduced by the coordinator, all three were caused by that fold, and none is a BLOCKER.
This is the fourth bug hunt, so the round cap (`docs/review-method.md` §0 Q4c) applies: they are filed as backlog #1035.

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: build-998-redesign
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX4-1, severity: Major, aim: deliverable, fix_induced: true, component: check-inventory, disposition: filed, summary: "ids are joined with commas and an id may hold a comma, so two checkpoints can print the same line"}
  - {id: CX4-2, severity: Minor, aim: deliverable, fix_induced: true, component: check-inventory, disposition: filed, summary: "--render given as the value of --root sends the load error to stderr"}
  - {id: CX4-3, severity: Minor, aim: deliverable, fix_induced: true, component: check-inventory, disposition: filed, summary: "an argument iterable that raises escapes main's exception net"}
```

| Finding | Why it is not a BLOCKER |
|---|---|
| CX4-1 | The line is for a reader; the gate compares the sets themselves, never the printed text. No component id and no inventory row id holds a comma today, so today's line is unambiguous. |
| CX4-2 | The exit code is 2 either way. Only the stream is wrong, and only when the root is literally named `--render`. |
| CX4-3 | The command line passes a list, which cannot raise there. Only a Python caller with its own iterable reaches it. |

Until backlog #1035 is done, two sentences in `scripts/check-inventory.py` are wider than the code: that no input value is
printed except through `_show`, and that every unexpected exception returns 2.

**Thrashing or prose floor?** Neither. Every finding here is fold-caused, but round 3's were not, and thrashing needs two
consecutive rounds. All three need code, so it is not the prose floor.

The bet written before this round is LOST on all three counts it could lose on: a Major was found, the r3 fold caused it,
and the first named failure observation (two different checkpoints printing the same line) was produced.
