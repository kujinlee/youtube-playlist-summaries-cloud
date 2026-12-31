Reviewed head: b4aaeb7c1472edf76991748f51e4373204da451e

## Findings

### CL3-1 — Minor — `newest_plan()`, scripts/check-stalled-work.py: a reason that ends before the new plan is still said of it, and the docstring does not say so

Claim (docstring): `unread` is for a plan older than the snapshot "whose own plan was set later, or was not read". There is a third way. When the snapshot's own plan was set earlier, `why = listed.get("unread")` carries that list's reason over whole, also when what was missing lies between the two plans and so is not after the new one.

Run, in a scratch folder with the branch's own functions: own plan 09:00, a master commit with no pull request number at 10:30, snapshot 13:00, the clock moved back, new plan 11:00.

```
hook ([], ['agenda-unread:the merges after this plan was set: no pull request number is in the subject of master commit s41'])
live {}
```

`live` is `derive_agenda` + `agenda_stale` over what that snapshot had read. The note is false here: the commit is from before the plan. The random histories gave the same with a cut merge log ("goes back only to 10:22", new plan 10:49).

It needs a clock that moved back, hides nothing, and ends at the next logged snapshot. The stored `unread` holds only the words of the reason, not its time, so the code cannot tell. Smallest fix: one clause in the BOUND, for example "what the snapshot could not read is said of the new plan too, though it may lie before it".

### CL3-2 — Minor — the header's signal (d), scripts/check-stalled-work.py: the new sentence makes the next one untrue

The branch puts "that plan is the one judged (backlog #1123)" directly before "A plan whose steps are all done, and one past its declared end, have no age here". For the plan just named, the first half does not hold until the next logged snapshot: every step with a source reads `cannot`, so an all-done plan over 24 h old gets an age. `newest_plan`'s docstring says this since round 1 (CX1-4); the header says the opposite with no exception.

Run: in 7,461 comparisons of random histories, 44 differed in the age, and in every one the live plan was all done. Smallest fix: "(but see `newest_plan`'s BOUND)" after that sentence.

## Held

- **A**, but for CL3-1. An oracle of my own: random histories of merges (with and without a pull request number), plans, hand ticks and snapshots (whole, with no agenda key, malformed, with no list, with a cut merge log), under a right clock, one that ran fast and was put right, and one that moved back and stayed slow. Each was judged by `agenda_facts` and by `derive_agenda` + `agenda_stale` over exactly what the last snapshot had read. Two seeds, 20,997 comparisons. Under a right clock and under a clock put right, no late merge was lost without a NOTE, and no needed NOTE was missing. The differences: "did not list them" (stated), the age of an all-done plan (stated in the BOUND), CL3-1, and one more, only under a clock that stays slow: a merge or a cut stamped after the plan by GitHub's clock, which goal-tree would call late and the hook does not (102 late merges, 87 notes). There the hook is the one that is right: the snapshot had already seen that merge, and the plan was recorded after the snapshot. The BOUND does not name this difference; I do not count it as a finding.
- **B.** 5,908 plans, each accepted by `parse_agenda` and written by `record_agenda` (rows, pull requests, both, `status:` segments, huge numbers, line-separator characters, a 5,000-character step; before, at and after the snapshot's minute; ends in the past and the future): 0 raised. In the histories of A: 0.
- **C.** Both real logs, read only: 781 snapshots, 64 plans. 69 pairs of a snapshot and a plan recorded after it and before the next one, each judged at 5 minutes and at 25 hours: 138 answers, 0 different from an oracle that takes the merges from `git log origin/master` cut at the snapshot's minute. No such plan is stamped before its snapshot, so the real logs never reach the `unread` branch. The hook's answer for the main checkout now: `([], [])`.
- **D**, but for CL3-2. The case counts (392, 122), the manifests' lengths (303, 91), the seconds in `sweep-growth.jsonl` (5 x 13.63 + 2 x 0.329; 8 x 13.63) and the results in rows 1123 and 1124 agree with the code. Mutation names describe their edits.
- **E.** All 13 mutations of backlog #1123 and both of backlog #1124 were applied by hand on a scratch copy; each turns the case it names red. Control: the unchanged copy fails three cases that need the hook's own path (F4 twice, R2-2) and none of the new ones. In the worktree: 392/392 and 122/122, and `check-plan-code.py --anchors .` is clean.
- **F.** Not a loosening. The hook is advice and always exits 0; no threshold, allow-list or exit code moved. Where it now says less (a replaced plan's STALE line, scripts/check-stalled-work.py `agenda_facts`), the plan it spoke of is no longer the plan. The compaction check's change for `<synthetic>` was ruled in round 1, and nothing found here shows that reason false.

## Not checked

- Row 1076's counts of servers left behind were not measured again; round 1's Claude half read the rows it cites.
- GitHub's `mergedAt` was not read for C: the oracle used master's committer minute.
- The hour that the autumn change repeats, and a reader in another time zone, were not run: goal-tree's own BOUNDs name both.
- Whether a case pins the equal-minute edges (`<` against `<=`) was not run.
- The mutation sweep itself was not run, by rule, and CI was not looked at.
- The oracle's snapshots hold no declared `waits on` and no open pull request.

VERDICT: CONVERGED
