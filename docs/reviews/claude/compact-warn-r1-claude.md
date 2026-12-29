Reviewed head: fe9c1a649d22e2b4b01641a9f96ebfc7ce2c51d8

Subject: `git diff 50c6b6c2b..HEAD` (backlog #1105, backlog #1106). Round 1, Claude half. The hooks were driven in a
throwaway clone with linked worktrees and a `gh` stub that always fails; the clone is deleted.

## Findings

### CL-1 — MAJOR — `.claude/settings.json` + `.claude/hooks/run-hook.sh`: in every checkout that predates this change the new hook exits 1 at every tool call, never warns, and the older capture is still shown as the newest

The launcher runs the copy in the checkout of the current folder, while the registration comes from the project folder. After
the merge, an agent working in a worktree made before it has the registration but not the file.

Ran, with a worktree at 50c6b6c2b beside one at HEAD, both launched through `run-hook.sh` of the new main checkout:

- `compaction-warn.sh` from the old worktree: rc 1, `run-hook: NOT RUN compaction-warn.sh — …/wold has no .claude/hooks/compaction-warn.sh`.
  That is one hook error for each tool call, worked or failed.
- With the agent's own live mark present, the same call: rc 1, no warning, mark still there. So the other agents also pay for
  Python until the mark is stale.
- Session S1 captured in the new worktree, then 1.5 s later in the old one. The later capture went to `wold/.remember/`. The
  restore in the main checkout printed `NEWEST CAPTURE for this session` over the EARLIER one. This is row 1105's own "Fails if".

How common: 68 of this repository's 69 worktrees lack the hook file today (counted from `git worktree list`; how many are
still worked in was not checked). It ends for each worktree when it takes in master, so it is transitional, but it is not
rare meanwhile. The docstring's bound names only a restore that does not clear the mark. It names neither the error at every
call nor the misplaced capture.

It does not block: exit 1 is non-blocking by the launcher's design (its L5).

**Fix:** the state now lives in the main checkout, so its code should come from there too. In `run-hook.sh`, resolve
`compaction-warn.sh`, `precompact-snapshot.sh`, `compaction-boundary.sh` and `compaction-print.sh` to the main checkout with the
lookup the `usage-pace-*` hooks use, but with a plain not-run answer of their own (stderr, exit 0), not the usage JSON. The
capture must then still list the session's worktrees, which `git worktree list` does from any of them. `compaction-warn.sh` runs
at every call, so measure the added git calls, or for that one hook only try the project folder's copy when the checkout has
none. If the launcher is not to change: make a missing `compaction-warn.sh` exit 0 silently, and state the misplaced capture as
a bound in the docstring and in row 1105.

### CL-2 — MINOR — `scripts/compaction-state.py` `main` / `new_receipt`: two orders in which a good capture is overwritten by a failure text

`new_receipt` moves a whole capture aside only at its own start. Both writes of a failure text go straight over `snapshot.md`.

- Overlap: capture 1 starts, capture 2 writes its receipt (nothing to move yet), capture 1 publishes a whole text, capture 2
  fails and writes `CANNOT RUN`. Ran in that order with the file's own functions: the folder then holds only `receipt.json` and
  `snapshot.md`, and the print has no EARLIER WHOLE CAPTURE. Capture 1 is gone. An automatic compaction followed by `/compact`
  within about 11 s gives this order.
- Receipt not written: with `write_in` raising ENOSPC for `receipt.json` only, `new_receipt` raises before the move, and the
  `except` in `main` writes `# NOT CAPTURED — CANNOT RUN` over the good `snapshot.md`. No `whole.md` was left.

**Fix:** put the "move it if whole, else delete it" step in one function, and call it from `new_receipt` and immediately before
each write of a text that is not whole (the `cannot_run_snapshot` path and the `except` path). One case for each order.

### CL-3 — MINOR — `scripts/compaction-state.py` `render_print` / `earlier_whole`: a capture that did not fail is said to have FAILED

`earlier_whole` runs whenever the newest capture is not matched, and its text always says "because the later capture FAILED at".
Two whole captures at 1000 and 1500, printed at 1200 (the clock moved back): the print says the receipt is 300 s in the FUTURE,
then `EARLIER WHOLE CAPTURE … shown because the later capture FAILED at …`. The later one was whole. READ, not run: the
nonce-differs branch (an overlap) reaches the same sentence.

**Fix:** say "because the later capture, of <time>, is not shown (see above)", or pass the reason in.

### CL-4 — MINOR — `scripts/compaction-state.py` `main`, `except`: in `--warn` mode a failure is printed to stdout

