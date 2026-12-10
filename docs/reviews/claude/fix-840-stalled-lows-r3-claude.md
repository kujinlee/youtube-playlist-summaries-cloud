Reviewed head: b95e1ea769cce799c6bb13004043a484ad15ae38

# Review round 3, Claude half: `fix-840-stalled-lows`

Scope: `git diff f80fc68e..b95e1ea7`, mainly `scripts/check-stalled-work.py`, and backlog rows 840, 841, 842 and 926.

## Result

One Medium, two Low. None is a BLOCKER, and the round 2 fold caused only CL3-L1 (the note) among them.

| Claim | Outcome |
|---|---|
| A counted run not in both reads with one status word is in doubt, and then no run is named for cancelling | Refuted for one state: the five status answers can disagree with each other (CL3-M1). Held everywhere else I drove |
| The count equals the gate's on the same answers, with no extra query | Held: 600 generated pairs of reads, every count over the limit equal to `gh_runs`, always six `run list` calls |
| `Budget.call` closes the pipes, never drains them, waits at most 1 s for the killed child | Held: 1.01 to 1.02 s for a 1 s deadline against escaped pipe holders, no descriptor left open |
| The age only orders the lines and is not printed | Held, but the base never printed it either (CL3-L1) |

## Findings

### CL3-M1 (Medium; not a BLOCKER) — a run the five status answers hold under TWO words is not in doubt, and the line can cancel the one that is running
- **Where:** `scripts/check-stalled-work.py:1262` (`gh_heavy_runs`) and `:1284` (`unsure_runs`).
- **Cause:** "the status read" is five separate queries. `gh_in_flight` joins them with `_union`, which keeps the first copy
  in query order, `queued` before `in_progress`. The second word is dropped before `unsure_runs` sees it.
- **Input (ran, real command line, stand-in `gh`, limit 1):** `--status queued` holds runs 1 and 2; `--status in_progress`
  holds run 2; the recent answer holds both as `queued`. In time: run 2 starts after the `queued` and recent queries are
  answered and before the `in_progress` one is.
- **What happens:** `2 heavy CI runs in flight, limit 1: b1 run 1, b2 run 2 — cancel down to the limit, keeping run 1
  (running first, then oldest): gh run cancel 2`. Run 2 is the running one and run 1 is still queued, so the line breaks
  its own keep order and discards the work in progress.
- **Should happen:** run 2 is in doubt, and no run is named for cancelling.
- **How wide:** in the product below, this is the whole set of failures: 12 of 600 pairs, every one with a run under two
  words in the five. The harmful ones are those where the word kept is the older one, as here. The same input with a FAILED
  recent answer gives the same cancel line. The accepted bound "no recent answer, nothing to compare" does not cover that:
  the five alone already disagree.
- **Grade:** the same harm and the same timing window as X2-M1 (a run that starts between two queries), which was graded
  Medium; I have not measured the skew between real answers. It is not settled by round 2: the decision was "in both reads
  with the same status word", and here one read holds two words. It costs CI time, not a false green, data loss or a
  security hole.
- **Base `f80fc68e`:** the same line (ran). Not caused by the round 2 fold; it is another state its rule leaves out.
- **Suggested fix (ran on a scratch copy):** let `gh_heavy_runs` return the five answers before they are joined
  (`cc._in_flight_from(cc.run_all(cc._guarded(...), cc._in_flight_argvs(cc.RUNS_LIMIT)), cc.RUNS_LIMIT)`);
  `capacity_facts` already joins them with `_union`, so the count does not move. In `unsure_runs`, a run is in doubt unless
  the words of ALL its copies are one word, and, when there is a recent answer, both reads hold it. On the copy: 345/345
  cases; the 12 pairs withhold the advice, the 4 agreeing pairs keep it, the count stays the gate's with six queries. That
  rule also covers a recent answer holding one id twice with two words (ran: advice given today), which I do not expect
  from one page of GitHub's. A case must drive the five through `gh_heavy_runs`, since the fixture's `listed` has one copy.

### CL3-L1 (Low; not a BLOCKER) — backlog row 842's closing note says the age is "no longer printed", and it never was
- **Where:** `docs/backlog.md`, row 842.
- **Input (ran):** the same two agreeing runs through base and head give the same line, with no age in it. `render` prints
  status, kind, text and action on both.
