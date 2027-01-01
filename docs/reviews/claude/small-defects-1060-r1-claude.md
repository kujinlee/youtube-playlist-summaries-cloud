Reviewed head: fc19933358b81c574c5bdb56e6449ed3dda5ecb2

## Findings

### CL1-1 — MINOR — a full disk is told only as "OSError"
- **Place:** `scripts/transcript_browser.py`, `save_titles` (`raise CacheUnsaved(type(exc).__name__)`).
- **Claim:** the page names the error that stopped the save.
- **What is true:** Python has a class of its own for a few errors only. In a scratch clone I made `write_private` raise each errno in turn and called `save_titles`:
  `ENOSPC -> CacheUnsaved OSError`, and the same `OSError` for EROFS, ENAMETOOLONG, EDQUOT, EIO, EMFILE and EXDEV; `EACCES -> CacheUnsaved PermissionError`.
  So for a full disk, a read-only volume or a quota the page says "it could not save the title cache: OSError", which does not tell them apart. Row 1060 asks for "the kind of error".
- **Why only MINOR:** the page is written in the same folder right after the pass. When that write fails too, the Refresh answers 500 with the page's own error text, errno included (seen for a folder without write permission). That it also fails on a full disk is inferred, not run.
- **Smallest fix:** when the class is plain `OSError`, send the errno's name, for example `errno.errorcode.get(exc.errno, "OSError")`. `ENOSPC` is an identifier, so the parent's check accepts it unchanged. Add one case with ENOSPC.

### CL1-2 — MINOR — the docstring of `pass_main` is too wide
- **Place:** `scripts/transcript_browser.py`, `pass_main`: "A save that raises ends the process nonzero (r3 L5), its one line then {"unsaved": the error's name}".
- **What is true:** a REFUSED save also raises. It stays CannotRun, and `main` then exits 2 and prints nothing on stdout (case 4.38 and the `except (CannotRun, ValueError)` branch). The docstring of `save_titles` states this correctly.
- **Smallest fix:** "A save whose write fails ends the process nonzero, its one line then ...; a refused one exits 2 with no line."

## Held

- **A.** Real Refreshes with a fake `claude`, a scratch HOME and seven fixture sections (titles are saved after every 5, so the between-calls save was met). Head against the base branch:
  - a folder in the cache's place from the start: 0 calls, `IsADirectoryError` (base: "exit 1"); the same folder put there during the calls: 7 calls, `IsADirectoryError` (base: "exit 1");
  - a cache file made immutable during the calls, so the temporary file cannot be renamed: `PermissionError` (base: "exit 1");
  - the folder losing write permission during the calls: 500 whose text holds "it could not save the title cache: PermissionError" (base: "exit 1"). With an older page in place, the served page's red bar holds the same text;
  - a folder in the place of `.gitignore` during the calls: 500 with `IsADirectoryError`.
  Two shapes do not name the save, and neither is a regression: the base says the same. A folder that can be written but not listed (mode 0300) says "exit 1", because the lock's `os.open` fails before any save. A folder with mode 0000 during the calls says "its report could not be read: PermissionError", because removing the token fails in `end_pass`.
- **B.** `save_titles` has three callers outside the suite, all in `pass_main`; none has an `except` for OSError, and the `finally` save behaves as before. HTTP codes and numbers of calls were the same on head and base in all 11 situations. No token or temporary file was left in any of them. The exit code stays 1.
- **C.** Case 4.38, and by reading: CannotRun is no OSError, so it passes the new `except` and exits 2.
- **D.** `read_pass` was driven with 17 real children. Markup, a space, a dot, an empty string, a surrogate, a bidi control, a newline, null, a list, two lines, and a valid report with exit 1 all give plain `{"broken": 1}`. The line with exit 0 gives `shape`, never a success. Letters of any script and a word of 200,000 letters are accepted. That does not matter: the only printer is `main`, with a class name; the output of `claude` goes to a pipe of its own; and the header and the bar escape the text.
- **E.** All 11 new mutations, the re-bound one and "a failed final save is swallowed" were run in private clones: `selected 13, measured 13, not ok 0`. Each turned the case it names red. That covers P30, P9, 4.29, 4.38 and P13.
- **F.** 4.31 compared a yes/no for "exit 1" and now compares the whole note, for the good press as well. P9 compares the same four things with a more exact report and text. Neither lost anything. The re-bound mutation ("a broken pass reads as an empty report") now names P13, whose child exits 3 with no `unsaved` line.
- **G.** The row's measured statements were reproduced, the read-only-from-the-start one included (500, with the error and the path, no call). The pin 163 + 11 = 174 holds. `check-plan-code.py --anchors .` is clean. `check-sweep-growth.py --base origin/small-defects-joint`: growth 792.0 s, allowance 792 s, OK. One docstring is too wide: CL1-2.
- **H.** By place:
- `save_titles`, the new `except OSError`: not a loosening
- `main`, the new `except CacheUnsaved`: not a loosening
- `read_pass`, the new `unsaved` branch: not a loosening
- `pass_note`, the new sentence: not a loosening
- `scripts/mutations/transcript_browser.json`, the re-bound entry: not a loosening
- `scripts/mutations/expected_mutations.py`, 163 to 174: not a loosening
- `scripts/sweep-growth.jsonl`, the new row: not a loosening

## Not checked

- **E, in part.** No mutation names 4.37 or the changed 4.31; that they go red was read from their expected texts (the base branch gives "exit 1" in both situations), not run as cases on the base.
- The unmutated suite as a whole: the coordinator's.
- A really full disk and a really read-only volume: only the errno was simulated.
- Linux and Python 3.12: the coordinator's.

VERDICT: CONVERGED
