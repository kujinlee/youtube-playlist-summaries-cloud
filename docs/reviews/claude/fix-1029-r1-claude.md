Reviewed head: 184d6c0da0c19be268c5a39a884eb304668a49bf

# fix-1029-selftest-fail-lines — round 1 — Claude half

Range: `git diff origin/master...HEAD`, base `122b38170`. Every result below was RUN on scratch copies of both trees unless it
says otherwise. Line numbers are in `scripts/check-selftest-counts.py` unless a file is named.

## Findings

### CL-1 — MAJOR — a failed case's `got`/`want`, and a crashed suite's cause, are dropped when they are on the next line

`evidence()` (`:711`) shows only the lines that START with `[FAIL]` once there is one. By a regex over their sources, 17 of the
109 pinned suites print the detail on continuation lines (among them `check-goal-status.py`, `check-ratchet-contract.py`,
`check-rc-contract.py`, `check-review-decision.py`, `gates-for-pr.py`, `gen-backlog-page.py`, `regen-pages.py`).

- **Input A:** `raise RuntimeError("planted RV1029 cause")` between two cases of `regen-pages.py`, then
  `check-selftest-counts.py --only regen-pages.py`. Its crash guard (`regen-pages.py:795`) prints one `[FAIL]` line, then
  `after case:` and the traceback, indented.
  **Observed:** the only evidence is `[FAIL] ⛔ the suite CRASHED: an exception escaped every case`. No exception, line or
  last case. Run directly, the suite prints all three.
- **Input B:** one wrong expected value in `check-goal-status.py`. **Observed:** `[FAIL] armed: every anchored node`; its
  `got:` and `want:` lines are absent.
- **Master:** showed neither, so this is a gap in the feature, not a regression. In Input A the reader still cannot tell what
  broke. A suite with NO `[FAIL]` line gets a 15-line tail and would have shown the cause.
- **Fix:** after each `[FAIL]` line, also take the lines that follow it and are indented deeper than it, up to a bound per
  case (say 15, then "… N more"). Add a case with a two-line `got:`/`want:` and one with an indented traceback.

### CL-2 — MEDIUM — the feature can be switched off where it is printed, and the self-test stays green

Three mutants of mine SURVIVE, each with rc 0 and no red case (an unmutated control is also rc 0):

| Mutant | Place |
|---|---|
| `report` prints only the first line of each problem | `report`, the `✗` loop (`:1014` on) |
| `report` prints only the first line of each CANNOT RUN | `report`, the `?` loop |
| `run_self_test` returns `out` instead of `out + err` | `:524` on |

The first two remove all of #1029's visible output. Every new case stops at `check_one`'s return value. The third loses the
traceback of a suite that dies outside a case. On master no rule needed that text; here it is the evidence.
**Fix:** one case that runs a red suite writing to stdout and stderr through the real `run_self_test`, `check_one` and
`report`, and asserts the captured stdout and stderr of `report`; add the three mutants to the manifest.

### CL-3 — MEDIUM — at exit 4 the NOT RUN cases are mostly not shown, though a new case says they are

The case `...and it shows which cases were NOT RUN` (`:1906`) passes because its fixture prints fewer than 15 lines.
**Input:** a clone without `docs/marketplace/components.json`, `--only gen-backlog-page.py` (a real exit 4).
**Observed:** `90 cases NOT RUN`, and the 15-line tail holds 1 `NOT RUN:` line, 12 `ok` lines and the 2 totals. **Master:** the
count only. The implementation matches the brief's stated claim (tail when no `[FAIL]`); the case's name is what is false. In
this repository a suite is required to exit 0, so exit 4 is rare here, which limits the severity.
**Fix:** for `NOT_RUN_RC`, list the lines starting `NOT RUN:` under the same 40-line bound, and give the fixture 20 `ok`
lines after its NOT RUN line.

### CL-4 — LOW — any `[FAIL]` line hides a later, different cause of death

