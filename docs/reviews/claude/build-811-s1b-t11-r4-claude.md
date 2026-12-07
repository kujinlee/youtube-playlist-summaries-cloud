Reviewed head: 432098c10b45f85551beee2a2374fda7a24488fd

# build-811-s1b-t11 — round 4, Claude half (adversarial; the only half this round)

Subject: `git diff b95fb798 432098c1` — the build of the Phase 6 redesign in
`docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md` (launcher hands the common directory,
one cancel rule, 75 s timeout). Round 4: only BLOCKERs are fixed; everything else is FILED.

**Result: no BLOCKER. 0 BLOCKER / 0 HIGH / 0 MEDIUM / 3 LOW / 2 INFO.** FAILS-IF 2 is literally true by its
letter, through a PRE-EXISTING line the build did not touch (L1); the coordinator must decide whether the
stop condition reads the letter. The other six HOLD under the inputs listed below.

## Findings

### L1 — LOW — the wrapper's fast path still starts one external child (`dirname`)
- **File:** `.claude/hooks/ci-capacity-post.sh:13` — `REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"`.
- **Evidence:** logging stubs for dirname/git/gh/python3/cat/sed/awk/perl/env/basename first on PATH
  (scratch `children.sh`): with the common directory handed and NO pending file, the wrapper exits 0 and the
  log holds exactly `dirname`. With the file present: `dirname`, `python3`. No `git`, no `gh`, on either path.
- **Why only LOW:** the child derives the script's own location, not the repository; it cannot steer which
  pending file is read, and its cost is inside the FAILS-IF 6 measurement (median 46.7 ms).
- **fix_induced:** no (line 13 predates the build). **Component:** post-hook (wrapper).
- **Fix:** `d=${BASH_SOURCE[0]%/*}` (a builtin parameter expansion) in place of `$(dirname ...)`, or move line 13
  below line 15 so the fast path exits before it. Needs no new filter, derivation or constant.

### L2 — LOW — reverting post_hook to its own `common_dir(at, run)` git call is killed by no case
- **File:** `scripts/ci-capacity.py:3125` (`common = place.common`); the bound in row 19 (`~8331-8371`) records
  only `_home_git` timeouts and `_locked` deadlines.
