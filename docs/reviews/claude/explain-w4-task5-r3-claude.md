Reviewed head: ad00424f79973411414638be753ae5218197c673

Subject: Task 5 of `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md` (backlog #1115, cut 2), and above all the
two folds ca41d1c73 and 9a7ec0a6f. Every trial ran in a clone under a fresh scratch folder, with its own HOME, TMPDIR and
EXPLAINER_SERVE_ROOT.

## Findings

### CL3-1 (MINOR): with a composer that will not load, a direct run writes no page at all
- **Place:** `scripts/goal-tree.py`, `main`, `served = default_out() if direct or a.out is None else None`; `default_out`
  loads `brief-compose.py` before `write_page` is reached, and only `SystemExit` is caught there.
- **Claim (C):** with a composer that will not load, "the page is still written, the warning stays". The new
  `_seed_retry` says the same in its docstring.
- **True instead:** true of `write_page`, not of the command run directly, which is how a project with no page runner
  builds its first page. With `scripts/brief-compose.py` replaced by a line that does not parse, and
  `goal-tree.py --page --out <file>`:

  ```text
  origin/master  direct                    rc=0  page written, with the warning
  aabce22ca      direct                    rc=1  no page, a traceback ending "SyntaxError: invalid syntax"
  ad00424f7      direct                    rc=1  no page, the same traceback
  ad00424f7      REGEN_MAIN_CHECKOUT set   rc=0  page written, with the warning and the note
  ```
- **Origin:** commit 375ee88a3 (cut 1, Task 2), not Task 5 and not a fold; it is not on master yet. The cases of cut 2
  call `write_page` directly, so they cannot see it.
- **Why Minor:** it needs a damaged shipped script, it is loud, no wrong page is left, and this repository's served page
  (built with REGEN_MAIN_CHECKOUT set) is still written. Read strictly, claim C does not hold for the command.
- **Smallest fix:** catch `Exception` beside `SystemExit` there and end with a one-line CANNOT RUN that names
  `brief-compose.py`; the page root cannot be known without it. Or say in claim C and the docstring that this holds for
  `write_page` only.

### CL3-2 (MINOR): the guard can be narrowed to `except SystemExit` and the whole suite stays green
- **Place:** `_cases_1115_c2`, the case "a composer that will not load leaves the page without its box, and it is said".
- **Claim:** the case holds the guard of `_seed_retry`, `except (Exception, SystemExit)`.
- **True instead:** its stand-in raises only `SystemExit`. Whole suite, in copies of the clone:

  ```text
  except Exception    1164/1165, [FAIL] explain wave 4 cut 2: a composer that will not load leaves the page ...
  except SystemExit   1165/1165 self-test cases passed
  ```

  The ordinary failures (a syntax error, an import error, and the missing function that the docstring names, an
  AttributeError) are therefore held by no case. The shipped code is right.
- **Smallest fix:** drive the case twice, once with `SystemExit` and once with an `ImportError`.

### CL3-3 (MINOR): the time that loading the composer takes is in no case
- **Place:** `_cases_1115_c2`, the case "the second run has what is left of the one time limit".
- **Claim (D):** the two runs stay inside the limit also when loading the composer is slow.
- **True instead:** the code does this, but nothing holds it. With what is left computed before `_seed_retry` and passed
  to the second run, the whole suite says `1165/1165 self-test cases passed`. The case's clock moves only in the first run.
- **Smallest fix:** let the case's `_sibling` move the clock by a second when it loads `brief-compose`, and expect
  `COMPOSE_TIMEOUT - 8`.

## Held

1. **The time-limit case.** Each of these turns it red under its own name: a constant (`COMPOSE_TIMEOUT - 7`), the full
   limit, the limit restarted after the first run, the first run's time counted twice (16 for 23), no floor (-1.0), a
   floor of 1, and `time.time()` in place of `time.monotonic()`. The one wrong limit found that passes is CL3-3.
   - **What the replaced clock reaches:** a spy on it saw only `write_page`, three reads where the limit is set and two
     where the second run is given its time. In the whole suite only the main thread is alive when that block starts.
   - **Put back:** with `write_page` made to raise in the first build (`OSError`), the second (`KeyboardInterrupt`) and
     the third (`RuntimeError`), `time.monotonic`, `subprocess.run`, `_sibling` and `ROOT` were all the originals after.
2. **The composer that will not load.** Narrowed to `except Exception`, the case fails under its own name and the suite
   goes on to its end (1164/1165). The other direction is CL3-2.
3. **The new end of the note.** Three generators use `seed_retry`: goal-tree, gen-backlog-page, gen-features-page. In
   each, with the seed page removed, the note was printed; with the file put back and the page built again, the page had
   one question box. So the advice is true for all three. The old wording is in no other test, script or page (search
   of the tracked files outside `docs/reviews`). The two mutations of `seed_retry` still resolve. The composer's own
   first line still says "re-run with --source ...", which round 1 ruled on.
4. **The product.** First build and second build: one `id="qbox"`, one `id="tray"`, no `tray-missing`. Seed page gone:
   no box, one warning. Seed page back, built over that page: one box, no warning. A build killed with signal 9 after
   0.6 s left the older page byte for byte as it was, and no partial file. The page is written by one rename at the end.
- **Suites on this head:** `goal-tree.py --self-test` 1165/1165, `brief-compose.py --self-test` 353/353. `check-plan-code.py --anchors .`: every anchor resolves
  once, 126 manifests, 11444 entries, every count equals its pin.
- **K.** Not a loosening, in either fold: one changes a note, a docstring and cases, the other only a case.

## Not checked

- The page in a browser, a question sent from it, and the recorded page name (B).
- The kill at other moments than 0.6 s, a time not matched to a step of the build; that no half page can be left is
  otherwise read from `_replace_into`.
- The mutation sweep, `check-explain-waves.py`, the growth row and the pin's arithmetic (H, beyond the anchors).
- E, F, I and J beyond the points above; round 1 went through them and the folds do not touch that code.
- A real installed project; the trials used a clone of this repository with an empty page root.

VERDICT: CONVERGED
