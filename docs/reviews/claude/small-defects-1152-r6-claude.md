Reviewed head: 19ce7240c41742cc0aa2c09e08574c4a6465c9ea

Subject: `caccaf64d913a44954d39b0960cafb6da915ec6d` only (KILL_DRAIN is 2 s for the self-test of `scripts/transcript_browser.py`).

## Findings

**CL6-1 — MINOR — the comment above case P20 (`scripts/transcript_browser.py`, "Call timeout 10 s, limit 19 s").**
Claim: "the child may start a call only in its first second". That was 19 - 10 - 5 - 3 = 1. The span is made in the
suite's process, so it is now 19 - 10 - 2 - 3 = 4: the child may start a call in its first FOUR seconds. The case still
decides what it did: the second call would start at about 10 s, after 4 s and, with the timeout left out of the cut-off,
before 14 s (11 s before this commit). A side effect, from the arithmetic and not reproduced: P20's child still drains 5 s
while its span leaves 2, so the case has up to 3 s less room for a slow start. It needs a start of more than 5 s AND a
first call 3 to 4 s after that to fail where it passed before.
Smallest fix: "in its first second" -> "in its first 4 s (KILL_DRAIN is 2 s here)". Or `limit=16`, which makes the span
1 s again; then the case's `< 19` and `child_span(19, 10)` change with it.

## Held

**A.** Every case that ends a pass or names one of the constants was read.
- `TITLE_PASS_LIMIT` (140) and `TITLE_PASS_BOUND` (152) are made at load, from 5. `child_span` reads KILL_DRAIN at the
  call. The cases that compare spans (4.21, P20, P25) make both sides in the suite's process after the change, so both
  sides use 2. P28's span is -40 instead of -43: still no call.
- The real 5 is still seen once, as before: P7 and the cases on the page's text expect the literal "140 s", which is
  90 + 45 + the KILL_DRAIN of load time. No case named `TITLE_PASS_BOUND` before this commit and none does now, so
  nothing was lost there.
- The two named mutations are decided by P17 (a pure rule) and P18 (KILL_DRAIN 0.6 s, its own value): neither needs 5.

**B.** A copy with a clock in `end_pass` and in `call_model`'s reap. Maximum over the whole suite:

| Where | passes ended (at 2 s + at 0.6 s) | longest kill phase | longest reap |
|---|---|---|---|
| macOS, load average 12 to 18 | 120 (115 + 5) | 0.022 s | 0.0005 s |
| Linux, `python:3.12`, `--cpus 0.5` | 118 (113 + 5) | 0.031 s | 0.019 s |

The bound is 2 s, about 65 times the longest. In both runs the only red cases were the ten that need node and jsdom,
which my copies did not have (150/160 and 148/158 passed).

**C.** In both runs 11 reaps in pass children logged 5 and the 4 in the suite's process logged 2. No case compares the
two. The one place where they meet is P20 (CL6-1).

**D.** With `_self_test_body` replaced by one that raises: inside it `(KILL_DRAIN, TITLE_PASS_LIMIT, TITLE_PASS_BOUND)` was
`(2, 140, 152)`, the exception came out, and KILL_DRAIN was 5 after it. `linux_end` saves and restores 2. No other
file under `scripts/` or `tests/` names KILL_DRAIN or calls this `_self_test`.

**E.** "about 120 passes": 120 counted on macOS, 118 in Linux as root; five of them spend 0.6 s, not the whole drain.
"ran past the 600 s ... NOT CHECKED": the log of job 164732221034 says so for both mutations ("did not finish in 600.0s").

**F.** No other mutation is near 600 s. All 182 mutations of this script were timed from the logs of the 144 shard jobs of
run 53195952265 (before this commit; control 39 to 45 s). After the two at 600 s the slowest are 283 s ("a Refresh no
longer tests the page's lock before its title pass"), 222 s ("the title call starts a session of its own") and 152 s.
The commit can only shorten a wait in `end_pass`.

`check-plan-code.py --anchors` is green: every mutation anchor still resolves exactly once.

## Not checked

- The two named mutations at 2 s in Linux, and the mutations of `end_pass` and `read_pass` on macOS: the coordinator's.
  By arithmetic the two should take about 41 + 115 x 2 = 271 s in CI.
- The commit message's 549 s (master) and 637 s (this branch): not measured again.
- The ten node and jsdom cases in my copies.

VERDICT: CONVERGED
