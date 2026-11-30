Reviewed head: bda267c93406fae8b7e775796868badadc271535

REVIEW GAP: codex — alternation (round 1 ran both halves; rounds 2+ run one half each, `docs/review-method.md` §0 Q4c; Codex owes round 3).

# Round 2 — `explain-w1-task2` — Claude half (adversarial)

The subject is PR #666 (draft), branch `explain-w1-s2-serve-copy`. It is mainly the r1 fold (`git diff 48ceb650..HEAD`),
with `origin/master..HEAD` also in scope. Codex sits this round out because rounds alternate from round 2.

## What was run (on bda267c9, this worktree)

| Check | Result |
|---|---|
| `python3 scripts/regen-pages.py --self-test` | rc 0, `126/126 self-test cases passed` (25.3 s) |
| `python3 scripts/explainer-serve.py --self-test` | rc 0, `self-test: 360/360 passed` (89.5 s locally, on a loaded machine) |
| `check-explain-wave1.py --run --require closure-brief-compose,refresh-everything-present,get-root` | rc 0. All three required ids are MET. The other ids are NOT MET or NOT RUN, which is expected before Tasks 3+ |
| `check-sweep-growth.py` | rc 0. Growth is 826.8 s against an allowance of 827 s |
| `check-selftest-counts.py --only regen-pages.py explainer-serve.py` | both pinned counts were verified by running them |
| All-manifest anchor resolve (`scripts/mutations/*.json`, globbed) | 7035 edits, each anchor occurs exactly once in its file, 0 bad |
| The 4 new mutations, killed by hand on a `git archive HEAD` copy | all 4 are killed, and each by the case its `expect` names (details below) |

## 1. Lazy load: is any moved name reached before it is bound?

- **AST scan of `scripts/regen-pages.py`.** I checked every module-level statement, default argument, decorator,
  annotation and class base. None loads a name in `MOVED`. The defaults that used to name `_git`, `LOCK_WAIT` and
  `move_serve_copy` now resolve at call time (`regen-pages.py:175,189,210,297-298,327`).
- **Completeness of `MOVED`.** Every free name the runner reads either is defined locally or is a builtin, or it is in
  `MOVED`. The only exception is `__file__`. Every name in `MOVED` is defined at the server's top level. The list is
  complete.
- **Paths that run before `main` binds.**
  - `install_signal_handlers` and `_on_signal` touch no moved name.
  - `--self-test` goes through `_self_test_cases`, which calls `_bind_server()` first. I ran a copy with the real
    `fixture_git.py` and no server. It gives `[FAIL] ⛔ the suite CRASHED`, which is the named red.
  - `regenerable()` now reads `_server()`.
  - The suite's subprocess driver calls `rp._bind_server()` (`:1726`).
- **Behaviour matrix.** I ran a lone copy of the runner at each of three revisions, with the server either missing or
  raising on load:

| | `--help` | bad flag | `--all` | `--hook` |
|---|---|---|---|---|
| origin/master | 0 | 2 | 1, "could not run (…)" | 0, "could not run (…)" |
| 48ceb650 | 1, traceback | 1, traceback | 1, traceback | 1, traceback |
| HEAD | 0 | 2 | **2**, CANNOT RUN carrying the server's error | 0, CANNOT RUN |

HEAD matches the convention the brief states (2 under `--all`/`--page`, 0 under `--hook`). One difference from
origin/master is deliberate: `--all` exits 2, where master exited 1 through the generic handler. The only exit code the
server checks is `!= 0` (`explainer-serve.py:2773`), so nothing depends on 1 versus 2.

**A slow server is the exception.** See MINOR 1.

## 2. New cases: does each go red on 48ceb650 for the reason its name claims?

The matrix row for 48ceb650 shows each claimed reason directly:
- `--help` and a bad flag gave rc 1 with a traceback. That is the reason the first case claims.
- `--all` and `--hook` gave a traceback with no CANNOT RUN line. That is the reason for the second and third cases.

The cases copy the runner by `Path(__file__).resolve()` into an empty `mkdtemp` and run it with `cwd=d`. So they do not
depend on the tree they run in, and the archive-copy kills below confirm it. The scratch parent `regen-lazy-*` is
removed at `:1834`. No `regen-lazy-*` was left in the system temp dir after the runs.

