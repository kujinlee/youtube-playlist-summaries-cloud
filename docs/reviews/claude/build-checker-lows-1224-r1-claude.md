Reviewed head: 32aca694d0843f47941990ac2b1e00368627d624

# build-checker-lows-1224, round 1, Claude half

Range `153bf780c..HEAD` (8 commits): backlog #995, #990, #965, #945, #946, #955. Git 2.49.0, Python 3.14.4, macOS.
"Old" is the file at 153bf780c, "new" is HEAD, both run from scratch copies.

## Suites (this worktree, temporary HOME, all rc 0)

| Suite | Last line |
|---|---|
| backlog_status.py | `105/105 passed` |
| gen-status-ask-page.py | `28/28 passed` |
| check-reference-namespace.py | `77/77 passed` |
| check-unlinked-keys.py | `49/49 passed` |
| check-transcript-references.py | `29/29 passed` |
| regen-pages.py | `170/170 self-test cases passed` |
| prune-merged-worktrees.py | `182/182 passed` |

## Findings

### CL-1 (MINOR) A real unlinked key after a URL closed by punctuation is no longer reported
- **File, symbol:** `scripts/check-reference-namespace.py`, `URL_END`, `in_url`, `list_head`
- **Input:** `` `https://x.com`=#12 ``; also `[see](https://x.com),a=#12`, `|https://x.com|a=#12|`, `https://x.com;n=#12`,
  `**https://x.com**=#12`. In `check-unlinked-keys.py`: `<p><b>https://x.com</b>=#12</p>` and
  `<p><a href="u">https://x.com</a><b>n=#12</b></p>` (inline text is joined with no space).
- **What happens:** old reports `#12`, new reports nothing. Only whitespace, `<`, `>` and `"` end a URL, so a backtick,
  `)`, `|`, `*`, `'`, `,` or `;` leaves everything after it inside the URL.
- **What should happen:** at least the characters that cannot be in a URL (backtick, `|`) end it, or the docstring states
  this bound. The one bound it states is "toward a false key"; this is the unsafe direction, a missed key.
- **Evidence:** `keys` run old and new on each input. No such line is in the repository today: over 120,029 tracked lines
  holding `#`, 21 keys went and 0 came, and all 21 are real URL fragments; 139 tracked HTML files gave the same 3,590
  findings.
- **FIX-INDUCED:** no

### CL-2 (MINOR) `keys` says "PURE, linear" and is now quadratic on a line of many `=#N`
- **File, symbol:** `scripts/check-reference-namespace.py`, `in_url`, called per key from `list_head`
- **Input:** one line, `"https://x" + "=#1," * 8000` (32 KB)
- **What happens:** 1.32 s, against 0.007 s before; time grows four times per doubling (0.088, 0.329, 1.324 s). Each key
  searches back to `://` and forward again.
- **What should happen:** carry the URL's end along the scan, or drop the word "linear".
- **Evidence:** timed old and new. The largest real input shows no difference (139 HTML files, 1.5 s each side).
- **FIX-INDUCED:** no

### CL-3 (MINOR) A later answer line with 7 or more digits no longer replaces the earlier answer, which is written
- **File, symbol:** `scripts/backlog_status.py`, `_ANSWER`, `_ANSWERED`, `apply`
- **Input:** row 14 pending; ask lines `- backlog #14: done` then `- backlog #0000014: open`
- **What happens:** old wrote `open` (the later line). New prints `NOT READ` for the later line and writes `done`, rc 0.
  A later line with a bad value (`- backlog #14: opne`) is HELD BACK instead, because `_ANSWERED` still sees its number.
- **What should happen:** hold row 14 back, or state that a line whose number is too long holds nothing back.
- **Evidence:** `apply` called old and new with those lines. `#000014` (6 digits) still reads as row 14 in both.
- **Why not BLOCKER:** the write is of an answer the ask does hold, the ignored line is reported, and nobody pads a
  number to 7 digits. Any other unreadable line has always behaved this way.
- **FIX-INDUCED:** no

