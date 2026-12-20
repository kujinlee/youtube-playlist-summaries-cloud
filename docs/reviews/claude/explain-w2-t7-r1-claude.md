Reviewed head: e5cbe8457fe92373450f0651238ceb2be6a821b1

# Explain wave 2 Task 7 (cut E): Claude adversarial review, round 1

Scope: `git diff 402f9a7d5..e5cbe8457`. Plan: `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` → Task 7.

## What was run (all at e5cbe8457)

| Check | Result |
|---|---|
| `gen-backlog-page.py --self-test` | 286/286, rc 0 |
| `check-features.py --self-test` | 132/132, rc 0 |
| `check-explain-waves.py --self-test` | 244/244, rc 0 |
| `check-features.py` (live tree) | rc 0 |
| W-7: `check-shipping-sets.py --closure … --subset explain-wave-2` | `0 gaps`, rc 0 |
| `check-explain-waves.py --wave 2 --run --require <W-5's seven ids>` | `7 met, 6 not met, 0 not run`, rc 0 |
| `check-explain-waves.py --wave 1 --run --only closure-generator,closure-runner` (behaviour 6) | both MET, sets unchanged (11 / 25 components) |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once (121 manifests) |
| Manifest lengths vs `expected_mutations.py` | gen-backlog-page 108, check-features 81, check-explain-waves 165; all equal |
| `check-sweep-growth.py --base origin/master` | growth 1,313.8 s ≤ allowance 1314 s, OK |
| The 4 new and 2 re-pointed mutations, each applied in a full copy of the worktree and that file's `--self-test` run | all 6 killed; every case each one names went `[FAIL]` |

## The brief's six questions

1. **The epic refusal is still enforced on every PR.** `check-features.py:659` passes `settled_slugs(nodes)` to
   `kind_problems`, which calls `bp.parent_errors(rows, slugs)` (`:468`) with a set. Nothing passes None there.
   CI runs `check-features.py` (`ci.yml:698`) and, through W-5, `w2-epic-still-refused`. That target is MET:
   the planted row 1012 `epic: w2-no-such-node` gives rc 1 and is named. An unknown `epic:` cannot get through CI
   end to end. If someone changed check-features to pass None, the existing case "⛔ #394: a parent naming a
   missing row or an unregistered anchor FAILS the gate" would go red (it reads `kind_problems` with a set), and
   so would the W-5 target.
2. **Moved and dropped cases.** The dropped proposed-node case is covered. check-features "⛔ F3: an epic naming a
   proposed node FAILS the gate" (`:865-870`) asserts the same refusal message for the same input class (a
   `proposed:` node). It also asserts that the settled set still holds `feature-map`, and its manifest entry
   "settled_slugs keeps proposed nodes" is the counterpart of the removed generator mutant. The former-slug case
   moved through the real path (`kind_problems` → `parent_errors`), with the same assertion. The "never an empty
   vocabulary" case moved too, but it now asserts something different; see L1.
3. **`parent_errors` with None.** Three callers pass a set: check-features `:468`, and the generator's self-test
   cases at `:3164` and `:3172`. Their behaviour is unchanged. Two places pass None: `main` and two self-test
   cases. Under None, the epic judgment the page used to make is now made only by `check-features.py`, which is
   intended (spec, cut E).
4. **The epic span.** `html.escape(str(v))` escapes `<`, `&` and both quote characters (`quote=True` by default).
   `EPIC_TITLE` is a constant with no quote character in it. A grep of scripts/, tests/, lib/, app/, components/
   and docs/explainers/ found nothing outside the generator that expects the old `/goals` link or the
   `chip parent` markup.
5. **W-7 and W-5.** If the step is removed or turned into a comment, the pin goes red, and the mutation naming
   wave 1's subset is killed. Detecting a reshaped step is limited by `step_runs` in the same way as the earlier
   W-4 and W-5 pins, so that limit is not new here. Both closure targets are MET at this head, so W-5's extended
   `--require` exits 0. After a merge, any new load reached from gen-backlog-page would turn
   `w2-closure-generator` red. That is the intended ratchet.
6. **Mutations.** See the table. The "restore the load" mutant is killed trivially by behaviour 1, because its
   replacement text contains the name. It is also killed independently by behaviour 2: the world has no
   features tree, so the run fails.

## Findings

### L1 (LOW). The moved "grammar problem FAILS" half passes on rc 1 for an ambient reason
`scripts/check-features.py:1289-1293`. `_drive_tree` rebinds only `FEATURES`, so `main` still reads the REAL
`docs/backlog.md`. Against the one-node tree `x`, the real backlog's epics already fail. I ran
`kind_problems(<real backlog>, settled_slugs(<tree x>))` and got
`row 23: epic: corrections-in-cloud …` and `row 75: epic: status-visibility …`. So `rc == 1` would hold even if
grammar problems stopped failing the gate.

The third element only proves the problem is PRINTED, not that it FAILS. The original generator case asserted
something stronger: `node_slugs` RAISED on a grammar problem and never returned a vocabulary.

Failure scenario: someone edits `main` so that `parse_features` problems print as warnings and are not added to
`problems`. This case stays green. Verified by running the expression above; the mutant itself was not run.

Fix: give the drive a backlog with no `epic:` row (rebind `BACKLOG` as well), or use a tree whose single node
is the epic the backlog names.

### L2 (LOW). The new `_world_run` subprocess adds an `unresolved:` census line to W-7
`scripts/gen-backlog-page.py:4918`. The W-7 output now prints
`explain-wave-2: unresolved: scripts/gen-backlog-page.py:4918 — a load this reader did not resolve … listed, not checked`.
It does not count as a gap, and W-7 still prints `0 gaps`. But it is one more line a reader learns to ignore in
the census, and it comes from a self-test helper, not a real load. Verified by running the W-7 command. I did not
diff it against the base. Optional: leave it as is and note it in the PR as expected.

VERDICT: CONVERGED