- **Evidence:** scratch mutant `p3_common_dir_back` (`common = common_dir(at, run)`): `--self-test --part t11`
  stays **35/35 green**. The mutant re-adds the git call Phase 6 removed: behaviourally equivalent today (run
  strips the ambient GIT_* too, so row 31's ambient-GIT_DIR leg cannot see it), but it is a blocking call the
  row-19 sum does not count. The code as built has no such call, so FAILS-IF 5 HOLDS; this is a test gap only.
- **fix_induced:** yes (Phase 6 item: post_hook reads Home.common). **Component:** tests / bound.
- **Fix:** in row 19, also wrap `run` for the post-hook call and assert it saw zero `git` argv (every git call
  the post hook makes goes through `_home_git`, which the sum counts).

### L3 — LOW — row 19 counts launcher call sites only in the spelling `git_clean -C`
- **File:** `scripts/ci-capacity.py:8362` — `sites19 = len(re.findall(r"\bgit_clean -C\b", launcher19))`.
- **Evidence:** a future `git_clean rev-parse ...` (no `-C`) would be an uncounted alarm term; the sum would
  under-state the worst case without going red. Today there are exactly 3 call sites, all with `-C`, so
  the bound is correct as built (61 s vs 75 s).
- **fix_induced:** yes (row 19's launcher term is new). **Component:** tests / bound.
- **Fix:** count `\bgit_clean\b` occurrences minus the definition line (`git_clean()`), and assert the count
  equals the `-C` count so a non-`-C` site goes red.

### I1 — INFO — the three wrapper mutation-manifest rows of arch-review item 7 were not built
`scripts/mutations/ci-capacity.json` / `expected_mutations.py` say so explicitly ("the manifest runs only
scripts/*.py --self-test"). Row 31's in-test legs cover the same three edits; I broke each in a scratch copy
(table below) and every one goes red in row 31. Recorded so the deviation from item 7 is visible, not as a gap.
**fix_induced:** yes. **Component:** tests.

### I2 — INFO — submodule as project: launcher and Home.of disagree, harmlessly
Project = a submodule: the launcher passes `super/.git/modules/sub`; `Home.of` raises CannotRun ("git listed
none"). The pre hook raises the same CannotRun, so no record is ever written there — not a divergence that can
skip a pending cancel. Pre-existing. **fix_induced:** no. **Component:** launcher.

## FAILS-IF table

| # | Verdict | Inputs tried / repro |
|---|---|---|
| 1 | HOLDS | scratch `probe.py`, 12 worlds, home path containing spaces: main; cwd in a linked worktree; project = linked worktree (cwd wt and main); project = symlink to home; ambient GIT_DIR=other; GIT_DIR+GIT_WORK_TREE=other; GIT_COMMON_DIR=other; GIT_INDEX_FILE=junk; GIT_CEILING_DIRECTORIES; GIT_DIR nonexistent; cwd in another repo. With a pending file where the pre hook writes it, the wrapper started python3 (rc 0) in all 12. CLAUDE_PROJECT_DIR unset or relative → launcher NOT RUN exit 1 with a stderr line (not a silent 0; the pre hook is equally not run, so no record exists). |
| 2 | **FAILS by the letter (L1)** | fast path starts `dirname` (pre-existing line 13); no git/gh/python3 on the fast path. Not a repository derivation. |
| 3 | HOLDS | same 12 worlds: launcher `$common` == pre-hook `common_dir(at)` == `Home.common` in every one; project = home/scripts subdir also same. |
| 4 | HOLDS | `_pending_records` (`ci-capacity.py:2914`) drops only runs of the pushed sha (`sha_of.get(i) not in (None, s.sha)`); `sha_of` is built from the same `runs` as `replaces`, so None cannot occur. Scratch mutants: re-adding an older-head filter → row 25 red; dropping the pushed-sha exclusion → rows 13 and 25 red (92 recorded and cancelled). skip-ci / unreadable message / tool_use_id None drop the whole record — pre-existing, documented. |
| 5 | HOLDS | 2 (stdin) + 3×3 (Home.of) + 15 (post deadline) + 2×10 (POST_LOCK_DEADLINE_S lock waits) + 3×5 (launcher alarms) = **61 s** vs 75 s on both post entries (≥10 s margin as row 19 asserts). Un-summed: python startup (~0.34 s measured), bash; alarm does not kill grandchildren (already filed 9(b)). No un-summed blocking call in the built code (but see L2: nothing pins that). |
| 6 | HOLDS | scratch `timing.py`, 25 runs each, load avg 4-9: launcher+wrapper with no pending file median **46.7 ms** (max 61.3); launcher + no-op probe 40.4 ms. Far under 20 calls >0.1 s. |
| 7 | HOLDS | L1-L3 fixes need no new filter, derivation or constant. |

## Break tests (scratch copies from `git archive 432098c1`, outside the repo; control `--part t11` 35/35 green)

| Mutant | Where | Result |
|---|---|---|
| w1 wrapper test inverted | ci-capacity-post.sh:15 | row 31 RED (no-file leg starts python3; file leg does not; launcher leg leaves t31g, no cancel) |
| w2 wrapper test removed | ci-capacity-post.sh:15 | row 31 RED in the no-file leg only |
| w3 argument ignored for a `git rev-parse --git-common-dir` | ci-capacity-post.sh:15 | row 31 RED (no-arg / relative legs and the ambient-GIT_DIR launcher leg) |
| w4 relative argument accepted | ci-capacity-post.sh:15 | row 31 RED in the relative leg |
| p1 older-head filter re-added | ci-capacity.py:2914 | row 25 RED (`[[91]]` vs `[[90, 91]]`) |
| p2 pushed-sha exclusion dropped | ci-capacity.py:2914 | rows 13, 25 RED |
| p3 post_hook calls `common_dir(at, run)` | ci-capacity.py:3125 | **GREEN 35/35 — L2** |
| l1 launcher arg from an ambient-steered git | run-hook.sh:158 | row 31 RED; check-run-hook m18c reported killed |
| l2 launcher passes no argument | run-hook.sh:158 | check-run-hook: all 4 P6 cases RED (argc 0); ci-capacity t11 green (slow path still consumes — correct) |
| l4 launcher passes `$root` | run-hook.sh:158 | check-run-hook: all 4 P6 cases RED (worktree root, not `.git`); row 31 RED |
| l3 git_clean alarm 5 → 10 | run-hook.sh | row 19 RED (`['10']`, margin False) |

check-run-hook.py's 4 new P6 cases go red for the reason their names claim (argument count / value). Its own
mutants m18b and m18c are reported killed in the full self-test.

## Commands and rc

| Command (in the worktree, stdin closed) | rc | Result |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 772/772, 54 s |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 193/193, 83 s |
| scratch `--self-test --part t11` over 11 mutants + control | — | table above |

## NOT RUN
- The mutation sweep (`check-plan-code.py --mutate`) — not asked; row 31's in-test legs were broken by hand instead.
- No GitHub or network calls (by brief); no live Claude Code hook invocation — the launcher was driven directly.
- FAILS-IF 4 by a live push: by code reading plus the p1/p2 mutants only.

VERDICT: CONVERGED
