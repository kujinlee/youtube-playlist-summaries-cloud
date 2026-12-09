Reviewed head: a51d7a6973adeea1322d17f53a33a5abe862cb24

# fix-883-restored-bytes — round 1, Claude half

Subject: `git diff 21cc64a0..a51d7a69`, backlog #883 (R3-CL-M1 of
`docs/reviews/claude/fix-870-union-log-r3-claude.md`): `scripts/check-review-recorded.py`
(`_master_moved`, `tail_candidates(moved=)`, the overlay arm in `round_tail`, `diff_argv(to=)`),
`scripts/mutations/check-review-recorded.json` (+9 mutations) and the pin in
`scripts/mutations/expected_mutations.py` (121 -> 130).

The mandate was to REFUTE that the fix is correct and complete. I could not construct a revert
the fix misses. I did find a false refusal on a real branch, and the required CI gate refuses
the branch as it stands.

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-review-recorded.py --self-test` | 335/335 |
| `/usr/local/bin/python3.12 scripts/check-review-recorded.py --self-test` | 335/335 |
| `python3 scripts/check-review-recorded.py --base 21cc64a0` | rc 1, first question ("no review round was recorded"): expected, because no round of this branch is filed yet. The second question was not reached. |
| `python3 scripts/check-sweep-growth.py --base 21cc64a0` | **rc 1, REFUSED** (R1-CL-H2) |
| `python3 scripts/check-docs.py` | OK |
| `python3 scripts/check-ratchet-contract.py` | OK |
| `python3 scripts/check-selftest-counts.py --only scripts/check-review-recorded.py` | verified, 1 of 102 |
| Manifest: every `expect` is a case name in the self-test output; every edit anchor occurs exactly once in the script | 130 mutations, 0 missing expects, 0 anchors off count |
| `diff_argv` callers (`grep -rn "diff_argv(" scripts/`) | every existing caller passes only `base_sha` or `added_only=`; the default `to="HEAD"` keeps their argv byte-identical, and the existing case `diff_argv("deadbeef")[-2:] == ["deadbeef", "HEAD"]` still pins it |

### Hand-applied mutations (scratch clone at a51d7a69 under the scratchpad, `r883/clone`)

| Mutation | Result | Red cases |
|---|---|---|
| `\| set(moved)) & set(branch_delta)` -> `) & set(branch_delta)` (manifest) | 331/335 | `#883 FAILS IF (pure)…`, `#883 through the gatherer: master's move…`, fixture B, fixture A |
| `diff_argv(fork…, to=onto)` -> `diff_argv(onto, to=onto)` (manifest) | 333/335 | fixture B, fixture A |
| overlay arm `if p in moved: return False` deleted (manifest) | 333/335 | `#883 (pure): a DIRTY-overlay path…`, `#883 through the gatherer: the overlay form…` |
| NEW, not in the manifest: `moved = master_moved(head, onto)` -> `moved = []` | 330/335 | red |
| NEW, not in the manifest: `merge-base head onto` -> `merge-base HEAD onto` | 333/335 | red |

Each one goes red on the case its manifest entry names.

### Attempts to make the fix miss a revert (real git, the module's own `round_tails` driven like `_tails_at`)

Probe: `r883/probe.py` in the scratchpad, run against both the base (`old.py`) and the head (`new.py`).

| Shape | base 21cc64a0 | head a51d7a69 |
|---|---|---|
| two master merges (m1 changes foo, m2 unrelated), then foo put back to the round's bytes | `[]` (missed) | `['scripts/foo.py']` |
| restore after a LATER round: round 1, merge, round 2, revert, scored for round 1 / round 2 | `[]` / charged | charged / charged |
| master ADDS a file; the branch merges it and then deletes it | `[]` (missed) | `['scripts/new.py']` |
| master RENAMES foo->foo2; the branch merges it and then renames it back | `[]` (missed) | `['scripts/foo.py', 'scripts/foo2.py']` |
| master `chmod +x`; the branch merges it and then reverts the mode | (not re-run) | `['scripts/foo.py']` |
| round 2's bytes restored after a second master change (scored for round 1 / round 2) | charged / `[]` (missed) | charged / charged |

The base missed every one of these shapes and the head catches every one, so the hole is closed
for every shape I could build. Three of the shapes (add-then-delete, rename-back,
restore-after-a-later-round) are not in the self-test; see R1-CL-L2.

## Findings

### R1-CL-H1 — HIGH — false refusal on a stacked branch after its parent is squash-merged: the round saw HEAD's exact bytes and is still charged

`scripts/check-review-recorded.py:899` (`tail_candidates` adds `moved`) and `:1016` (`master_explains`).

**Measured on a real branch.** I ran the base script and the head script on 33 local branches
that add verdicts (scratch clone, `--base origin/master`; driver `r883/cmp.sh`, output
`r883/cmp2.txt`). 32 gave the same output under both. One did not, `build-811-s1-t8`:

- base: `ok — review recorded in this range: …build-811-t8-r1-claude.md, …`
- head: `FAILED — 3 round(s) ran and guarded code was committed after every one of them. The closest (build-811-t8-r2-codex.verdict.json) never saw: scripts/check-shipping-sets.py`

