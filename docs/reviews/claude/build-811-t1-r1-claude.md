Reviewed head: 3f2f5b7aae944fea81f40dea74d78aba0c87420a

# Build review — backlog #811 S1 Task 1 (resource table and count), round 1, Claude half

Subject: `git show 3f2f5b7a` — `scripts/ci-capacity.py`, `scripts/ci-capacity.json`,
`scripts/mutations/ci-capacity.json`, `scripts/check-fixture-variation.py`. Plan:
`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` (Global Constraints, Decided by the planner,
Interfaces, per-task footer, Task 1).

## Summary

No BLOCKER and no High. Fidelity holds: every Task 1 *Produces* name is built with the Interfaces signature;
the table is byte-for-byte the Interfaces JSON; the docstring carries the purpose, the §5.4 bound (script,
alias, git hook, web page, other clone, other machine, scheduled run), the exit codes and `# 37 cases`; the six
manifest entries are exactly the plan's six rows and all six are killed and attributed. The count
(`is_heavy`/`in_flight`/`heavy_in_flight`/`decide`) is correct and fail-closed on unknown status words.

What does not hold is (3)'s second half: several of `load_table`'s fail-loud lines, and the "exactly one"
guards of the workflow scans, have NO case, so deleting them leaves the suite green. One of them, deleted,
turns a malformed table into a number that admits a second heavy run (F1).

## Findings

### F1 — Medium — `load_table`'s type and parse guards are untested; one deleted guard admits a second heavy run
`scripts/ci-capacity.py:87-95` (`except (OSError, ValueError)`, `isinstance(doc, dict)`, the limit's
`isinstance(limit, int) ... isinstance(limit, bool)`, and the `runner_slots`/`heavy_jobs_per_heavy_run` loop).
Row 13 has two cases: a missing key, and `limit = 0`. Nothing feeds a non-integer limit, a bool, a string, a
non-object document, malformed JSON or a missing file.

Evidence (constructed mutations, each run through `--self-test` in a scratch copy of 3f2f5b7a):

| Mutation | rc | Result |
|---|---|---|
| M1 limit check reduced to `if limit < 1:` | 0 | SURVIVED |
| M2 the runner_slots / heavy_jobs validation loop disabled | 0 | SURVIVED |
| M3 `except (OSError, ValueError)` → `except OSError` | 0 | SURVIVED |
| M8 `isinstance(doc, dict)` check disabled | 0 | SURVIVED |

Consequence of M1, constructed: a table with `"limit": 1.5`. The delivered code says
`CannotRun ... heavy_runs_in_flight.limit is 1.5, not an integer >= 1` (correct). With M1 applied it loads,
and `decide(Start('pr-create', ..., counts=True), [one in-flight heavy run], [], 1.5)` returns `ADMIT` —
a number instead of failing loud, two heavy runs in flight. The code is right today; nothing keeps it right.

Fix: add row-13 cases — limit `1.5`, `true`, `"1"`; `heavy_jobs_per_heavy_run.value` `"39"`; a JSON array
document; the text `{bad`; a path that does not exist — each asserting `CannotRun` naming the key or the file.
Add manifest entries at least for the limit's type test (`isinstance(limit, int) or isinstance(limit, bool) or`
removed → the `1.5` case) and the `ValueError` catch (→ the malformed-text case).

### F2 — Low — row 13's missing-key case is killed by a crash, not by itself
`scripts/ci-capacity.py:342-350` (`load_err` catches only `CannotRun`). Mutation M4 (the `_TABLE_KEYS` loop
emptied) gives rc 1 via an uncaught `KeyError: 'heavy_runs_in_flight'` that aborts the whole suite — no
`[FAIL]` line for the named case, and every later case unrun. The harness would count it killed but not
attributed. Fix: in `load_err`, `except Exception as exc: return f"NOT CannotRun: {type(exc).__name__}"`, so
the case itself goes red.

### F3 — Low — `not_limited` is not validated, so a wrong shape crashes instead of CANNOT RUN
`scripts/ci-capacity.py:80-95`, consumed at `:208`. Constructed: `"not_limited": [1]` → `load_table` returns,
`table_drift` raises `AttributeError: 'int' object has no attribute 'get'`; `"not_limited": null` →
`TypeError`. (A `{}` is reported as drift, `table None`, which is loud and fine.) Fix: in `load_table`, require
a list of objects each with a string `what`, else `CannotRun` naming `not_limited`.

### F4 — Low — `schema` is required but never checked; unknown keys pass
`scripts/ci-capacity.py:76-95`. Constructed: `"schema": 99, "unknown": 1` loads without complaint. The plan
does not demand rejecting either, so this is optional; a `schema != 1` → `CannotRun` costs one line and stops a
future table format from being read by the old reader.