**Input:** a suite that prints `[FAIL] a demo`, then a traceback, or `os._exit(3)` after an error line.
**Observed:** only the demo line. The comment above `OTHER_FAIL_MARKERS` (`:705-708`) gives exactly this ("a crash after such a
line would be hidden by it") as the reason weaker markers never replace the tail; the `[FAIL]` branch does replace it.
`fixture_git.isolated()` covers a raise by printing its own `[FAIL]` line; a kill, a hang or `os._exit` is not covered. No pinned
suite I captured prints a line-start `[FAIL]` when green, so the demo half is hypothetical today.
**Fix:** for a signal or a timeout, show the tail as well as the `[FAIL]` lines; or state the bound in the docstring.

### CL-5 — LOW — the tail is of stdout followed by stderr, so 15 stderr lines hide all of stdout

**Input:** an unrecognised failure line on stdout, then 30 lines on stderr, exit 1. **Observed:** 15 stderr lines; the stdout
line is lost and the label does not say so. **Fix:** a tail per stream, or say in the label that stderr comes last.

### CL-6 — LOW — disclosure: a developer's environment can be printed, but only if `fixture_git`'s isolation is itself broken

- The cases comparing the whole environment (`fixture_git.py:549, 572, 573, 582, 597, 607`) run inside `isolated()`. With an
  ordinary break (an extra variable left behind) and `FAKE_API_SECRET` planted in the caller, the sentinel printed 0 times;
  what printed was the allowed set, such as `USER`, `PATH`, `HOME`.
- With `_replace_environ` changed so that it deletes nothing, the sentinel printed 4 times (26,931 bytes; master 195 bytes, 0
  times). `fixture_git.py --self-test` prints the same cases when run directly.
- **CI:** the step that runs this check (`ci.yml:847-852`) sets no `env:` and no secret, and the only `GITHUB_ENV` write is a
  start time. I found no secret this could reach in that job.
- A line is never cut: a 5,000,000-character `[FAIL]` line printed whole (5,000,226 characters; master 184). The docstring
  states this bound.
- **Fix (optional):** cut each shown line at about 2,000 characters and say how many were cut. That bounds both.

## Held

- **Exit codes:** 13 probe suites (exit 1, 3 and 4, a signal, a timeout, undecodable bytes, NUL, `\r`, ANSI, stderr only, a 5 MB
  line, no output, exit 0 with no count) gave the same exit code on both trees. No crash or hang on the branch.
- **The `✗` line:** its first line was unchanged where compared; on master I compared its text only for some probes and the
  exit code and length for the rest.
- **Wrong suite:** the evidence is built inside `check_one` from that call's own output and joined to that suite's verdict, so
  the pool cannot mix two suites.
- **Green suites:** a suite that exits 0 prints none of its output, including when its count has drifted. An exit 0 with no
  count line also shows none, as on master.
- **Downstream readers:** `batch-ci.py` reads failed logs only when sweep shards alone failed; `gates-for-pr.py` uses the exit
  code; this check's own green self-test prints no line-start `[FAIL]`, so `parse_fail_names` has nothing to misread.
- **Mutations:** in a hand-run of the 16 new entries, all 16 went red and each named case was among the red ones. 9 turned
  only the named case red; 7 turned others red too, which the harness allows. `check-plan-code.py --anchors .`: 122 manifests,
  9858 entries, each anchor resolving once.

## Not run, or partial

- The full `--mutate` sweep (not allowed in this review). The 16 entries were applied by my own script, not by the harness.
- A capture of all 109 pinned suites: 107 exited 0, and none of those printed a line-start `[FAIL]` (only `check-goal-status.py`
  printed another marker, 2 lines). `batch-ci.py` and `check-shipping-sets.py` hit my 500 s limit with the machine at load
  78-124, so their green output is NOT CHECKED. That is not evidence about this branch.
- The 17 suites in CL-1 were found by a regex; I reproduced two and read some of the others.
- Whether GitHub acts on an indented `::error::` line inside the evidence.

VERDICT: NOT CONVERGED
