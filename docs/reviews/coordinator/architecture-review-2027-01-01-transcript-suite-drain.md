# Architecture review (Phase 6, narrow): the wait of the transcript page's self-test (backlog #1060)

**Verdict: LAND AS IT IS.** The present design (PASS_DRAIN, read by `end_pass` only, set to 2 s in the body's own save
and restore block) removes the cause of the findings of rounds 6 and 7. Of round 8's two findings, CL8-1 was not made
by the fix: the same gap is on the tree before the three designs (section 1, trial C). CL8-2 is wording that lags.
Both stay filed in backlog #1153. No edit of `scripts/` is asked for.

**This verdict is wrong if** CI on this head reports either mutation of `end_pass` ("kills nothing once the pass has
exited", "does not ask /proc") NOT CHECKED again; or if a case that passes at `ae44dd2ee` goes red there when `end_pass`
waits `KILL_DRAIN * 4` (then the design took a check away, and CL8-1 must be closed before landing); or if a reader
of KILL_DRAIN other than `end_pass` sees a value other than 5 inside the suite.
**Subject:** `small-defects-1152` at `532bca256866a4c3a208995c15e7b89a8603ba00`. **Armed by** rounds 7 and 8.

## 1. Each finding of rounds 6, 7 and 8: its cause

| Finding | Cause | Made by the fix before it? |
|---|---|---|
| CL6-1 (Minor) | Design 1 set KILL_DRAIN, which `child_span` reads too, so the comment at P20 named the wrong second. | Yes, design 1. |
| CX7-1 (Blocker) | Design 2 put a function between the isolated block and the body. `check-fixture-git-isolation.py` looks for direct calls of the body, so a second way to it was no longer refused. | Yes, design 2 only. A cause of its own: where the setting stood, not what it set. |
| CX7-2 (Major) | KILL_DRAIN was 2 on both sides of the span cases, so a literal 2 in `child_span` lived. | Yes, designs 1 and 2: the shared name. |
| CX7-3 (Major, declined) | A killed group has 2 s and not 5 to read empty in P12. | Yes, all three designs: it is the purpose. Longest kill measured here 0.026 s. |
| CX7-4 (Major) | The text said "the suite runs with 2 s"; P18 uses 0.6 s. | Yes, design 2's docstring. |
| CL8-1 (Minor) | No case reads the drain that `end_pass` has in the program. | **No.** Trial C: at `ae44dd2ee`, with `end_pass` waiting `KILL_DRAIN * 4`, the suite gives the same result as unchanged. Design 3 gave an old gap a line of its own (444). The ruling's `fix_induced: true` is too strong. |
| CL8-2 (Minor) | Case P18's name and the docstring of `end_pass` say KILL_DRAIN; the code reads PASS_DRAIN. | Yes, design 3. Wording only; true of the program, where the two are equal. |

## 2. One cause, and does the present design remove it?

**One cause for CL6-1, CX7-2 and CX7-4:** the suite changed a name that five places read (`end_pass` twice, the reap
in `call_model`, `child_span`, and the texts). Design 3 removes it: KILL_DRAIN is never set by the suite again
(`grep`: the only assignments are line 443 for KILL_DRAIN, and 444, 1715, 2976, 2982, 3500 for PASS_DRAIN).
CX7-1 had another cause, and design 3 removes that too: nothing stands between the isolated block and the body.
**What no design removes:** under the two mutations the suite's time on Linux is about `base + passes x drain`. Run
here: 120 ended passes, 115 at 2 s and 5 at 0.6 s, base 68 s on this Mac. Computed: 115 x 2 + 3 + 68 = 301 s
(measured by rounds 6 and 8 in Linux: 300 s and 327 s); at 5 s, 646 s (measured 637 s). The line moved from about
105 passes to about 250 (at 1.44 times the base). It is still a line. See section 4.

| Other design | Weighed |
|---|---|
| No second constant: the suite sets KILL_DRAIN | This is design 1. CX7-2 refuted it: the span cases lose the real 5. Out. |
| A parameter of `end_pass` | 115 of the ended passes come through `read_pass` and `run_pass`, so the parameter goes through three signatures and about 25 call sites, and its default is as unread as line 444. Larger, same gap. |
| Fewer ended passes | Each belongs to a case of `read_pass` or `end_pass` (P7, P12 to P15, P28, P30). Removing any makes a check weaker. Out. |
| The two mutations' case alone (early stop, `--suite-stop`, backlog #481) | The script has not opted in, and a seeded run stays FULL (`check-plan-code.py`, comment "seeded runs stay FULL (D6)"), so the nightly sweep would still run past 600 s. Does not cover the case. |
| A longer limit (`SUITE_TIMEOUT_CEILING`) | It is one value for all 127 targets, so every mutant that hangs would cost more; and master stood at 549 s of 600 before this work. It moves the line without a cause removed. |
| 0.6 s for the whole suite, as P18 has | Smaller time (about 72 s), but 23 times the longest kill and not 77 times. No gain worth a fourth design. |

**Smaller or better design: none found.**

## 3. CL8-1 and CL8-2: a sign of a wrong design, or its finish?

Its ordinary finish, and CL8-1 is older than the design. The severities fell from a Blocker and three Majors to two
Minors, and the cause of section 2 is gone. **File, do not finish now.** Three reasons:
- CL8-1's fix is a case, a mutation, the stated case counts (160 in the script's texts), and a row of
  `scripts/sweep-growth.jsonl`. That is four places in a component where each of three fixes made findings.
