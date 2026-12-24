Reviewed head: 0db432666369bdff79a1e7951b729f633183ebae

# fix-1029-selftest-fail-lines — round 3 — Claude half

Range: `git diff origin/master...HEAD`; round 2 fold: `git diff 1306b529d..HEAD`. Results were run on exported copies of master
and of the branch, unless marked otherwise. Line numbers are in `scripts/check-selftest-counts.py`.

No BLOCKER or MAJOR. Two MINOR, four NIT.

## Findings

### CL3-1 — MINOR — a long one-line `[FAIL] name: got … want …` loses its `want` (caused by the r1 fold, not r2)

`evidence` (`:741`) keeps the first 2,000 characters of a line. Many suites here print `got` and `want` on ONE line, so what is cut
is the expected value, and the line is not repeated in the tail.

- Input 1: a suite that prints `[FAIL] page: got '<p><p>…', want 'THE WANT'` (`<p>` 1,500 times) and exits 1. Observed: the line ends
  with a count of characters not shown; `THE WANT` is nowhere in the report.
- Input 2, a real suite: this script's own, made red by swapping the two stream labels in `evidence`. Of its 13 red cases, the two
  printed-report cases were cut, by 182 and 679 characters, each inside its `want`.

Expected: both ends of the line, as the same function already does for a long detail.
The cut is announced, and the case name and the start of `got` survive, so this is not a silent loss.
Proposed fix: show the first and last 1,000 characters with the count between them.

### CL3-2 — MINOR — what a timed-out suite prints on SIGTERM is thrown away, and the stated bound does not cover it (not caused by a fold)

`run_self_test` (`:530`) re-raises the exception built BEFORE `kill_group`; `kill_group`'s own `proc.communicate(timeout=grace)`
collects what came after and discards it.

- Input: a suite with a SIGTERM handler that does `print("SIGTERM CAUSE at line 9", flush=True); os._exit(1)`, then prints `start`
  and sleeps. Driven with an 8 s limit instead of 600 s.
- Observed: `did not finish`, then a stdout tail of `start` only. Expected: the handler's line, or a bound that says so.

The docstring says "what a killed suite had not flushed is lost"; this text WAS flushed. I did not look for a pinned suite that
prints on SIGTERM. Proposed fix: one clause in the bound ("and what it prints after the kill signal").

### CL3-3 — NIT — the `return` count misses a verdict added without a new `return` (caused by the r2 fold)

The comment "a new one is red here until it has an ending above" is true only for an added `return` inside `verdict`.

- `if rc == 7: return ("cannot", …)` added to `verdict`: 124/125, red, as claimed.
- `return ("cannot", "… crashed (SEGV)") if rc == -11 else (…)` in the killed branch: green, 125/125.
- An early `if rc == 7: return …` added to `check_one` before `evidence`: green, 125/125.
- `check_one` attaching evidence only for `rc in (None, 0, 1, 3, 4, -9)`: green, 125/125.

None of these is a defect in the code: anything `verdict` returns gets the evidence, because the attachment is outside it. That is
also why the count adds little. Proposed fix: say "a new `return` in `verdict`", or delete the count and its `ast` read.

### CL3-4 — NIT — a detail indented by a tab under a marker indented by spaces is dropped (caused by the r1 fold)

`marked_cases` (`:727`) compares counts of whitespace characters. `    [FAIL] tabbed`, then `\tgot: TABCAUSE`, then 30 `ok` lines,
exit 1: `TABCAUSE` is not in the report. Proposed fix: `expandtabs()` before counting. I did not see a pinned suite doing this.

### CL3-5 — NIT — a plain count drift now prints a green suite's fixture output (caused by the r2 fold, by its ruling on CX2-2)

`check-goal-status.py` with its declared count raised by one, through `--only`: the DRIFT line is followed by "its lines that start
with another FAIL marker", `FAILED — 1 document(s) cannot tell …`, and two `CANNOT RUN —` lines, all printed by passing cases. The
verdict line is still first and right. No fix asked for; it follows from "every verdict shows its evidence".

### CL3-6 — NIT — `scripts/mutations/check-selftest-counts.json` lost its final newline (caused by the branch)

Master's file ends `]` and a newline; the branch's ends `]`. Proposed fix: put it back.

### Size

The behaviour is justified: the row is a CI failure nobody could read. Most of the script's diff is cases, not code. Candidates to
delete, none required: the `return` count (CL3-3), and the "N of them shown above" arithmetic.

## Held

- **Verdicts, order and exit codes equal master's.** 673 suites of my own, as real processes through `audit` and `report` of each
  script: 16 stdout texts x 7 stderr texts x 6 endings, plus one with another declared count. They include invalid UTF-8, a
  character split across the streams, colour codes, NUL, CR, form feed, U+2028, two counts, `cases NOT RUN` on either stream, exits
  1, 4 and 255, signal 15 and an uncaught exception. Every verdict kind but the two timeout ones occurred. With the evidence lines
  removed, both output streams are identical. A second set of nine suites, two of them timed out, is identical too. Not driven
  against master: the "process group was not seen to end" verdict.
- **Through `main`:** `--only` over two altered pinned suites (one red, one drifted) exits 1 on both, with the same verdict lines;
  the branch adds the evidence.
- **Grandchild holding a pipe:** in the group or outside it, the elapsed time is master's (9.0 s for that set on both).
- **Cost is linear, and higher than master's.** 20,000 marked lines show 40 and a count. 700,000 repeats of a three-line block: 6.6 s
  and 423 MB against 0.3 s and 139 MB. 90 MB of unterminated OSC starts: 12.2 s and 678 MB against 0.6 s and 292 MB. A 30 MB
  unterminated CSI with other junk: 3.3 s and 190 MB against 0.4 s and 178 MB. The report stayed under 5 KB each time.
- **Binary output** (every byte value, 50 times) prints without a crash.
- **Mutations:** all 34 of #1029's are killed, each `expect` matching exactly one red case, beside an unmutated control at 125/125.
  Of my own, those that dropped the late stderr, swapped the streams, dropped a marker, decoded strictly or lifted the shared detail
  bound are killed. Three that narrow `CONTROLS` (no C1 range, colours only, no two-character sequences) survive: a cosmetic gap.
- `check-plan-code.py --anchors .` OK (9876); `check-sweep-growth.py` OK (415.1 s against 416 s); POPULATION is 109 as stated.

## Not checked

The full `--mutate` (house rule). The coordinator's 101-suite capture, and its list of four suites with a column-0 marker. How
GitHub renders an indented `::error::` line: the branch prints one through unchanged.

My first differential run was invalid (a relative path, so no suite ran) and was discarded; the figures above are from the rerun.

## Thrashing

The r2 fold caused no finding above NIT.

## Loosening answers
LOOSENING-CHECK e5f632575a29: not a loosening
LOOSENING-CHECK 57865488763f: not a loosening
LOOSENING-CHECK 4fc60112da79: not a loosening
LOOSENING-CHECK 26e5c83c94f1: not a loosening
LOOSENING-CHECK a57f45f49f44: not a loosening
LOOSENING-CHECK 254b2bf20065: not a loosening
LOOSENING-CHECK 203159bdf6e4: not a loosening
VERDICT: CONVERGED
