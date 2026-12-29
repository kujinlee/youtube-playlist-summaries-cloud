Reviewed head: 3da6dcbf8ff00977f66f1e1b808e9e269aa92e6b

# explain-w3-checkers-join45, round 4, Claude half

Range: `git diff fc265cafb..HEAD` (fc4935557 and 3da6dcbf8). Two Minor findings; no Blocker, no Major.

## Findings

### CL-1 (MINOR) — `scripts/sweep-costs.json`, `scripts/check-plan-code.py` row: the same stale price, and `--fit` is green because of it

Claim (B and D): the plan fits a pull request with about 1% to spare, and no other suite's price has gone stale.

What is true: check-plan-code.py is priced 35 s for control, re-control and mutation. That timing is from PR #734, when the suite had 636 cases; it now has 777. This pull request's own shards measured:

| Shard (log) | Lines | Control | Median | Mean |
|---|---|---|---|---|
| 31 (job 161906086467) | 48 mutations, all check-plan-code.py | 62 s | 61 s | 60.1 s |
| 34 (job 161906086636) | 47 mutations, a few of another target | 55 s | 52 s | not used |

So the price is 1.5 to 1.7 times too low. `sweep-costs.py --fit` prints worst shard 1923 s and 4029 of 4080 s. I ran its own functions with only this row changed:

| check-plan-code.py price | Worst shard | Needed for a pull request (60 + worst x 1.44 + 1200) |
|---|---|---|
| 35 s (committed) | 1923 s | 4029 of 4080 s: fits |
| 55 s | 2007 s | 4150 of 4080 s: DOES NOT FIT |
| 61 s | 2048 s | 4210 of 4080 s: DOES NOT FIT |

Why this is not a Major: no mutation should be lost at this head. In a full selection under the committed prices, the check-plan-code.py shards hold 52 mutations each. At 60.1 s that is about 3250 s of suite time, about 3310 s with setup, and about 3800 to 3900 s at the slowest runner speed seen in these logs (x1.16 to x1.18). The limit is 4080 s. The nightly at two seeds is about 6560 s, about 7700 s on such a runner, of 8280 s. What is gone is the room for one stopped 600 s run, and a runner about 1.24 times slower than shard 31's ends in the red that shard 8 had.

Fix: do not add check-plan-code.py mutations on this price. In the next change that touches the table, price it from shards 31 and 34, pay the growth row (about 565 runs x 20 to 26 s, 11,000 to 15,000 s), and make the room first, by the planned speed-up of check-explain-waves.py or by another limit. File it now, so that "1% to spare" is not relied on when the join adds mutations.

### CL-2 (MINOR) — `scripts/sweep-costs.json`, `sources`, the check-explain-waves.py note: the slowest shard is missing

Claim (B): the shards measured medians 61, 68, 59 and 59 s, and shard 8 ran out of time.

What is true: those four are right, but shard 11 (job 161906086531, log saved 12:03, after the commit) also ran out of its budget, and it is the slowest. Gaps between its progress lines: median 70.0 s, mean 72.1 s, min 69 s, max 99 s; 55 of 57 mutations had a verdict. The note says "shard 8 ran out" and that x1.44 "covers the slowest".

The price itself holds with shard 11 counted: its mean is 1.18 times 61 s, under 1.44. At 61 s a shard holds at most about 31 of these mutations, about 2240 s at 72.1 s each.

Fix: add shard 11 to the note (median 70, max 99, also out of time) with the next edit of the file. No change of price is needed.

## Held

**A.** Shard 34's log shows exactly seven mutations "matched 0 red case(s)", 40 of 47 credited, all seven naming this case. I applied each of the seven to a copy in memory, evaluated the case and passed its red line through the cut of `parse_fail_names`: all seven go red and all seven are credited now. The fixture changed only in the text after the case name, in the input and in the want; every form is still there (indented `[FAIL]`, `FAIL:`, `row N: FAIL`, `FAILED`, `DRIFT`, both crosses) and so are both negatives. For the other manifests I recorded got and want of every case in check-plan-code, goal-tree, check-stalled-work, check-features and gen-features-page: no case that is an `expect` holds ": got ". check-explain-waves.py prints its values through `_unparsed`, which breaks that text.

**B.** Medians of shards 7 to 10 re-derived from the logs: 60.8, 67.7, 58.8 and 58.5 s. x1.44 is enough for shard 8: its mean is 1.13 and its single worst run 1.36 times the price. Readers of `sources`: `parse_sweep_costs` takes a list of strings, `partition_line` prints them, `keep_rows` in sweep-costs.py matches only the prefix `hand-timed:<target>@`, which is unchanged. The "1% to spare" is qualified by CL-1.

**C.** `check-sweep-growth.py --base origin/master`: exit 0, growth 13,594.3 s against 13,595 s from seven rows. Without the new row the other rows give 2,747 s for about 2,746 s of other growth, so 10,848 s is the exact need, paid once, and its reason is true.

**D**, apart from check-plan-code.py:
- goal-tree.py: 1126/1126 in 52 s here, against 14.8 / 12.9 s. A mutant run stops at the case it names; over all 1155 mutations that case comes on average 11.6 s after the first one on this Mac. Not stale.
- gen-features-page.py: 132/132 in 15.5 s, about 73 s of processor time against the 50 s its 12 s price was scaled from, so about 17.5 s by the same rule. Low, and an estimate, but all 139 mutations in one shard are then about 2430 s. No shard runs out.
- check-stalled-work.py: 384/384, 24 s of processor time, about 14 s at check-plan-code.py's ratio of CI to local, against 13.2 to 13.6 s. In line.
- check-features.py: 157/157 in 1.3 s against about 5.1 s. Priced high.
- batch-ci.py: 265/265. This branch adds four cases that call functions on text and start no process, so it did not make the price stale.

All seven self-tests passed in this worktree.

## Not checked

- A: values that come to hold ": got " only under some other mutation. I read green values for every expected case and red values for the seven only.
- B: the new price in a CI run; none has run at this head.
- C: nothing left out.
- D: gen-features-page.py, goal-tree.py, check-stalled-work.py, check-features.py and batch-ci.py have no log here, so theirs are local timings and ratios. batch-ci.py took 278 s here on a loaded machine, too noisy to compare with 27.4 s. No shard 12 log was there.
- Seen in passing, not grown by this branch: check-fixture-variation.py measured a mean of 85 s in shard 15 against a price of 53 s; that shard finished.

Loosening: neither commit loosens a gate. The fixture change restores the credit of seven mutations, the price goes up, and the growth row pays for it under the existing rule.

VERDICT: CONVERGED
