Reviewed head: 7b2d9ab9de70ae2e4420d0e6317dd955b9c203b4

# goal-open-rows — adversarial review, round 1 (Claude half)

Backlog #768. Range `origin/master..HEAD` (d7d63d4e, 7b2d9ab9). Every experiment ran on a `git archive HEAD` copy
under `mktemp -d` or through an importing probe script in the scratchpad; nothing in the worktree was edited except
this file and its verdict.

## Findings

### H1 (High) — an empty, header-less or garbled backlog draws "0 open backlog rows on /features" under every goal

`scripts/goal-tree.py:3769` (`read_open_rows`) promises "Never raises and never a silent zero: an unread backlog is
the tree's ⚠ CANNOT RUN line". `scripts/gen-features-page.py:951` (`open_rows_by_node`) promises "Raises on an
unparseable table". Both hold only for a file that cannot be OPENED or DECODED. Measured with
`read_open_rows(<tmp checkout>, nodes)` and `tree_lines(...)`:

| `docs/backlog.md` content | `"error"` returned | lines drawn |
|---|---|---|
| missing (the self-test's case) | yes | ⚠ CANNOT RUN |
| bytes `\xff\xfe…` | yes | ⚠ CANNOT RUN |
| empty file | **no** | `⋯ 0 open backlog rows on /features` under every goal |
| `# Backlog\n\nnothing\n` (no table) | **no** | same |
| header + one row `| x9 | broken | x |` | **no** | same |

`backlog_page().parse` returns `[]` for all three without raising, and `open_rows_by_node` never passes the parser's
`unread` out-parameter, so a refused row is also dropped silently from a non-empty backlog (an undercount). This repo
already treats a refused line as a problem in the same file: `needs_from_backlog` (`goal-tree.py:1618`) collects
`unread` and surfaces "N line(s) of docs/backlog.md the row parser could not read". /features' `collect` has the same
blind spot (pre-existing, and the two pages still agree), but the new line is the one that states, in words, that the
goal has zero. Fix: pass `unread` through `open_rows_by_node` and raise (→ CANNOT RUN) when it is non-empty or when
the parse yields 0 rows from a file that has an items table; add the empty/no-table case to `_cases_768`'s CANNOT RUN
case next to the missing-file one.

### M1 (Medium) — a goal whose node claims no area reads "0 open backlog rows on /features"; /features says "gaps not counted"

`scripts/goal-tree.py:2769` (`if not gaps: return "0 open backlog rows on /features"`), against
`scripts/gen-features-page.py:336-342` (`gaps_html`): a node that claims no area and inherits none is drawn as
`claims no area — gaps not counted`, with the docstring "so '0 gaps' would read as 'nothing open' — the misreading the
count was added to end". Rendered /features from HEAD on the real tree and compared every node's card label with
`open_rows_line` over the real backlog: the numbers agree on all 45 nodes, and the label disagrees on 10 —
`product, share-and-download, shared-dig-deeper, cloud-sync, platform, serve-path-bounding, dev-infrastructure,
token-usage, memory-recall, memory-hygiene`. `token-usage`, `memory-hygiene` and `product` are goals in
`docs/goal-threads.md`, so the live tree would tell the owner "0 open" for a goal /features explicitly declines to
count — the exact "a quiet goal looks finished" reading backlog #768 exists to end. Same class, smaller: a snapshot
goal whose slug is not a node at all (undeclared, or unresolvable through `was:`) gets
`open_rows["by_node"].get(slug) or []` (`:2786`) → "0 open backlog rows on /features", linked to
`/features#goal-<slug>`, an anchor /features never emits (probe: goal `ghost`). Fix: carry "not counted" (no area, or
not a node) through `by_node` (e.g. `None` vs `[]`) and draw /features' own `NO_AREA` wording, or no line, instead of 0.

### L1 (Low) — no case pins the no-area / not-a-node goal

`_cases_768` builds node `c` with `areas: gamma` (a claimed area with no rows), so the zero case never meets a node
`gaps_html` would mark `NO_AREA`. A case asserting the goal-tree wording against `gaps_html` for an area-less node
would have caught M1.

### Informational (not findings)

- **(2) /features output unchanged by the `collect` → `backlog_bands` refactor.** Two `git archive HEAD` copies, one
  with origin/master's `gen-features-page.py` swapped in, same inputs, each `--out` to a mktemp dir: the HTML differs
  only in the chrome's `generated … · <sha>` stamp (the copies' own commits).
- **(1) agreement.** Probe tree with a multi-area row (`(alpha) (beta)` → primary a, shared into b), a child-node row
  (counted on the child, not the parent — matching the card, which is per node), a ✅ row (out), a no-severity row
  (`·`, matching the card's `1·`), an unclaimed-area row (on neither page), and a row named by a thread under a
  DIFFERENT goal: counts and glyphs match /features' card in every node with an area.
- **(3) exclusion.** `page_backlog_refs` takes refs from every thread of every goal; a hidden row is still in the
  `· M open on /features` total and in the `already a thread` count, so it is neither lost nor counted twice; shared
  rows are dropped by `open_gaps` before the line sees them.
- **(4) anchor.** `key_link("node", slug, view="features")` = `/features#` + `node_id(slug)`; /features' card id is
  `frag_id(slug)`, which equals `node_id(slug)` for every SLUG-shaped name. Live goals are resolved through `was:`
  (`resolve_snapshot`, `:3901`) before drawing, so a renamed slug links its current card; the card also carries
  `card_second_ids` for the old one.
- **(6) the cases bite.** On a copy: `page_backlog_refs` → `return set()` turned 2 of the 6 #768 cases red (the
  agreement and the exclusion case); `open_rows_line`'s zero branch → `return None` turned the ZERO case red.
- **(7) load edge.** `goal-tree` now loads `gen-features-page` by path (`_sibling`), and origin/master's goal-tree
  did not (0 occurrences). `check-shipping-sets --map docs/marketplace/components.json` → `0 gaps`, rc 0 (both
  components are in package `comprehensibility`).
- Commit d7d63d4e edits `docs/backlog.md`, and 7b2d9ab9 edits `scripts/sweep-growth.jsonl` and
  `scripts/mutations/expected_mutations.py` — files the shared-object guard reserves for the coordinator at landing.
  Already committed, so per the guard they stay; the coordinator should know they are on this branch.

## rc table

| command | rc |
|---|---|
| `goal-tree.py --self-test` | 0 (662/662) |
| `gen-features-page.py --self-test` | 0 (73/73) |
| `gen-backlog-page.py --self-test` | 0 (253/253) |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 (0 gaps) |
| `check-selftest-counts.py --only scripts/goal-tree.py scripts/gen-features-page.py` | 0 |
| /features render, origin/master vs HEAD script, same inputs | 0 / 0, identical but for the SHA stamp |

## NOT RUN

- The goal-tree mutation slice (~57 min; CI runs it) — by design.
- `goal-tree.py --page` / `--print` against the real ledger and log (forbidden here: they read the main checkout's
  state); the real-tree comparison above used `read_tree` + `read_open_rows` + `open_rows_line` directly against a
  /features page rendered to a mktemp dir.
- Timings: none reported.

VERDICT: NOT CONVERGED