`compaction-warn.sh` states "Only the JSON answer goes to stdout; a failure goes to stderr". A payload whose `tool_response` is
an array nested 200,000 deep (400 KB, under MAX_STDIN) gave rc 0 and this on STDOUT:
`compaction-state: NOT CAPTURED — CANNOT RUN — RecursionError: …`. `read_payload` catches only `ValueError`. The mark was kept.
An unlistable marks folder takes the same path by reading (`os.listdir` raises); run through the hook, the shell's glob
found nothing first, so Python did not start.

**Fix:** in that `except`, print to `sys.stderr` when `args.warn`. Add a case with a raise in `--warn`.

### CL-5 — MINOR — `scripts/compaction-state.py` `take_mark`, `main`: four clauses have no case and no mutation

Each was weakened in a copy and the self-test run as the mutation harness runs it. All four stayed green, 170/170:

- a mark dated in the future is live (`0 <=` dropped);
- another agent's unreadable mark is kept, not removed;
- `write_in`'s temporary file is not skipped (it could be unlinked while another hook is writing the mark);
- the print does not say that a mark could not be removed (`if stuck:`).

The docstring promises the first two in words ("dated in the future or unreadable is removed silently").

**Fix:** one case with three files in `.marks` (future, empty, `.x.1.ab`) and another agent's call: the first two gone, the
third kept, nothing told. One case for `stuck` with a read-only marks folder. A mutation for each clause, with the pin and the growth row.

### CL-6 — MINOR — cost: a mark whose agent makes no further call slows every agent for up to 30 minutes

Ran: another agent's call with a live mark starts Python and leaves the mark (0.18 s here on this run; the builder's figure is
345 ms on a loaded machine). Nothing ends it before STALE_AFTER if the owner died, ended its turn, or the session was closed or
cleared. After that the first call by anyone removes it. So the bound is 30 minutes. The docstring gives the cost but not
that length.

An exact shell filter for ANOTHER SESSION's marks is possible: mark names start with the session id. Between agents of one
session it needs `agent_id`, whose place in the payload I did not check, so a prefix read could not prove it absent.

**Fix:** state "for up to STALE_AFTER" in the docstring and the hook's comment. The filter is optional.

### CL-7 — MINOR — `CLAUDE.md`, *After a compaction*: the earlier capture has an age limit that the sentence leaves out

"If that capture failed, an earlier whole one is shown below it, with its own time." It is shown only when under 30 minutes old;
otherwise the print says it is not shown. **Fix:** add "if it is under 30 minutes old".

## Held

- Safety of the session, for checkouts that have the hook: exit 0 in a main checkout, a linked worktree, a checkout with a broken
  `.git`, with no `python3` on PATH (macOS bash 3.2, stderr only), with a read-only or unlistable marks folder, and with a
  foreign `GIT_DIR` in the session. No answer was printed in any failing world except CL-4's text. `--warn` starts no child of
  its own beyond git, which runs under a limit of at most 5 s; stdin is read for at most 2 s.
- Right agent: another agent's call got nothing and left the mark; the owner was told once, with valid hook JSON and the main
  checkout's handoff path, and the mark went. The unlink comes before the telling, so two calls at once cannot both tell.
- Path tricks: session and agent ids must match SESSION_ID in full, so neither `/` nor `.` can enter a name, and `<sid>.<agent>`
  cannot be ambiguous. All 2,596 subagent transcript file names of this project carry ids of that form. The Agent tool allows names of 64
  characters, and the ids seen add 18, so a name of 63 or more would be refused as NOT CAPTURED. None is near that.
- Main checkout not found: NOT CAPTURED or stderr with git's reason, and nothing was created in the current folder.
- A capture killed between the receipt and the move, or between the move and the write: by reading, the nonce differs or
  `snapshot.md` is missing, and `whole.md` is judged by its own time. No old capture passes for the new one.
- `--self-test` 172/172 (the docstring's number). `--anchors .` clean: 126 manifests, counts equal their pins.
  `check-hook-commands.py` ok. `check-sweep-growth.py --base origin/master` covered (1,381.8 s of 1,382 s).
  `check-fixture-variation.py` ok.
- The 17 new mutations: read, each edits the clause its name gives and names a case that asserts it. The new cases use a
  repository in a temporary folder; none names a real checkout's `.remember/`. The one read of a real `.claude/` is `settings.json`.

## Not checked

- No mutation was run through the harness (`--mutate`), as the brief asks. That each new one goes red is from reading.
- No real compaction. How the harness shows a PostToolUse hook that exits 1, and whether the agent sees it, was not observed.
- The timings in the hook's comment were not repeated under the builder's conditions.
- A submodule, a separate git dir, a relative gitdir and a symlinked `.git` were read through, not run.
- "done — PR #NNN" is a known blank. Row 1105's and row 1106's accounts of 12-28 were not checked against the transcript.

VERDICT: NOT CONVERGED
