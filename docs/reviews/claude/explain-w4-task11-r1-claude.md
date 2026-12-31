Reviewed head: d670adb79aab900a90a5e0690f629f5e7edaba14

Subject: `git diff 212a57b56..HEAD`, Task 11 of explain wave 4 (backlog #1115, cut 8). Python here: `python3` is 3.14.4; CI pins 3.12.

## Findings

### CL-1 (MAJOR): on Python 3.14 a workflow file that cannot be examined hides both lines

- **Place:** `has_nightly_sweep` in `scripts/session-state.py`, the filter `if f.is_file()`.
- **Claim:** "A folder or file that cannot be read keeps them: unknown is never 'this project has no sweep'" (its docstring; the same rule is in the review prompt).
- **What is true:** in Python 3.14 `Path.is_file()` returns False for a permission error; in 3.12 it raises. So on this machine's `python3`, which is what the SessionStart hook runs, such a file is skipped as "not a file" and the answer is False. A workflow that is a dangling link gives False on both versions.
- **Evidence:** the function called on scratch projects whose only workflow held the marker:

| State | 3.14.4 | 3.12.9 |
|---|---|---|
| file mode 000 | True | True |
| workflows folder mode 000 | True | True |
| workflows folder readable but not searchable (0444) | **False** | True |
| `ci.yml` a link into a folder that cannot be searched | **False** | True |
| `ci.yml` a dangling link, or a link loop | **False** | **False** |

- **Reach:** `ci.yml` here is a regular file, so this needs damaged permissions or a link. It is MAJOR because a stated behaviour does not hold, and the two Python versions disagree.
- **Smallest fix:** skip only what is known to be a folder, and let the read raise: `for f in ...iterdir() if not f.is_dir()`. A dangling link then raises `FileNotFoundError` from `read_bytes`, which the present `except FileNotFoundError` would turn into False, so that clause must cover the folder listing only. `is_dir()` also returns False on a permission error in 3.14, which is the safe direction here: the read is tried and raises. Add a case with a dangling link (it needs no permissions, so it also goes red as root).

### CL-2 (MAJOR): a session in a linked worktree loses both lines, without a word, when the main checkout's files lack the workflow

- **Place:** `collect`, `nightly = has_nightly_sweep(main[0])`.
- **Claim refuted:** B, "no state exists in which a red or late nightly sweep here is now hidden without a word".
- **Evidence:** a scratch repository with a stub `gh`, running the real script:

```
marker on main and worktree, from worktree: both lines   gh: pr list, issue list, api ...full-sweep-green
main on a branch WITHOUT the marker, from worktree that has it: sweep lines=[]   gh: pr list
main sparse without .github, from main: sweep lines=[]   gh: pr list
main sparse, from worktree: sweep lines=[]   gh: pr list
bare hub, from its worktree that has the marker: sweep lines=[]   gh: pr list
```

  Before this change every one of these printed both lines. The marker entered `ci.yml` on 2026-11-15 (`84e53b9bc`); 273 of the 601 local branches do not contain that commit, so checking out any of them in the main checkout produces the second row.
- **Severity:** by its letter this meets the prompt's BLOCKER line ("can now go unreported"). I rate it MAJOR because the main checkout is on `master` now, its eight newest reflog rows are all fast-forwards of `master`, and it is not sparse or bare. The coordinator may rate it higher.
- **Note:** the plan asks for "the main checkout", so the code follows the plan; the plan's rule has the hole. The first half of the case `a linked worktree reads the main checkout's workflows` asserts the hidden state (marker in the worktree only, no lines).
- **Smallest fix:** `nightly = has_nightly_sweep(main[0]) or has_nightly_sweep(root)`: either checkout holding the workflow shows the project has the run. A project with neither still prints nothing, so P10 (a) holds. That case's first half becomes "both lines"; the entry that replaces `main[0]` with `root` must be re-bound and is still killed by the second half. The sparse main checkout read from itself stays hidden; say so as a bound.

### CL-3 (MINOR): wrong versions of `has_nightly_sweep` pass all 202 cases

- **Place:** the case `a workflows folder that cannot be read keeps both lines`. It drives one error only, `NotADirectoryError` (a file where the folder should be). No case covers a file that cannot be read, though the docstring states that behaviour.
- **Evidence:** each edit applied in a scratch copy, whole suite run, exit 0 with no `[FAIL]`:
  1. a read error on a single file swallowed as "does not hold the marker";
  2. `except (FileNotFoundError, PermissionError): return False`;
  3. only `*.yml` read, so a `.yaml` workflow is missed.
- **Smallest fix:** the dangling-link case of CL-1 kills 1. Give one fixture workflow the suffix `.yaml` to kill 3. For 2, a case that injects a `PermissionError` rather than using `chmod`, which root ignores.

## Held

- **A.** With no `.github`, and with a workflow that lacks the name, from the main checkout and from a linked worktree: no line, and the stub `gh` logged only `pr list`. The block printed whole, exit 0. No script or hook other than `session-state.py` reads the two lines: the other hits of the search are the mutation lists, `ci.yml`, documents, and unrelated text in `check-plan-code.py`. `render` already accepted None for both.
- **B, in part.** The real script run in this worktree prints `SWEEP-RED ISSUES: none open (gh answered).` and `FULL SWEEP: last GREEN full sweep 9 h ago (run 52616998305, commit 6f225e0b).` Where git cannot name the main checkout, `main_checkout` returns `root`, so its own workflows are read. The exceptions are CL-1 and CL-2.
- **C.** `fetch_sweep_red` and `fetch_green_markers` are called by `collect` alone outside the suite.
- **D.** 202/202 pass. The replaced `MARKER_NAME` is restored in a `finally`. The moved folder goes from the worktree fixture to a main fixture that has none. `_sweep_lines` matches line prefixes only, so its use of the real clock cannot change a result. Exceptions: CL-3.
- **E.** `--anchors .`: every anchor resolves once, 126 manifests, counts equal their pins. The 7 new and 3 re-bound entries were each applied in a scratch copy with one suite run: all ten went red, and the case each `expect` names was among the red ones. Five turn further cases red as well; `check-plan-code.py` judges the named case and accepts extra ones (its case "an extra case under one, is an ordinary attributed kill"). The re-bound entries still make the edits their names state. `check-sweep-growth.py --base 212a57b56`: growth 106.8 s, allowance 107 s, OK.
- **F.** The docstring's case count is verified by `check-selftest-counts.py --only session-state.py`. The changed words are right apart from the sentence in CL-1.
- **G.** The three planned cases exist and pass; neither half of FAILS IF occurs in the scratch project or here.
- **H. A loosening, limited to a report line, not a gate.** Nothing that blocks a merge reads these lines. The alert at session start is weaker than before in the states of CL-1 and CL-2, at `collect` in `scripts/session-state.py`.

## Not checked

- CI's own mutation sweep, and the suite under Python 3.12 (only `has_nightly_sweep` was run there).
- `check-fixture-variation.py` and the full `check-selftest-counts.py`: a combined command passed my time bound and was stopped before they reported.
- `sweep-costs.py --fit`: not run.
- Whether the main checkout was ever on a branch without the marker since 2026-11-15: only its eight newest reflog rows were read.

VERDICT: NOT CONVERGED
