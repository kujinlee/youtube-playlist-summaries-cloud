Reviewed head: 5000cb650d3e45e3cc8be3391b8bcb0138a2f33d

# land-1208b-shards — round 3, Claude half

Subject: `git diff d7cd28d8..HEAD`. The only code change is commit 5000cb65, `scripts/check-shipping-sets.py`: the
Phase 6 pinned edge-set case moves from `(398, "488edc497754139b")` to `(400, "ac7f199cd1216399")`. The other files
in the delta are review notes, a verdict JSON and one decision-log row (docs only).

Mandate: refute that the re-pin is correct and complete.

## Result of the refutation attempt

The NUMBER and HASH hold. The recorded CAUSE of one of the two edges is wrong.

- Edge set recomputed with the script's own `edge_pairs` over `tracked()` `.py` files (live tree at HEAD), and with
  the script's own `edges_at` (a `git read-tree` + `checkout-index` of the commit into a throwaway dir — git's own
  checkout, isolated from this worktree) at `land-1208` (bf2533a4), `HEAD` and `d7cd28d8`:
  - live HEAD: `(400, 'ac7f199cd1216399')`; `edges_at(HEAD)` and `edges_at(d7cd28d8)`: the same.
  - `edges_at(land-1208)`: `(398, '488edc497754139b')` — equal to the old pin.
  - gained vs land-1208: exactly `scripts/goal-tree.py -> scripts/ask_answerer.py` and
    `scripts/goal-tree.py -> scripts/goal-tree.py`. Lost: none.
  - Both enter through `scripts/goal-tree.py`, changed only by 9433eafb / 204413bd / merge 1923966c (backlog #851,
    fix-851-ask-recompose). The other twelve `.py` files land-1208..HEAD changes contribute no edge.
- d7cd28d8 already carried the 400-edge set, so round 2's head had the stale pin; 5000cb65 is the fix and nothing
  since moves an edge.

## Findings

### MEDIUM-1 — the self-edge's recorded cause is wrong: it is not `regenerated_mark('goal-tree.py')`

`scripts/check-shipping-sets.py:3559-3561` (and the 5000cb65 commit message) says:

> `goal-tree.py` -> `goal-tree.py` (it names itself in `regenerated_mark('goal-tree.py')`, which the reader counts as a reference)

The reader does not count that call. A string handed to an arbitrary call is not an edge to `python_loads`; minimal
reproduction, run through the script's own `python_loads`:

    python_loads("scripts/goal-tree.py", "import ask_answerer\nx = ask_answerer.regenerated_mark('goal-tree.py')\n")
    -> ({'scripts/ask_answerer.py'}, [])        # the import only, no self-edge

Split by component over the real file: `_Loads(...).paths()` yields no self-candidate; `name_tables` yields
`scripts/goal-tree.py`. The only all-bare-script-name literal in the file is the new #851 self-test's EXPECTED tuple:

    scripts/goal-tree.py:8863:             ("goal-tree.py", "goal-tree.py"))

`name_tables` (`check-shipping-sets.py`, "a dict, list, tuple or set literal whose every value is a string that is a
bare script file name") reads that 2-tuple as a table of sibling scripts. At land-1208, `name_tables` over
goal-tree.py yields no self-edge, although the file already names `goal-tree.py` 10 times (docstrings, argv strings).

Why it matters: the count is right, but the comment is a provenance record for the pin. A later change that edits
line 8863's expected value (or line 4380) will move the pin in a way the comment says the opposite of: removing the
`regenerated_mark` call leaves 400, rewriting the test tuple drops it to 399. Fix: reword the ⟳ 2026-12-09 comment
(and nothing else) to name `name_tables` reading the self-test's expected tuple at goal-tree.py `("goal-tree.py",
"goal-tree.py")`. Not a BLOCKER: the gate's verdict is correct.

### LOW-1 — the self-edge is a reader false positive, but of a class that is already pinned, so the pin hides nothing new

Q2 of the mandate. A test's expected-value tuple is not something goal-tree.py executes, so by the reader's own
definition ("the repo-relative files `rel` EXECUTES") the edge is spurious. It is harmless to any closure (a file
always contains itself) and it is not new as a class: the live set already holds nine other self-edges —
`agent-watchdog.py`, `begin-plan.py`, `check-page-links.py`, `check-plan-code.py`, `check-selftest-counts.py`,
`codex-review.py`, `compaction-state.py`, `fixture_git.py`, `mkt_stage.py` — and six of them
(`check-page-links`, `check-plan-code`, `check-selftest-counts`, `codex-review`, `compaction-state`, `mkt_stage`)
get it from `name_tables` too (two of those also from `_Loads`). Pinning it is therefore consistent with the existing pin. If tightening is
wanted, it belongs in `name_tables` (e.g. a literal of one repeated name, or a literal in a `case(...)` expected
position, is not a table) and is a separate backlog item, not a change for this branch. File, do not fold.

### No finding — mutation anchors (Q3)

`scripts/mutations/check-shipping-sets.json`: 254 edits, every `edits[i][0]` occurs exactly once in
`scripts/check-shipping-sets.py` at HEAD. No manifest contains `488edc497754139b`, `ac7f199cd1216399` or
`pinned = (`; the only anchor near the pin is `    if got[:2] == tuple(pinned):\n` (in `pin_verdict`, unchanged),
which still resolves once. A sweep over all `scripts/mutations/*.json` edits whose file the script could resolve:
8288 anchors, 0 not-exactly-once. No manifest file changed in d7cd28d8..HEAD.

### No finding — self-test (Q4)

`python3 scripts/check-shipping-sets.py --self-test`: rc 0, last line `241/241 self-test cases passed`; 0 FAIL /
CANNOT RUN lines.

## Commands run (cwd = this worktree)

| Command | rc |
|---|---|
| `git rev-parse HEAD land-1208`; `git diff --stat d7cd28d8..HEAD`; `git show 5000cb65 -- scripts/check-shipping-sets.py` | 0 |
| scratch script `r3edges.py . land-1208 HEAD d7cd28d8` (loads the script, `edge_pairs(tracked .py)` live + `edges_at(rev)`, diffs, lists self-edges) | 0 |
| `git log --oneline land-1208..HEAD -- scripts/goal-tree.py scripts/ask_answerer.py`; `git diff land-1208..HEAD -- scripts/goal-tree.py` | 0 |
| inline python: `_Loads` vs `name_tables` split over goal-tree.py; minimal `python_loads` repro; `name_tables` over `land-1208:scripts/goal-tree.py` | 0 |
| inline python: locate the all-bare-name literal (line 8863) | 0 |
| inline python: classify the nine pre-existing self-edges | 0 |
| inline python: anchor-uniqueness over `scripts/mutations/*.json` and over `check-shipping-sets.json` alone | 0 |
| `python3 scripts/check-shipping-sets.py --self-test` | 0 (`241/241 self-test cases passed`) |

Note: instead of a scratch `git worktree add` at land-1208, the base set was built with the script's own `edges_at`
(git's `checkout-index` into a throwaway directory with its own index and git dir), which reads the commit and not
this worktree. No worktree was created, so none needed removing. Nothing was committed, pushed or stashed.

VERDICT: CONVERGED