### CL-4 (MINOR) Three numbers read from files still reach `int()` unbounded, against the new comment
- **File, symbol:** the comment on `MAX_DIGITS` in `scripts/backlog_status.py` ("A longer one read from a file is never
  handed to `int()`"); `row_states`' docstring (TOTAL, with its refusals listed)
- **Input, each with 5,000 digits:** (a) `part of: backlog #<digits>` in a row's kind mark, through
  `gen-backlog-page.kind_mark`; (b) a key of the record's `pending`; (c) a key in one ask of the record's `asks`
- **What happens:** (a) `classify_rows` raises Python's "Exceeds the limit (4300 digits)", naming no row. (b) CANNOT RUN,
  rc 2, when `main` is called; from the command line a traceback, since `backlog_vocab._initial_pending` converts at
  import. (c) `--check` says `0 problem(s)`, rc 0, and `--apply` says CANNOT RUN, rc 2.
- **What should happen:** narrow the comment to row numbers and answer lines, and name the record in the docstring; or
  bound these too.
- **Evidence:** all three run old and new, with the same result in both. Nothing is written by any of them.
- **FIX-INDUCED:** no

### CL-5 (MINOR) A docstring count is stale
- **File, symbol:** `scripts/check-reference-namespace.py`, module docstring, "`--self-test`  runs 76 cases"
- **What happens:** the suite now runs 77 (76 at 153bf780c). The other scripts whose case count changed updated theirs.
- **What should happen:** 77.
- **Evidence:** both suites run.
- **FIX-INDUCED:** no

### CL-6 (MINOR) The Refresh button's timeout keeps the clock mismatch that #946 fixed next door
- **File, symbol:** `scripts/explainer-serve.py`, the Refresh handler, `began_ns = time.time_ns()` (line 4021), passed as
  `since_ns` to `mark_failed` (line 4064)
- **What happens:** by reading, on Linux a page rebuilt within a few ms of the click can keep a FAILED banner after a
  Refresh timeout: the defect of #946, by the other caller of `mark_failed` with a start time.
- **What should happen:** use the same clock, or file a row. #946 names only `regen-pages.py`, so this is not a gap in
  its fix.
- **Evidence:** read, not run. The same mismatch in `regen-pages.py` was run (see E).
- **FIX-INDUCED:** no

## Held

- **A.** Rows numbered 999999 and `000014` are accepted with the same output as before. 1000000, `0000014` and 5,000
  digits are refused by name; the first two were accepted before, and no real row has them. Digits of another script
  (`१४`) read as 14 in both. The parser is handed no over-long row number: `row_lines`, `classify_rows` and `_row_index`
  refuse first. On the real backlog and record, `--check`, `--owner-list` and `--apply` (on a scratch copy) print the same
  bytes old and new, and the copy did not change.
- **B.** 200 random worlds (rows cut or widened, escaped `|`, empty Status cells, "no Status cell" as text, decided and
  pending rows, long numbers) through `row_states`, `--check`, `--verify`, `--apply`, `--migrate`, `--owner-list` and the
  walkthrough page. Old gave a ShapeError traceback in 130 worlds each for four of the commands; new gave none, and wrote
  nothing on any CANNOT RUN. `row_states` itself raises only `Unread`, for a long row number. Only `backlog_status.py`
  caught the ShapeError that `classify_rows` used to raise; its refusal text and exit code are unchanged.
- **C.** Built with real git: absent file, absent folder, path under a file, a symbolic link or a submodule, a sibling
  whose blob is missing: all None. Present files, including glob characters, unicode, a shallow HEAD and a reachable
  partial clone: the right text. A missing or corrupt tree or blob, and a partial clone whose source is gone: raises, and
  the commands say CANNOT RUN, rc 2. Paths starting with git's `:(top)` magic now read as absent; no caller passes one.
- **D.** See CL-1 for the corpus. `x = #12`, `x=#12/#13`, `(https://x.com)#12`, table cells with spaces, and `<td>`
  neighbours stay keys.
- **E.** `main` driven through CannotRun, OSError and RuntimeError, with the page old, written just before the start, and
  rebuilt during the run. With no clock lag old and new agree in all. With a 5 s lag only the rebuilt page changes, from a
  false banner to none; the other two still show it. A stop signal writes no marker in either. 3,000 rounds of write,
  start, write never dated a file on the wrong side of the start. Both kinds of missing scratch file fall back to the
  system clock. The bound on another file system is true; note that a temporary folder with coarse times could date the
  start early and so hide a banner, which the text covers without giving the direction.
- **F.** Dropping `--not` turns three cases red, all from the one real-git branch `direct`.
  Six breaks of `own_commit` and `made_here`, each run with the old and the new `_MadeHere` condition (red cases, new/old):
  `--not` dropped 3/8, reflog membership not asked 4/4, never admitted 15/15, `--count` added 15/10, `reset` and `branch`
  counted as made here 8/8, `--not <head>` 10/10. The five cases lost in the first were red only because the old fixture
  looked for `--not`, not because a commit was judged wrongly; the old condition with that break has the same three
  real-git reds as the new one. No other break lost a case.
  Real git writes `revert: ...` and `am: ...`, which `made_here` does not count, so the stated bound is true. A revert
  finished after a conflict, or with `git commit`, is logged as `commit:` and does count.
- **G.** The 17 new mutation entries and the 2 changed ones each turn the case they name red. All 122 pins equal their
  manifest's length, and every anchor in every manifest matches exactly once. My own breaks, at least two for each new
  case, all went red in the case aimed at:
  - #995: limit 5, limit 5000, wrong line number.
  - #990: another empty reading, `< 2` for `< 3`, ShapeError read as no rows, the row left out of the message.
  - #965: the old `cat-file -e`, `ls-tree` with no path, an unchecked `show`.
  - #945: `=` dropped, the head returned anyway, no URL asked for. Changes to `URL_END` go red only in the shared rule's
    own suite, not in the two other readers'.
  - #946: start 60 s late, start at the epoch, fallback 0, the system clock again.
- **H.** Apart from CL-1, CL-2, CL-4 and CL-5, the changed comments and docstrings match what I ran.

## Not checked

- Linux: the coarse file clock was imitated by moving `time.time_ns()` 5 s ahead, not met on a real kernel.
- The Refresh timeout of CL-6 was read, not run.
- `check-plan-code.py --mutate` was not run, as the brief forbids it. The mutants ran in my own scratch copy, where three
  `regen-pages.py` cases that need tracked files are red without any change; I read past those three.
- Whether the predicted 170 s in `sweep-growth.jsonl` is right.
- #965 part (2), the pinned row 8 case, is not in this diff. If the row is ticked done, that half needs its own answer.

VERDICT: CONVERGED
