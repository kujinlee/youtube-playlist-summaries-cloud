Reviewed head: 16e686c78a11c44de37ef96467bd76aca58c450f

Subject: `git diff w4-t13-and-defects...HEAD` (base 65b9d1635), rows backlog #1031 and backlog #1057.

## Findings

### CL1-1 — MINOR — `docs/backlog.md`, row 1031: the one measured head is described the wrong way round

Claim: "one head with two runs that disagreed, a run created first whose re-run started last, so silence costs almost
nothing".

What is true: the re-run started FIRST, 16 s before the other run was created, and was cancelled 6 s before that.
Read from GitHub (`gh api repos/{owner}/{repo}/actions/runs/<id>[/attempts/N]`, branch `goal-tree-running-815`, head
05ee31da), the only head with two runs among 999:

| run | attempt | started | ended | conclusion |
|---|---|---|---|---|
| 47501493796 | 1 | 2026-12-05T08:54:46Z | 10:44:01Z | failure |
| 47501493796 | 2 | 2026-12-05T10:46:12Z | 10:46:22Z | cancelled |
| 47511077522 | 1 | 2026-12-05T10:46:28Z | 12:36:16Z | success |

So the run created last was also the newest attempt. The old rule was right on the only live example (green, advice
given) and the new one is silent there. That is the cost the row accepts, not an instance of the defect. The row's
other numbers hold (1,000 runs read, 999 heads, 41 runs with attempt > 1, one head with two runs).

Fix: say "one head with two runs that disagreed: a cancelled re-run, then a green run started 16 s later. The old rule
was right there; the new one gives no advice."

### CL1-2 — MINOR — `scripts/sweep-growth.jsonl`, row `small-defects-1031`: 135 s where the gate measures 20 s

Claim: 135 s for "three more mutations", one of them for ci-capacity.py (115 s).

What is true: ci-capacity.py has 535 mutations before and after (its pin is unchanged), and the gate charges nothing
for a replacement:

    $ python3 scripts/check-sweep-growth.py --base 65b9d1635
      growth           20.0 s
      allowance        135 s from 1 row(s) this branch adds

Two mutations are added, not three. The gate adds up every row a branch brings, so the spare 115 s would cover one
later ci-capacity.py mutation on this branch that nobody recorded.

Fix: `"seconds": 20`, and "two more mutations, for session-state.py; one of ci-capacity.py is replaced".

## Held

- **A.** 484 ordered pairs of runs on one head (success, failure, cancelled, timed_out, skipped, neutral,
  action_required, stale, startup_failure, queued, in progress; same second or 5 s apart; both listing orders), old and
  new `_queue_pair` side by side: the new one says green only when both succeeded, the order never matters, and it never
  says green where the old one did not. 40 answers go from green to silent, each with one run that is not a success. A red
  run of another head, workflow, event or branch does not silence a green one. No run: no advice. A null conclusion
  refuses the command as not run, as before. Ordinary loss: 1 head in 999 (CL1-1).
- **B.** Only `_queue_lines` (its docstring), `_queue_pair` and the cases differ in ci-capacity.py (AST compare). Through
  `hook()` with a fake `gh` and a real conflicting repository, 216 worlds (`gh pr create`, `gh run rerun`, `ls`; limits 1
  and 9): verdict and refusal text are equal in all, admits and refusals both met; 6 lost the advice, none gained it.
- **C.** 19 pages through the old and new reader and `green_sweep_status`: every state (`cannot`, `never`, `fresh`) is the
  same. Only pages shorter than their count have new wording. 0 of 0 is still an empty whole list; a missing, null,
  string, float or negative count is still unparseable; damaged entries are still refused. A whole page cut at each of its
  321 places is never read as a list and never called incomplete. The one caller of the reader is `collect`; a search of
  the repository found no reader of the old words. The printed line reads right.
- **D.** session-state.py 222/222, ci-capacity.py 1182/1182 (Python 3.14.4, macOS). In a copy without `.git`:
  session-state.py 222/222 and the 14 Task 6 cases green. The six new, re-bound or replaced mutations and one neighbour
  each die through the case they name (7 of 7). Further edits also go red: no `if not mine`, `all` for `any`, the larger
  id alone. The old tie case's worlds are covered by the new one (same second, both orders). The older case "page SHORT
  of total_count" dropped the wording, which the new case checks in full. Anchors: each resolves once. Linux, root and
  load by reading: the touched cases use no clock, file mode or process timing of their own.
- **E.** Docstrings (222 and 1182) and pins (206 and 535) are right. Row 1057 is right: GitHub lists 7 markers, total 7,
  none expired. Row 1031 and the growth row: CL1-1 and CL1-2.
- **F.** By place:
  - `_queue_pair`, `any(... != "success")`: not a loosening; advice only, and a subset of what was given before.
  - `_queue_lines` docstring: not a loosening.
  - `fetch_green_markers`, `!=` split into `>` and `<`: not a loosening; both still return no list and a reason.
  - T6 tie case replaced: not a loosening.
  - Case "page SHORT of total_count", text check dropped: not a loosening; the new case holds it.
  - ci-capacity.json, three mutations re-bound or replaced, pin 535: not a loosening.
  - session-state.json, one re-bound and two added, pin 204 to 206: not a loosening.
  - sweep-growth.jsonl, 135 s: not a loosening of the check, but 115 s more room than the change needs (CL1-2).

## Not checked

- No run on Linux, as root, or under Python 3.12 (D is by reading there).
- The whole ci-capacity.py suite in a folder without `.git`: only its Task 6 cases.
- Mutations of the two manifests that the change did not touch, and CI's own sweep.

VERDICT: CONVERGED