- **What happens:** the note credits this branch with a change of output it did not make. What changed is the docstring and
  the case's name.
- **Base:** the row is open there. Caused by the closing commit `b95e1ea7`, not by the code fold.
- **Suggested fix:** "the age was never printed: it only orders the lines, and the docstring now states …".

### CL3-L2 (Low; not a BLOCKER) — the case "two runs in doubt are both named, in the order the line lists them" does not test the order
- **Where:** `scripts/check-stalled-work.py`, the `#840 r1: two runs in doubt …` case.
- **Input (ran on a scratch copy):** `unsure_runs(five, newest, keep)` changed to `unsure_runs(five, newest, heavy)`, the
  joined order instead of the keep order. All 345 cases stay green.
- **Why:** the runs in doubt are 5 then 4 in both orders. Only the order of two names is at stake, never the advice.
- **Base:** has no such case. It came with the round 1 fold; round 2 kept it.
- **Suggested fix:** give run 4 an age above run 5's, so the line lists 4 first and the joined order 5 first.

## Backlog rows
- **840:** true of the code, except for the state in CL3-M1, where "not in both reads with the same status word" is asked of
  one of the two words the five hold.
- **841:** true.
- **842:** CL3-L1.
- **926:** true, and now measured: `deadline_run(1)` returned at 2.01 s in each of five escaped-child shapes, where
  `Budget(1).call` returned at 1.01 s. Its "not measured" can be replaced by that figure. The second 1 s in "1 s + 1 s on a
  killed child's pipes" is a wait on the child, as the row's next sentences say; I did not see it spent.

## What I ran
- The real command line over 600 generated pairs of reads for two runs at limit 1, with a logging stand-in `gh` checked to be
  what PATH resolves. For each run the five held: nothing, `queued`, `in_progress`, `queued` and `in_progress`, or
  `in_progress` and `waiting`; the recent answer: nothing, `queued`, `in_progress`, `completed`, or a new word. The 25 pairs
  with an empty recent answer were left out (accepted bound). The oracle compared each raw answer, and the count with
  `ci-capacity.gh_runs`. Result: 497 in doubt, 16 cancel lines, of which 12 are CL3-M1 and 4 are right; no advice withheld
  when all answers agree; no wrong count.
- 23 further inputs on head: recent answer failed, not JSON, empty text, empty list, with a missing, null, string, boolean or
  float field, with a duplicate id, full at 100 rows with and without the counted run; a status answer failed or full; a
  row whose own word differs from its query; an attempt field; a differing event; three runs with one in doubt. Every
  unreadable answer gave its NOT RUN note. The same set on base for the comparison.
- `Budget.call` with a 1 s deadline, with no stdin and with 5 MB of it, on Python 3.14.4 and 3.12, against a grandchild in its
  own session holding the pipes while the child sleeps, exits first, closes its own pipes or ignores SIGTERM, and one that
  keeps writing. `deadline_run` against the same on 3.14.4.
- `check-stalled-work.py --self-test`: 345/345 on 3.14.4 (scratch copy) and 3.12 (worktree). `prune-merged-worktrees.py --self-test`:
  108/108. `gen-backlog-page.py --self-test`: 254/254.
- All 17 new or changed manifest entries on a scratch copy: every named case went red. All 233 entries' anchors match once.
- Ten edits of my own. Red: doubt asked of the kept runs only, of the excess only, only the first doubt named, the recent
  read not asked, an `in_progress` run never in doubt, only the child killed, nothing killed, no wait on the child.
  Green: the order (CL3-L2), and the pool cut to 2 workers, which is not a defect: no deadlock, as the comment there claims.

## Not run
- The other 216 manifest entries, `check-plan-code.py --mutate`, `check-sweep-growth.py` and the other repository gates.
- Real GitHub: the skew between real answers, and whether a run is really returned by two status queries.
- Status words `requested` and `pending` in the product (they take the same path as `waiting`, by reading).
- Linux, and a child the kernel is slow to end.

## Loosening answers
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening

VERDICT: NOT CONVERGED