### F5 — Low — the `types:` scan misses a flow-map and a quoted key (fails open on its own falsifier)
`scripts/ci-capacity.py:149-163`. Constructed inputs and outputs:
`on: {pull_request: {types: [opened]}}` → `[]`; `on:\n  "pull_request":\n    types: [opened]` → `[]`.
Both are valid workflow YAML with a `types:` filter on `pull_request`; row 11's purpose is to go red when one
appears. The repository's files are block style today, so nothing is missed now. Fix: accept
`^["']?pull_request["']?\s*:` as the key, and on the inline `on:` pseudo-line report any `pull_request` whose
flow value holds `types`.

### F6 — Low — the scans' "exactly one" guards and the `verify` existence check have no case
`scripts/ci-capacity.py:172-173`, `:196-197`, `:191`, `:180-181`. Constructed mutations, `--self-test` rc 0,
SURVIVED: M5 `_shards` `!= 1` → `< 1`; M6 `ci_schedule_parallel` `!= 1` → `< 1`; M9 `_job_block(ci_text,
"verify")` deleted; M11 `_job_block`'s end-of-block reset deleted; M7 `pull_request_types`'s `pr_indent` reset
deleted (that one only adds false reports, fail-closed). M9 matters most: with it gone, a `ci.yml` that
renamed `verify` would still count 39 and report no drift. Fix: three `CannotRun` cases — a job with two
`shard:` lines, a text with two schedule `max-parallel` values, a `ci.yml` text with no `verify` job — plus a
`types:` under a sibling trigger after `pull_request` (`pull_request:` then `issues: types: [opened]` → `[]`).

### F7 — Low (plan-literal, stated for the record) — the 39 is verify + shards only
`scripts/ci-capacity.py:186-189`. `ci.yml` already has a third job, `mutation-sweep-complete` (sequential, via
`needs`, so peak occupancy is still 39). A new PARALLEL job, a matrix `include:`, or a second matrix axis on
`mutation-sweep` would change a heavy run's runner demand with no drift reported. This is what row 9 says to
build, so it is not a departure; a cheap hardening is a case asserting the set of `ci.yml` job names equals
`{verify, mutation-sweep, mutation-sweep-complete}`, so a new job forces a look at the 39.

## (4) The `check-fixture-variation.py` change

Necessary: with the `ci-capacity.py` entry removed (scratch copy), `check-fixture-variation.py` → rc 1,
`ci-capacity.py: newly discovered and not pinned`. Minimal: one `EXAMINED_KEYS` entry, 14 keys, which equal
what `analyse()` derives (`check-fixture-variation.py scripts/ci-capacity.py` → `14 parameter(s) examined`,
rc 0). It touches no other script's key set, no `EXEMPT` and no `KNOWN_UNVARIED`; whole population rc 0
(2866 parameters, 118 files); `--self-test` 67/67. Not a weakening. (Observed, pre-existing, not this
change's: the pin is a FLOOR — dropping `decide.limit` from the pin still passes — so the entry cannot hide a
lost key.)

## Commands run

| Command | rc | Note |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` (review worktree) | 0 | 37/37 |
| `python3 scripts/check-plan-code.py --mutate . --only ci-capacity.py` (review worktree) | 1 | NOT MEASURED: no `EXPECTED_MUTATIONS` pin (coordinator-owned, absent by design) |
| same, scratch copy of 3f2f5b7a + temporary pin `"scripts/ci-capacity.py": 6` + `node_modules` symlink, `--only scripts/ci-capacity.py` | 0 | 6 mutations, 6 killed, 6 attributed, 0 survivors |
| constructed mutations M1–M12 via `--self-test` (scratch copy) | — | killed: M4 (crash), M10, M12; survived: M1 M2 M3 M5 M6 M7 M8 M9 M11 |
| `python3 scripts/check-fixture-variation.py scripts/ci-capacity.py` | 0 | 14 parameters |
| `python3 scripts/check-fixture-variation.py` | 0 | whole population |
| same with the entry removed (scratch) | 1 | entry is necessary |
| `python3 scripts/check-fixture-variation.py --self-test` | 0 | 67/67 |

## NOT RUN

- The mutation sweep in the review worktree itself (refused for the missing pin; run in a scratch copy instead).
- Any CI, `gh` or network call (forbidden by the brief).
- The other gates of `check-schema-gates.sh` / `check-docs.py` (out of scope for this subject).

VERDICT: NOT CONVERGED
