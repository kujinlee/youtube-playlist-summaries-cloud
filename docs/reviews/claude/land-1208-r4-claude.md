Reviewed head: 398873037312c2e3dacd3cdf686c8b7495e8c149

# land-1208 round 4 — Claude half (adversarial)

Subject: `39887303` (Phase 6 rebuild of the launcher checks: ALARM829 in `scripts/check-run-hook.py` and T11 row 19 in
`scripts/ci-capacity.py` read a timer-reading fake git instead of the launcher's text). Worktree
`.claude/worktrees/land-1208`, HEAD `39887303`. Mandate: refute that the rebuild is correct. Round 4 is the cap:
findings below are FILED unless marked BLOCKER.

**Summary.** The rebuild does what it claims for every mutant whose wrong alarm sits on a path a timed world drives:
the r1–r3 bypasses (`CORE::alarm(30)`, heredoc, fork, cleared alarm, Time::HiRes over-arm on macOS) are killed, both
self-tests pass and both hand-applied manifest mutations are killed. It is NOT a correct replacement for master's row 19
on three axes: (1) an unarmed git that does not go through PATH is invisible to every check, and the Phase 6 document
states the opposite; (2) a call on the owner-success (submodule) layout of the ci route is neither counted nor charged,
where master's site count refused it; (3) a clean alarm of 2–4 s passes, where master's row 19 refused anything but 5.
(2) and (3) are loosenings against master on the flagged row-19 lines. None makes the branch worse than master on the
property the launcher protects in the corpus that exists today, so none is a BLOCKER; all are filed.

## Findings

### R4-CL-M1 (MEDIUM) — an unarmed git that bypasses PATH is invisible, and the Phase 6 document says it would be RED

- Where: `scripts/check-run-hook.py:86` (the BOUNDS list omits it); `scripts/check-run-hook.py:1334` (`timed = "PATH" not
  in c.extra` — the fake is reached ONLY through PATH); `docs/reviews/architecture-review-2026-12-08-land-1208-launcher-checks.md:198`
  ("If the launcher ever calls git by an absolute path, the fake is not run and the call count is 0: RED, not green").
- Fixture: `rland4/drive.py cmdp` adds `: "$(command -p git -C "$root" status …)"` before `    root=$main;;` on the
  shared usage/ci route (an UNARMED git, no perl). `drive.py abs` does the same with `/usr/bin/git`.
- Result: full world check `MUTANT cmdp: rc=0` (133 worlds green). Row 19's observation (`drive.py cmdp route`):
  identical to the unmutated launcher — `separate=True [(5 rev-parse),(5 config),(5 rev-parse)] charge 15 faults []`.
- Why the document's claim is false: the call count is 0 only when EVERY call bypasses PATH. One extra bypassing call
  among armed ones leaves the count at its owed value, so `want_calls` is satisfied and nothing reads the extra call.
- Not a BLOCKER: master's text scan was equally blind to a bare `command -p git` (it counted `git_clean -C` sites).
  Fix shape (filed, not prescribed): a world whose PATH-resolved `git` is the fake AND whose `/usr/bin/git`-style
  escapes are caught — e.g. assert the launcher's text holds no `git` token outside `git_alarmed` (a SHAPE check), or run
  the route with a `PATH` that has NO real git so a bypass fails loudly; at minimum state it as bound (8) and correct
  line 198 of the Phase 6 document.

### R4-CL-L1 (LOW, a loosening on the flagged row-19 lines) — a git call on the owner-success layout of the ci route is uncounted and uncharged

- Where: `.claude/hooks/run-hook.sh:229-230` (`elif owner=$(git_clean -C "$common" rev-parse --show-toplevel …)` →
  `main=$owner`); `scripts/check-run-hook.py:866` (`ci_route_calls` builds only the `--separate-git-dir` and ordinary
  layouts); `scripts/ci-capacity.py:8772-8782` (row 19 charges what that one layout logs).
- Fixture: `drive.py owner4` replaces `      main=$owner` with `      main=$owner; : "$(git_clean -C "$owner" status)"` —
  a 4th armed call reached only when the common dir is not `.git` AND git names an owner (a submodule).
- Result: `MUTANT owner4: rc=0` (full world check); row 19's route observation identical to the unmutated launcher
  (charge 15). Master's row 19 over the same text: `sites19 = 4` → `launcher_t = 20 ≠ 15` → RED.
- Bound statement: bound (1) "a path no world drives is not observed" is stated in check-run-hook's docstring
  (`scripts/check-run-hook.py:86`) but NOT in row 19's comment (`ci-capacity.py:8772`), which calls the
  `--separate-git-dir` layout "its worst layout: 3 git calls" — true of the launcher today, but not something row 19
  can observe being true. A reader of row 19 is not told that its 15 s is the worst of the layouts it builds, not of the
  route.

### R4-CL-L2 (LOW, a loosening on the flagged row-19 lines) — a git_clean alarm of 2–4 s passes; master refused anything but 5

- Where: `scripts/check-run-hook.py:772` (`CLEAN_FLOOR = 2`), `:814` (`call_faults`: `1 ≤ read ≤ CLEAN_S`);
  `scripts/ci-capacity.py:8782` (`call_charge` charges the BOUND, 5 s, whatever was read).
- Fixture: `drive.py clean2` / `clean3` set `clean_alarm_s=2` / `3`.
- Result: `MUTANT clean2: rc=0` (full world check). Route: reads `[(2…),(2…),(2…)]` (clean3: 3s), faults `[]`, charge 15
  → row 19 green. Master's row 19: `alarm19 = ['2']` → `launcher_t = 6 ≠ 15` → RED.
- Why it matters (it is not merely "shorter is safer"): a clean call killed by its alarm ends the ci route in
  `usage_not_run`, which for a ci-capacity hook is `exit 1` with "CI capacity is NOT being checked"
  (`run-hook.sh:85`), i.e. NON-blocking. A 2 s alarm on a loaded machine turns a slow-but-healthy `rev-parse` into a
  capacity gate that silently does not run. The floor of 2 was chosen to tolerate load lowering a 5 s READING; it also
  admits a 2 s ARMING, and the two cannot be told apart from one reading. n4h (armed 1 s) is the only floor mutant.
- Not a BLOCKER: no launcher today arms below 5; the risk is a future edit the check would wave through.

### R4-CL-L3 (LOW) — on Linux (CI) a sub-second over-arm passes; the kill is macOS-only

- Where: `scripts/check-run-hook.py:814` (`1 ≤ read ≤ bound`, integer seconds from `alarm(0)`).
- Fixture: `drive.py hires14` arms with `Time::HiRes::alarm($s+0.4)` (registry 1.4 s, clean 5.4 s).
- Result on this Mac: `MUTANT hires14: rc=1` — killed (macOS `alarm()` rounds the remainder UP: reads 2 and 6).
- On Linux: NOT run here (no Linux host). Inferred from the Phase 6 document's own Linux measurement
  (`armed 5, read 0.7 s late -> 4`, i.e. round-to-nearest): 1.4 → 1 and 5.4 → 5, both inside the bound, so the same
  mutant would be GREEN in CI, where the self-test is the gate. The over-arm is < 0.5 s per call (≤ 1.5 s per route),
  hence LOW. Not stated among the bounds.

### Probed and killed (no finding)

| Mutant (fixture) | What it does | Result |
|---|---|---|
| `forkparent` | perl arms, forks, the CHILD execs git (fork clears the alarm) | `rc=1`, 88 worlds red (reads 0) — killed |
| `cleared` | `alarm shift; alarm 0; exec` | `rc=1`, 90 worlds red — killed |
| `forkrearm` (control) | fork, the child re-arms the right alarm | `rc=1`, 2 worlds red — not a pure control: my parent perl exits `$?>>8` (0) when the child is killed, so the two never-answering cases (r3, #829 r1 fold) see a timeout as success. The sleeping witnesses catch it; the timer reading alone would not |
| `presleep` | arms 9, sleeps 4 in perl, execs git (git reads 5; the launcher spends 9) | `rc=1`, 55 worlds red (the fake read 9 s on this Mac: perl's `sleep` does not consume the pending alarm the way I assumed) — killed here; bound (3) covers the Linux case where it might read 5 |
| `hires14` | Time::HiRes +0.4 s | killed on macOS (see L3) |
| `failpath` | an unarmed `command -p git` only in the registry-FAILURE branch | `rc=0` — survives; that branch runs only in worlds that name their own PATH (`fakebin-fail` & co.), which are untimed (`check-run-hook.py:1334`). Bound (1) covers it in substance; it is the same hole as M1. |

Env-var / `BASH_ENV` re-arm and git aliases: not separately fixtured. `git_alarmed` unsets every exported `GIT_*` name
before exec (`run-hook.sh:116-120`), and `BASH_ENV` affects the hook's bash after the git calls, not the timer git
inherits; a git alias does not change what process inherits the alarm. The fake logs the inherited timer, so any of
these that leaves the timer wrong is seen exactly as `cleared`/`forkparent` are.

## Flakiness

- One 4-copy concurrent run of the 133-world check: all four `rc=0` in 27 s, 0 `[FAIL]`, 0 `CANNOT RUN`. One run on one Mac; it bounds nothing about a loaded Linux runner.

- Below-floor in all 3 runs on a loaded Linux runner: a 5 s alarm read below 2 needs > 3 s between perl's `alarm` and
  the fake's `alarm(0)` (two execs and a perl start), three times in a row. Plausible only under extreme load; the
  consequence is RED (`low_reads`), not a silent pass, so it fails closed.
- Slow first exec vs the 1 s registry bound: the bound is an upper bound and load only lowers a reading. Linux `alarm()` returns 1 for any pending remainder under 1 s (it reads 0 only once the alarm has fired), so a slow exec cannot give a false red on the registry call. Reasoned from the kernel's `alarm_setitimer`, not run on Linux.

## Fail-open paths

- No perl: CANNOT RUN (covered by the self-test; bound (6)).
- Unreadable or empty log: `read_calls` returns `[]`; a world that owes calls re-runs and is CANNOT RUN (exit 2); a world
  that owes none passes on zero calls — that is bound (1) again: only `want_calls` worlds prove the fake ran.
- Fake never executed at all: `timer_fake_fault` (the manifest entry "the timer fake's own check never reports a fake
  that logs nothing") — killed per the self-test.
- Row 19: `ci_route_calls` returning None or raising → `faults19` non-empty → row red (`ci-capacity.py:8778-8790`).

## Commands run

```
$ python3 scripts/check-run-hook.py --self-test          # in the land-1208 worktree
256/256 passed  rc=0  real 2m22s
$ python3 scripts/ci-capacity.py --self-test --part t11
38/38 passed  rc=0  (24.5 s); row 19 true

# full world check over each launcher mutant (rland4/drive.py <name>; crh.main([], launcher=<scratch copy>))
none 23s MUTANT none: rc=0
owner4 21s MUTANT owner4: rc=0
clean2 19s MUTANT clean2: rc=0
cmdp 22s MUTANT cmdp: rc=0
failpath 21s MUTANT failpath: rc=0
hires14 23s MUTANT hires14: rc=1
presleep 486s MUTANT presleep: rc=1
forkparent 56s MUTANT forkparent: rc=1
forkrearm 20s MUTANT forkrearm: rc=1
cleared 55s MUTANT cleared: rc=1

# load test: 4 concurrent copies of `python3 scripts/check-run-hook.py` (no self-test running)
copy1..copy4 rc=0 27s fails=0 cannot=0 (each)

# row 19's observation over mutants (drive.py <name> route): (secs, subcommand) per call
none   sep [(5 rev-parse),(5 config),(5 rev-parse)] charge 15 ; plain 2 calls charge 10
owner4 identical to none
clean3 reads 3 each, faults [] charge 15 ; clean2 reads 2 each, faults [] charge 15
cmdp, abs  identical to none

# master's row-19 text read over the same mutants
none   alarm19=['5'] sites19=3 -> 15  pass
owner4 sites19=4 -> 20  FAIL
alarm3 alarm19=['3'] -> 9  FAIL

# two manifest mutations (scripts/mutations/ci-capacity.json), hand-applied to a scratch copy outside the repo
m0 "row 19 observes an ORDINARY checkout (2 calls)"  -> t11 rc=1, row 19 FAIL (got charge 10, want 15)  KILLED
m1 "the launcher is charged its single longest call (max)" -> t11 rc=1, row 19 FAIL (got 5, want 15)  KILLED

# exported-project fixture (rland4/exported.sh) for c07b04ed90c7
master, cwd outside any checkout: usage NOT RUN JSON, rc 0 (nothing ran)
master, cwd in a foreign checkout: the FOREIGN checkout's usage hook ran
branch, both cwds: the exported project's own usage hook ran, rc 0
```

c07b04ed90c7 decided: master's usage NOT RUN exits 0 ("unknown is not a stop"), so it stopped nothing; the branch runs a
gate whose verdict can only add a stop, and the copy it runs is the one under `CLAUDE_PROJECT_DIR`, which every
non-usage hook already ran on master. Where the cwd was a foreign checkout master ran the FOREIGN copy — the branch is
stricter there.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 310f0d015957: not a loosening
LOOSENING-CHECK 086521c531df: not a loosening
LOOSENING-CHECK c07b04ed90c7: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK 0f42de057223: not a loosening
LOOSENING-CHECK dc1aae130f8d: not a loosening
LOOSENING-CHECK 817c64551d3b: not a loosening
LOOSENING-CHECK 8215ba5b60e7: not a loosening
LOOSENING-CHECK b1d917b48070: finding: row 19 now passes a launcher whose git_clean alarm is 2-4 s (reads 2-4, charged 5) where master's alarm19 == ['5'] refused it; a short alarm makes a slow git end the ci route in a non-blocking NOT RUN (R4-CL-L2)
LOOSENING-CHECK a5a8bd115fd1: finding: a git_clean call reached only on the owner-success (submodule) layout of the ci route is uncounted, where master's site count (4 != 3) refused it (R4-CL-L1)
LOOSENING-CHECK 8121e685925e: finding: the launcher term charges only the calls of the --separate-git-dir layout, so a call on an undriven layout is charged 0 s where master charged every git_clean site 5 s (R4-CL-L1)
VERDICT: NOT CONVERGED
