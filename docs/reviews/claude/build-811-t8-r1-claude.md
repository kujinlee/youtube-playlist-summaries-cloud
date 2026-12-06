Reviewed head: 859354f9bf8c216847744e637108e6a0ba50df89

# backlog #811 S1 Task 8, round 1, Claude half: check-stalled-work prints OVER-CAPACITY

Subject: `git diff fc5b90fd..859354f9`. Spec: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`
`## Task 8`. Probes ran against the worktree at 859354f9 (pure ones by loading the module by path) and, for
mutations, in ONE scratch clone at 859354f9 under the session scratchpad. No real `gh` call was made: every gh
answer came from an injected `runs=` fake, a fake `run` given to the REAL `ci_capacity.gh_in_flight`, or a `gh`
stub script put first on `PATH` for the end-to-end deadline probe.

## Findings

### B1 (BLOCKER) — in the hook, a heavy-run count that could not run prints NOTHING when nothing else is stalled

`scripts/check-stalled-work.py:841` (`hook_block`): on rc 0 the block is built only from NOTE lines that contain
`AGENDA_UNREAD`. The new note opens with `CAPACITY_UNREAD` (`:231`), so it is never picked up and the hook returns
`None`, which is the same output as "nothing is wrong". The hook is the channel layer 4 exists for. The brief's
severity table names "a cannot-run that prints nothing or reads as fine" as a BLOCKER, and this repo already
settled the question for the agenda note (`:839-840`, r1 Codex + Claude MAJOR: "a missing or unreadable log is NOT
CHECKED, never clear").

Evidence (`probe1.py`: a clone with an origin/master, a goal-tree log holding no agenda, prs=`[]`):

| runs | CLI (rc, capacity line) | `hook_output` |
|---|---|---|
| `[]` | 0, none | `None` |
| REAL `gh_in_flight`, fake run rc 1 | 0, `NOTE heavy CI run count NOT RUN (the OVER-CAPACITY line): gh exited 1 reading the CI runs in status queued: fake gh: no network` | **`None`** |
| REAL `gh_in_flight`, 100 queued heavy rows (a list that may be truncated) | 0, `NOTE ... NOT RUN ...: the CI runs in status queued filled the 100-row limit` | **`None`** |
| end to end, `gh` stub on PATH exiting 1 (`probe3.py rc1`) | 0, the NOTE | **`None`** |
| end to end, `gh` stub printing `{not json` (`probe3.py badjson`) | 0, the NOTE | **`None`** |

The truncation row is the worst case: 100 queued heavy runs is the largest over-capacity there can be, and the hook
says nothing at all. The same drop happens when the hook DOES print a block for another reason. With no goal-tree
log, the "nothing stalled, one check did NOT run" block lists the agenda note and leaves out the capacity note
(`probe1.py [no log] runs=down`), and its summary says "the stale-agenda check NOT RUN" only. Pure form:
`hook_block(*render([], {}, note_lines(["capacity-unread:x"], None)))` returns `None`.

The module docstring's bound (`:85-86`, "like every NOTE the hook prints this one only beside a stalled line") is
false: the agenda NOTE is printed with nothing stalled. Row 5 tests only the CLI (`run`), so nothing in the suite
sees the hook path.

**Fix:** in `hook_block`'s rc-0 branch, select notes that start with either `AGENDA_UNREAD` or `CAPACITY_UNREAD`
(name the set once, for example `HOOK_UNREAD = (AGENDA_UNREAD, CAPACITY_UNREAD)`), and make the summary name every
check that did NOT run, not only "the stale-agenda check". Add a hook case beside row 5, with the REAL
`gh_in_flight` given a fake run that returns rc 1 and nothing else stalled: the block is not None, and it holds
the NOT RUN line. Add a mutation that drops `CAPACITY_UNREAD` from the selection, expected to fail that case. Fix
the docstring bound at `:85-86` to match.

### M1 (MEDIUM) — the production wiring is never exercised: four mutants that silently turn layer 4 off survive

Every suite call to `run`, `hook_output` and `_drive_main` passes an injected `runs=`, and those fakes ignore
`repo` and `b`. So the default `runs=gh_heavy_runs` and `collect`'s `b` reaching it are never run by the suite.
Row 9 calls `gh_heavy_runs` directly. The suite is the full self-test in the scratch clone; every mutant below
was applied by hand there:

| Mutant | Suite |
|---|---|
| `main`'s default `runs=gh_heavy_runs` becomes `lambda repo, b=None: []` | **264/264 pass** |
| `run`'s default becomes the same no-op | **264/264 pass** |
| `hook_output`'s default becomes the same no-op | **264/264 pass** |
| `collect` passes `None` for `b`: `capacity_facts(runs, repo, None, ...)` | **264/264 pass** |

In production, the first three turn layer 4 off with no line and no note. The fourth raises an
`AttributeError`, which is not caught by `capacity_facts`'s except clause, so the whole check becomes an "unexpected"
CANNOT RUN. The code at 859354f9 is correct: `probe3.py two-heavy`, with a `gh` stub on PATH and no `runs=`, printed
the right OVER-CAPACITY line in both the hook and the CLI, after exactly five `--status` calls and none without
`--status`. But nothing guards that.

Two of the new `check-fixture-variation.py` exemption reasons (`capacity_facts.b`, `capacity_facts.repo`) say
"row 5 drives them through run() into the REAL gh_in_flight". That is false: row 5's `_runs_down` ignores `repo`
and `b` and gives `gh_in_flight` its own lambda. The `b=None` survivor shows it.

**Fix:** add one case that calls `run` (or `_drive_main`) with NO `runs=`, and with a `gh` stub on `PATH`. The
suite already does this for `gh pr list` near `:2142`. The stub answers the five `--status` queries with two heavy
runs. Assert that the OVER-CAPACITY line is printed and that the stub saw five argvs. Add the four mutants above
to the manifest, expected to fail that case. Correct the two exemption reasons.

### M2 (MEDIUM) — a slow runs query voids the WHOLE check, against `capacity_facts`'s own docstring

`capacity_facts`'s docstring (`:219-222`) says a deadline `CannotRun` is "ONE NOT RUN note, and every other line of
the check is unchanged". Not so: the runs query shares `collect`'s one `Budget`, so a hung `gh run list` uses up
the deadline for the git calls too. `probe3.py sleep30` (a `gh` stub that sleeps 30 s, deadline 15) gave, in
15.0 s: `CANNOT RUN — the check passed its 15s deadline before git ls-tree -r` in both the hook and the CLI (rc 2).
With deadline 3 the same thing happened in 3.0 s. The deadline itself holds (item 4 passes), and the failure is
loud, not silent, so this is not a BLOCKER. But one more `gh` query can now cost every other line of the check,
and the docstring says it cannot.

**Fix:** either give the capacity query a sub-budget (for example `min(b.left(), DEADLINE_S / 2)`) so that its
timeout is a note while the git calls keep their time, or correct the docstring and the module bound to say that a
query that outlives the deadline makes the whole check CANNOT RUN, as a slow `gh pr list` does.

### M3 (MEDIUM, spec-level, transitional while the limit is 1) — "cancel all but the front" over-cancels when the limit is above 1

`capacity_item` (`:175`) names `runs[1:]` for cancelling. With the limit-2 table and three heavy runs
(`probe4.py`): `3 heavy CI runs in flight, limit 2: b1 run 1, b2 run 2, b3 run 3 — cancel all but the front (run
1): gh run cancel 2; gh run cancel 3`. Run 2 is inside the limit, and the line tells you to cancel it. That is a
destructive instruction beyond what is needed. It is not one of the brief's BLOCKER shapes: the front is never
named and no light run is named (probes P2 and P2c). It is also literally what the plan says. With the shipped
limit of 1 the two readings are the same, so this is transitional.

**Fix (needs a plan word):** keep the oldest `limit` runs and cancel `runs[limit:]`, with "the front" read as the
first `limit` runs. Or pin the plan's literal reading in a case with limit 2, so that the choice is recorded.

### L1 (LOW) — the age of the line is not asserted

`capacity_item` ages the line from `runs[limit][2]`: when the limit was first exceeded. Probe P2 gave 900 as
expected. But the mutant `runs[0][2]` (the front's age) survives the suite (264/264, in `mut2.py`). **Fix:** assert
`age_s` in row 1 with runs of different ages. A run created in the future (clock skew) gives a negative age (`-100`,
P2b); clamp it at 0.

### L2 (LOW) — a misplaced comment

`:231`: the comment "every agenda note opens with it; `hook_block` prints those on their own" moved from
`AGENDA_UNREAD` to the new `CAPACITY_UNREAD` line. It is now false for the constant it sits on, and it is the comment
that would have pointed at B1. **Fix:** move it back, or rewrite it once B1 is fixed.

### L3 (LOW) — the manifest pin comment miscounts the rebinds

`scripts/mutations/expected_mutations.py` says "5 STALLED_STATES/HOOK_TIERS anchors rebound". The diff of
`check-stalled-work.json` against fc5b90fd changes FOUR existing entries (the hunks at 1355, 1462, 1566, 1774) and
adds six. The brief's "9 re-anchored" does not match either. The count of 159 is right. **Fix:** say 4.

### L4 (LOW) — first-tier crowding

OVER-CAPACITY shares the first tier with DIRTY-NO-CI and is sorted by age within it. With eight older DIRTY-NO-CI
lines, the 8-line cap cuts the OVER-CAPACITY item line. It survives only in the summary count (`probe4.py`:
item line shown False). Eight conflicting PRs at once is unlikely. Either record this as a bound, or put
OVER-CAPACITY ahead of DIRTY-NO-CI within the tier.

## Probe table

| # | Probe | Input | Observed | Result |
|---|---|---|---|---|
| 1 | Count = the gate's count | 400 seeded random lists (0-7 runs; events pull_request/push/schedule/dispatch; branches f/master/batch/x/batch-x; 7 status words including `completed` and `action_required`; workflows CI/X/ci), each given to `capacity_facts` and to `ci_capacity.heavy_in_flight` | 0 mismatches | PASS |
| 1b | Off by one at the limit | 1 heavy run, limit 1 / 2 heavy runs | `[]` / one line | PASS |
| 1c | Completed and unknown statuses | `completed` + 1 heavy / `action_required` + 1 heavy | no line / a line (the same as the gate: anything not `completed` is in flight) | PASS |
| 2 | Which run is the front | 4 heavy runs + 1 schedule run, in all 120 orders, with a created-time tie (502 and 504 both at NOW-900) | 1 distinct line; front run 502 (oldest; the tie goes to the smaller id); cancel 504, 503, 501; the schedule run never named | PASS |
| 2c | A light run named for cancel? | a push to master (age 99999), 2 heavy runs, a `batch/z` push of workflow X | only the 2 heavy runs named; cancel 11 only | PASS |
| 2d | Over-cancel above limit 1 | limit 2, 3 heavy runs | cancels 2 and 3 | M3 |
| 3 | NOT RUN, CLI | the REAL `gh_in_flight`: rc 1 / bad JSON / 100-row truncation; also end to end with a `gh` stub | one NOTE naming the reason; every other line unchanged; rc unchanged (0) | PASS |
| 3h | NOT RUN, hook | the same inputs | **`None`** when nothing else is stalled; dropped from the block that IS printed when there is no goal-tree log | **B1** |
| 4 | Five queries, together, inside the deadline | a `gh` stub on PATH logging each call; `sleep 30` with deadline 15 and with deadline 3 | 5 calls per measurement, all with `--status` (queued, in_progress, waiting, requested, pending), none without; returned at 15.0 s and 3.0 s as a framed CANNOT RUN | PASS (the deadline holds); M2 (the whole check is lost) |
| 4b | Loading ci-capacity by path | 3 cold `exec_module` runs | 0.062-0.067 s | PASS |
| 5 | First tier, nine other items | row 6 in the suite; mutation 8 below | survives | PASS |
| 5b | Branch shaping | `feature/x`, `a b`, `x;rm -rf ~`, `$(id)`, 80 and 81 x's, `é` | the unsafe and 81-character names withheld; the safe ones printed (run ids are typed int by `_field`) | PASS |
| 5c | Eight older DIRTY-NO-CI + OVER-CAPACITY in the hook | pure `render` + `hook_block` | OVER-CAPACITY item line cut | L4 |
| 6a | `components.json` exclusion | scratch clone: fc5b90fd's `components.json` over the 859354f9 tree, `check-shipping-sets.py --map` | `gap: scripts/ci-capacity.py — in no component and no exclusion`; with the new entry, `0 gaps`. The reason is TRUE: `.claude/settings.json:27,187` run `ci-capacity.sh` / `ci-capacity-fail.sh`, which run `scripts/ci-capacity.py`. Both edges into it come from governance files (`check-stalled-work.py`, itself excluded with the same reason at `:887`, and the hooks). The exclusion does not hide any check of ci-capacity's own behaviour, which has its own 681-case suite | PASS, not a loosening |
| 6b | Fixture-variation exemptions | each reason read against the suite | `main.runs`, `gh_heavy_runs.*` and `capacity_facts.runs/table` are true; `capacity_facts.b/repo`'s "row 5 drives them through run() into the REAL gh_in_flight" is false | M1 |
| 6c | check-shipping-sets pin 388 to 389 | the comment's claim of one new edge, check-stalled-work to ci-capacity | the edge exists (`ci_capacity()` loads `ci-capacity.py` by path); the self-test passes (inside CI's runs; not re-run separately here) | PASS |
| 6d | `sweep-costs.json` | method read against the T7 row | scaled by local growth from the nightly price, the same method as T7's row; `mutations` is the sample count (`sweep-costs.py:274`), not the manifest count, so leaving it at 453 is correct; `--fit` FITS (schedule 7671 of 7680 s, 0% to spare) | PASS, with a margin note |
| 7 | Mutations: the 6 new + the 4 rebound entries | each applied in the scratch clone; the full self-test run | 10/10 rc 1 with every expected case failing (details below) | PASS |
| 7b | Every anchor in every manifest | `anchors.py` over every `scripts/mutations/*.json` in the clone | 7845 anchors, 0 not exactly once | PASS |
| 7c | Pin | `EXPECTED_MUTATIONS["scripts/check-stalled-work.py"]` against the manifest's length | 159 = 159 | PASS |
| 7d | Unguarded mutants (my own) | the 4 wiring mutants, age from the front, front = newest | 5 survive (M1, L1); front = newest is killed by row 1 | M1, L1 |

Mutation details. "Only that case" does not hold for 5 of the 10, but the harness needs only the named case to fail,
and every extra failure is a related case:

| # | Mutation | Expected case(s) failed | Extra cases failed |
|---|---|---|---|
| 0 | UNMEASURED into the first tier (rebound) | yes | none |
| 1 | DIRTY-NO-CI out of the tiers (rebound) | yes | 4 (545 r1 capped, #647 tier, 545 hook carries, 545 P6) |
| 2 | DIRTY-NO-CI into the STALLED tier (rebound) | yes | 2 |
| 3 | STALE-AGENDA not stalled (rebound) | yes | 1 (#647 end to end) |
| 4 | `>` to `>=` | row 2 | rows 3, 4 |
| 5 | `in_flight` instead of `heavy_in_flight` | row 3 | row 8 |
| 6 | limit is the literal 1 | row 4 | none |
| 7 | CannotRun prints nothing | row 5 | none |
| 8 | OVER-CAPACITY into the last tier | row 6 | none |
| 9 | `gh_runs` instead of `gh_in_flight` | row 9 | none |

## Commands

| Command | rc | Output |
|---|---|---|
| `python3 scripts/check-stalled-work.py --self-test` | 0 | 264/264 (22.4 s) |
| `python3 scripts/ci-capacity.py --self-test` | 0 | 681/681 |
| `python3 scripts/check-selftest-counts.py --only scripts/check-stalled-work.py` | 0 | 1 of 102 pinned suites verified |
| `python3 scripts/check-fixture-variation.py` | 0 | OK — 2948 parameters, 110 exempt |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS — schedule 7671 of 7680 s (0% to spare); other 3866 of 4080 s |
| `check-shipping-sets.py --map` (scratch clone, old and new `components.json`) | 0 / 0 | 1 gap / 0 gaps |
| `mut.py` (10 changed manifest entries, scratch clone) | — | 10/10 killed by their expected cases |
| `mut2.py` (6 reviewer mutants, scratch clone) | — | 5 survive, 1 killed |
| `anchors.py` (every manifest, scratch clone) | 0 | 7845 anchors, 0 bad |

Probe scripts are in the session scratchpad, `t8r1/` (probe1-4.py, mut.py, mut2.py, anchors.py).

## NOT RUN

- `check-shipping-sets.py --self-test` and `--closure` as a whole: `--closure` is CANNOT RUN in the clone
  (`node_modules/markdown-it` absent; `npm ci` was not run). The 389 pin is covered only by reading its comment and
  by the `--map` gap probe.
- `check-plan-code.py --mutate`, the real harness: the mutations were applied by my own runner (`mut.py`), using the
  same sequential anchor substitution and the same `[FAIL] <name>: got` parse.
- Any live `gh` or GitHub run: forbidden by the brief. `gh_in_flight`'s answers against real GitHub output are
  witnessed only by ci-capacity's own suite.

VERDICT: NOT CONVERGED
