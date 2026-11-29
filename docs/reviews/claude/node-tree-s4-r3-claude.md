Reviewed head: b95a882f759a4c641749bb22356786b78a6e4c03

# Round 3 — `node-tree-s4` — Claude half (adversarial)

**Subject:** the round-2 fold, `bc0249d8`, and its sweep row `ce466fc5`. Both are in `scripts/goal-tree.py`: D1 (`resolve_snapshot` reads `also`, `priority.order` and `done_open[].slug` through `was:`) and D2 (`_merge_threads`, and `changes()` comparing `copies`).

**Result:** no BLOCKER and no MAJOR. Three findings, all low-weight. Two are fix-induced: one NIT about how a line reads, and one MINOR coverage gap in the fold's own new clauses.

**Real-data check.** I ran the fold over the real log (main checkout `.claude/goal-tree-log.jsonl`, 426 snapshots), reading it through the current `docs/features.md`:
- No thread got `copies`. The log's four renames are each one-to-one (`dev-speed-first`, `token-usage-first`, `guard-harness-audit`, `compaction-guards`).
- No slug in `goals`, `also`, `priority.order` or `done_open` was left non-current.

So D2's machinery is never used by today's log. Every scenario below is built by hand.

## Findings

### F1 — NIT — `scripts/goal-tree.py:1432` (`changes()`, the `copies` comparison) — fix_induced: true

**What happens:** when a key gains a second copy between two snapshots, the change line is mute.
- **Setup:** at T1 the key `fix · PR #61` is only under `m-a`. At T2 it is under both `m-a` and `m-b`, and both now map to `merged`.
- **What `changes()` prints:** `[fix] PR #61: open → ⏳ open — PR #61 open`.
- **Why that is mute:** the state is the same and the detail is the same (distinct details are joined, so identical ones collapse). The line says nothing a reader can see. `story()` counts it as "a thread's detail changed".
- **Before the fold** the same pair read `added [fix] PR #61` under `m-b`, which was informative.

**A related case:** the two former goals swap order between snapshots and their copies' details differ. `detail` and `copies` are both in log order, so this prints `open → ⏳ open — d2 | d1` for a pure reordering.

**Bound:** both need two former goals that each held one key in the same era. The real log has no such era (0 of 426 snapshots).

**A fix, if wanted:** key `copies` by the slug each copy was logged under, not by list position. That makes order irrelevant, and the change line can name which former goal's copy appeared or changed.

### F2 — MINOR — `scripts/goal-tree.py:380` (base choice) and `:384` (the `also` union) in `_merge_threads` — fix_induced: true

The fold's docstring states two rules that no case pins. I tested each by hand-mutating an isolated `git archive HEAD` copy and running the full self-test.

**`base = next((c for c in cs if c.get("state") not in LANDED), cs[0])` replaced by `base = cs[0]`:** 656/656 still pass.
- This rule decides the state the page shows when the copies disagree.
- I built the case: copy 1 `merged`, copy 2 `open`. The page shows `⏳ PR #61 · w61 — landed | still open`, which is correct for the rule ("open work beats a landed reading").
- The shipped case only flips the SECOND copy to `merged`. With the mutant, the first copy is still the base and still open, so the case cannot tell the two apart.

**`m["also"] = also` replaced by `pass`:** 656/656 still pass.
- With this mutant, an `also` held only by the non-base copy is dropped.
- The page would then lose a `↔ shared` line, and list that node QUIET.

**Scope:** this is a coverage gap, not a wrong behaviour. Both clauses behave as documented on the inputs I built. It is fix-induced only in that the fold added both clauses without a case.

**A fix, if wanted:** add two inputs to the "one key in two merged goals" case, each with a mutation:
- the FIRST copy landed and the second open;
- an `also` on the second copy only.

### F3 — NIT — `scripts/goal-tree.py:417` (`needs_from_tree`) and `:280` (`resolve_snapshot`) — fix_induced: false

Brief item 2 asked whether any slug a snapshot names is still unresolved. One is: `needs[].ref` where `source == "tree"` is a node slug (`_item("decision", "tree", n.slug, …)`), and it is not read through `was:`.

