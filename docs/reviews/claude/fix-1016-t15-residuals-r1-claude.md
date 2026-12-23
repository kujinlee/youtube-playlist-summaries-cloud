Reviewed head: b12c09fae022593bd5e6fe402c08ef84822cc09c

# backlog #1016 (explain wave 2 Task 15 residuals) — round 1, Claude half

Diff reviewed: `git diff f7d1e2f70 b12c09fae` (scripts/check-explain-waves.py, its mutation manifest,
expected_mutations.py, sweep-growth.jsonl).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-explain-waves.py --self-test`, in the worktree (HOME set to a temp dir) | `293/293 self-test cases passed`, rc 0 |
| The same, in a `git archive HEAD` copy with no `.git` | `293/293 self-test cases passed`, rc 0 |
| Manifested mutant "backlog #1016 CX-1: a tray that could not be driven takes item 7's observation with it" on an archive copy | KILLED: 291/293. Both named expect cases red (the CX-1 case, and step 8) |
| Manifested mutant "backlog #1016 CX-2: the outer seam catches only Exception" | KILLED: 292/293. The CX-2 seam case is red: `[('ESCAPED', 'SystemExit'), ('ESCAPED', 'KeyboardInterrupt'), …]` |
| Manifested mutant "backlog #1016 CX-3: attempt carries a CannotRun as NOT RUN" | KILLED: 291/293. Step 4 and step 6 are red. Step 6 got `NOT RUN` where `CANNOT RUN` was wanted |
| Manifested mutant "backlog #1016 CX-3: the SIGKILL escalation is NOT RUN" | KILLED: 292/293. Step 5 got `('RAISED', …)` where `('CANNOT RUN', …)` was wanted |
| UNMANIFESTED mutant: the teardown's `raise CannotRun(f"the teardown: …")` changed to `NotRun` | KILLED by the step 6 case (292/293), but the manifest has no entry for it (CL-3) |
| UNMANIFESTED mutant: `ends` drops `"CANNOT RUN"` from its word tuple | KILLED by the step 4 and step 6 cases (291/293), but the manifest has no entry for it (CL-3) |
| Listener processes left behind | none of mine. The explainer-serve processes still running all started on 2026-12-03 under other paths |

## How each REFUTE target came out

- **A false green when an observation failed.** None found. A `Failed` comes back from `attempt` carrying its class
  in `word`, and `need` raises the same class. `item` prints `got.word`. The rc reads
  `{"CANNOT RUN", "NOT RUN"} & set(words)`, so every word that is not MET or NOT MET gives rc 2. In `fetch_tray`
  (the `--run` target), a failed tray raises through `need` into `run_main`'s `except NotRun`, and the result is
  NOT RUN, never MET.
- **A BaseException that discards judged lines or exits with the wrong code.** At the `accept_main` seam, none. The
  seam catches BaseException, prints `sorted(judged)` and then the CANNOT RUN line, and returns 2. I verified this
  with the judged-then-raise case and the SystemExit/KeyboardInterrupt/GeneratorExit case, and each one's mutant is
  killed. One path inside `served()` still converts a KeyboardInterrupt into an item verdict (CL-1). It was there
  before this diff.
- **CANNOT RUN against NOT RUN.** This matches the redesign (architecture review 2026-12-22 §3.1). It says "SIGKILL
  only after that, and that escalation is reported as CANNOT RUN whatever follows", and "No claim and an answering
  port is CANNOT RUN". The builder kept a start that took SIGINT and then exited as NOT RUN. §3.1 does not name that
  case, and I accept the choice. "Whatever follows" holds: when the teardown also leaves something behind after a
  SIGKILL, the CannotRun from the teardown replaces the start's CannotRun, so the word is still CANNOT RUN. The
  SIGKILL text survives only as `__context__`.
- **Wave 1 changed.** Not in behaviour. `CannotRun` subclasses `NotRun`, so every `except NotRun` in wave 1
  (`run_main`, and `acceptance`'s `except (NotRun, iso.CannotRun, OSError)`) still catches it and prints the same
  text. `_accept_wave1` takes `judged` and ignores it. The only change is the seam: a wave-1 SystemExit or
  KeyboardInterrupt now ends rc 2 with a CANNOT RUN line instead of propagating. Wave 1 calls no in-process
  `sys.exit` (I grepped the file), so nothing relied on the old behaviour.
- **A case that passes for an ambient reason.** None found. As root, the chmod 0 case gives a false RED, not a
  false green (CL-2).
- **A mutation whose expect case cannot go red.** None found: every mutant I spot-checked went red through the case
  its manifest entry names.

## Findings

**CL-1 — LOW — scripts/check-explain-waves.py:371-378 (`served`).** A KeyboardInterrupt or SystemExit raised while
the server is up is replaced by the teardown's `raise CannotRun(...)` when `end_claimed` reports a leftover. Python
replaces the in-flight exception with the one raised in the `finally`. `attempt` (around `serve_and_drive`, in
`accept_wave2`) catches that CannotRun, because it is a NotRun. The run then makes items 7 and 3 CANNOT RUN and
carries on through items 1, 4, 5 and 6, which run the shipped suites. So in that state a Ctrl-C does not stop the
run. The rc is still 2, so this is not a false green. The pattern predates this diff (it raised `NotRun` before). It
is in scope because CX-2's docstring now says "a KeyboardInterrupt ends the run rc 2", and that is not true when the
teardown leaves something behind.
*Fix:* in `served()`'s inner `finally`, leave a non-`Exception` BaseException in flight alone. Check
`sys.exc_info()[1]`: when it is a BaseException that is not an Exception, add the leftover to it with `add_note` and
let it propagate, so the seam prints it. Raise `CannotRun` only otherwise. This adds no try/except inside
`accept_wave2` and no identity lookup.

**CL-2 — LOW — scripts/check-explain-waves.py:4095-4101 (`serve_oserror`).** The injected serve OSError relies on
`chmod(0)` stopping the serve from reading `questions.md`. As root, the read succeeds and items 7 and 3 come out MET.
The step 8 case and the OSError case then go RED. That is a false red, not a false green. CI runs as the
non-root `runner` user on `ubuntu-latest`. The suite already depends on this elsewhere (`unreadable()`, line ~5734,
`chmod(0)`). I could not find a root-proof file-level injection: `q.is_file() and …` short-circuits on a directory,
a FIFO and a symlink loop alike.
*Fix:* state the bound in the case docstring ("as root this case goes red: chmod 0 does not stop root's read"), or
make it NOT RUN when `os.geteuid() == 0`.

**CL-3 — LOW — scripts/mutations/check-explain-waves.json.** Four of the new CANNOT RUN sites have no manifest
entry: the teardown's `raise CannotRun` (line 378), the could-not-claim `raise CannotRun` (line 331),
`word, text = got.word, got.why` (line 2670), and the `ends` word tuple (line 2719). I mutated two of them by hand
(the teardown and `ends`), and existing cases kill both (step 6; step 4 and step 6). They are covered today, but no
manifest entry would show a later refactor that unbinds those cases.
*Fix:* add entries for them, at least the teardown and `ends` (verified killed above), and bump
`expected_mutations.py`.

**CL-4 — LOW — scripts/check-explain-waves.py:56.** The module now uses three unrelated `CannotRun` classes:
`css.CannotRun` (lines 217, 574, 2097), `iso.CannotRun` (lines 1148-1165, 1431, and accept_wave2's
`except getattr(iso, "CannotRun", NotRun)`) and the new module-level one. In wave 1's `acceptance`, the comment
"the map reader's CannotRun included" (line 1432) now sits next to a bare name that means something else. The
behaviour is right: every reference is qualified or intended. A reader has to resolve which class each one means.
*Fix (optional):* rename the new class to something like `InstrumentCannotRun`, or add a single-line note at its
definition naming the other two.

## Verdict

No BLOCKER, HIGH or MEDIUM. All three residuals are fixed as claimed. CX-1 removes the sentinel and gives the tray
its own `Failed`, so a driver failure (NotRun or OSError) affects item 3 alone. CX-2's seam catches BaseException
and prints the judged lines first. CX-3 carries the word through `attempt` and `need`, so the timeout, claim and
teardown paths read CANNOT RUN with rc 2. The stop conditions hold: explainer-serve.py is not in the diff, the
teardown gains no identity lookup, and `accept_wave2` gains no try/except. The four LOW findings can be filed or
folded.

VERDICT: CONVERGED
