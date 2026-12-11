Reviewed head: 4029a71ad16bd7026a4e84999ef57bfaba6a1c3a

# fix-816-902-goal-tree, round 3, Claude half (adversarial)

Scope: the whole change `5ff9c7ac..HEAD`, with most attention on the round 2 fold `e786e4b7..HEAD`.
Result: two Low findings, no High, no Medium, no blocker. Both round 2 findings (X2-M1, X2-M2) are fixed.

## Findings

### CL3-L1 (Low): the Owed half of a split thread absorbs a ledger entry whose id is that PR's number

- BLOCKER: no. Caused by the round 2 fold: no (same output at `e786e4b7`). Caused by the branch: yes.
- Where: `scripts/goal-tree.py:3189` (`_split_held`, the Owed half's label) with `:3221` (`agenda_now_items`, the join by label).
- Input, run:
  - threads `- fix · backlog #11, backlog #12 · two rows · waits on the owner` and `- fix · PR #30 · solo`
  - open PR 30 titled `a (backlog #11)`, open PR 31 titled `b (backlog #12)`
  - ledger entry `{"id": "PR #31", "what": "look at the failing shard", "on_done": "d", "at": "11-01 09:00"}`, with no goal and no thread
- Observed at HEAD: Owed has one line, `PR #31 — two rows waits for: the owner`. The entry's own text is gone, and the
  session block says `OWED AND IDLE: none`.
- Observed at the base `5ff9c7ac`: the entry has its own line, and the block says `OWED AND IDLE (1)`, `PR #31 — no reason recorded — idle 4 days`.
- Why Low and not a blocker, although the block does say "none":
  - `session-state.py --add "PR #31" …` without a goal and a thread is refused today (run, rc 2), so only an old or
    hand-written entry has this shape. An entry hung under a thread is drawn under the thread's refs and was not absorbed (run, `backlog #13`).
  - None of the 162 ledger ids in the snapshot log has the form of a reference.
  - The base already joins by name in the plain case: a waiting thread `PR #31` and an entry `PR #31` are one line, and
    the block says "none" there too (run at the base). The branch extends that rule to a label it makes up itself.
- Fix, run: key the join on `(x["label"], "prs" in x)`, because only a thread's item carries `prs`. The entry and its idle
  line come back. It also separates the plain case above, which is a change from the base that the author should want or decline.

### CL3-L2 (Low): a PR number written with a leading zero keeps the owed PR in the Running half's label

- BLOCKER: no. Caused by the round 2 fold: yes, in the sense that its fix is incomplete (the output is the same at `e786e4b7`). Caused by the branch: yes.
- Where: `scripts/goal-tree.py:3189`, `_split_held`. The label's refs are compared as text with `PR #{n}`, while `REFS_RE` (`:156`) accepts `PR #030` as PR 30.
- Input, run: `- fix · PR #21, PR #030 · both · waits on the owner` and `- fix · PR #21 · solo`, PRs 21 and 30 open.
- Observed: Running says `thread PR #21, PR #030 (GOAL 1 · ga — both) waits for: the owner` while Owed lists `PR #30`.
  This is X2-M1 again for one spelling. No PR is lost and no wait is lost. `docs/goal-threads.md` has no such spelling today.
- Fix, run: compare the refs by kind and integer. Running then names `thread PR #21` only.

Both fixes applied together: self-test 782/782; 12,000 generated inputs show no lost token. No case goes red without them, so each would need its own case.

## The six claims

1. **Labels never empty or wrong: holds, except CL3-L2.** 30,000 generated inputs (4,462 of them split a thread): no empty
   label, no Running label naming an owed PR. A thread that names only backlog rows keeps its row label on the Running half.
2. **The shortened label changes no grouping: not refuted.** The same inputs, compared with round 2: no grouping difference.
3. **No PR under both, nothing disappears: holds, except CL3-L1.** No PR was lost, duplicated or put on the wrong side, and
   no goal was lost. The one shape where a number shows on both sides is a ledger entry *named* `PR #31` under Owed while a row-resolved
   thread runs PR 31; the base prints the same (run as a control).
4. **An unread NEEDS YOU group is never quiet: not refuted.** 880 combinations of lists, malformed values and unread sources:
   a group is quiet exactly when it was read and is empty.
5. **The cases fail for the fault they name: holds.** My own mutants: QUIET after the first goal section, and QUIET after
   UNDECLARED, each turn only the position case red. With no page written when `nodes` is None, "a quiet node is listed by
   name" is red among 19; with no page at all, 27 are red including the position case. The missing-page protection (backlog #871) is kept.
6. **The mutations bind: holds.** All 16 new or changed entries of the branch turn the case they name red, the four of this fold included
   (each of those four turns exactly one case red).

## What I ran

- `python3 scripts/goal-tree.py --self-test` at HEAD: 782/782.
- A generator comparing HEAD with round 2 and the base: seeds 1, 2, 3 with 6,000, 12,000 and 12,000 inputs.
- A replay of the 570 logged snapshots: 0 split threads, 26 items naming a waiting thread, 0 PRs on both sides, 0 quiet lines for an unread
  group. One old snapshot raises KeyError at the base and at HEAD alike. So the split itself has no real example in the log.
- The 16 mutations, four mutants of my own and the fix for both findings, in one scratch clone, since deleted.
- `python3 scripts/check-plan-code.py --anchors`: every anchor resolves once (115 manifests, 8,682 entries).
- Controls for both findings at the base, at round 2 and at HEAD; `session-state.py --add` in a temporary root.
- The flagged line `899175edf2d9`: the replaced text is a self-test fixture's message, and `origin/master` already holds the new text.

Two mutation runs were moved to the background by the tool when they passed its time limit (203 s and 196 s). Both finished and were read in full.

## Not run

- The full mutation sweep, and `goal-tree.json` entries this branch does not change.
- The page in a browser; its HTML was read as text only.
- The generator used no leading-zero refs (CL3-L2 came from reading `REFS_RE`, then a run) and no declared worktrees, so a split thread
  with a worktree building it was not tried.
- From reading only: NEEDS YOU items have the kind `decision` or `action`; I did not trace every producer of `kind`.
- The PR-only gates and the rest of the test suite.

## Loosening answers
LOOSENING-CHECK 899175edf2d9: not a loosening

VERDICT: CONVERGED