- CL8-2's whole fix is larger than "two texts". The case name is the `expect` of three mutations (`grep -c` in
  `scripts/mutations/transcript_browser.json`: 3), and a third text has it too: the name of the mutation "`end_pass`
  does not ask /proc … on Linux every pass spends KILL_DRAIN" (manifest line 1484). Found here; add it to the row.
- Nothing is false about the program. Landing closes three defects and a red CI; two Minors do not outweigh that.
**For the row of backlog #1153:** `TITLE_PASS_BOUND` is read by no code and no case (`grep`: lines 47, 656, 1049 only,
all text or its own definition). So CL8-1's better fix is not `saved[4] == KILL_DRAIN`, which compares two names, but
a case that times one `end_pass` on a child that cannot be reaped against what the bound allows. NOT FILED here: this
review writes one file.

## 4. The class: a mutation that makes every case slower

How I looked: `scripts/sweep-costs.json` (127 targets), `suite_limit` = min(600, max(120, 20 x control)), so the room
of a suite is 600 / control once its control is over 30 s. Computed, none measured; no mutation of these was run.

| Candidate | Control | Room | What could fill it |
|---|---|---|---|
| `scripts/ci-capacity.py` | 115 s | 5.2 times | 1,182 cases: 0.41 s more per case; or `LOCK_DEADLINE_S` (15 s) spent whole 33 times. |
| `scripts/explainer-serve.py` | 83 s | 7.2 times | `SUITE_STOP_WAIT` (5 s) spent whole for each server the suite ends (`end_server`): about 100 servers, less the gain of its 6 shard processes. The nearest likeness to this case. |
| `scripts/check-run-hook.py` | 70 s | 8.6 times | 282 cases: 1.9 s more per case. |

`scripts/transcript_browser.py` itself is third by room (72 s, 8.3 times). **No check sees this before CI does:**
`check-sweep-growth.py` prices the mean second per mutation, and the worst mutant of a target is not in the table.
For the backlog: a suite that ends processes could state `passes x drain + base` against the ceiling as a case.

## Ran, read, not checked

- **Ran**, in one scratch folder with its own HOME, on macOS, Python 3 and node 20.18.2, three copies of `scripts/`:
  **A** the head, with a counter around `end_pass`: 120 calls (115 at 2 s, longest 0.026 s; 5 at 0.6 s), PASS_DRAIN and
  KILL_DRAIN 5 before and after, 67.7 s. **B** the head with `PASS_DRAIN = 60`. **C** `ae44dd2ee` with `KILL_DRAIN * 4`
  in both waits of `end_pass`. All three: 150 of 160 passed, and the same ten red, which are the jsdom and render
  cases (my copies held `scripts/` only, so node found no module). Also `check-fixture-git-isolation.py`: rc 0, 133
  scripts.
- **Read:** the three diffs, `git diff ae44dd2ee..HEAD -- scripts/`, the rulings of rounds 6 to 8, the reviews of
  rounds 7 and 8 whole and round 6's parts A to C, `end_pass`, `read_pass`, `run_pass`, `suite_limit` and its comment.
- **NOT CHECKED:** Linux, and so the two mutations' real time: 301 s is computed, 300 s and 327 s are the rounds'.
  CI's runner against that Docker image. The ten cases that need node, in all three trials. `KILL_DRAIN = 60` at
  `ae44dd2ee`. Any mutation run. The three candidates of section 4 beyond the table and a `grep` of their constants.
