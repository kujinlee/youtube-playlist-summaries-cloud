Reviewed head: 6e49842809bafc9a05faf1b0f2818506623027dc

# Explain wave 3 checkers, Task 2: round 4, Claude half

## Findings

None.

## Held

**A. The diff is that one case.** `git diff db5c53571 HEAD -- . ':!docs'` shows one file, `scripts/check-features.py`: the helper `_reported`, its docstring, and the wanted value of the cut N case. `git diff --quiet db5c53571 HEAD -- .github/workflows/ci.yml` exits 0, so that file is the same.

**B. The changed case still sees every fault tried.** I took the real `_report_case`, `_reported` and the case's two operands out of the file, and ran them with one fault at a time. The control was green and all 28 faults were red:

- the passed line: absent, another prefix, one space fewer, no indent, a trailing space, a value added;
- the failed line: absent, printed twice, another prefix, no indent, no name, `got`/`want` swapped, the two values swapped, ` - got`, ` got:`, `:got`, `got2`, two spaces after `got`, the separator doubled, a comma before `want`, `want3`;
- the tally: always True, always False, inverted, absent, kept twice, reversed;
- the two cases given in the other order.

The cut makes no two different lines read the same: joining the pieces with `: got ` gives the line back, whatever the line is. No piece can hold `: got `, so the case's own values cannot either.

**C. All 15 `explain wave 3 cut` entries are attributed by exact name.** Each was run through the whole suite in a staged copy. I called `check-plan-code.py`'s own `parse_fail_names`, and asked for exit 1 and exactly one red case equal to each `expect`. The 15 passed, cut N with that case as its only red one. The staged control was 146/146, exit 0.

`one-mutant.py` cuts and compares names as the harness does. It is looser in two ways: it takes any exit code other than 0 as a kill, where the harness takes only 1, and it reads stdout alone, where the harness reads stderr too. Neither changes a result here: every exit code was 1.

**D. No other entry added since 57fb8e7e3 has the fault.** There are 70 new or changed entries, in two manifests, and no `expect` holds `: got `.

- `check-features.json`, 16 entries: the 15 above and `G2: main does not read the threads file's names`, which I also ran: attributed.
- `check-explain-waves.json`, 54 entries: that suite's runner prints both values through `_unparsed`, which turns each `: got` into `:got`, and a raised case through `fixture_git.raised`, which does the same. So the cases whose inputs hold `[FAIL] x: got 1 want 2` cannot move the cut. No entry was a real suspect, so none was run.

## Not checked

- The 54 entries of `check-explain-waves.json` were read, not run.
- The fault trials of B ran the extracted functions, not the whole suite. The whole suite was run for cut N's own mutation.
- That the old case was killed and not attributed was taken from the brief, not run again.
- A first run of C and one of B were thrown away: they overlapped on one scratch copy. The results above are from later runs, one at a time, on a restored copy.

VERDICT: CONVERGED
