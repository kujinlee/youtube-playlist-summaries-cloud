Reviewed head: 8a3e4264dba9626d966dfe8ee230ad137210a13a

# Claude half, round 1 — backlog #1033, #1034, #1035

Subject: `git diff 1e4271560 HEAD -- scripts/`. Mandate: refute. Suites, each whole, one at a time, HOME a temporary folder:
check-selftest-counts 117/117 (rc 0), check-inventory 389/389 (rc 0), check-stalled-work 374/374 (rc 0; R2-2 and F4 green).

## Findings

### CL-1 — MINOR — `scripts/check-inventory.py`, `_answer_moved`: the comma ambiguity of #1035 is still in the line above the fixed one

- **Input:** a recorded answer over phase-1 `{z}`; the checkpoint now is `{z, "a", "b, c"}`, or it is `{z, "a, b", "c"}`.
- **What happens:** both give `phase-1 rows now also: a, b, c` and `rows at >= 3x now also: a, b, c`, so the "was given over a
  different checkpoint" line is the same for two different checkpoints. `_answer_moved` still does `', '.join(sorted(ids))`.
- **Should happen:** the same JSON array as the `This checkpoint is` line, which is distinct and is printed after it.
- **Evidence:** called `_answer_moved` with `_checkpoint_sets` replaced by those two sets; the two results compared equal.
  Pre-existing; the row names only the fixed line, so this is the same class at a second site. The complete output of a
  stop still differs, through the fixed line.

### CL-2 — MINOR — `scripts/check-selftest-counts.py`, `evidence`: two alterations are made and the report does not say so

- **Input:** a timed-out suite with stdout bytes `10%\r20%\r\nx ##[error]y\r\n` (23 characters).
- **What happens:** `its stdout, 21 character(s):`, then `| 10%`, `| 20%`, `| x ##[\error]y`. The count is of the text after
  line ends are normalised, not of what the suite printed. Neither the changed line ends nor the added backslash is stated
  in the report; the backslash is stated only in the module docstring, the line ends only in a code comment.
- **Should happen:** count the characters before normalising, or have the docstring say what the count counts; and state the
  `##[\` form where the reader of a CI log sees it, or accept it as a written bound.
- **Evidence:** ran `captured` then `evidence` on that input. No text is lost, and `##[` to `##[\` is reversible (a printed
  `##[\error]` shows as `##[\\error]`). A suite that finishes is read through a text pipe, so its `\r` is translated earlier.

### CL-3 — MINOR — self-tests: three behaviours can be broken with every case green

Each edit was made to a scratch copy and the copy's whole suite was run; each survived at rc 0:

1. `check-stalled-work.py`, `gh_started`: `f"{len(totals)} different numbers` changed to `len(pages)`. No case has two pages
   that repeat one total beside a different one, so "3 different numbers from 20 to 21" for totals 20, 20, 21 is not caught.
2. `check-stalled-work.py`, `capacity_facts`: `except Exception` changed to `except BaseException`. No case pins that an
   interrupt or `SystemExit` from the job reader is not swallowed.
3. `check-inventory.py`, `main`: the usage error sent to `status` (stdout) and not to stderr. The cases read only its rc 2.

The code is right today in all three. Should happen: one case each, or a repeated total added to the 30-page case for (1).

### CL-4 — MINOR, pre-existing — `scripts/check-inventory.py`, `main`: an exception can still leave as Python's exit 1

- **Input:** `PYTHONUNBUFFERED=1 python3 scripts/check-inventory.py` with stdout a pipe whose reader is closed.
- **What happens:** the status print raises BrokenPipeError, the net prints to the same stream and raises again: traceback,
  rc 1, this guard's code for "row errors". With buffered stdout the rc is 120. The docstring says "never Python's own exit 1".
- **Should happen:** rc 2 when the net's own print fails, or the docstring states the bound.
- **Evidence:** ran it at this head and at 1e4271560: the same rc in both, so this change did not cause it.

## Held

- **Claim 1 (runner commands).** 200,000 random streams, built from `::error::x`, `##[error]`, `##[`, `#`, `]`, `\r`, `\n`,
  `\r\n`, `\v`, `\f`, `\x1c`, `\x85`, U+2028, U+2029, NUL, U+FEFF, tabs and bars, half of them cut at a random 1 to 10
  characters. Lines were split as .NET `ReadLine` does. No line began with `::` after trimming and none held `##[` before a
  letter. A 200,003-character stream cut inside `##[` shows `| error]…`. By reading, the "check itself crashed" text is the
  one other place that prints an exception's own text, and `verdict` takes only digits from a suite's output.
- **Claim 2.** Empty and whitespace-only streams are told apart, final blank lines are shown, and the end of a long stream is
  the part shown. The exception is CL-2.
- **Claim 3.** RuntimeError, KeyError, MemoryError, RecursionError, OSError and CannotRun from the job reader each keep the
  OVER-CAPACITY line, with `cancel nothing yet` and the reason. KeyboardInterrupt and SystemExit escape `capacity_facts`.
  The deadline is a CannotRun raised by `Budget.call`. The totals text is 107, 138 and 141 characters for one, two and thirty
  totals, and 155 for thirty ten-digit ones; none is cut at 200.
- **Claim 4 (streams).** 16 argument lists run as processes, `--root --render`, `--render --root X`, `--root X --render`,
  `--root --root`, `--root --self-test` and a trailing `--root` among them: stdout unless `--render` was read as an option,
  usage errors on stderr with rc 2, `--self-test` unchanged. The `This checkpoint is` line is distinct for comma ids.
- **Claim 5.** A grep of scripts, .github, hooks, .agents and top-level docs found no parser of the changed text.
  `.agents/skills/needs-you/SKILL.md` names the `This checkpoint is` line but not its format, and stays true.
- **Claim 6.** All 12 new mutations turned the case they name red, and only that case, for the stated reason. The 11 older
  mutations also run (inventory 8, its re-anchored ones among them; selftest-counts 3) turned their named cases red too.
  Two edits that make only one of the two printed id sets ambiguous for comma ids survive the new comma case, which renames
  ids in both sets; the older both-sets case still pins the JSON form of each, so an ordinary comma join of one goes red.
  Moving the count before normalisation, breaking only the first `##[` of a line, and dropping the bar on stderr went red too.
- **Claim 7.** The changed docstrings and comments match the code, except as CL-2 and CL-4 say.

## Not checked

- GitHub's real runner. Its parsing rules were modelled in the probe, not observed in a CI log.
- CL-1 through a whole inventory tree; it was run at the function.
- The older mutations not selected above, `check-plan-code.py --mutate`, and the seconds in `sweep-growth.jsonl`.
- An unexpected exception from the runs read or the recent read, not the job reader: outside #1034's stated scope.
- Windows line handling, and Python versions other than the local one.

VERDICT: CONVERGED
