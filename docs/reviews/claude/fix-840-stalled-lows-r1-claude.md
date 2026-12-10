Reviewed head: 99c38381e64114d031ee6e6e86fbef333da45288

# Review round 1, Claude half: `fix-840-stalled-lows`

Scope: `git diff f80fc68e..99c38381 -- scripts/` (backlog rows 840, 841, 842). The Codex half was not read.

## Result

No High, no Medium, four Low. None is a BLOCKER. This is round 1, so no finding comes from a previous fold.

| Claim | Outcome |
|---|---|
| #840: the count matches the gate's | Held on every input where the gate could count. Where the recent read fails, the gate refuses and this script counts the five alone, as its docstring states |
| #841: no wait past the deadline on a pipe someone else holds | Held. Escaped pipe holders: base +1.00 s past the deadline, head +0.00 to +0.01 s. Output already received was never returned as an answer |
| #842: the age bound is stated correctly | Held. The age is not printed; row 842's example gives 10, and a re-run that keeps its first `createdAt` gives 90 where the overload is 5 s old, as the text says |

## Findings

### CL1-L1 (Low) — the recent answer adds a new way to advise cancelling the only live run
- **Where:** `scripts/check-stalled-work.py:1439` (`counted`), advice in `capacity_item`.
- **Input (ran, fake `gh`):** the no-`--status` answer was taken first and holds run 1 `in_progress`; the five were answered
  after run 1 ended and run 2 began, so they hold run 2 alone.
- **What happens:** head rc 1, `2 heavy CI runs in flight, limit 1: b1 run 1, b2 run 2 — cancel down to the limit, keeping
  run 1 (running first, then oldest): gh run cancel 2`. Run 1 is over; run 2 is the only live run.
- **Base:** rc 0, no line for this input. The class exists on base: when the five hold a run 1 that the recent answer
  already calls `completed`, base and head both print the same "keeping run 1 … cancel 2".
- **Should happen:** the count may equal the gate's, but a wrong gate count only refuses a start, while this line names a
  run to cancel. A run the two reads disagree about should not be the one that is kept at another's expense.
- **Why Low:** (reading, not measured) the six queries start together, so run 1 must end and run 2 begin inside the skew
  between two answers. The advice is stale by longer than that whenever somebody acts on it later, on base too.
- **Suggested fix:** state it as a BOUND beside the #840 text and have the action say to check a run's status before
  cancelling. Leaving the count alone keeps it equal to the gate's.

### CL1-L2 (Low) — two cases pass with the behaviour they name broken
Each edit was applied to a scratch copy; all 338 cases stayed green.
- **The age case** (`811 T8 r1 L1: the line's age is since the (limit+1)-th oldest run in flight was created…`, renamed by
  this branch): `sorted(r.created for r in heavy)[limit]` changed to `[-1]` (the NEWEST run) survives. The fixtures have
  exactly limit+1 runs, so the two are the same run. Base has the same gap; the new name now states the rule not tested.
  With three runs and limit 1 the two differ. Fix: a third run in that fixture.
- **The #840 case**: these survive: (a) `_union`'s arguments swapped, so the recent copy wins, which differs from the gate
  when a run is `in_progress` in the five and `completed` in the recent answer; (b) recent runs added only when their
  status word is NOT one of the five, which loses a run that moved from `queued` to `in_progress` between the five reads
  (the gate counts it; head does too today). Fix: give run 501 `completed` in the recent answer and add a recent-only
  `in_progress` run.

### CL1-L3 (Low) — "the 8-line cap never cuts it (at most one exists)" is false, in the paragraph this branch rewrote
- **Where:** module docstring, lines 71-72.
- **Input (ran):** nine open PRs, each with an older cancelled run on its head (also `OVER-CAPACITY` lines), plus two heavy
  runs in flight 50-60 s old.
- **What happens:** the CLI prints the count line; the `--hook` block does not. Within `OVER-CAPACITY` the order is by age,
  and the count's age is the one #842 says is usually too low. The hook's summary still gives the `OVER-CAPACITY` total.
- **Base:** the same; the comment at `HOOK_FIRST` already says the count line is no longer the only one.
- **Suggested fix:** correct the sentence, or rank the count line before the cancelled-run lines.

### CL1-L4 (Low) — a flooding child overruns by more than the stated 1 s
- **Where:** `Budget.call`; docstring "Past it a call waits only for its killed child to end (at most 1 s)".
- **Input (ran):** a child that writes to stdout without stopping.
- **What happens:** deadline 0.5 s returns at 1.01 s, 1.0 s at 2.06 s, 1.5 s at 3.09 s (3.39 s on 3.12). `p.wait` took
  0.00 s; the time is `communicate` joining what it had received (657 MB to 1.9 GB) plus freeing it. The overrun grows
  with the bytes, not with a wait.
- **Base:** worse (5.16 s for a 1 s deadline). 52 MB and then a stall returned at 1.05 s, so a real `gh` or `git` answer is
  not affected.
- **Suggested fix:** none in code; say in the bound that it does not cover a child that floods.

## Unclaimed changes of output or exit code
None found. Over 21 run-list scenarios base and head differed only where the recent answer held a heavy run the five did
not (rc 0 to 1 plus the line), which is #840. Notes and elapsed times were the same, including a hung recent query (2.02 s
of a 4 s deadline on both) and a hung status query.

## What I ran
- `python3 scripts/check-stalled-work.py --self-test`: 338/338 on Python 3.14.4 and on `python3.12`.
- `python3 scripts/prune-merged-worktrees.py --self-test` (the other user of `Budget`): 108/108, rc 0.
- The six relevant manifest entries on a scratch copy (the four new, the re-anchored F4, the one whose case was renamed):
  every anchor matched once, and the case each names went red.
- Ten edits of my own. Red: no wait on the killed child; no kill; only the child killed; the recent share ignored; a
  timeout returned as rc 0. Survived: the three in CL1-L2, and two with no effect I could see (pipes not closed by hand;
  stdin left out of the close).
- Base, head and `ci-capacity.gh_runs` over one fake `gh` (checked to be what PATH resolves): a new status word; one run in
  several reads with different statuses; queued, waiting, pending, requested; schedule, master push, batch push; a pull
  request from a branch named `master` and a hostile branch name; a 100-row status list; a full recent list; failed,
  garbage, mistyped, slow and hung answers.
- `Budget.call`, base and head: SIGTERM ignored; a grandchild in the group; escaped grandchildren holding stdout, stderr or
  both; floods; closed pipes; 20 MB and exit 0 (returned whole); 5 MB of stdin never read; eight calls at once. No file
  descriptor was left open.
- `agent-watchdog.git_dirty`, the one git call outside `Budget`, with an escaped pipe holder: 1.00 s for a 1 s timeout.

## Not run
- The other 217 manifest entries, and `check-plan-code.py --mutate`.
- `check-selftest-counts.py` was stopped unfinished after about three minutes; `check-fixture-variation.py` and
  `check-sweep-growth.py` were not reached.
- Nothing against the real GitHub: the skew between real answers, and that a real re-run keeps `createdAt`, are not measured.
- A child the kernel is slow to end (the stated 1 s bound), and Linux.

VERDICT: CONVERGED
