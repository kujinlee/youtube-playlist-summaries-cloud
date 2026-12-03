# Round 1 — `goal-open-rows` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: goal-open-rows
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: false, component: cannot-run, disposition: fixed}
  - {id: CH1, severity: High, aim: deliverable, fix_induced: false, component: cannot-run, disposition: fixed}
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: no-area-node, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: no-area-node, disposition: fixed}
```

Codex: `docs/reviews/codex/goal-open-rows-r1-codex.md`. Claude: `docs/reviews/claude/goal-open-rows-r1-claude.md`.

**XH1 and CH1 are the same defect, found independently by both halves: a false zero.** In these cases every goal prints
"0 open backlog rows on /features" instead of ⚠ CANNOT RUN:
- an empty backlog;
- a backlog with no Items table;
- one containing only `garbage`;
- one whose open row the parser cannot read (`⭐5`).

`open_rows_by_node` never asks for the parser's `unread` output and does not check that the Items table exists. Fix:
treat a missing table or any non-empty `unread` as CANNOT RUN, and add cases for each of the four inputs.

**CM1 and CL1: a node that claims no area is not "0 open".** /features says "claims no area — gaps not counted" for these
nodes; /goal-tree must say the same, never "0". Three live goals are affected (`token-usage`, `memory-hygiene`,
`product`). A goal with no node at all must not link to an anchor /features never emits. Fix: carry the no-area state
and the no-node state through to the goal-tree line, and add a case for each.

**Held, according to both halves:**
- /features renders identically on master and on this branch from the same inputs.
- The counts agree on all 45 real nodes.
- The exclusion neither hides a row from both pages nor counts it twice.
- The anchors match, renamed slugs included.
- The hand-applied mutations went red.

**Route: ACCRETE.** Both fixes are local, and neither finding was caused by an earlier fold.