## 3. New mutations

I applied each mutation to its own `git archive HEAD` copy and ran the owning suite.

| # | Mutation | Result | Named `expect` red |
|---|---|---|---|
| 0 | `_COPY_IN_SUITE = False` | 120/125, rc 1 | yes, the `⭐ #627 r2 (Codex M2): EVERY writer…` case, plus 4 others |
| 1 | the guard re-raises | 123/125 | yes |
| 2 | the load moved before `parse_args` | 122/125 | yes, the `--help` case, plus the other two lazy-load cases |
| 3 | `_suite_owns` drops its containment clause | 358/360 | yes, behaviour 4, plus the `#627 r2` fetcher case |

The archive copy is not a git checkout, so the runner suite runs 125 cases there rather than 126. One case is NOT RUN
outside a repository. All four expected names were among the reds.

## 4. Behaviour 4(a)'s "outside" leg

- The leg places its checkout with `mkdtemp(prefix="explainer-762-outside-", dir=os.path.dirname(real_td))`.
- `real_td` is the `fixture-tmp-*` dir that `fixture_git.isolated` makes in the host temp dir. So the leg's checkout is
  a sibling of that dir.
- `_suite_owns` (`explainer-serve.py:2326-2333`) requires `real.startswith(base + os.sep)`, and a sibling cannot
  satisfy that. The leg really is outside the suite's dir, and only the containment clause refuses it: mutation 3 turns
  it red.
- It is removed in a `finally` with `shutil.rmtree(far, ignore_errors=True)`. After both server-suite runs, no
  `explainer-762-outside-*` was left in the host temp dir.

## Findings

**MINOR 1: a stop signal that arrives during the server load is swallowed and reported as "did not load".**
- **Where:** `scripts/regen-pages.py:546-551`.
- **Cause:** the new guard catches `(Exception, SystemExit)`. `_on_signal` (`:469-480`) is installed before `main()`
  (`:1842`), and it raises `SystemExit(128 + signum)`. A SIGTERM from the Refresh timeout, a SIGHUP, or a ^C that lands
  while `_bind_server()` is loading is therefore caught as a failed load.
- **Observed:** I used a server whose module body sleeps 5 s and sent SIGTERM after 2 s.
  - origin/master: rc 143 for both `--all` and `--hook`, with no message.
  - HEAD `--all`: rc 2, `⚠  CANNOT RUN — pages NOT rebuilt: explainer-serve.py did not load (SystemExit: 143)…`
  - HEAD `--hook`: the same line with **rc 0**.
  - So a killed runner says it is healthy (rc 0) under the hook, and it misnames a stop as a load failure.
- **How likely:** the real server loads in about 0.125 s, so the window is narrow. That is why this is MINOR and not
  MAJOR.
- **Fix:** let the signal's exit through. For example:
  - have `_on_signal` raise a private subclass (`class _Stopped(SystemExit)`), and add `except _Stopped: raise` ahead of
    the guard; or
  - narrow the guard to `except (Exception, SystemExit) as exc: if isinstance(exc, SystemExit) and _STOPPING: raise`.

  Add a case that runs a copy beside a slow server, signals it during the load, and expects rc 143 with no
  "did not load" line.

**NIT 1: eight `MOVED` names are bound but never read by the runner.**
- **Where:** `scripts/regen-pages.py:156-160`.
- **Which names:** `GIT_DRAIN`, `GIT_GRACE`, `LOCK_FILE`, `REPO_VARS`, `SERVE_COPY_LOCK_WAIT`, `SHA`,
  `_inside_suite_tmp` and `_stop_git`. They have no `Load` anywhere in the runner. The suite reaches `GIT_GRACE` and
  `GIT_DRAIN` through `_server()` (`:1057-1076`), as it must.
- **Why it matters:** binding them as runner globals invites the very mistake the comment at `:154` warns about. A later
  `GIT_GRACE = 0.5` written in the runner would change the runner's copy, and the server would never see it.
- **Fix:** drop the unread names from `MOVED`, or add a one-line note that they are bound only for external readers.
  There are none: no other script imports this runner as a module.

VERDICT: CONVERGED
