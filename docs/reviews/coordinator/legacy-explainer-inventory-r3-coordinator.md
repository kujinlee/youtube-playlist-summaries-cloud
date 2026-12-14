# Round 3 — `legacy-explainer-inventory` (backlog #814) — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: legacy-explainer-inventory
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: inventory-stamp, disposition: declined}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: inventory-stamp, disposition: declined}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: inventory-stamp, disposition: declined}
  - {id: R3-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: inventory-stamp, disposition: declined}
```

REVIEW GAP: codex — alternation (Codex ran round 2).

Claude: CONVERGED, 4 Low. It confirmed:
- inventory 0 problems; self-test 43/43, also under Python 3.12.9; page_markup 323/323;
- 38/38 mutations killed, each by the case it names;
- `--stamp` on a copy of the real pages writes nothing.

**The round-3 bet held:** no BLOCKER and no High.

Between rounds, origin/master was merged in (707c2e185). PR #751 had raised the sweep to 96 shards. The branch's own
80 -> 81 change was dropped for master's 96, because 96 still fits with this branch's 45 mutations: `sweep-costs.py --fit`
gives 7428 of 7980 s, 7% to spare.

**Declined, and FILED as backlog #964.** All four are in `--stamp`, a tool run by hand. None occurs on any tracked page,
and each fails loudly, not silently:
- **R3-CL-L1** (version-dependent title parse): the CI check (`check-explainer-inventory.py`) reports mark/banner
  disagreement.
- **R3-CL-L2** (`>` inside a `</title>` attribute): the same check reports the doubled mark.
- **R3-CL-L3** (malformed inventory lines skipped by `--stamp`): the check reports them on every run.
- **R3-CL-L4** (CRLF to LF): no tracked page has `\r`.

The row carries the reviewer's two-line fixes: after stamping, assert `page_markup.historical(result) == reason` (covers
L1 and L2); exit 2 on inventory problems (L3); and `newline=""` (L4). They are not folded here because each needs a red
case and a mutation, which would make this round's fixes non-trivial and owe a fourth hunt. That hunt is past the cap,
for Lows only.
