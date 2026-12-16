Reviewed head: 4fb6996744d41815756d68b2323a282c9b0a317b

# Review, round 1, Claude half: branch `fix-970-step-states` (backlog #970)

Scope: `git diff origin/master...HEAD` (4 commits; `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`,
`docs/backlog.md`, `expected_mutations.py`, `sweep-growth.jsonl`). Mandate: refute, not confirm.

**Ran:** `python3 scripts/goal-tree.py --self-test` → `834/834 self-test cases passed` (67 s wall). The full
mutation sweep was not run (as the brief said). Also ran the new `step_refs` over every step of the real
`.claude/agenda-log.jsonl` in the main checkout (381 steps), and timed `git show origin/<b>:docs/backlog.md` over
20 real remote branches.

## Findings

### M1 (Medium): `refs` now means "declared status source", but three other consumers still read it as "the keys this step is about"

`scripts/goal-tree.py:3189` stores `step_refs(...)` (declared source only) as the step's `refs`. Before the fix that
field held every mention, and it has consumers besides the step's state:

- `goal_agenda_steps` (`scripts/goal-tree.py:3894`) → `step_goals` (`:3459`): a goal's `agenda step n` tag and the
  page's **Focus — the next steps, by goal** block;
- `agenda_digest` (`:3484`, used at `:3527`): `named` decides which threads merged after the agenda was recorded
  are listed as late or unplanned work ("merged since, not on the agenda");
- `derive_agenda` (`:3313`): the declared `waits` are looked up by `_refset(st["refs"])`.

**Failure scenario:** the real 12-14 agenda (`agenda-log.jsonl` line 94) had the step
`harness-ships-elsewhere · backlog #471 slice S1 (the classifier): build, review, PR, merge`. Re-recorded under
this branch, `step_refs` returns `[]`, so:
(a) the step is FREE. That is intended, and its detail now says so.
(b) It also tags no goal, so the Focus block puts it under no goal, although it plainly works on backlog #471.
(c) When backlog #471's PR merges, the digest lists it as merged-but-not-on-the-agenda, although the agenda
named it.

Measured over the whole log: 98 of 381 recorded steps lose at least one ref, and 37 become FREE. 6 of those use the
form `<goal slug> · backlog #N …`, where a goal slug leads and the key is in the second segment.

No case pins (b) or (c), and the `parse_agenda` docstring BOUND covers only the status reading. **Fix:** keep the
two meanings apart. `refs` = the declared status source (status only). Add a `mentions` field (or recompute
`REF_RE.findall(st["text"])` at the use site) for goal tagging and the digest's `named`. Add one case where a
mention-only step still tags its goal and is not listed as late. Alternatively, if dropping the tag is intended,
state it in the BOUND and pin it with a case.

### L1 (Low): a failed fetch leaves `branch_rows` reading stale branch heads, and the CANNOT RUN does not say so

`collect` records a failed `git fetch` only in `errors["merged"]` (`scripts/goal-tree.py:2444-2446`), then still
calls `branch_rows` (`:2639`) against whatever `refs/remotes/origin/*` held before.

**Failure scenario:** the fetch fails. A PR opened (or a row pushed onto its branch) since the last good fetch has
no remote ref, or a stale one. With no ref, it is named unread: good. With a stale ref that lacks the new row,
`git show` succeeds, the row reads `CANNOT RUN — backlog #N is not a row …`, and nothing names the failed fetch.
The reverse also happens: a branch force-pushed to drop a row still reads "filed in PR #M" from the stale ref.

**Fix:** pass `fetch_why` into `branch_rows`. When it is set, return `({}, f"the open branches were not fetched
({fetch_why})")`, or append it to `branch_rows_error`.

### L2 (Low): a fork PR's `headRefName` can name an unrelated origin branch

`branch_rows` (`scripts/goal-tree.py:2408-2426`) reads `origin/<headRefName>` for every open PR. For a
cross-repository PR, `headRefName` is the fork's branch name (`master`, `main`, `fix-x`), and an origin branch of
the same name may exist.

**Failure scenario:** a fork PR from a branch named like an origin feature branch attributes that branch's new rows
to the fork PR ("filed in PR #<fork PR>"). Injection is not possible: the call is an argv list, the argument starts
with `origin/`, and ref names cannot contain `:`. This is a wrong ref, not unsafe input. The docstring's BOUND says
a fork's branch "is not there", which is false when the names collide.

**Fix:** add `isCrossRepository` to the same `gh pr list --json` field list. Treat such a PR as unread, with that
reason.

### L3 (Low): the filed-row detail contradicts itself

`scripts/goal-tree.py:1353` prepends `backlog #N filed in PR #M, not merged` to the existing detail, which for a row
no PR title names is `no PR names it yet`. The pinned output is
`backlog #500 filed in PR #31, not merged · no PR names it yet` (self-test at `:10997`): it says a PR files the row
and that no PR names it.

**Fix:** when `filed` is non-empty and the prior state was `next`, replace the detail instead of appending to it.

### L4 (Low): one sequential `git show` per open PR, with no deadline

`branch_rows` runs up to `OPEN_LIMIT` (100) `git show` calls in sequence, each with a 30 s timeout, outside any time
budget (compare `MEASURE_BUDGET_S`). Measured at about 64 ms per call over 20 real branches, which is about 6 s at
100 open PRs. That is fine today, and unbounded in the hang case. **Fix (optional):** use one
`git cat-file --batch` call, or a shared deadline.

### I1 (Info): the conclusion that (3) was not reproduced is sound, and the shape points to a likely source

I found no producer that puts a path where a key's number belongs:
- `KEY_REF` (`page_markup.py:114`) and the `#(\d+)` pointer read (`goal-tree.py:2383`) are digit-only;
- `merged_rows`, `fates` and the stored `refs` are integers;
- `key_segments` and `link_html` only wrap matched keys.

The reported string `backlog #967, backlog #968, backlog #docs/backlog.md` is exactly the master-side detail for
step 4 of that agenda (stored refs `[967, 968, 966]`), with the middle elided:
`CANNOT RUN — backlog #967, backlog #968, backlog #`~~`966 is not a row of the Items table in `~~`docs/backlog.md`.
So it was most likely a display or transcription elision of that very CANNOT RUN message, not a garbling producer.
Part (2) of this fix removes that message for a row filed on an open branch. The property case at `:11035` can only
guard against a future regression (its inputs never produce such a key), and the mutation for (3) checks that it
does so.

## The new cases and mutations (refutation attempts)

- (1): the `_m970` case varies the world (`src()` against `closed_rows={12}`), so a `status:` reading that ignored
  the world cannot pass both; the FREE/mention case pins the exact detail. The mutations "a lead segment that only
  STARTS with a key" (a `match` instead of `fullmatch`) and "every key … again" each flip the 3rd or 5th step's
  refs, which the case compares whole.
- (2): the `branch_rows` case varies root (`R2` against `r`), the PR order (`{32, 31, 33, 34}`, so "the HIGHER PR"
  dies), and an unread `headRefName` that is missing as well as one that is absent. It also asserts
  `[["git","show"]] * 3`, which proves no `gh` call. The `collect` case answers the `gh` list with
  `headRefName` rows only when the field was asked for, so "collect does not ask for each open PR's head branch"
  dies for the reason its name gives.
- I could not make any new case pass with its fix broken, except for the uncovered behaviours in M1 and L1-L3.

VERDICT: NOT CONVERGED
