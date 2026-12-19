# Round 4 — `explain-w2-s1` — coordinator — NOT CONVERGED (Codex); the Phase 6 stop condition (a) FIRED → retreat C

Half: [`codex/explain-w2-s1-r4-codex.md`](../codex/explain-w2-s1-r4-codex.md) (NOT CONVERGED, 2 BLOCKER), at `0555f9cc1`.
REVIEW GAP: claude — alternation (round 3 was the Claude half).

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w2-s1
halves:
  codex: ran
findings:
  - {id: XB1, severity: BLOCKER, aim: instrument, fix_induced: false, component: ci-pin, disposition: filed}
  - {id: XB2, severity: BLOCKER, aim: instrument, fix_induced: true, component: ci-pin, disposition: fixed}
```

## The stop condition, quoted

From [`architecture-review-2026-12-18-explain-w2-s1-ci-pin.md`](../architecture-review-2026-12-18-explain-w2-s1-ci-pin.md),
written before the fold: abandon B if the fold or the next round shows **"(a) a pin that is green, without a
refusal, on a workflow whose `verify` job does not run the command"**. The retreat is C: restore the pin code to
`a6b28f494`; change only the docstrings and `PIN_FORM`, so they say the pin fails open on the listed forms and counts
any job; file CL1–CL3 as one backlog row. No reader logic is added.

## Rulings

| Id | Finding | Ruling |
|---|---|---|
| XB2 | `env: {A: [ # ] }` followed by `run: <cmd>` and then `]}`. `open_value` counts the bracket inside the `# ` comment as closing the flow collection, so the `run:` line inside it reads as a step: both pins green, no refusal. **Fold-caused** (`be8474aa4`'s `open_value`) | **(a) FIRED → retreat C.** Removing B removes `open_value`, so the defect leaves with it (`fixed` by the retreat commit) |
| XB1 | `if: false` on the spend-log step: both pins green. **Pre-existing**: the line reader at `a6b28f494` answered the same way, and B's docstring stated it as a bound | **Filed** in the retreat's backlog row, with CL1–CL3. The question being answered is "is it run", which `if:` changes, so this bound is wider than a reader bug |

## Dissent, recorded so that this is not an override without a reason

The coordinator would have kept B, for three reasons:

1. XB2's input puts an array in `env`, and it is **NOT VERIFIED** that GitHub accepts that workflow at all.
2. The fix is one line in a function B added: drop a `# ` comment before counting. That is neither a workflow-line
   pattern in a guard nor a second refusal, so stop condition (b) would not fire.
3. C restores a reader that the review measured at 9 false greens on 27 synthetic workflows. Two of those are on
   ordinary shapes: the command in another job, and under `matrix.include`. B measured 0.

`docs/review-method.md` and the house rule on self-authored retreats settle it the other way. The condition was
written before the evidence, by this same process, in terms that leave nothing to judge, and it fired. The gate wins.
B's code stays in git history (`be8474aa4`..`ded940f29`) for whoever picks up the filed row. A redesign that reads
YAML for real (review option A) or repairs `open_value` belongs to that row, never to this branch.
