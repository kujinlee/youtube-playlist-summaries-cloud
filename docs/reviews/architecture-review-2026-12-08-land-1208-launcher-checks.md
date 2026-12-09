# Architecture review (Phase 6) — the two checks that read the hook launcher's text (land-1208)

Convened 2026-12-08 by `docs/reviews/coordinator/land-1208-r3-coordinator.md` (THRASHING, armed). Subject: branch
`land-1208` at `55f2394a`, the launcher `.claude/hooks/run-hook.sh` and the two checks that judge it:

- **ALARM829** in `scripts/check-run-hook.py` — the alarm each launcher git call is armed with;
- **row 19** in `scripts/ci-capacity.py` (`launcher_git_term`, `routing_else`) — the ci-capacity route's worst-case
  git time, as alarm seconds × call sites.

Everything below was RUN on this Mac (12 cores, macOS, load average 4–10 unless a row says otherwise) with a scratch
prototype outside the repository, against temporary git repositories and scratch copies of the launcher. One check
was repeated on Linux (`ubuntu:24.04` in Docker, no network). Nothing in the repository was changed except this
document. No code was pushed and GitHub was not contacted.

## Verdict — REDESIGN both checks onto one observation; the hypothesis stands, with a cheaper mechanism

1. **The hypothesis was not refuted.** Judging the launcher by what it does kills every fixture of rounds 1–3, all
   nine of them, with no reading of the launcher's text (table under *Measurement 1*).
2. **The mechanism in the hypothesis (a sleeping fake, timed) is the wrong one to build on.** It costs 16.7 s per
   evaluation, its noisy side is the side the assertion is about (an upper bound on a wall-clock time), and at load
   average 71 it lost the 1 s call outright.
3. **Recommended mechanism: the fake `git` reads the timer it was started with.** The launcher arms an alarm in perl
   and then `exec`s git, and a pending alarm survives `exec`. So a fake `git`, first on PATH, is handed the very
   timer the launcher armed and can read it with perl's builtin `alarm(0)`. It then answers as the real git. It
   never sleeps. One evaluation costs 0.39 s, and the reading can never be HIGHER than what was armed, on a machine
   at any load.
4. **Keep one sleeping witness per alarm, on the unmutated launcher only.** The timer reading says what WOULD kill
   the call. This review's own attempt to refute it found a launcher that arms 5 s and is never killed
   (`trap '' ALRM`). The fake must also report an ignored or blocked SIGALRM as "not armed", and the suite's two
   existing never-answering cases (`H1SLOW`, and "r3 a git that never answers") stay as the proof that an armed
   timer really ends the call.
5. **Row 19 stops scanning shell.** Its launcher term becomes the sum of the timers read on the ci-capacity route in
   the world that makes the most calls (three calls, 5 + 5 + 5 = 15 s). About 120 lines of shell-structure matching
   and four mutation entries are deleted.
6. **Loosening id `c07b04ed90c7`: not a loosening.** Fixture under *The `c07b04ed90c7` answer*.

## Arming evidence

Two components, each with two consecutive rounds whose finding was caused by the previous round's own fix
(`docs/review-method.md` → *The arming condition — full account*):

| Component | Round 1 fold | Round 2 finding (from that fold) | Round 2 fold | Round 3 finding (from that fold) |
|---|---|---|---|---|
| ALARM829 | a PATH shim logs the seconds handed to perl | R2-CL-M1: it reads the argument, not the alarm (`shift; alarm 5` passes) | a `PERL5OPT` module overrides `CORE::GLOBAL::alarm` | R3-CX-M1: `CORE::alarm(30)` goes round the override |
| row 19 | count only the text before the first column-0 `else` | R2-CL-L1: a nested unindented `else` ends the cut early | match `if`/`fi` by nesting depth | R3-CX-L1: a here-document's `else` and `fi` end the scan early |

Both lines have the same root. Each fold moved a reading of the launcher's TEXT one step nearer to its behaviour (the
perl argument, then the perl call, then shell structure), and each review found the next place the two differ. A
third fold in the same style would parse here-documents and `CORE::` calls, and the next round would find the form
after that. R2-CL-L2 (filed, not fixed) is the same class from the other side: row 19 counts two spellings of a call
and not what a call costs.

## Measurement 1 — does the behavioural form kill every fixture so far?

Command: `python3 probe.py timers` (scratch prototype; the fake is printed under *The fake*). Each fixture is the
branch's launcher with one edit. Three launcher runs per fixture, with the fake first on PATH:

- **registry**: an ordinary hook, cwd in a registered worktree of the project;
- **ci**: `ci-capacity-post.sh`, the project a `--separate-git-dir` checkout (the layout that makes three calls);
- **usage**: a usage-pace hook, cwd in a registered worktree.

The assertion: registry = exactly one call, `worktree list`, armed in (0, 1]; ci = exactly three calls, each armed in
(0, 5]; usage = three calls, the first in (0, 1], the others in (0, 5]. The numbers are the seconds left on the timer
when the fake started.

| Fixture | registry | ci route | ci worst case | Verdict |
|---|---|---|---|---|
| control (the branch's launcher) | 0.58–0.99 | 4.99, 4.99, 4.99 | 15 s | GREEN |
| R1-CX-H1 `registry_alarm_s=5` | 4.99 | 4.99 ×3 | 15 s | RED |
| R1-CX-H1 the lookup goes through `git_clean` | 4.99 | 4.99 ×3 | 15 s | RED |
| R2-CL-M1 perl `shift; alarm 5` | 4.99 | 4.99 ×3 | 15 s | RED |
| R2-CL-M1 perl `shift; alarm 30` | 29.99 | 29.99 ×3 | 90 s | RED |
| R3-CX-M1 `alarm shift; CORE::alarm(30)` | 29.99 | 29.99 ×3 | 90 s | RED |
| R3-CX-L1 here-document, then a reachable extra call | 0.99 | 4.99 ×4 | 20 s | RED (four calls) |
| R2-CL-L1 nested unindented `else` holding a call | 0.99 | 4.99 ×4 | 20 s | RED (four calls) |
| R2-CL-L2 `git_alarmed 30` plus one extra call | 0.99 | 4.99, 29.99, 4.99, 4.99 | 45 s | RED |
| extra: no alarm at all | 0 | 0 ×3 | unbounded | RED |
| extra: perl forks git (`system`) instead of `exec` | 0 | 0 ×3 | unbounded | RED |
| extra: a bare `git` call with no wrapper | 0.99 | 4.99 ×3, then 0 | unbounded | RED |
| extra: a call added in the routing `else` arm | 4.99, 0.99 (two calls) | 4.99 ×3 | 15 s | ci GREEN, registry RED |

Total: 5.10 s for the 13 fixtures (39 launcher runs), so 0.39 s per fixture.

The last row is the one row 19's text scan had to reason about (loosening id `a5a8bd115fd1`): a call in the `else`
arm cannot run for a `ci-capacity*` name. The behavioural form gets that for free (the ci route still makes three
calls), and it charges the call to the route that does run it, where it spends an ordinary hook's timeout.

**The sleeping form over the same fixtures** (`python3 probe.py sleep <seconds>`; the k-th call never answers, and
its lifetime is the time until the launcher's next logged event):

| Fixture, sleeper length | registry lifetime | ci call lifetimes | wall |
|---|---|---|---|
| control, 30 s | 1.03 | 5.01, 5.02, 5.02 | 16.7 s |
| control, 8 s | 1.03 | 5.01, 5.03, 5.03 | 16.7 s |
| R3-CX-M1 `CORE::alarm(30)`, 8 s | 8.03 | 8.01, 8.03, 8.03 | 32.5 s |
| R3-CX-L1 here-document, 8 s | 1.03 | 5.02, 5.01, 5.03, 5.02 | 21.6 s |
| R2-CL-L2 `git_alarmed 30` + extra call, 8 s | 1.02 | 5.00, 8.03, 5.02, 5.02 | 24.6 s |
| R2-CL-M1 `shift; alarm 5`, 8 s | 5.03 | 5.01, 5.02, 5.02 | 20.5 s |
| control, 8 s, at load average 71 | **not observed** | 5.01, 5.05, 5.04 | 16.9 s |

It kills the same fixtures. Both forms agree on every number (a timer read of 4.99 is a lifetime of 5.01–5.05), which
is the cross-check that the timer reading means what it claims.

## Measurement 2 — cost and timing noise

**Why the sleeping form needs one launcher run per call.** On the ci-capacity and usage routes a git call that is
killed makes the launcher print NOT RUN and exit. A fake that sleeps on every call therefore shows only the FIRST
call. Reaching the second and third needs the earlier calls to answer, so the route is run three times.

| | timer-reading fake | sleeping fake |
|---|---|---|
| One evaluation (registry + ci route) | 0.39 s | 16.7 s (1 + 5 + 5 + 5 s of waiting) |
| An evaluation of a mutant that lengthens an alarm | 0.39 s | 20.5–32.5 s with an 8 s sleeper |
| Sleeping git calls per evaluation | 0 | 4 |
| The side noise acts on | the reading can only be LOWER than armed | the lifetime can only be LONGER than armed |
| The side the assertion needs | an upper bound (`≤ 1 s`, `≤ 5 s`) | an upper bound |

Where the cost lands (counts read from the branch): `check-run-hook.py --self-test` takes 117 s today (242 cases).
It applies 68 launcher mutants in-process, each re-running only the cases it names, and 5 of them name ALARM829.
`scripts/mutations/check-run-hook.json` has 54 entries, and the sweep re-runs the whole self-test for each.

- **Sleeping form, derived from the measured rows above (not itself run in the suite):** one base evaluation, the 5
  existing mutants and about 4 new ones (the `CORE::alarm` bypass, the here-document, the extra call, `git_alarmed
  30`) come to roughly 16.7 + 5 × 20.5 + 32.5 + 21.6 + 24.6 + 20.5 ≈ 220 s added to a 117 s self-test. Across 54
  sweep entries that is about 3.3 hours of added shard time per full sweep.
- **Timer form, derived the same way:** 10 evaluations × 0.39 s ≈ 4 s added per self-test.

**Could the sleeper be short, with margins?** The sleeper's length does not set the cost. A healthy call is killed at
its alarm (1.03 s, 5.01–5.05 s), whether the sleeper is 8 s or 30 s. The length only caps what a mutant costs, and it
must be clearly longer than the bound to tell "killed at 5 s" from "the sleeper ended": 8 s is the shortest that
separates 5 s from 8 s with a 2 s margin. So yes, bounds such as registry < 3 s and clean in [4.5, 7.5) would hold on
a loaded runner, at 16.7 s per evaluation. The problem is the next row.

**Timer-read noise** (`python3 probe.py noise <n>`; armed value minus the value read):

| Condition | Reads | min | median | max |
|---|---|---|---|---|
| idle, 5 s calls | 300 | 8.8 ms | 10.2 ms | 18.2 ms |
| idle, 1 s calls | 100 | 8.9 ms | 10.1 ms | 259.5 ms |
| 64 busy processes (load average 85), 5 s calls | 180 | 15.3 ms | 16.3 ms | 22.5 ms |
| 64 busy processes, 1 s calls | 60 | 15.5 ms | 16.3 ms | 945.7 ms |

The two large maxima are the FIRST execution of a newly written fake file. Four consecutive registry reads of a new
fake gave 413, 13, 15 and 16 ms. macOS checks a new executable once.

**The one real flake, and it hits both forms.** A fake whose first start takes longer than 1 s is killed by the 1 s
alarm before it can log. Measured: 946 ms at load 85 (it just made it), and "not observed" in the sleeping run at
load 71 (it did not). The rebuild must:
- run each fake once before any case (the suite already does this for `fakebin-*` with `--version`);
- treat a MISSING call as "re-run, up to three times, then CANNOT RUN", never as a pass and never as a count of zero;
- treat a reading ABOVE the bound as red at once. No load can raise a reading, so that side needs no retry.

**Linux.** perl's builtin `alarm(0)` in the exec'd process, `ubuntu:24.04` with only `perl-base`:

```
armed 1 -> alarm(0) reads 1        armed 5 -> alarm(0) reads 5        armed 30 -> alarm(0) reads 30
CORE::alarm(30) bypass -> 30       fork via system -> 0               no alarm -> 0
armed 5, read 0.7 s late -> 4      armed 1, read 0.7 s late -> 1
```

macOS gave the same, except `armed 5, read 0.7 s late -> 5` (it rounds up; Linux rounds to nearest). So the assertion
is `1 ≤ read ≤ bound`, never `read == bound`. `Time::HiRes` is NOT in `perl-base` on that image, so the fake must use
the builtin `alarm(0)` and `POSIX` (which is there), not `getitimer`.

## Measurement 3 — what the behavioural form cannot see

Each is a bound to state in the check's docstring.

1. **A path no world drives.** Measured: a 30 s call gated on a file (`[ -e "$root/.rare-state" ] && git_alarmed 30
   …`) is GREEN in a world without the file and RED (`4.99, 4.99, 4.99, 29.99`) in a world with it. The text scan
   counted such a call. This is the one thing given up, and it is why the route must be driven over many worlds:
   - calls made per route, measured: ci route 2 in an ordinary checkout, 3 with `--separate-git-dir`; usage route 2
     from the project dir, 3 from a registered worktree; ordinary hook 0 from the project dir or an exported project,
     1 from a registered worktree;
   - the existing corpus, run under the fake (`check-run-hook.py`, 130 worlds, 27 s): 155 armed launcher calls, 48 of
     them `worktree list` at 1 s and 107 (`rev-parse`, `config --bool`) at 5 s, none at any other value and none with
     SIGALRM ignored. So the invariant can be asserted over the whole corpus, not one case.
2. **The fake stands in for git.** What the real git does with the timer after `exec` is not observed. Lead, not
   measured: git's progress meter arms `ITIMER_REAL` itself for commands that show progress, which would replace the
   launcher's alarm. The launcher's three subcommands are not known to do so.
3. **Time the launcher spends outside git.** Neither form bounds it: a slow `cd`, `pwd -P` on a hung mount, or a
   pipe held open. Row 19's launcher term is git alarms only.
4. **A kill that is not a timer in the git process.** A sibling watchdog or a `timeout` wrapper reads as 0, so the
   case goes RED. The check fails closed and would need rework if the launcher's mechanism changed.
5. **A signal the process will not die from.** Measured on the first version of the fake: `trap '' ALRM` in the
   launcher gives timers of 0.96 and 4.99 (GREEN) while an 8 s sleeper lives its full 8 s. With the fake reading the
   signal's disposition and mask, the same launcher reads 0 everywhere (RED). The sleeping witnesses cover the rest.

## Measurement 4 — can a fake git be injected at all?

Yes, and nothing new is needed. `grep -n PATH .claude/hooks/run-hook.sh` finds no line: the launcher never sets or
resets PATH. `git_alarmed` unsets only the exported `GIT_*` names and then runs `perl` and `git` by PATH lookup. The
suite already injects four fakes this way (`fakebin-fail`, `-projfail`, `-walkfail`, `-record`) and a slow one.

- The fake's own settings must not be named `GIT_*` (they would be unset) and must be in the suite's `ENV_ALLOW`, or
  be written into the fake file. This review's first corpus run logged nothing because its log variable was not in
  `ENV_ALLOW`.
- If the launcher ever calls git by an absolute path, the fake is not run and the call count is 0: RED, not green.
  ⚠ **Corrected 2026-12-08 (round 4, R4-CL-M1):** true only when EVERY call bypasses PATH. A bypassing call that
  REPLACES an armed one drops the count, so it is red; one ADDED beside the armed calls (`command -p git`, `/usr/bin/git`)
  leaves the count at its owed value and is never read — green. That bound is stated in both checks' docstrings
  (`scripts/check-run-hook.py`, bound (7); `scripts/ci-capacity.py`, `row19_launcher_term`) and the finding is filed.

## The recommendation

**One fake, one invariant, two consumers.**

1. **Extend `fakebin-record`** (it already records each call and then answers as git) into the timer-reading fake:
   one line per call holding the seconds armed, whether SIGALRM is ignored or blocked, and the arguments.
2. **ALARM829 becomes the invariant read from that log:** every git call the launcher makes is armed; `worktree
   list` at no more than `registry_alarm_s`; every other call at no more than `clean_alarm_s`; with the call count
   the route owes. Assert it in the ALARM829 world, and as a standing invariant in every case that runs under the
   recording fake.
3. **Row 19 reads the same log.** A small shared module (for example `scripts/launcher_probe.py`: build the fake,
   run the launcher, return the calls) is used by both self-tests. Row 19 builds one `--separate-git-dir` project,
   runs `ci-capacity-post.sh` through the real launcher, and takes `sum(read)` as the launcher term: it pins three
   calls and 15 s. That also closes R2-CL-L2, since each call is charged what it is armed with, however it is
   spelled.
4. **Keep the two never-answering cases as they are.** They are the behavioural proof that an armed alarm ends the
   call; mutants of the "armed but not killed" kind name them.

**Pre-committed retreat.** If a later round shows a launcher whose git call outlives a timer that the fake read as
armed, unignored and unblocked, the per-call reading moves to the sleeping form for the UNMUTATED launcher only
(16.7 s once per run), and the timer reading stays for mutants. A finding of the form "this path is not driven" is
answered by adding a world. Neither answer reads the launcher's text again.

## What code gets deleted

- `scripts/check-run-hook.py`: `ALARM_MODULE`, `alarm_recorder`, `alarm_recorder_fault`, `alarms_called`, the
  recorder set-up in the world builder (the `PERL5OPT` block), the recorder's own self-check case ("R2-CL-M1 the
  alarm recorder records the alarm perl ARMS…"), and the `alarmenv` path entries. The `alarm_log` / `want_alarms`
  fields of `Case` are replaced by the call log's.
- `scripts/ci-capacity.py`: `routing_else`, `launcher_git_term`, `_SH_STRING`, `_SH_COMMENT`, `_SH_IF_WORD`,
  `LAUNCHER_CI_IF`, `LAUNCHER_ELSE`, `LAUNCHER_CASE`, `LAUNCHER_GIT_CLEAN` (35 references), and the two fixture cases
  "T11 row 19 (land-1208 r1 R1-CX-L1)" and "T11 row 19 (land-1208 r2 R2-CL-L1)".
- `scripts/mutations/check-run-hook.json`: the two round-2 entries ("ALARM829 runs without the alarm recorder", "the
  recorder's own check never reports a recorder that records nothing").
- `scripts/mutations/ci-capacity.json`: the four entries on the cut (two R1-CX-L1, two R2-CL-L1).

## The cases and mutations the rebuild needs

**Cases.**
1. ALARM829, rebuilt: registry route = one call, `worktree list`, `1 ≤ read ≤ 1`; usage route = that call plus
   backlog #513's, each `1 ≤ read ≤ 5`.
2. The ci-capacity route in the three-call world: exactly three calls, each `1 ≤ read ≤ 5`, sum 15.
3. The ci-capacity route in an ordinary checkout: exactly two calls (so the three-call world is known to be the
   larger one, and a change in which layout is worst is seen).
4. Row 19: the launcher term is the sum from case 2's measurement, and the row's expected tuple pins `(3 calls,
   15 s)`.
5. The fake's own check, replacing the recorder's: perl arms 3 s and `exec`s the fake, which must report 3 (and 0
   with SIGALRM ignored). A fake that cannot report is CANNOT RUN. A missing perl is CANNOT RUN.
6. A missing call after three runs is CANNOT RUN, shown by a fixture fake that never logs.

**Launcher mutants (the in-process `MUTANTS` list; a manifest entry can only mutate a `.py` file).** Keep n4f, n4g,
n4h, n4i, n4j. Add:
- `alarm shift; CORE::alarm(30); exec …` (R3-CX-M1);
- no alarm (`shift; exec …`), and perl forking git with `system`;
- the here-document with a reachable extra `git_clean` call in the ci-capacity arm (R3-CX-L1), killed by case 2;
- the nested unindented `else` with a call (R2-CL-L1), killed by case 2;
- `bare=$(git_alarmed 30 -C …)` plus one extra call (R2-CL-L2), killed by cases 2 and 4;
- a bare `git -C` call with no wrapper, killed by case 2;
- `trap '' ALRM` at the top, killed by the fake's disposition reading AND by `H1SLOW`.

**Manifest entries (Python side).** The invariant is not compared (the log is read and dropped); the bound for
`worktree list` is taken as `clean_alarm_s`; an ignored SIGALRM is not reported as unarmed; a missing call is counted
as zero calls instead of CANNOT RUN; row 19's launcher term is a constant instead of the measured sum.

## The `c07b04ed90c7` answer — not a loosening

The flagged line is master's `.claude/hooks/run-hook.sh:125`, `case $name in`, which the branch changes to
`case ${exported:+exported-}$name in` (now line 214). Codex's fact is right: an exported project (an absolute
`CLAUDE_PROJECT_DIR` with no `.git`) now runs its own usage-pace hook where master printed NOT RUN. Whether that
loosens anything depends on what master's refusal stopped. Fixture (`python3 q5.py`: master's launcher and the
branch's, real git, a probe hook that exits 7):

| World | Hook | master | branch |
|---|---|---|---|
| cwd in the exported project | usage-pace | **rc 0**, nothing ran, fixed JSON "usage pace NOT RUN" | **rc 7**, the exported project's copy ran |
| cwd outside any checkout | usage-pace | rc 0, nothing ran, the same JSON | rc 7, the exported project's copy ran |
| cwd in an unrelated repository with its OWN usage hook | usage-pace | rc 7, the **unrelated repository's** copy ran | rc 7, the **project's** copy ran |
| cwd in the exported project | ordinary gate | rc 7, the project's copy | rc 7, the project's copy |
| cwd in an unrelated repository | ordinary gate | rc 7, the **unrelated repository's** copy ran | rc 7, the **project's** copy ran |
| the REAL `usage-pace-prompt.sh`, cwd in the exported project | usage-pace | rc 0, the launcher's NOT RUN JSON | rc 0, the hook's own CANNOT RUN JSON (`origin/master:scripts/check-usage-pace.py could not be read`) |

- Master's NOT RUN for a usage hook exits 0: it lets the session's action through with a warning. It refused to RUN
  a hook; it did not refuse anything the session did. The branch runs the hook, whose verdict can stop the action
  (rc 7 here). Nothing that master stopped is let through.
- The copy that runs is the one under `CLAUDE_PROJECT_DIR`, the same directory the launcher itself is read from
  (the launcher's stated limit L2). No copy from the cwd gains trust. In rows 3 and 5 the branch is stricter: master
  ran an unrelated repository's copy.
- With the project's real usage hooks the session sees the same thing on both (a fixed "cannot run" JSON, exit 0),
  because `usage-pace-run.sh` needs git to load the guard from `origin/master`.
- The one thing that changes hands: the warning now comes from the exported project's hook, not from the launcher.
  A hand-made exported copy whose usage hook was a silent stub would lose the warning. That is trust in
  `CLAUDE_PROJECT_DIR`, which every other hook already has.

LOOSENING-CHECK `c07b04ed90c7`: not a loosening — stricter. (A review half must still record this; a Phase 6
document's answer is not a half's.)

## What we decided in this work that is not written down

1. **Row 19 treats the launcher's time as git alarms and nothing else.** No statement says the launcher's other work
   is taken as zero. It should be a stated bound of the row.
2. **The ci-capacity pre-hook and fail-hook (60 s each) have no row that counts the launcher's 15 s.** Round 2's
   budget table noted it as pre-existing; nothing files it. With the shared measurement it is one more consumer.
3. **Which layout is the worst case.** Three calls happen only when the common directory is not named `.git`. In
   this project's own layout the route makes two calls (10 s). Row 19 budgets the three-call layout; that choice is
   in no comment.
4. **The alarm protects only where SIGALRM is not ignored on entry.** An ignored signal is inherited through `exec`.
   If the harness ever started hooks that way, no launcher git call would be bounded. It belongs among the
   launcher's stated limits (after L8).
5. **What "loosening" means for a hook that reports NOT RUN with exit 0.** The two reviewers answered `c07b04ed90c7`
   differently because one read "a different path runs" and the other read "something refused is let through". The
   definition the gate intends is the second; it is not written where the reviewers' prompt takes it from.
6. **A missing observation is CANNOT RUN, a high reading is red.** The asymmetry (no load can raise a reading; load
   can lose one) is the reason the timer form is safe on CI. It must be written in the check, or a later fold will
   "fix a flake" by widening the bound.

Items 2 and 4 are new work and should go to the backlog and the roadmap when this review is folded. Items 1, 3, 5
and 6 are sentences owed by the rebuild.

## The fake (load-bearing; the scratch prototype is not kept)

```perl
#!/usr/bin/perl
use POSIX qw(sigprocmask SIG_BLOCK SIGALRM);
my $left = alarm(0); alarm($left) if $left;                    # read the timer the launcher armed, and put it back
my $old = POSIX::SigSet->new; sigprocmask(SIG_BLOCK, POSIX::SigSet->new, $old);
$left = 0 if ($SIG{ALRM} // '') eq 'IGNORE' or $old->ismember(SIGALRM);   # armed but harmless reads as not armed
open(my $fh, '>>', LOG_PATH) or exit 99; print $fh "$left\t@ARGV\n"; close $fh;
exec REAL_GIT, @ARGV;
```

`LOG_PATH` and `REAL_GIT` are written into the file by the world builder.

## Bounds of this review

- The timer form was measured in a prototype with three worlds of its own, and over the suite's 130 worlds only as a
  tally of armed values. The standing invariant over every case was not built.
- Suite and sweep costs for both forms are arithmetic over measured per-evaluation times, not runs of a rebuilt suite.
- Linux was checked for the timer reading only (`alarm(0)` after `exec`), in a container on this Mac, not on a
  GitHub runner. The noise figures are macOS figures.
- `ci-capacity.py --self-test --part t11` was not re-run here; its counts are Codex's round-3 figures.
- The claim about git's progress meter (Measurement 3, item 2) is a lead from knowledge of git, not a measurement.
