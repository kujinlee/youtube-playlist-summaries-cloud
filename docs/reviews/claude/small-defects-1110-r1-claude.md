Reviewed head: 2761d135bf571aeca8a76bbd6f9cfbe33cee6b50

Subject: `git diff b5a5087c9..HEAD` (backlog #1110, backlog #1111, backlog #1061). Old = a clone at b5a5087c9, new = a clone at the head. This Mac's python3 is 3.14.4; /usr/local/bin/python3.12 is 3.12.9.

## Findings

None in this diff.

**Outside the diff, not counted in the verdict, but it stops the PR.** `python3 scripts/check-sweep-growth.py` exits 1 at this head, against fork point e3186da90 (origin/master): "REFUSED — this branch raises the sweep's predicted cost by 1,977.9 s, 54 s past its allowance" (allowance 1924 s from 7 rows). At b5a5087c9 it already refuses: 1,850.1 s against 1796 s from 6 rows, 55 s past. This diff adds 127.8 s and its row holds 128 s, so the shortfall comes from the joined earlier work. Smallest fix: append the row the gate prints (54 s) with its real reason.

## Held

A. Step limit (backlog #1110). `_one` was driven old and new with no value, 0, 1, 4, 15, 015, 1.5, -3, "15", '15', abc, empty, `${{ x }}`, 1e2, `15 # note`, a non-ASCII digit, and 30, 400 and 5,000 nines.
- Whole values give exactly twice the old limit. None and 0 stay 0, which is the run's `--timeout`. Fractional, negative, quoted and unreadable values are NOT RUN ("not a shape this script reads") in both.
- `run_step` on a script that sleeps 60 s: no own limit with a 1 s run timeout gives TIMEOUT after 1.2 s; an own limit of 1 s with a 30 s run timeout gives TIMEOUT after 1.4 s. Same statuses as old. A 400-digit value raises in both.

B. Names of skipped cases (backlog #1111). `run_parts` was driven in 11 worlds.
- One skip, three skips, and two parts that skip: every name printed behind its part. No skip, or a summary counting 0 while two lines were printed: nothing printed.
- Names `[FAIL] a red: got 1 want 2`, `7/7 self-test cases passed`, `99 cases NOT RUN`, `CANNOT RUN — z`, and names holding a newline, a carriage return or U+2028: each stays behind `p | `. The rest of a name after a line break is dropped, never shown bare.
- A part that ends early, one that is cut, and a count above or below the lines printed: same outcome and problems as old.
- `summary_total`, `parse_fail_names` and `not_run_control_line` of check-plan-code.py, `printed_total` and the count rule of check-selftest-counts.py gave the same answers old and new in all 11 worlds. The first four also did on real output of check-explain-waves.py with the wave 4 spec removed. pre-ci-gates.py reads only the exit code (`status_of`). By reading, `suites_fresh_rule` and `_not_run_diff` want `NOT RUN: ` at the start of a line, so they take no prefixed line.
- Over 20,000 characters of names (400 long ones) are cut to the last 20,000, and the cut is announced. The docstring says so.

C. Only two suites use `run_parts`. Old and new:
- `ci-capacity.py --self-test`: rc 0, 1126/1126, identical output.
- `check-explain-waves.py --self-test`: rc 0, 517/517 in both.
- Its part `wave3` alone with the spec removed: rc 2, 175/177, `1 cases NOT RUN` in both (rc 2 because I ran one part of four). The new output adds only `wave3 | NOT RUN: explain wave 4 P4: ...`.

D. The hook's `_hook` was driven in process on both Pythons with 17 values.
- Old raised for str, bytes, int and plain classes whose metaclass raises on `==`; new records all four as foreign. That metaclass also raised on `__instancecheck__` and attribute reads.
- Every honest value (str, bytes, None, int, an honest str subclass, True, float, bytearray, -1, 2**80, a path with NUL) gave the same answer old and new. One other change: a class whose metaclass answers True to every `==` was resolved before and is foreign now, which is the stated rule.
- Bound: with a thread calling `os.chdir` in a loop, the outside directory was reached and the inside one recorded, for a relative `open` and for a listing, on both versions. My rate was 16% on 3.14.4 and 21 to 22% on 3.12.9 (7,897 and 10,323 of each kind); an earlier run gave 11% and 8% for `open`. So "about one call in four" depends on harness and load, and is higher than I saw; the bound itself is true.
- `mkt_isolate.py --self-test`: 112/112 on both.

E. Conversions, on both Pythons, each value foreign when raw and resolved to the right directory when converted: `str(x)`, `bytes(x)`, `int(x)` for plain subclasses, `StrEnum`, `IntEnum` and an `Enum` mixed with bytes; `operator.index(x)` for an object with only `__index__`, also one that returns an int subclass. An `Enum` mixed with str is not repaired by `str(x)` and is by its held value, as the docstring says. By reading, a path object whose `__fspath__` returns a str subclass is a family the docstring does not name; no ordinary path class does that, so it is no finding.

F. Mutations and counts. All six new mutations and the three re-bound ones, run through mutrun.py: each red through the case it names, 9 of 9. `check-plan-code.py --anchors .` is green (126 manifests, 11,636 entries). Each anchor sits in the code its name speaks of. Declared and printed counts agree: 114, 56, 112. Pins 111, 67, 105 match the manifests. The growth row is right for this diff (127.8 s against 128). The three backlog rows are true, with the note on the rate under D.

G. Searches of scripts, docs, .github, .agents and the hooks found no text that still states the old rule of backlog #1110 or backlog #1111, beyond the two known comments in ci-capacity.py.

H. Flagged ids of this diff:
- `a7809b5647fd` scripts/mkt_isolate.py:535: not a loosening. A docstring line that states a bound the hook already had.
- `e01a1154f948` scripts/suite_parts.py:36: not a loosening. A docstring line; more is printed, no exit code or count changes.
- `df9ca71512cc` scripts/suite_parts.py:37: not a loosening. The same sentence.
- The code itself: the listing check is stricter or equal (D). The local step limit is longer, and a hung step is still TIMEOUT; CI's own limits are untouched.

## Not checked

- `suite_parts.py --self-test` on 3.12: it says CANNOT RUN there (`os.waitid` is missing before 3.13 on macOS). Run on 3.14.4 only.
- check-selftest-counts.py and check-plan-code.py as whole programs over a suite with a skipped case; their reading functions were run on the output instead.
- A real run of pre-ci-gates.py over the whole of ci.yml.
- The race rate on Linux.
- Which earlier subject's growth row is short.

VERDICT: CONVERGED
