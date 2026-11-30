Reviewed head: 70a7062d11fad7999b2d40ab6c74e3bfaee4817b

# PR #667: backlog #767 `/features` tally and gap-first order, round 1 (Claude half)

Subject: `git diff origin/master...HEAD`: `scripts/gen-features-page.py`, `scripts/mutations/gen-features-page.json`,
`scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/backlog.md` (rows 767 and 768).
Mandate: try to refute it.

## What was run (worktree at the reviewed head)

| Check | Result |
|---|---|
| `python3 scripts/gen-features-page.py --self-test` | 72/72 passed, 3.4 s |
| `python3 scripts/check-features.py` | clean: 45 nodes, 29 areas each claimed once |
| `check-selftest-counts.py --only gen-features-page.py` | verified (1 of 98 pinned suites, scope `--only`) |
| `check-sweep-growth.py --base origin/master` | **rc=1, REFUSED**: growth 18.1 s against an 18 s allowance (see M1) |
| All-manifest anchor resolve (`check-plan-code.anchor_problems` over every `scripts/mutations/*.json`) | 7005 entries, 0 problems; gen-features-page has 90 entries, matching its pin of 90 |
| Every new or changed entry's `expect` names an existing case | 19 of 19 |
| Built both pages into scratch (`--out`) | features: written, no G7 refusal. backlog: 719 rows, **432 open** |
| Tally read back from the built `/features` page | PRODUCT 19, PLATFORM 14, DEV INFRASTRUCTURE 399; **Total 432**, which equals the backlog page's 432 open rows |
| Gap label before state badge, built page | 45 summaries and 42 `<li>` index lines: 0 with the badge first. The 3 trunk-head `iname` lines carry no badge (the trunk nodes have no state) |
| Trunk links | 3 section ids (`trunk_product`, `trunk_platform`, `trunk_dev-infrastructure`), each the target of exactly one tally row. Every `id` on the page is unique |
| HTML tag balance, whole built page (stdlib `HTMLParser`) | 0 mismatched or unclosed tags |
| Killed by hand on a `git archive HEAD` copy | 6 mutations (below), each red on its `expect` case |

### Hand-killed mutations

| Mutation | Red cases | `expect` case red? |
|---|---|---|
| tally forgets a node's children | 4 (including two existing G7 cases) | yes |
| a section with no tally row passes | 1 | yes |
| g7_refusal ignores the tally's problems | 2 | yes |
| an index line shows the state badge first | 2 (including the rewritten "two levels" pin) | yes |
| the tally's grand total is not held to the distinct open rows | 1 | yes |
| a second trunk section of one name reuses the first id | 1 | yes |

The harness requires each `expect` entry to equal exactly one red case (`check-plan-code.py`, the `expect` loop in
`run_mutations`). It does not require that no other case goes red, so the extra reds above still count as attributed kills.

### Probes of question 1: can a cell disagree with the cards while the refusal stays silent?

`trunk_tally` sums `open_gaps` through `gap_counts`, and `gap_label` now calls the same `gap_counts`. That makes it one
count, not a second parse. `tally_problems` holds each row to the card headings rendered inside the section it links
to, and holds the Total row to the distinct open rows. Edge cases I built:
- **A row claimed by two nodes** (fixture row 2: primary under `pa`, shared under `ib`) is counted once. Covered by a case.
- **A node outside any trunk** is already a `parse_features` error ("sits outside any trunk"). It renders as a
  `trunk_` row with an empty name and the refusal stays silent, but the build already reports the map problem.
- **A trunk with no nodes** gets no section and no tally row, so the two agree.
- **A trunk named `Total`** gets id `trunk_total`. The reader tells it from the Total row by `class="ttot"`, not by
  name, so the refusal stays silent and is correct to.
- **A row with no severity mark** gets a `·` column. The live page has one such row, in DEV INFRASTRUCTURE.
- **Duplicate section names** get `_2` ids and separate rows. Covered by a case at two inputs.
- **A trunk node that claims no area but owns fragments** would be counted by the tally while its card says "not
  counted". `tally_problems` would then refuse the build loudly, so this is not a silent disagreement.

I found no input where a cell disagrees with the cards and the refusal stays silent.

## Findings

**M1 (MAJOR): the branch fails its own PR-only sweep-growth gate.** `scripts/sweep-growth.jsonl` (last line, added by
4d55ca7c) gives this branch 18 s of allowance, and `check-sweep-growth.py --base origin/master` at the reviewed head
measures 18.1 s of growth: "REFUSED — this branch raises the sweep's predicted cost by 18.1 s, 1 s past its allowance",
rc=1. The integer allowance was rounded down from a fractional growth. The 18.1 s may also come from the merge of
origin/master (which brought the cost-table refresh in #665) changing a price. Either way, at this head the gate is red,
and CI runs it on the PR (backlog #755). **Fix:** set `"seconds": 19` on that row, or round the growth up when writing
the row. Re-run `check-sweep-growth.py --base origin/master` to confirm rc=0.

**m1 (MINOR): the trunk-head index line's order is unguarded.** The backlog #767 FAILS IF covers every "index
line". `render_index.nest`'s trunk head (`scripts/gen-features-page.py:478-480`) was reordered correctly: for a trunk
node with `state: built` I measured `<span class="iname">… gaps … subtree … state built</span>`. But `_gap_first`
(`scripts/gen-features-page.py:2067-2070`) reads only `<summary class="nhead">` and `<li>` lines, never the `iname`
span. No mutation covers the `nest` reorder either; the two order mutations bind `render_node` and `line`. Moving
`state_html(tnode)` back to the front of the trunk head would leave all 72 cases green. No live trunk node has a state
today, so nothing renders wrong now. **Fix:** add `re.findall(r'<span class="iname">(.*?)</span><ul>', page, re.S)` to
`_gap_first`'s population, give the fixture one trunk with a `state:` (a trunk slug with `state: built` parses without
error), and add a mutation that moves `state_html(tnode)` to the front of the `nest` head.

**n1 (NIT): the `·` column has no legend.** The live tally shows a `·` column (1 row, DEV INFRASTRUCTURE), and neither
the caption nor the header explains it. A reader cannot tell that it means "no severity mark". **Fix:** use
`title="no severity mark"` on that `<th>`, or a short caption clause when the column is present.

**n2 (NIT): one case name is narrower than what the case checks.** "tally refusal: a trunk row off by one at one
severity is refused" also checks a row that links to no section and a missing row (`scripts/gen-features-page.py`,
around 2090-2101). Two mutations name it as `expect` for those reasons ("a section with no tally row passes", "a tally
row linking to no section passes"). The kills are real, but the name does not say why the case goes red. **Fix:** split
those two inputs into a case named for them, such as "tally refusal: a row pointing nowhere, or a section with no row,
is refused".

VERDICT: NOT CONVERGED
