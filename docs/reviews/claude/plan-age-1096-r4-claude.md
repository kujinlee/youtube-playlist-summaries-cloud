Reviewed head: 45b7a47207545d1f8bafb88ddc93a6cf796face0

Round 4, Claude alone, on `git diff cba8bac91 45b7a4720 -- scripts`, plus one reading of the branch's change to
`docs/backlog.md`. Faults were put into staged copies, one at a time, and the whole hook self-test was run on each.

## Findings

**CL4-1 — Minor — `docs/backlog.md`, row backlog #1096: "Built" and the status cell leave out the two exemptions.**
The row says "so is the plan's age past 24 h" and "a plan over 24 h old, or older than a merge no step names, is STALE
on the page, in `--print` and in the note". `plan_overage` in `scripts/goal-tree.py` returns None for a plan whose
steps are all done and for one past its declared end. I called `agenda_stale` on both, 49 h 05 m old with no unnamed
merge: each gives `{}`, so the note is silent. The page says EXPIRED or "every step is done" instead, so the owner is
not misled there. The hook's module text states the exemption; the row does not.
**Fix:** add "unless its steps are all done or its declared end has passed, which the page says in other words".
Smaller, same row: "every pull request ... is on the STALE line" holds by name for the first 8 (`LATE_SHOWN`). With 10
unnamed merges the line names 8 and ends "and 2 more".

**CL4-2 — Minor — `scripts/check-stalled-work.py`: no hook case has two late merges. Older than this commit.**
With `gt.late_text(got["late"])` changed to `gt.late_text(got["late"][:1])`, the hook would name one merge and hide the
rest. The self-test stays 384/384, with the old stand-in and with the new one. The production code is right.
**Fix, to file:** one case whose snapshot has two unnamed merges, and that mutation.

## Held

- **A.** The syntax trees of the two versions of `check-stalled-work.py` are equal outside `_self_test_body`. The
  self-test passes 384/384 in the tree and in a staged copy.
- **B.** The case goes red, alone, when only `plan_stale` is taken from the hook's own goal-tree, and when the whole
  function uses its own. I found no wrong result that the old stand-in caught and the new one misses:

| Fault in the hook or in goal-tree | Old stand-in | New stand-in |
|---|---|---|
| own `plan_stale` (manifest entry) | red, by `KeyError: 'steps'` | red, by the wrong subject |
| own goal-tree for everything | red | red |
| own `snap_agenda` | 384/384 | 384/384 |
| own `late_text` | 384/384 | 384/384 |
| `late_text` replaced by a plain join | 384/384 | 384/384 |
| `late_text` given the first merge only (CL4-2) | 384/384 | 384/384 |
| `snap_agenda` bypassed | red, another case | red, the same other case |
| `plan_done` clause removed from `plan_overage` | red, the finished-plan case | red, the finished-plan case |

  The manifest entry now fails for the reason its case names; before, it failed by a crash. The case proves only that
  `plan_stale` is read from the goal-tree given. It never proved that of `snap_agenda` or `late_text`. One bound of the
  new form: a goal-tree function that calls `plan_stale` itself would still reach the real one, not the replacement.
  `agenda_stale` calls none today.
- **C.** With the finished-plan mutation: 383 passed, 1 failed, and the one is the named case.
- **D.** The fixture has one step, merged, naming backlog #40, and one merged thread, backlog #40; the name says that and
  no more. The name occurs once in the script and in one `expect`. `check-plan-code.py --anchors .`: every anchor resolves
  once, 126 manifests.
- **E.** The other sentences of the row agree with the code: `agenda_context`, the hook and the timeline read
  `plan_stale`; the page and `--print` judge the age at the clock they are given; unread merges print NOT READ. On the
  cause, the main checkout's goal-tree log has no thread from 12-25 on that refers to PR #803, PR #804 or backlog #1071,
  and shows backlog #1087 as a merged in-flight thread at 12-27 10:40. `docs/process-checklists.md` is not changed by
  the branch and does not mention backlog #1096.

## Not checked

- `PR #NNN` in the row's status cell is a placeholder; it must be filled in when the pull request exists.
- The rest of the branch (rounds 1 to 3 read it), the goal-tree self-test, and any mutation of `goal-tree.json`.
- `check-plan-code.py --mutate`, the review-record gates, `pre-ci-gates.py`, a merge with current master, and CI.
- The row's first half (what the page showed on 12-27) beyond the log reading above.

VERDICT: CONVERGED