- **Consequence:** a `proposed:` node renamed while it stays proposed reads in history as `needs you, cleared: a` plus `needs you, new: b`.
- **Arguably correct:** the ask names the name that was awaiting a pick, and that name changed.
- **Not a page defect:** the NEEDS section renders from the live run, never from a logged snapshot.
- **Other slug fields I checked:**
  - `inflight_loose[].goal_undeclared` and `parked_loose[].goal_undeclared` are left as written. That is correct: each was undeclared under the tree it was logged against, because `derive` already resolves ledger goals through `was:`.
  - `parked_loose[].landed` holds thread keys, not slugs.
  - `goals[].placed` carries entry ids.

Recorded for completeness. No change needed unless the coordinator wants the class closed.

## Attack items from the brief, answered

1. **Does `_merge_threads` hold under real inputs?**
   - **Counts and refs (G7):** a merged key counts once. The `merged` totals are `{items: 1, lines: 1}`. Two copies each with `also: [other]` give ONE `↔ shared` line under `other`, and `other` stays at `{items: 0, lines: 0}`. Refs cannot differ between copies, because the key is `relation · refs_text` (`parse_thread_line`).
   - **State when the copies disagree:** the open copy wins, as documented. The weakness is the test gap in F2. In practice the state is derived from the same refs, so the copies agree.
   - **A thread in only one snapshot:** going from one copy to two prints the mute line in F1. `said_through` sees it as a change. That is correct, since the content did change.
   - **The `handed` pairing:** a ledger `fix · PR #70` in the earlier snapshot, then a tracked `side · PR #70` under both `m-a` and `m-b`. This pairs ONCE: `declared on master: [side] PR #70 (was in the ledger as [fix] PR #70 under merged)`, with no false `added` and no false `removed`.
   - **Dead branch:** a ledger copy and a tracked copy cannot share one key, because `ledger_threads` drops a ledger thread whose ref is declared anywhere.
2. **Unresolved `was:` fields:** I read the snapshot schema at `derive()` (`scripts/goal-tree.py:1351-1358`), plus `_priority_fact` and `_done_open_fact`. The only unresolved slug field is the F3 one.
   - An `also` that resolves onto the thread's own goal (`m-a` shared with `m-b`, both now `merged`) is not drawn as shared, and the page has no duplicate `id`.
3. **Do the four mutations each target their fix?** Yes. Each was applied to its own isolated copy, and each makes exactly ONE case fail, the one its `expect` names (655/656 each).
   - The `done_open` half of D1 has no mutation of its own. A hand mutant there (drop `now_of`) is killed by the same priority/done_open case, so that clause is covered.
   - The two uncovered clauses are F2.
4. **Anything else in `git diff origin/master...HEAD` at BLOCKER or MAJOR?** Nothing found.
   - I did not re-review the whole 21-file diff line by line. Round 1 had both halves on it.
   - I spot-checked the fold's neighbours: `said_through`, `story`, the timeline loop, and the by-id `placed` index at `:1458` (an entry id can sit under only one goal, so the merge cannot duplicate it). I also ran the full local link check, which builds `/goal-tree`.

## What I ran

| Command | rc | Result |
|---|---|---|
| `python3 scripts/page_markup.py --self-test` | 0 | 207/207 |
| `python3 scripts/check-page-links.py --self-test` | 0 | 108/108 |
| `python3 scripts/gen-features-page.py --self-test` | 0 | 66/66 |
| `python3 scripts/gen-goals-page.py --self-test` | 0 | 94/94 |
| `python3 scripts/goal-tree.py --self-test` | 0 | 656/656 |
| `python3 scripts/check-page-links.py --build --ci` | 0 | `/goal-tree` NOT RUN in CI mode, by design |
| `python3 scripts/check-page-links.py --build` (local) | 0 | 4 pages including goal-tree, 59397 fragment links, G8 on 3 views |
| `python3 scripts/goal-tree.py --page --out <scratch>` | 0 | 20 MB page, no duplicate `id` |
| 4 manifest mutations, each in an isolated copy | 1 each | each fails only its named case |
| 3 hand mutations (`done_open` resolution, base choice, `also` union) | 1, 0, 0 | the last two survive (F2) |
| a probe of `_merge_threads` / `changes()` over hand-built pairs, and over the real 426-snapshot log | — | as cited above |

The `--page` run printed that the Ask tray was left out ("brief-compose did not finish in 30s"). That happened while the other self-tests were running alongside it, and it is not related to the fold.

VERDICT: CONVERGED