**Why it is false.** That branch merged its parent `build-811-s1-t7` before its rounds. Round r2
is at `51dda8ba`. The parent was then squash-merged to master as `6036fa8d` (#706), and the
child merged master afterwards (`7c7e1ada`). For `scripts/check-shipping-sets.py`:

- HEAD's blob is `2fba7e8c`, which is exactly round r2's blob, so the round saw every byte of the file that merges.
- master's blob at `onto` is `6a8bde9b`. That is the parent's version, and **it occurs in the round's own history**: `git rev-list 84110344..51dda8ba -- scripts/check-shipping-sets.py` holds a commit with blob `6a8bde9b`.
- `merge-tree 51dda8ba 6036fa8d` CONFLICTS on the file, because the squash and the merged parent both edit the same pin line (`388` on one side, `389` on the other). So `master_explains` cannot clear it.

Nothing of master's was undone. The squash's content is already in the reviewed bytes. The
conflict is an artefact of squash-merging a parent that a child had merged. The same shape on a
synthetic repo (`probe.py`, case `s`) is charged by the head and not by the base. The control
without the conflict (case `s2`) clears under both.

**Why HIGH.** This gate blocks every merge, and stacked task branches whose parent is
squash-merged are this project's routine workflow (the backlog #811 S1 tasks t1–t12). The fail
direction is closed, and the escape exists (one more round, or `NO-REVIEW:`). But a false
refusal costs a full review round, and the message does not explain it (R1-CL-M1). No case
covers the shape.

**Suggested direction (a hypothesis; run it on the corpus before adopting it).** The rule cannot
tell a revert apart from the round already containing master's version, so add that test. A
`moved` path whose HEAD entry equals the round's entry is still charged, unless master's entry at
`onto` for that path occurs as the path's entry in some commit of `merge-base(round, onto)..round`.
Fixture B passes that test as a revert: `a = 2` is never in the round's history. In
`build-811-s1-t8`, `6a8bde9b` is in the round's history, so the round reviewed the step from
master's version to HEAD's bytes. If that is rejected, write the case down as a STATED BOUND in
the docstring and in the failure message instead of leaving it silent.

### R1-CL-H2 — HIGH — the required CI gate `check-sweep-growth.py` refuses the branch

`python3 scripts/check-sweep-growth.py --base 21cc64a0` exits **1**:
`REFUSED — this branch raises the sweep's predicted cost by 10.2 s, 11 s past its allowance. Top contributors: + 10.2 s scripts/check-review-recorded.py`.
The 9 new mutations are priced, but `scripts/sweep-growth.jsonl` has no `fix-883-restored-bytes`
row (`git diff 21cc64a0..a51d7a69 -- scripts/sweep-growth.jsonl` is empty). As it stands, the PR
cannot merge. Fix: append the row with a real reason (the shape of the rows at
`scripts/sweep-growth.jsonl:118-120`: mutations 121 -> 130, what each clause kills, and the
measured suite time).

### R1-CL-M1 — MEDIUM — the failure message misstates a #883 charge as "guarded code was committed after every one of them"

`scripts/check-review-recorded.py:1112` (`tail_verdict`). A path charged only through `moved`
has HEAD equal to the round's commit, so nothing was committed to it after the round. The
message tells the author the round "never saw" bytes that it did see. On `build-811-s1-t8` the
author is told `scripts/check-shipping-sets.py` changed after the round. It did not: master
changed under it. This gate's stated selling point is a message that claims no more than its
evidence. A #883 charge should say *"master changed this path since the round and HEAD does not
carry master's version"*. That is also what lets an author recognise R1-CL-H1's false case and
choose `NO-REVIEW:` knowingly.

### R1-CL-L1 — LOW — `_master_moved(onto=None)` returns `[]`, and the guarantee its docstring relies on covers only a deterministic failure

`scripts/check-review-recorded.py:1420`. `main` computes `onto` with a SECOND
`git merge-base` call (`merge_onto`) after `changed_paths` succeeded with the first. A transient
failure of only the second call gives `onto=None`, so `moved=[]` and a revert to the round's bytes
is not a candidate. `master_side` is also `None` in that state, but the strict rule never runs for
a path that is not a candidate, so the result is a silent clear. The window is narrow (two
identical calls, the second failing), so this is LOW. Raising `CANNOT RUN` in `_master_moved` when
`onto` is None, and passing an explicit `[]` in the stub cases, would make the fail direction
local instead of relying on a call made elsewhere.

### R1-CL-L2 — LOW — three shapes the fix catches have no case

The add-then-delete, rename-back and restore-after-a-later-round shapes in the table above are
caught today. They are caught only through `master_explains`' `is_absent(now)` arm and the
`--no-renames` flag, and no #883 case witnesses them. For example, a mutation of `diff_argv` that
dropped `--no-renames` only for `to != "HEAD"` would not be caught by a #883 case. Add the
add-then-delete fixture to the real-git block at minimum.

VERDICT: NOT CONVERGED
