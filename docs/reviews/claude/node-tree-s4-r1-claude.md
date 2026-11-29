Reviewed head: 87c8a5c4bdae9eac808f435dbe2cac79ba9a74ac

# node-tree S4 (the views), round 1, Claude half

**Scope:** `git diff origin/master...HEAD` on branch `node-tree-s4-views` (draft PR #659).
- Tasks 17–21 of `docs/superpowers/plans/2026-11-24-goal-node-tree.md`.
- Spec: `docs/superpowers/specs/2026-11-23-goal-node-tree-design.md`.

Mandate: adversarial. I tried to refute each claim, not confirm it.

## What was run (in worktree `.claude/worktrees/node-tree-s4`, at the head above)

| Check | Result |
|---|---|
| `python3 scripts/page_markup.py --self-test` | 207/207, rc 0 |
| `python3 scripts/gen-features-page.py --self-test` | 65/65, rc 0 |
| `python3 scripts/gen-goals-page.py --self-test` | 93/93, rc 0 |
| `python3 scripts/goal-tree.py --self-test` | 651/651, rc 0 |
| `python3 scripts/check-page-links.py --self-test` | 108/108, rc 0 |
| `python3 scripts/check-page-links.py --build --ci` | rc 0; "G8 read 45 node(s) on 2 view(s) (goals, features)" |
| `python3 scripts/check-page-links.py --build` (local, 3 views) | rc 0; "G8 read 45 node(s) on 3 view(s)", 59141 fragments checked, 0 unchecked |
| Built /goals page, inspected by hand | 45 cards (23 bare, 22 full). Every node with `was:` is a full card |
| A scratch fixture driving `match_rows` / `subtree_open` / `render` (outside the repo) | Matches the reading in N2 below |

**Not run:**
- The mutation sweep (`check-plan-code.py --mutate`). I checked each new manifest entry's name and case against its case by reading, not by running it.
- W4 for `check-shipping-sets.py`.

## Findings

No BLOCKER or MAJOR finding.

### M1: a bare node drops its `was:` and `done:` lines (MINOR)

**Where:** `scripts/gen-goals-page.py:821`, in the `render_goal` bare branch.

**Defect:** the bare branch emits only the slug, the cross-view links and the sentence. `is_bare` (`:453`) checks three things only: no anchored document, no ADR and no request. It does not check `was:` or `done:`.

**Failure scenario:** a node gains `done: 2026-12-01` (or `was: old-name`) but has no document, ADR or request. /goals then shows one line with no done mark and no former names. That breaks Task 19's behaviours for the Done and Was lines.
- The old ids still land, because `second_id_html` is emitted. Only the visible text is lost.

**Latent:** today every `was:` node is a full card, and no bare node carries `done:`.

**Untested:** no case drives a bare node that has `done:` or `was:`.

**Fix:** either make `done`/`was` count against bareness in `is_bare`, or render those lines in the bare branch. Add a case either way.

### M2: two logged goals that resolve to one current slug give two `goal-<slug>` sections (MINOR)

**Where:**
- `scripts/goal-tree.py:280` (`resolve_snapshot`);
- `scripts/goal-tree.py:2650` (`tree_blocks`).

**Defect:** `resolve_snapshot` maps each logged goal to its current slug one goal at a time. It never merges two goals that land on the same slug.

**Failure scenario:**
1. A node is given `was: a, b`: a merge of two goals that were logged separately.
2. The newest logged snapshot was taken before the merge, so it still holds goal `a` and goal `b`.
3. /goal-tree then renders two sections with `id="goal-<slug>"`.
4. Any `by_slug`-style map keeps only the last of the two, so half the threads vanish from lookups.

**Who catches it:**
- CI does not build /goal-tree, so CI cannot catch this.
- Only a local `check-page-links.py --build` would catch it, through rule 4 or G8 "one goal- id per slug per page".

**Latent:** no live node has two former slugs that were both logged as goals.

**Fix:** merge the threads of goals that resolve to the same slug inside `resolve_snapshot`, keeping `then` as a list. Alternatively, refuse with MALFORMED.

### N1: a parent node that has no goal of its own is listed as QUIET (NIT)

**Where:** `scripts/goal-tree.py:2650`, `tree_blocks`.

**Behaviour:** if a parent's children carry threads, the QUIET line names the parent but shows no subtree total.

**Not a G7 violation:** nothing is counted twice. But a reader sees "quiet" over a subtree that has activity.

### N2: `subtree_open` counts a row that is shared under a descendant but primary outside the subtree (NIT)

**Where:** `scripts/gen-features-page.py:359`.

**Reproduced with a fixture:**
- Row 2 is tagged `(cloud) (worker)`. It is primary under `gamma` and shared under `kid`, which is a child of `alpha`.
- `alpha` then shows "2 open in its subtree" although only 1 row is primary there.

**Why this is a NIT, not a defect:**
- The spec §2.3 reads "the DISTINCT refs over its subtree", and the code meets it literally.
- The card heading sums (G7's second clause, `g7_refusal`) count primaries only, so the two numbers measure different things.

**Fix:** say so on the page, or in the case named "G7: a parent counts distinct rows".

## Attack points

### 1. Enumerated Behaviors

Every behaviour I traced in Tasks 17–21 is implemented and has a case that can fail. The one gap is M1: no case drives a bare node that has `was:` or `done:`.

### 2. G7 (counting each item once)

**/features:**
- A shared row is excluded at every count site: `open_gaps`, `rendered_gap_counts`, the card headings, and `match_rows`'s `shared` half.
- `g7_refusal` (wired in main at `gen-features-page.py:1939`, before either output is written) refuses a page whose primary counts do not sum to the number of distinct open rows.
- The "double count refuses" case shows the refusal fires on a band that forgot to mark a row shared.

**/goal-tree:**
- `goal_totals` counts distinct `(kind, n)` over the subtree.
- An `also` thread is rendered as one `shared_line`, counted nowhere.
- The mutations "a thread shared in through `also` is added to that node's count" and "items count every ref on every line" name cases that assert exactly that.

I found no way to count one ref twice within a subtree, other than the definitional point in N2.

### 3. G8 (one `goal-<slug>` id per node, links that land)

**Ids and links:**
- `node_id_problems` requires exactly one `goal-<slug>` per node per view.
- Every heading links the other two views (`xview_html` on all three pages). There is a mutation per link.
- A hand-built `#goal-` href is caught by the widened `HREF_LITERAL` and `HOME_PATHS`.

**Old bookmarks:**
- `#g-<slug>` and `#f-<slug>` are emitted as `sid` spans.
- On /features, the bare `<slug>` is emitted too (dropped on a chrome-id collision).
- `#goal-<former>` is emitted on every view.
- On /features, OPEN_HASH_JS follows `data-card`, so an old id opens its folded card.

**/goal-tree:**
- CI does not build it.
- The local `--build` ran G8 over it with 0 problems at this head.
- The remaining hole is M2.

### 4. PRIORITY

**The words:** the `docs/goal-threads.md` line quotes the owner's words byte for byte (compared against the brief).

**One spelling for both outputs:** `priority_line` is the single text spelling. Both `render_text` (`--snapshot --print`) and `agenda_head_html` use it, so the print and the page cannot disagree.

**Escaping:** `agenda_head_html` passes the text through `html.escape` and links only the order slugs.

**Change detection:** the line is in the snapshot (`_priority_fact`) and so in the fingerprint. A change to it is a change a reader sees.

### 5. Deviations

| Task | Deviation | Judgment |
|---|---|---|
| 18 | Duplicate ids are refused by CI rule 4 only, not at build time | Not a loosening of what was agreed: the owner accepted it on 11-28 (ledger `s4-overnight-decisions` item 2). The page still cannot reach master with a duplicate, because rule 4 runs in CI on /features |
| 19 | SystemExit when a goal-threads heading names no node | Correct: it fails loudly, and there is a mutation for "dropped silently" |
| 19 | CANNOT RUN when goal-threads.md is missing | Correct |
| 19 | Cards in tree order | This is what spec §3.1 says |
| 19 | Per-thread PR counts removed | This is what spec §3 says ("/goals does not show activity counts") |
| 20 | Six mutations re-bound | Each re-bound name targets current code, and its case asserts it |
| 20 | Node totals in `<p class="goal-items">` | Fine |
| 20 | Test index `[0][6]` → `[0][-1]` | Keyed to the last element, which survives the tuple growing. Not weaker |
| 21 | The QUIET line carries no links | Consistent with spec §3.1 "others are listed by name only". Only node headings must carry links |
| 21 | `main` returns CANNOT RUN on an unreadable or empty tree | Correct, and the opposite of fail-open. A mutation covers it |
| 21 | Fold-summary regex widened to accept the `xviews` span | Acceptable: it widens only to admit the new span, and the case still asserts the summary |
| 21 | New import edge check-page-links → check-features, pin moved to 368 / d0c8e0dcbcb86c9b | Consistent with the new edges. W4 was not run, which is a process gap, not a code defect |

### 6. Fail-open

No missing or unreadable input yields a green result:
- `read_nodes` returns CANNOT RUN on an unreadable or empty tree;
- gen-goals-page reports CANNOT RUN without goal-threads.md;
- goal-tree returns CANNOT RUN (rc 2) on an unreadable tree or an empty log;
- g7_refusal refuses when a row has no claimed tag.

### 7. Mutations

I read every new entry in the five manifests against the case it names. Each one targets live behaviour, and each named case asserts the property the mutation breaks:
- page_markup: 8 entries;
- gen-features-page: 9;
- gen-goals-page: 11;
- goal-tree: 8;
- check-page-links: 7.

None of them was executed in this round.

VERDICT: CONVERGED
