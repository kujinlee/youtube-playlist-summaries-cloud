Reviewed head: 3d96e3c9f43647aa053c05be8048bc0f65bba064

# land-1208 round 2 — Claude half

Subject: the round 1 fold `3d96e3c9` (R1-CX-H1, R1-CX-L1), plus the whole launcher change
`git diff origin/master...HEAD -- .claude/hooks/run-hook.sh scripts/check-run-hook.py scripts/ci-capacity.py`.
I tried to refute each claim. Mutations were applied to a scratch copy made with `git archive HEAD` at
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/revland2/`. The repository was not modified.
Baseline on that copy: `python3 scripts/check-run-hook.py` gave `ok — every world as required — 130 world(s)` in 20 s.

## Findings

### MEDIUM — ALARM829 does not observe the alarm that is ARMED, so the R1-CX-H1 defect can come back with every suite green
`scripts/check-run-hook.py:700` (the shim) and `scripts/check-run-hook.py:1012` (ALARM829).
The perl shim logs `$3`, which is the argument `git_alarmed` passes to perl. It does not log the alarm that perl
sets. So a launcher whose perl line ignores that argument passes ALARM829.

Mutant E, `.claude/hooks/run-hook.sh:116`:
`exec perl -e 'alarm shift; exec @ARGV or exit 127' "$secs" git "$@"`
→ `exec perl -e 'shift; alarm 5; exec @ARGV or exit 127' "$secs" git "$@"`
With this change the registry lookup is armed at 5 s again, which is exactly R1-CX-H1: 5 + 8 > check-idle-stop's 10 s.
- `python3 scripts/check-run-hook.py` → `ok — every world as required — 130 world(s)` (21.6 s). It SURVIVES.
  ALARM829 still logs `1` and `5`. H1SLOW still passes, because the 5 s alarm kills the 20 s `sleep` shim.
- `python3 scripts/ci-capacity.py --self-test --part t11` → `39/39 self-test cases passed`. Row 19 never reads the
  perl line (see the `b1d917b48070` answer below).

The in-self-test mutants n4f, n4g and n4h all change the NAMED VALUE or the routing, so they cannot detect this.
**Fix.** Observe the alarm perl actually sets, still without a clock. One way: a module on `PERL5OPT` (the launcher
unsets only `GIT_*`) that overrides `CORE::GLOBAL::alarm`, logs its argument, and then calls `CORE::alarm`. Add mutant E
to the in-self-test list.

### LOW — row 19's reachable cut ends at the FIRST column-0 `else`, so a reachable call after a nested unindented `else` goes uncounted
`scripts/ci-capacity.py:3425`. `els = text.find("\nelse\n", ci_if)` takes the first column-0 `else` after the routing
`if` and treats it as the routing `else`. Consider this nested block inside the ci-capacity arm:
`if …; then :` / `else` / `  : "$(git_clean -C "$root" status)"` / `fi`. Measured with the module loaded in the
scratch copy, `launcher_git_term` returns `(['5'], 3, 15, None)`: 3 sites, green. The whole-file count that master
used gives 4, which is red. An indented nested `else` IS counted (mutant B measured `(['5'], 4, 20, None)`), so this
needs unidiomatic layout.
**Fix.** Cut at the `else` that pairs with the routing `if` (for example, the first `\nelse\n` after `ci_if` that is
followed by the `dir=$(pwd -P` line), or fail when a column-0 `else`/`fi` appears inside the arm.

### LOW — row 19 counts only two spellings, so one swap plus one addition keeps the count at 3 while the real cost grows
`scripts/ci-capacity.py:3423-3448`. Mutant C made two edits. It changed `bare=$(git_clean -C …` to
`bare=$(git_alarmed 30 -C …`, which is a literal alarm the regex `git_alarmed "\$(\w+)" -C` does not see. It also added
`: "$(git_clean -C "$root" status)"` before `root=$main;;`. With both edits the launcher can spend 5+30+5+5 = 45 s
before a post hook starts, so the worst case is 2 + 9 + 15 + 20 + 45 = 91 s, above 75. Result:
`ci-capacity.py --self-test --part t11` → `39/39 self-test cases passed`. It SURVIVES. A single edit dies, because the
pinned site count of 3 catches it (mutant B: `got … 2 … want … 3`). The row's budget column, however, stayed `[True, True]` even
in mutant B. The budget arithmetic is blind to any git call not spelled `git_clean -C` / `git_alarmed "$NAME" -C`,
including a bare `git -C` and `git_clean` without `-C`.
**Fix (cheap).** Fail the row when the reachable text holds any `git_alarmed`, `git_clean` or `\bgit\b` call that
neither regex accounts for.

### LOW — "a slow machine costs a warning, never a gate" is true only for the project's own worktrees
`.claude/hooks/run-hook.sh:110` (also `:26-28`). In a FOREIGN checkout (a scratch clone, a vendored clone,
`.remember/`), a lookup cut off at 1 s keeps the walked checkout's own copy (`:178-182`). That loses the protection
backlog #829 exists to provide for that hook call. Examples: a scratch clone's own `block-default-branch-push.sh`
runs, and under `.remember/` the push gate is NOT RUN, as it was on master. This is within the stated contract
("never NOT RUN where master runs"). But the 1 s alarm makes the degradation five times as easy to trigger as the
5 s one did. Measured here: `git worktree list --porcelain -z` takes 0.02–0.03 s over 59 worktrees at load 7.75. At
the load of ~230 noted today, 1 s is not far-fetched.
**Fix.** Reword the bound: on a timeout, a foreign checkout falls back to master's behaviour, not backlog #829's.

### LOW (pre-existing, not introduced by this branch) — hook budgets the launcher comment does not cover
See Q1. `ensure-plan-leak-hook.sh` has a 30 s timeout, but `scripts/check-plan-leak.py:97` sets
`GIT_TIMEOUT = 60` for each git call, so its stated worst case is already over budget before the launcher's 1 s.
`compaction-boundary.sh` (20 s) states no total.

## Q1 — Is the hook timeout budget true?
`python3 -c` over `.claude/settings.json`, every launcher entry that has a `timeout`, compared with the bound each
hook states:

| Hook | timeout | stated worst case (source) | + 1 s lookup | verdict |
|---|---|---|---|---|
| check-idle-stop.sh | 10 | 8 s (`scripts/check-idle-stop.py:97`) | 9 | fits |
| compaction-print.sh | 15 | 13.5 s from python start (`scripts/compaction-state.py:127`) | 14.5 | fits; only 0.5 s is left for bash + perl + git + bash + python start-up |
| precompact-snapshot.sh | 15 | 13.5 s from its start (same script) | 14.5 | fits, same 0.5 s margin |
| compaction-boundary.sh | 20 | **UNSTATED**; derived 2 (STDIN_WAIT) + 15 (SNAPSHOT_TIMEOUT, `check-compaction-boundary.py:118-119`) + parse | ≈18 | fits by derivation, not by a statement |
| stalled-work.sh | 30 | DEADLINE_S = half the timeout (`check-stalled-work.py:88-89`) | 16 | fits |
| session-state.sh | 60 | 55 s, `$SECONDS`-based (resets at the launcher's `exec bash`) | 56 | fits |
| ensure-plan-leak-hook.sh | 30 | **60 s per git call** (`check-plan-leak.py:97`) | 61+ | **already over before the lookup** (pre-existing) |
| regen-pages.sh | 180 | per-generator timeouts, no total stated | — | unstated |
| ci-capacity*.sh | 60/75 | do not take the else arm; 3 × 5 s `git_clean` = 15 s; row 19 covers the 75 s post entries | — | the pre-hook (60) and fail-hook (60) have no row that counts the launcher's 15 s (pre-existing) |

Hooks with no `timeout` get the harness default and are not at risk. A usage-pace hook pays 1 s (lookup) + up to
15 s (`git_clean` × 3) and has no timeout set. compaction-boundary.sh fits (≈18 of 20) but states no bound.

## Q2 — Can the 1 s alarm cause a WRONG result rather than a slow one?
For the project's own worktrees, no. The listing is accepted only when its last NUL field is exactly `rc=0`
(`run-hook.sh:178`). An alarm-killed git exits 142, and any partial field runs into the `rc=` marker, so a cut-off
listing can never pass for complete. The fallback is always the walked checkout itself, never `$proj`. A registered
worktree therefore gets its own copy either way, and the project dir itself never does a lookup (`:161`).

Mutant A treated an alarm-killed lookup (`rc=142`) as "not listed", which is the lost design that falls through to
the project. It was KILLED by H1SLOW: `got (0, …/main/…gate829.sh …) want (2, …/wtnew/…gate829.sh …)`.

For a FOREIGN checkout the result is not wrong relative to master, but it is not backlog #829's result either.
See the LOW finding on `:110`.

## Q3 — Does ALARM829 fail without the fix, independent of machine speed? Does `launcher_git_term` refuse Codex's malformed launchers?
- **Speed independence: yes.** ALARM829 compares the logged `$3` values (`["1"]` for the one `worktree list`,
  `["5"]` for everything else) and never reads a clock.
  - Without the fix, git_clean's `5` reaches the lookup, so the case reads `["5"]` and goes red (n4f and n4g cover
    this).
  - BUT the case does not witness the alarm actually armed: mutant E survives (MEDIUM above).
- **Codex's fixtures: yes, all four refuse.** The case at `ci-capacity.py` row 19 (R1-CX-L1) checks four fixtures: the
  renamed `case` marker, the same with the registry call removed, a missing `else`, and the marker placed before the
  `if`. Each returns `(None, None, <message naming the marker>)`. It ran green in `--part t11` (39/39 on HEAD).
- The cut has two other blind spots, shown by the nested-`else` and two-spelling LOWs above.

## Q4 — Two (here five) hand-applied mutations, scratch copy

| # | Mutation | Command | Result |
|---|---|---|---|
| A | `run-hook.sh:178` an alarm-killed lookup (`rc=142`) is treated as unlisted, so the project's copy runs | `check-run-hook.py` | **KILLED** by H1SLOW |
| B | `bare=$(git_alarmed 30 -C …)` (a literal alarm, invisible to row 19) | `ci-capacity.py --self-test --part t11` | **KILLED** by row 19's pinned site count (`2` vs `3`); the budget column stayed `[True, True]` |
| C | B, plus one extra `git_clean -C` before `root=$main;;` (3 sites, 45 s real) | same | **SURVIVED** (39/39) |
| D | perl line `'shift; alarm 30; …'` | `check-run-hook.py` | **KILLED** by H1SLOW and `r3 a git that never answers` (the 30 s alarm outlives the 20 s sleep) |
| E | perl line `'shift; alarm 5; …'` (the R1-CX-H1 defect) | `check-run-hook.py`; `ci-capacity.py --part t11` | **SURVIVED** both (130 worlds ok; 39/39) |

The flagged re-anchored mutants are present on HEAD: m10 at `check-run-hook.py:1271` and g1 at `:1365`.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK b1d917b48070: finding: row 19 now takes the alarm from the `clean_alarm_s=` assignment and never reads the perl line, so a launcher whose perl arms a different alarm (`'shift; alarm 30; exec @ARGV or exit 127' "$secs"`) passes, where master's regex on the perl line found no alarm and failed the row
LOOSENING-CHECK a5a8bd115fd1: finding: the reachable cut ends at the first column-0 `else` after the routing `if`, so a `git_clean -C` after an unindented nested `else` inside the ci-capacity arm is reachable but uncounted (3 sites, green), where master's whole-file count saw 4 and failed the row
LOOSENING-CHECK 8121e685925e: not a loosening
VERDICT: NOT CONVERGED
