Reviewed head: 866d136c82724064ab3d1030436f0e016b70f090

# backlog #868 — check-shipping-sets diagnostics, round 1, Claude half

Subject: `git diff origin/master...HEAD`, which touches `scripts/check-shipping-sets.py` (+89/-5) and
`scripts/mutations/check-shipping-sets.json` (+6 mutations). Fixtures are under
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev868/` (`live.py`, `fx.py`, `mut.py`).
Nothing was written in the worktree except this file.

**I did not run the full self-test.** The lead told me Codex was running it in this worktree, so the 216/216
count comes from Codex, not from me.

## Mandate results

| Claim | Result | Evidence |
|---|---|---|
| (a) no assertion loosened | **HOLDS** | The old `want` was `(395, "846938e2da86df3b", [])`; the new `want` is `(*pinned, []) == (395, "846938e2da86df3b", [])`. A green pin returns the same 3-tuple as before. A moved pin returns a 4-tuple, which is never equal to the 3-tuple, so it stays red. A pin that holds while `optional:` lines appear returns a 3-tuple with a non-empty list, which is red. The two new cases are additive. No other case's pass condition changed in the diff. |
| (b) branch_edges never hides the cause | **REFUTED**, see R1-CL-M1 | the lost-edge fixture below returns `[]` |
| (c) the NOTE cannot make a red read as a pass | **HOLDS**, with R1-CL-L3 | The NOTE contains no `[FAIL]` line and no `self-test cases passed`. It does not match `check-plan-code.NOT_RUN_COUNT` (`(\d+) cases NOT RUN`, because the NOTE has no digit before "NOT RUN"). The rc is still `1 if fail else 0`. |
| (d) no new import edge moves the pin | **HOLDS** | `live.py` run on the worktree gives `395 846938e2da86df3b`, equal to the pin. `check-shipping-sets.py`'s outgoing edges are still only `build-shipped-corpus.py` and `fixture_git.py`. No edge targets an untracked file. |
| (e) each of the six mutations is killed by its named case | **HOLDS** (all 6, not just 3) | `mut.py` applies each manifest edit to a scratch copy of `scripts/`, then evaluates that case's exact `got`/`want` against the mutant. The control is True/True. Mutants 1–3 make case 1 False. Mutant 4 crashes case 1 with `AttributeError: 'list' object has no attribute 'startswith'`, which `case()` turns into a red. Mutant 5 crashes case 2 (`'NoneType' ... startswith`). Mutant 6 makes case 2 False. Bound: this re-implements the two case bodies and does not use the suite runner. |

`fx.py` covered the rest of (b):

| Fixture | branch_edges output | Verdict |
|---|---|---|
| a file renamed into a path with a space (`scripts/b b.py`) | `['scripts/a.py -> scripts/b b.py']` | ok (`-z`) |
| source renamed only (`a.py` to `z.py`) | `['scripts/z.py -> scripts/b.py']` | ok |
| only the TARGET changed | `['scripts/a.py -> scripts/b.py']` | ok |
| detached HEAD | `['scripts/a.py -> scripts/b.py']` | ok |
| `origin/master` absent | `NOT RUN: git merge-base HEAD origin/master exited 128: fatal: Not a valid object name origin/master` | ok |
| shallow clone (`--depth 1`), then a branch | `['scripts/a.py -> scripts/b.py']`; `[]` on the clean clone | ok |
| run under `fixture_git.isolated()` against the real worktree | edges listed, not NOT RUN | ok, so isolation does not blind it |
| **an edge LOST on the branch** | **`[]`** | **R1-CL-M1** |

## Findings

### R1-CL-M1 (MEDIUM) — a pin moved by a LOST edge is diagnosed as `[]`, the exact misreading #868 set out to fix
`scripts/check-shipping-sets.py:286`, and its use at `:3124`.

`branch_edges` filters the **current** `pairs`. An edge the branch removed is no longer in `pairs`, so it can
never be listed. When the branch's only change to the edge set is a removal, the moved pin prints
`{'edges touching files changed since origin/master': []}`. That reads as "this branch touched nothing, so the
move is pre-existing on master", which is the 2026-12-07 misreading that backlog #868 was filed about.

Fixture (`fx.py`, case `lost`): `origin/master` holds `scripts/a.py` and `scripts/c.py`, and each runs
`subprocess.run(["python3", "scripts/b.py"])`. On the branch, `a.py` becomes `x=2` and is committed.

```
LOST before ['scripts/a.py -> scripts/b.py', 'scripts/c.py -> scripts/b.py'] after ['scripts/c.py -> scripts/b.py'] branch_edges: []
```

The pin count goes 2 → 1, so it is red, and the diagnosis is `[]`. A deleted `.py` source, or a deleted target,
gives the same result. The docstring at `:272-273` admits "An edge LOST ... is not listed", but the key text the
reader sees at `:3123` does not say so.

The fix needs to name the cause in this case. Two options:
1. Also list the changed `.py` sources whose edges at the merge-base differ. For example, run `git show <mb>:<f>`
   through `python_loads` for each changed tracked `.py`, and print the result as `gained` and `lost`.
2. At minimum, when the list is empty, return a string that says edges lost on the branch are NOT listed, and name
   the changed `.py` files.

Option 2 should also go in a case whose fixture removes an edge.

### R1-CL-L1 (LOW) — the list is a superset of the cause, so it does not name which edges moved
`scripts/check-shipping-sets.py:286`.

The function lists every live edge that touches a changed file, not the edges that differ from the pin. Run on
this branch, where the pin is green, it returns 7 edges, every one through `check-shipping-sets.py` itself, and
none of them moved:

```
branch_edges: ['scripts/check-explain-wave1.py -> scripts/check-shipping-sets.py', ..., 'scripts/mkt_stage.py -> scripts/check-shipping-sets.py']
```

Every branch that re-pins edits this file, so these 7 will appear on every red. The reader still has to diff by
hand. This is the same root as M1: a gained/lost diff against the merge-base fixes both.

### R1-CL-L2 (LOW) — the call-site wiring is untested: dropping the diagnosis survives
`scripts/check-shipping-sets.py:3121-3124` and `:1570-1571`.

The six mutations exercise `branch_edges` and `renderer_note` as units. Nothing covers where they are called from:
- Replacing `branch_edges(REPO, pairs)` with `[]`, or deleting the `+ ({...},)`, is never observed. On a green pin
  that branch of `pin_got` does not execute. On a red pin the case is red either way.
- Deleting `print(note)` at `:1571` is likewise unobserved.

The new behaviour is reachable only by reading output, and no case reads it. This is the "unit coverage does not
compose" shape. A fix is a case that drives `pin_got`'s diagnostic arm, or a small extracted function
`pin_verdict(pairs, pinned, diag)`, with a deliberately wrong `pinned` and an assertion on the 4th element.

### R1-CL-L3 (LOW) — a builder that cannot be loaded now crashes the WHOLE suite before case 1
`scripts/check-shipping-sets.py:294` and `:1570`.

`renderer_note(REPO)` calls `_corpus_builder()` outside any `case()` and outside the `CannotRun` wrapping that
`decision5` gives the same load. Fixture: a scratch copy of `scripts/` with `build-shipped-corpus.py` replaced by
`def (:\n`.

```
renderer_note RAISED: SyntaxError invalid syntax (build-shipped-corpus.py, line 1)
```

Before this change, that break was a set of named `CANNOT RUN: decision 5 cannot be read` reds and every other
case still ran. Now it is a traceback with no cases run and no summary line. It is still rc 1, so it is never a
pass (claim (c) holds), but it is a loss of diagnosis in a change whose purpose is diagnosis. A renamed
`MARKDOWN_IT` crashes the same way with `AttributeError`. Fix: wrap the call, and on failure print a NOTE that the
renderer check could not run.

## Not checked
- I did not run the full self-test count (216/216 is Codex's). The mutations were evaluated by re-implementing the
  two case bodies, not through `check-plan-code.py --mutate`.
- I did not test a non-UTF-8 path in `git diff -z` output under `text=True`. A decode error would propagate out of
  `pin_got`, and `case()` would turn it into a red, so it is never a pass. I did not run it.
- I did not test a stale local `origin/master` (not fetched). By construction it attributes master's later changes
  to the branch, which is noise and not a pass.
- I did not test a conflicted mid-merge working tree.
- I did not test CI's `actions/checkout` layout. By the `origin/master absent` fixture it gives `NOT RUN`, which
  is honest.

VERDICT: NOT CONVERGED
