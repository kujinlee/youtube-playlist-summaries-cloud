# Round 1 — `features-tally-767` — coordinator — five findings, all fixed

Subject: PR #667 (backlog #767), branch `page-coherence-767`, reviewed at `70a7062d` (Codex) and the same head
(Claude): the `/features` page-top tally by trunk and severity, its self-refusal, and the gap-first heading order.

- Codex: `docs/reviews/codex/features-tally-767-r1-codex.md`. 1 MAJOR, 1 MINOR. NOT CONVERGED.
- Claude: `docs/reviews/claude/features-tally-767-r1-claude.md`. 1 MAJOR, 1 MINOR, 2 NITs. NOT CONVERGED.

Severities map MAJOR → High, MINOR → Medium, NIT → Low, the set `check-review-decision.py` validates.

```yaml
round: 1
fixes_nontrivial: true
subject: features-tally-767
halves:
  claude: ran
  codex: ran
findings:
  - {id: M1, severity: High, aim: instrument, fix_induced: false, component: sweep-growth-row, disposition: fixed}
  - {id: CXm1, severity: Medium, aim: deliverable, fix_induced: false, component: tally-sections, disposition: fixed}
  - {id: m1, severity: Medium, aim: instrument, fix_induced: false, component: gap-first-order, disposition: fixed}
  - {id: n1, severity: Low, aim: deliverable, fix_induced: false, component: tally-legend, disposition: fixed}
  - {id: n2, severity: Low, aim: instrument, fix_induced: false, component: tally-refusal-cases, disposition: fixed}
```

**M1 (both halves): the branch failed its own sweep-growth gate.** The row allowed 18 s; the gate measured 18.1 s.
The row was rounded down from a fractional growth. After the fold's three new mutations, the gate measures 21.0 s.
The branch's single row now allows 22 s, rounded up, and `check-sweep-growth.py --base origin/master` returns rc 0.

**CXm1 (Codex): a trunk with no node had no tally row.** `trunk_tally` read its rows from `group_tree`, which groups
NODES, so a slugless `##` with nothing under it vanished. `map_trunks` now reads the map's trunk headings with
`parse_features`' own heading test. `sections` adds each empty trunk to the groups at its place in the file, and both
the page sections and the tally read `sections`. An empty trunk gets an empty section and a row of 0s, and the
refusal sees the two agree. Case: "tally: an empty trunk keeps a row of 0s linking its section", over two maps
(the empty trunk in the middle, then last). It failed before the fix and passes after. A mutation dropping the empty
trunk is killed by that case. ⚠ Bound: `main` passing `trunks=map_trunks(map_text)` is not reachable from the self-test.
Dropping that argument would leave the live page as it was before this fold, and no case would go red. The live map has
no empty trunk today.

**m1 (Claude): the trunk head's index line order was unguarded.** `_gap_first` now also reads the `iname` span. The
fixture's PROD trunk carries `state: built`, and the order case expects 10 ordered lines (was 8). A mutation moving
`state_html(tnode)` to the front of `render_index`'s trunk head is red on that case.

**n1: the `·` column had no legend.** Its header carries `title="no severity mark"`, and the caption explains `·`
when the column is shown. The reader `rendered_tally` now accepts attributes on a column header, which the existing
`·`-column case caught at once. Case: "tally: the no-mark column says what it is" (shown vs not shown), with a
mutation.

**n2: one case name was narrower than what it checked.** The two inputs (a row pointing nowhere, a section with no row)
now form "tally refusal: a row pointing nowhere, or a section with no row, is refused". The two mutations that named
the old case for those reasons now name this one, and both are still killed.

A further case, "map: every `##` heading is a trunk, a deeper one is not", drives `map_trunks` at two literal maps.
`check-fixture-variation.py` refused a single argument expression without it.
