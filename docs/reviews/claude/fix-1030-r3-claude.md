Reviewed head: f4d1f08c09417fc57f7c4e22c14945d8a11e0fbd

# fix-1030 round 3, Claude half (backlog #1030 and #1032, `scripts/goal-tree.py`)

Suite: `python3 -B scripts/goal-tree.py --self-test`, HOME in a scratch folder: `1101/1101 self-test cases passed`, exit 0. No timing red, so nothing was re-run alone.

## Findings

### CL-1 (Low): an empty reason hides that the earlier agendas were not read
- Where: `scripts/goal-tree.py`, `snap_history`; its callers `earlier_agenda_lines` and `_earlier_agendas_html` test `if bad:`.
- Input: a snapshot with `"agenda_history": {"malformed": ""}`, with any current agenda.
- What happens: `snap_history` returns `([], "")`. The empty text is falsy, so `--print`, `--agenda` and the page say nothing, as if there were no earlier agendas.
- What should: they say NOT READ. The version before the fold (e8c5e00a8) did, for a readable current agenda: "earlier agendas NOT READ — the snapshot's earlier agendas are not in an agenda's shape". The function's own comment also says a falsy malformed value is still said.
- Evidence: both versions imported and given the same snapshot; the new one printed no line, the old one the line above. The new table has no row for an empty reason, so the suite is green.
- Severity: no producer writes an empty reason. `main` writes one constant, "they are in that same agenda log". Only a hand-edited log line, or a future writer, reaches it.
- Fix: use the snapshot's reason only when it is not blank, else the shape message. Add the row to the table. (A reason of only spaces prints `NOT READ —` with nothing after it; this fix covers that too.)
- Cause: round-2 fold line — yes: `if isinstance(hist, dict) and _is(hist.get("malformed"), str):` / `return [], hist["malformed"]`

### CL-2 (Low): with no readable current agenda, a checkout that was NOT READ is said nowhere (the builder's known report, confirmed)
- Where: `scripts/goal-tree.py`; `checkouts_unread` and `checkouts_active` are read only through `agenda_digest`, which runs only when the current agenda is readable.
- Input: a snapshot whose `agenda` is null, malformed or absent, with `checkouts_unread` set, or with a `checkouts_active` row carrying `unread`.
- What happens: neither is mentioned in `agenda_lines`, `render_text`, `agenda_html` or `render_page` (0 mentions in each). With a current or expired agenda each is mentioned once in all four.
- What should: the line is said whatever the agenda's state, as the earlier agendas now are.
- Severity for a real user: small. An expired agenda still shows it, so it needs a log with no agenda or a torn one, and the torn one is itself loud. When the whole checkout list fails, a live run also names `git worktree list exited 128` in its CANNOT RUN line, exits 2 and logs nothing (`--agenda` run in the fixture; the not-logged branch read in `main`). What is left silent is one unreadable checkout beside a missing or torn agenda.
- Cause: round-2 fold line — no.

## Held

1. Earlier agendas. 7 states of the current agenda x 17 history shapes, including `{}`, `{"malformed": 3}`, `{"malformed": null}`, a dict with other keys, a list with one bad row, `""`, 0, false, null, a tuple and no key. What is said is the same for every current state in all three outputs. Every bad shape says NOT READ except CL-1's. A logged snapshot with the key removed draws in `--print` and on the page, with no line on earlier agendas.
2. Readers of `agenda_history`. By search over scripts, hooks and commands, `snap_history` is the only product reader; nothing iterates the raw value. Run end to end in the suite's fixture with a torn log: the dict is logged, a second run says "unchanged", `--print` and `--page` from the log both say NOT READ, and a repaired log is logged again. The fingerprint covers the key, so a log torn before this change is logged once more; harmless.
3. The page. It is one section with balanced tags in all 119 combinations. `agenda_lines`, `agenda_view_lines` and `agenda_html` equal e8c5e00a8's for a current, expired or undeclared-end agenda, except for the histories the fold means to change and CL-1. Whole `render_text` and `render_page` are identical for those three with two earlier agendas.
4. Refusal. `--agenda`, its prefixes from `--a`, and repeats pass. Every other real option is refused with exit 2 in every form tried (`--out ''`, `--out=--a`, `--tick-agenda 0`, `--landed ''`, `--self-test`). argparse itself refuses `""`, `-`, `--`, `--ag=1`, `--agenda=x`, a positional and `@file` with exit 2 (Python 3.14.4). `--help` prints help and exits 0. No stand-in for the main checkout, the suite or the other modes was reached in any refusal.
5. Exit codes, run in the fixture. 0: current, expired, none recorded. 1: torn log, log that is a directory, malformed threads file (no agenda line). 2: fetch failed, worktree list failed, no backlog file (hole first, agenda below); features file missing, no main checkout (no agenda line). Torn log with a failed fetch gives 2 with the hole first. A malformed threads file with a failed fetch gives 1 and does not name the fetch: the help allows it, since no agenda is printed. A missing threads file was read in the code, not run.
6. See CL-2.
7. The table's expected text is written by hand, not taken from the renderers. Nine new or re-bound mutations were repeated in memory, by index in `goal-tree.json`: 199, 1109, 1112, 1113, 1114, 1115, 1116, 1117, 1118. Control 1101/1101. Each mutation went red through the case it names, with no crash.
8. The count 1101 is right. The help, the module docstring and the changed docstrings and comments match what ran, apart from CL-1's comment.

## Not checked

- The other new or re-bound mutations, and the full mutation sweep.
- Python versions other than 3.14.4, for how argparse treats a bare `--`.
- The self-tests of other scripts that use this one; their use of the key was searched, not run.
- Rows 1030 and 1032 are not in this worktree's `docs/backlog.md`; they were read from branch `goal-tree-batch-1224`.
- Seen, not this change's: when an agenda goes from readable to malformed, `changes` says "no change a reader would see". e8c5e00a8 says the same.

## Verdict

Both of round 2's findings are fixed at their cause. The two findings here are Low: CL-1 needs a value no producer writes, and CL-2 was there before this change.

VERDICT: CONVERGED
