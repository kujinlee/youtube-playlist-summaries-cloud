Reviewed head: 31fb234a0899191105bb5182612d331db2b733da

# Claude half, round 3: backlog #1033, #1034, #1035

Mandate: refute. Weighed most: `git diff 000ba3a6d HEAD`. The three suites ran whole, together, on a loaded machine (load average
62 to 135), HOME a temporary folder: check-selftest-counts 127/127 rc 0; check-stalled-work 376/376 rc 0 (F4 and R2-2 green, so
nothing was re-run alone); check-inventory 391/391 rc 0.

## Findings

### CL-1, Low: `scripts/check-selftest-counts.py`, `run_self_test` / `captured`: flushed output is reported as "nothing"

- **Input:** a suite that writes `[FAIL] cause` to fd 1 and `err` to fd 2, closes BOTH descriptors, then hangs past the timeout.
- **What happens:** `nothing on its stdout` and `nothing on its stderr`. All of it is lost.
- **Should happen:** the 13 and 4 characters are shown, or the bound is stated. The docstring's bound covers only what the suite
  "had not flushed"; this was flushed.
- **Why (inferred from the behaviour, not traced in the library):** once both pipes are at end of file `communicate` waits for the
  process, and that wait's `TimeoutExpired` carries no output. `captured` reads None as "nothing yet".
- **Evidence:** run through `check_one` with the real `run_self_test`, a 12 s timeout, Python 3.14.4. Controls: closing only stdout
  and hanging shows both streams; closing both and exiting 1 shows the output.
- `Cause: round-2 fold line — no`

### CL-2, Low: `scripts/check-selftest-counts.py`, self-test: the cut is never tested on a stream that holds a carriage return

- **Input:** two mutants, each on a scratch copy: `cut = max(0, len(line_ends(text)) - SHOWN_CHARS)`, and
  `neutral(line_ends(text)[cut:])`.
- **What happens:** both survive, 127/127 rc 0. `evidence`'s docstring says "The count and the cut are of the text as it came". Only
  the count half has a case with a carriage return; the 200,000-character case uses `x` alone. With the second mutant a long
  CRLF stream loses characters at the cut that the line does not own up to.
- **Should happen:** one case over a stream longer than 200,000 characters with CRLFs in it. The code itself is right today: a cut
  inside a CRLF gave `200004 character(s), the first 4 NOT SHOWN`.
- `Cause: round-2 fold line — no`

### CL-3, Low: `scripts/check-selftest-counts.py`, self-test: the round 2 case covers one of the two command forms

- **Input:** a mutant that replaces `neutral(...)` on the "nothing to check" line with only `.replace("##[", "##[\\")`.
- **What happens:** 127/127 rc 0. The case's name says the line "breaks a workflow command in the `--base` it quotes", but its base
  holds only `##[error]`; a base with a line end and `::error::` would then print raw.
- **Should happen:** the base in the case holds a line end and a `::` command too, as the CANNOT RUN case beside it does. The code is
  right today (see Held). Only a hostile `--base` holds a line end.
- `Cause: round-2 fold line — yes`: `rc = main(["--changed", "--base", "HEAD^{/##[error]}"])`

### CL-4, Low: `scripts/check-selftest-counts.py`, `changed_paths`: a `--base` with a glob character passes as "nothing to check"

- **Input:** `--changed --base 'origin/mast*'`, or `--base 'orig[in/master'`.
- **What happens:** rc 0 and `nothing to check`. git takes `<base>...HEAD` for a path pattern, not a revision, and prints an empty diff.
  The misspelling without a glob character, `origin/mastre`, is CANNOT RUN, rc 2, as it should be. Against the real
  `origin/master` the branch changes 11 paths that match `scripts/`.
- **Should happen:** CANNOT RUN, as `CannotScope` promises ("never a pass"). Ending the argument list with `--` should make git read it
  as a revision; that fix was not run.
- **Evidence:** the three commands run against this worktree. Not from this subject (#402); found while driving the line round 2 fixed.
  No git branch name can hold these characters, so it takes a mistyped value.
- `Cause: round-2 fold line — no`

### CL-5, Low: `scripts/check-inventory.py`, `main`: two stated stream and exit behaviours have an unstated exception

- **Input a:** `--render 2>&-` (stderr closed). `sys.stderr` is None, so `print(..., file=None)` writes to stdout and the `OK: 48 rows`
  line lands in the Markdown table. The comment says "under --render stdout is the table's". Measured by a diff of the two outputs.
- **Input b:** `--render` with stdout a pipe whose reader has closed, stderr healthy, output buffered: exit 120. The ACCEPTED BOUND
  speaks of the stream the net's message goes to, which here is stderr and can be written, so the text implies rc 2. Unbuffered
  it is rc 2, as stated.
- **Should happen:** one clause in the docstring for each. Neither is exit 0 for a failure or exit 1 in place of "row errors".
- `Cause: round-2 fold line — no`

## Held

1. **Nothing raw.** Driven through `main`: a base holding a line end, `::error::` and `##[error]`; `--only` names holding `##[error]` and a
   lone CR; git's own multi-line error text. Driven through `run_suites`: a heartbeat and a crashed check whose name and exception
   held both forms. Each came out behind the bar and with `##[\`. Every `print` outside the self-test was read: each prints fixed
   text and numbers, or text that went through `neutral`. `argparse` prints a bad `--jobs` value raw and KeyboardInterrupt leaves
   as a traceback: both are the stated bound.
2. **Counts and cuts.** A cut inside a CRLF, 200,003 two-byte characters, a timeout inside a four-byte character (counted as one U+FFFD),
   and a suite that closes stdout: right in each, except CL-1.
3. **Tally.** CRLF, a lone CR before it, and a CR progress bar after it all read 7. `line_ends` per stream is the translation a
   text pipe makes, so no valid UTF-8 output reads differently. Output with an invalid byte is now read where it used to be a crash.
4. **check-stalled-work and check-inventory.** An unexpected exception withholds the advice and keeps the count; KeyboardInterrupt and
   SystemExit pass through. With stdout unwritable and no `--render`, check-inventory exits 1 unbuffered and 120 buffered, as stated.
5. **Mutations, each on a scratch copy with a green control per script.** From the manifests, all red by the case they name:
   check-selftest-counts entries 77, 85, 86, 95, 100, 102 to 113; check-inventory 202, 203, 209 to 213; check-stalled-work 278 to 281
   (0-based). That is 28, the round 2 entry (113) included. Of eight of my own, five went red and three survived (CL-2 twice, CL-3).
6. **Text and counts.** 127, 376 and 391 match the suites; the pins 114, 282 and 214 match the manifests; `check-plan-code --anchors`
   resolves every anchor once. The 12 s sweep-growth row matches the 12.208 s price. The corrected comment about carriage returns
   is true, and no other sentence in the file still says that only a timed-out suite keeps them.

## Not checked

- GitHub's real runner: what it obeys was taken from the code's own statement, not observed.
- Linux: every run was on macOS, Python 3.14.4.
- The other manifest entries, and a whole mutation sweep.
- The suites that check-selftest-counts pins were not run through it.

## Verdict

0 Blocking, 0 High, 0 Medium, 5 Low. One Low (CL-3) is on a round 2 line, and it is a gap in a test, not in behaviour.

VERDICT: CONVERGED
