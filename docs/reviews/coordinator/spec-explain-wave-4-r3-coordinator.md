# Explain plugin wave 4, the goal tree: spec, round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: spec-explain-wave-4
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "P4 (d) and the table name two refusals that still write an earlier page; a missing asks folder or remote does so too."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "No done item observes the session-state.py half of cut 5 on a project whose branch is main."
```

REVIEW GAP: codex — alternation

Claude alone read `98951d52a`. CONVERGED: no Blocker, no Major, two Minors. It ran all 29 facts rows; each reproduced in what a done item or a cut
rests on. The coordinator read the text for both findings and ran no row.

**CL-1, CL-2: accepted.** The fold waits for the review below, which decides its shape.

Thrashing or prose floor? **The gate fired, and the review is convened.** Rounds 2 (CX-2, CX-3) and 3 (CL-1) each hold a finding
that the previous fold caused, all in `done-items`. That is the arming condition as written, whatever the severity.

- CX-2 and CX-3: round 1's fold added done items P8 and P9 whose observations could not fail. A fault of the item.
- CL-1: round 2's fold made P4 (d) name the refusals that still leave a page. It named two of four. The same promise stands in the
  table of section 2, in P4 and in section 4, so one fold must keep three texts equal.

Whether a redesign removes that cause is the question the architecture review answers, narrowly: `done-items` only.

**After the review.** Verdict LAND WITH A NAMED EDIT, `architecture-review-2026-12-29-wave-4-done-items.md`. One cause for all four findings: an
item copies part of a list that stands elsewhere. Round 3's own wording for CL-1 would have been wrong again: five refusals leave the earlier page,
not four, and the backlog file and the features file, one row until now, behave differently.

FOLD: coordinator — the review wrote every text ready to paste (E1 to E7) and a script copied them in; the coordinator added one sentence, that
part J's hours were not argued again. Round 4 goes to Codex.
