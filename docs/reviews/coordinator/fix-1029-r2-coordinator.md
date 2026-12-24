# Backlog #1029, a red suite shows its evidence: round 2 ruling and fold (coordinator)

Round 2 alternates, so only the Codex half ran. Codex: NOT CONVERGED (3 MAJOR, 1 MINOR). All four reproduced, all four
fixed at c87ba5183; none refuted, none filed.

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1029
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX2-1, severity: Major, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: fixed, summary: "a detail line that starts with ok: is taken as a passing case and dropped"}
  - {id: CX2-2, severity: Major, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed, summary: "a wrong or unread count is reported without the suite's evidence"}
  - {id: CX2-3, severity: Major, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: fixed, summary: "two counts on two streams verify a suite that master refused"}
  - {id: CX2-4, severity: Minor, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: fixed, summary: "the NOT RUN count in the verdict differs from master's"}
```

**The fold takes behaviour out.** The word list that ended a detail and the separately read count are gone. The verdict is
master's logic again (`verdict`), and `check_one` attaches the evidence to whatever it returns, in one place.

| Finding | Caused by the r1 fold? | What changed | Evidence |
|---|---|---|---|
| CX2-1 MAJOR: a cause that reads like a passing line is hidden | Yes: 4f322b72f added the `PASSING` word list | The word list is removed. A detail is the deeper-indented lines, whatever they say. | The reviewer's input now prints `ok: database actually corrupt` under its marker. The unit case and the printed-report case both hold such a line; both were red first. |
| CX2-2 MAJOR: drift and unread counts show no evidence | No: the first version left them out on purpose, and r1 kept that | One attachment point covers every verdict that is not a pass. | The reviewer's input now prints its marked line and its cause. One case drives all seven verdicts and counts the `return`s in `verdict`, so an eighth is red until it has an ending there. The printed report covers both kinds too. |
| CX2-3 MAJOR: 80/80 on stdout and 81/81 on stderr verified as 81 | Yes: e7aa736f4 read the streams apart for the count | The count is read from stdout + stderr joined bare, as on master. | The reviewer's input is CANNOT RUN (exit 2) again. |
| CX2-4 MINOR: `2 cases NOT RUN` where master says 12 | Yes: the same change | The same fix. | The verdict line says 12 again, as on master. |

## The verdict and the exit code are master's

`verdict` is master's `check_one` body; only its name, its docstring and its `run` argument differ. Measured two ways:

- 245 constructed suites, run as real processes through each script's `audit` and `report`: the four CX2 inputs, a silent
  suite, and 8 stdout texts x 6 stderr texts x 5 endings (exit 0, 1, 3, 4, signal 9). Verdict lines, their order, the number
  that agree and the exit code are identical to master's. The r1 fold gives different verdict lines on the same set.
- The captured output of 101 of the 109 pinned suites, given to both scripts: no verdict differs. The other 8 passed 250 s
  on a loaded machine and were not captured: batch-ci, check-fixture-variation, check-merge-ready, check-page-links,
  check-plan-code, check-publishability, check-run-hook, check-shipping-sets.

**Withdrawn from round 1:** its CX-2 row said the count parser's mid-line join was fixed. It is not a part of this row and is
back as on master: `1/1 passed` with no newline, then a warning on stderr, reads as no count (CANNOT RUN, a refusal). The
evidence under that verdict now shows both lines.

## What removing the word list costs

Passing lines indented deeper than a marked line are shown under it, within the bounds (16 lines a case, 120 together).
Among the captured suites most print passing cases at the marker's own indent. The known exceptions are gen-backlog-page.py at
exit 4 and four suites whose `[FAIL]` is at column 0 and whose passing lines are indented by two: check-regen-backlog-hook,
check-regen-features-hook, check-spend-log and check-storage-grant-pin. The docstring states this bound.

## Gates (at c87ba5183)

- `check-selftest-counts.py --self-test`: 125/125 (two cases in, two out, one renamed). Five cases were red before the fix.
- Mutations: 115 -> 112. Three per-verdict entries went with the code they cut; three were turned round to pin the new rule.
  All 34 of #1029's, and the 5 older ones on the same lines, are killed by the case each names, on exported copies beside an
  unmutated control at 125/125. The full `--mutate` was not run (house rule: CI runs it).
- `check-plan-code.py --anchors .` OK (9876 entries).
- `check-sweep-growth.py --base origin/master`: this branch's one row goes from 452 s to 416 s.

## Thrashing

Three of the four findings came from the round 1 fold; none of round 1's came from a fold. So this is the FIRST such round, and
the arming condition (two in a row) is not met. If round 3 finds a defect caused by this fold, it is.
