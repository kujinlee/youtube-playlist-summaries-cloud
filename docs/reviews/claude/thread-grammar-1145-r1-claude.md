Reviewed head: 4d43f4ffef9bfd9a1f7fa20905931849b1a3d447

Backlog #1145, first half, round 1, Claude half. Subject: `git diff e1109e38f..HEAD`. Every trial ran in a scratch
project (a clone of an export of this head) with a scratch HOME and a stand-in `gh` that lists no PR.

## Findings

### CL1-1 · MAJOR · `scripts/session-state.py`, docstring and message of `thread_unread`

**Claim:** "a stored line that parser refuses stops every build of the goal tree page", and the warning printed to the
writer: "a thread it cannot read stops the goal tree page".

**True instead:** a refused thread in the ledger stops no build. `ledger_threads` in `scripts/goal-tree.py` adds
`entry <id>: its thread is not read — <reason>` to the problems shown on the page and goes on; its docstring says so ("A
bad line or an unknown goal is a PROBLEM shown on the page, never dropped in silence"). Only the same line in the tracked
`docs/goal-threads.md` stops the build (`parse_threads` raises `Malformed`).

Evidence: `{"id": "bad", …, "goal": "needs-you", "thread": "side · nothing yet · x"}` written straight into the scratch
ledger, as the version before this change stored it, then `python3 scripts/goal-tree.py --out <page>`:

```
== BAD THREAD IN LEDGER: build rc 0 bytes 252566 | problem on page: True
```

It is Major by the brief's definition (a stated behaviour that does not hold). Its weight is small: the refusal is still
useful, since the thread would not be hung and the line is later copied into the tracked file. But the reason given for
the refusal is false, and it is printed to a person.

**Smallest fix, words only:** "a stored line that parser refuses is not hung under its goal, and stops every build once it
is copied into docs/goal-threads.md"; the same in the message. The title of row 1145 ("accepted when it is written, and
then no page can be built") has the same gap; its body tells the copy correctly.

### CL1-2 · MAJOR · `scripts/session-state.py`, `thread_unread` and the `--add` path; `docs/backlog.md` row 1145

**Claim:** "Where goal-tree.py cannot be loaded … the entry is still stored" (docstring); "the entry is stored, and the
thread is said NOT CHECKED with the cause" (row).

**True instead:** only when `--after` AND `--done-when` are both `none`. With a ref in either, `parse_after` loads
goal-tree.py first, outside the new `try`, and nothing is stored: exit 2 when the file is absent, a traceback and exit 1
when it has a syntax or import error. The documented example in `scripts/goal-tree-conventions.md` has such a ref
(`--done-when 'backlog #2'`), and so have 6 of the 10 entries of the live ledger.

```
absent   after=none       rc 0 held [('x', 'side · later · x')]   thread NOT CHECKED …
absent   after=PR #990101 rc 2 held []   CANNOT RUN — ledger …: [Errno 2] No such file or directory: '…/scripts/goal-tree.py'
syntax   after=PR #990101 rc 1 held []   SyntaxError: invalid syntax            (a traceback)
import   after=PR #990101 rc 1 held []   ModuleNotFoundError: No module named 'no_such_mod_x'   (a traceback)
```

The version before the change also stored nothing in the absent case with a ref, so this is no regression: the promise is
new, not the loss. The case and the mutation "an entry is lost where goal-tree.py cannot be loaded" use `none`/`none`
only, so they cannot see it.

**Smallest fix:** say the limit in the docstring and the row ("when `--after` and `--done-when` are `none`; a ref there
cannot be read without goal-tree.py, and the entry is refused"). Storing refs unchecked would be a larger change.

### CL1-3 · MINOR · `scripts/session-state.py`, `except Exception` in `thread_unread`

A `SystemExit` while goal-tree.py loads is not caught. With `import sys; sys.exit(0)` as the file, `--add` with
`none`/`none` ends with exit 0, prints nothing and stores nothing; the version before stored the entry. With
`raise SystemExit('boom')`: exit 1, `boom`, nothing stored.

```
before exit0 none/none (0, True, '')      after exit0 none/none (0, False, '')      (exit code, ledger written, stderr)
```

No present module was seen to exit at load, hence Minor. **Fix:** `except (Exception, SystemExit)`.

### CL1-4 · MINOR · `scripts/session-state.py`, `thread_unread`: a thread stored in silence that damages the page

A thread whose own `· also` field names no node is accepted without a word, and the tree then draws a node that does not
exist. The flag `--also no-such-goal` is refused for the same slug.

```
--thread 'fix · PR #990010 · alsoword · also no-such-goal'  -> rc 0, stored, stderr ''
goal-tree.py --snapshot --print:  NODE · no-such-goal
                                  ↔ shared · [fix] PR #990010 · alsoword — primary: needs-you
```

It was so before the change, and no build stops. **Fix:** in `main`, put the parsed thread's `also` through
`goal_refusal` with the others; or name it in row 1145 as not done.

### CL1-5 · MINOR · `scripts/session-state.py`, EXIT CODES of the module docstring

It gives 1 for "a ledger command REFUSED" and 2 for "a ledger command that cannot write". The new refusal exits 2 and is
named in neither. **Fix:** add "or an `--add` whose thread, refs or date do not read" to the text for 2.

## Held

- **A**, but for CL1-4. 26 threads went through `--add`, and a page was built for each that was stored: every build
  ended with exit 0. Stored and built: with a dash, a trailing line break, a carriage return, U+2028, trailing spaces, a
  blank what, `also` its own goal, `also` with a trailing comma, a wait, a blank wait, one ref twice, a 30-digit number,
  Arabic digits, HTML, an escape character, `PR #0`, a no-break space. Refused with exit 2 and nothing stored: a line
  break inside, a leading space, a blank or empty thread, two dashes, `also` after `waits on`, 5,000 digits, a lone
  surrogate. Two entries with one key: both stored, the page is built and says the second is already hung. `thread_unread`
  takes the dash off exactly as `ledger_threads` does.
- **B.** 9 live ledger threads and 192 lines of `docs/goal-threads.md` through `thread_unread`: 0 refused, 0 unchecked.
- **C.** A bad thread, alone or with a bad goal, `--after` or `--until`: the ledger is byte for byte the same each time.
  The bad goal is still refused with exit 1, a bad `--after` with its own message; a bad date, a bad worktree and the
  entry's own ref are still refused with exit 2 when the thread is good. With a bad thread and a bad date the thread is
  named first and the date at the next try.
- **D**, but for CL1-2 and CL1-3. Absent, syntax error, import error and a file without the parser: stored with
  `none`/`none`, NOT CHECKED with the cause. The parser call is outside the `try`, so its own errors are not hidden.
  goal-tree.py imports session-state.py as a module and its `main` does not run. The scratch project held only the ledger
  and its lock afterwards. Cost of one `--add` on this loaded Mac: 0.5 s before, 2.9 s after (`none`/`none`); with a ref
  3.6 s before, 5.3 s after.
- **E.** `ledger_add` is called only in `main` and in the suite of session-state.py; `.claude/`, `tests/` and the other
  scripts hold no call. The suite's threads all parse. The example of `goal-tree-conventions.md` has a right thread.
- **F.** `session-state.py --self-test`: 229/229 under Python 3.14 and under 3.12. The seven new mutations and the one
  re-bound were run in private clones: 8 of 8 red through the case each names, by its whole name. `--anchors .` passes.
  The cases use a folder of their own and a patched loader, with no clock, permission bit or user id.
- **G**, but for the sentence in CL1-2. 213 mutations equal the pin; 229 cases equal the docstring; 7 x 15.3 s = 107.1 s,
  the row says 108; `check-sweep-growth.py` is covered. The row stays open and says the tracked file is not done.
- **H.** By place, in the changed lines of `scripts/`:
  - `thread_unread`, the `except Exception`: not a loosening. Before, no thread was checked at all.
  - `thread_unread`, the `raise ValueError`: not a loosening; it refuses more.
  - `ledger_add`, the call before the lock: not a loosening. The goal/thread pair and the blank goal are checked before it,
    every other refusal after it.
  - `main`, the warning on stderr with exit 0: not a loosening. The same entry was stored before with no warning.
  - the re-bound mutation "damaged ledger lines are not written back": not a loosening; same intent, still red.
  - the pin 206 -> 213 and the growth row: not a loosening; they match what was added.
- Also run: `check-fixture-variation.py`, `check-ratchet-contract.py`, `check-docs.py` OK;
  `check-shipping-sets.py --closure` and `--map` each print `0 gaps`.

## Not checked

- Linux and root: not run, only read.
- The row's figures about the second half (`1 gaps` for explain-wave-3, a closure of 11 and 22 components).
- The full mutation sweep, the wave 4 acceptance targets and the self-test of goal-tree.py (not changed here).
- Whether the page's look is harmed by the escape character or the HTML: only the exit code and the size were read.

VERDICT: NOT CONVERGED
