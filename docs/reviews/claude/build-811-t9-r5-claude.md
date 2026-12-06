Reviewed head: 6afefb70e674a759c06fcd255a46edb3e90a8693

# #811 S1 Task 9 — round 5, CLAUDE half (past the round cap: only a BLOCKER is fixed)

Subject: `git diff e717ae7c..6afefb70 -- docs/process-checklists.md` (1 file, 1 line: the
`.claude/hooks/ci-capacity.sh` + `scripts/ci-capacity.py` row of *Mechanically enforced checks*).

## Findings

No BLOCKER. Every factual sentence I could probe matches the code, and every named symbol exists.

- **R5-CL-L1 (LOW, FILE).** "Heavy: an unfinished `CI` run ... (`is_heavy`)". `is_heavy`
  (scripts/ci-capacity.py:232) tests only the workflow, event and `batch/` branch. "Unfinished" is
  `in_flight` (status != `completed`), and the two are joined in `heavy_in_flight`. The sentence is true
  of the code, but the symbol it cites decides only part of it. Fix: cite `heavy_in_flight`.
- **R5-CL-L2 (LOW, FILE).** The rewrite drops `--repair` (P13, for a corrupt reservation file). No symbol
  the row names leads to it. A reader can still recover it because the CANNOT RUN message names
  `--repair` (module docstring: "A corrupt file is CANNOT RUN naming `--repair`"). The rewrite also
  drops the `unread` rule (P18/P19: a start the parser cannot read precisely is counted and refused at
  the limit, and every start outside home is `unread`). That rule can be recovered through
  `_read_gh_argv` (its `Optional` return), which the row names. Neither is a contradiction.
- **R5-CL-L3 (LOW, FILE, already there before the fold).** "`gh pr merge` pass SILENTLY" and "Bound: ... a
  merge". `--self-test` T5 row 27 shows that a PARSER CRASH turns `gh pr merge` into the NOT RUN deny. In
  that case a merge IS refused (fail-closed). The old row had the same gap. The row's citation of row 27
  covers it only for a reader who opens the test.
- **R5-CL-L4 (LOW, FILE).** "Reservations ... at most 600 s (`RESERVATION_TTL_S`)". `_age` (r1 fold
  R1-CL-L3) keeps counting a reservation dated in the future (a clock stepped back) until `now` passes
  `at + 600`. Measured in wall time, that can exceed 600 s. This is an edge case of the stated bound, not a
  contradiction of the normal path.
- **Q4, does the row still restate conditions? No restatement remains.** "a `gh` or `git push` command that can start
  one is refused at the limit" is the generic rule, and it immediately points to `_read_gh_argv`,
  `_gh_start`, `_read_api`, `_push_start`, `_claimed` and `decide` for every exception. "CANNOT RUN denies
  a counted command" is a one-clause summary of `_answer_of`'s CANNOT cells. It does not re-list the
  conditions. The class that rounds 3–4 found, the push-replacement / merge-tree / two-PR conditions, is gone.

## Probe table

| # | Sentence (row) | Code | Result |
|---|---|---|---|
| 1 | Heavy = `CI`, `pull_request` or `push` to `batch/`, anyone's | `is_heavy` :232; `heavy_in_flight` :244 | TRUE (L1: attribution) |
| 2 | limit 1, in `scripts/ci-capacity.json` | `heavy_runs_in_flight.limit: 1` | TRUE |
| 3 | symbols `_read_gh_argv` `_gh_start` `_read_api` `_push_start` `_claimed` `decide` | :1658 :1551 :1587 :1277 :2157 :248 | all EXIST |
| 4 | `gh workflow run`, `gh pr merge` silent (T5 rows 7, 27) | case "T5 row 7" :5512 asserts `none` ×4; "T5 row 27 (control)" :5700 asserts `""` | TRUE (L3) |
| 5 | batch-ci calls `--ask`; what it accepts is `_ask` | scripts/batch-ci.py `_ask` :1363 runs `--ask` | TRUE |
| 6 | Override: hook reads command, `--ask` reads environment | `hook` :2755 `_override(command)`; :6843 `os.environ.get(OVERRIDE) == "1"` | TRUE |
| 7 | CANNOT RUN denies, naming override; under it admits, NOT RUN, writes nothing (P12) | `_answer_of` CANNOT branch; `_cannot` :2408 | TRUE |
| 8 | lock / reservation paths | module docstring THE RESERVATION | TRUE |
| 9 | at most 600 s (`RESERVATION_TTL_S`); earlier by `--release`, `is_own_run`, `fail_hook` | :110 `= 600`; `_ended` uses TTL + `is_own_run` :2113; `fail_hook` :2797 | TRUE (L4) |
| 10 | no `if:` filter | .claude/settings.json ci-capacity.sh entry: `command` + `timeout: 60`, no `if` | TRUE |
| 11 | no `git`/`gh` call when `has_trigger` false | `hook`: `if not has_trigger(command): return ""` before any call | TRUE |
| 12 | Layer 4 line `OVER-CAPACITY ci … heavy CI runs in flight, limit N:` | check-stalled-work.py `capacity_item` :781 | TRUE |
| 13 | `--status` counts GitHub's runs only | `status_lines` :620 — `heavy_in_flight(gh_runs(run))`, no reservations | TRUE |
| 14 | main checkout without the hook NOT gated, one NOT RUN stderr line | run-hook.sh `usage_not_run` ci-capacity branch: one `echo … >&2; exit 1` | TRUE |
| 15 | hook killed at 60 s: not gated, nothing of ours prints | settings `timeout: 60`; ci-capacity.sh prints only after python returns | TRUE by reading (not executed) |
| 16 | `RESERVATION_TTL_S`, `is_own_run`, `fail_hook`, `has_trigger`, `is_heavy` exist | :110 :2113 :2797 :463 :232 | all EXIST |

## Commands and rc

| Command | rc | Output |
|---|---|---|
| `python3 scripts/check-docs.py` | 0 | Documentation integrity OK |
| `python3 scripts/check-anchors.py` | 0 | 80 headers, 16 nodes, floor 22 held |
| `python3 scripts/check-plan-file-tags.py` | 0 | 0 across 4202 documents |
| `python3 scripts/check-reference-namespace.py --base origin/master` | 0 | no bare `#N` added in 15 surfaces |
| `python3 scripts/check-doc-citations.py --base e717ae7c` | 0 | OK. It runs `git diff --cached <base>`. The worktree is clean, so index = HEAD and this reads the fold's commit range exactly |
| `python3 scripts/check-doc-citations.py --base origin/master` | 0 | OK (the CI form) |

(The first attempt wrapped the first three checks in `timeout`, which is absent on macOS, and gave rc 127. I re-ran them
without it. The rc values above come from that re-run.)

## NOT RUN

- `ci-capacity.py --self-test` was not run. The subject is one prose row, and the cited cases were read, not executed.
- The 60 s hook-kill path (probe 15) was established by reading the code, not by running it.
- `check-doc-citations` passing is vacuous for this row, which carries no `path:line` citation. The check had nothing to resolve.
- `origin/master` is not an ancestor of 6afefb70. The `--base origin/master` runs therefore cover master's own drift
  as well as this branch's changes.

VERDICT: CONVERGED
