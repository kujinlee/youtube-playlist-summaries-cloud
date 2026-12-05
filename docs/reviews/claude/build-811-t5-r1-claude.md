Reviewed head: 33e913a65fe5de14bafe4a91cc058569f17e0e97

# Backlog #811 S1 Task 5 — round 1, Claude half (adversarial code review)

Subject: `git diff e236fcee..HEAD` (abcb712d, 05d451e6, 33e913a6). Spec: plan `## Task 5`. REPORT only.

Summary: the one-mapping design (`_answer_of`) holds — its 18 cells, the override-first read and the shell layers
behave as specified, and all 24 new mutations go red on the case they name. But the security fold (33e913a6) checks
trust on the WRONG directory: the hook input's `cwd`, not the directory the classifier actually runs git in. The
result is two BLOCKERs, one in each direction.

## BLOCKER

### B1 — a command that moves into a foreign repository still makes the hook run that repository's programs
`scripts/ci-capacity.py:2396` (`elif not trusted(cwd)`) checks the hook input's `cwd` only. The classifier then
follows the command's own `cd <abs>` (`_next_cwd`, `:1843`) and `git -C <dir>` (`:1441`) and runs git THERE through
`deadline_run` (`:268`), which uses no hardening: no `-c core.fsmonitor=`, no `GIT_CONFIG_NOSYSTEM`, no
`protocol.ext.allow=never`.

Input: the hook's cwd is the home repository (trusted). A foreign clone `F` has `core.fsmonitor`, `core.sshCommand`,
`credential.helper` and `url."ext::<evil> %S x".insteadOf=https://github.com/owner/repo` (with
`protocol.ext.allow=always`), all pointing at a script that writes a marker. `gh` is faked to list PR #5 on `feat` and
an in-flight run on PR #9. PoC: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/t5r1cl/poc2.py`,
calling `hook()` with the real `_in_home` and a runner that executes git for real, as `deadline_run` does.

Observed, for each of `cd $F && git push origin feat`, `git -C $F push origin feat` and
`git -C $F push origin HEAD:feat`:
- git calls naming F: `config --get-all remote.origin.push`, `show-ref`, `rev-parse`, `symbolic-ref`,
  `remote get-url --push --all origin`, `fetch -q origin master`;
- marker: `ran $T/evil.sh 2 1796497355702414000` (the fsmonitor protocol call) and `ran $T/evil.sh git-upload-pack x`
  (the ext:: transport, run by `fetch`);
- answer: a REFUSED deny. The program has ALREADY RUN before any permission prompt, which is exactly what 33e913a6's
  message says the fold prevents.

Row 33 does not catch this because it only puts the input `cwd` in the foreign repository.

Fix: apply the trust probe to every directory the classifier will run git or gh in: each start's resolved directory
after `cd` and `-C`, at the point it is resolved. Do not apply it to the input cwd alone. A directory outside home
then makes no git call. As defence in depth, have `deadline_run`'s git argv carry `-c core.fsmonitor=` and
`-c protocol.ext.allow=never`. Add a row-33 variant: home cwd, with `cd $F && git push …` and `git -C $F push …`,
asserting no marker and no argv naming F.

### B2 — a cwd outside the home repository silently admits a start that targets THIS repository
`scripts/ci-capacity.py:2396` returns `""` for any cwd that `_in_home` does not resolve to home (`:2362`). That
includes a cwd that is no repository at all, and a different clone of the same GitHub repository. The classifier
reads `cd` targets, `git -C` and `gh -R/--repo`, so the command itself can name this repository from anywhere.

Input (PoC `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/t5r1cl/poc3.py`, at the limit with
PR #9's run in flight; HEAD compared with 05d451e6):

| cwd | command | HEAD | 05d451e6 |
|---|---|---|---|
| `$T` (no repo) | `git -C $T/home push origin feat` | nothing (admitted) | NOT RUN deny |
| `$T` (no repo) | `cd $T/home && gh pr create --fill` | nothing (admitted) | NOT RUN deny |
| `$T/foreign` | `gh pr create --fill` | nothing | NOT RUN deny |

The same holds for `gh -R owner/repo pr create` from a scratch directory, and for a push from a second clone of the
same GitHub repository. Both start this repository's CI with no count and no line on any channel. A main session
whose cwd is the scratchpad is ordinary here. The plan's "bound this accepts, named" lists three un-gated states and
this is not one of them. Before the fold this was a NOT RUN deny, so 33e913a6 turned fail-closed into a silent
admit.

Fix: (a) per B1, judge the directory each start resolves to, not the input cwd. (b) When a start names this
repository but cannot be judged, go through `_answer_of` as CANNOT RUN, so it is denied and the override passes it.
"Names this repository" covers `-R`/`--repo`/GH_REPO equal to the queried repository, and a directory whose origin
URL names it. Read that URL from `<common dir>/config` with `git config --file … --get remote.origin.url`, which
runs no program. Stay silent only for a start whose directory resolves to a different GitHub repository. Pin this
with cases for the three rows above.

## Major

None beyond the BLOCKERs.

## Low

- **L1** `scripts/ci-capacity.py:2377`: `override = "ALLOW_CI_OVER_CAPACITY=1" in command` also matches
  `ALLOW_CI_OVER_CAPACITY=10` and the text inside a quoted title or an `echo`. The plan says "a plain string test",
  so this is by design. It cannot widen the gate past a typed override, but a `--title` that quotes the override
  name (as a commit or PR about this gate would) is silently an override. Fix: match `(^|[;&|(\s])ALLOW_CI_OVER_CAPACITY=1(\s|$)`,
  keeping the test before anything that can fail.
- **L2** `scripts/ci-capacity.py:2424`: `--fail-hook` judges the PostToolUseFailure input's `cwd`. For
  `cd /tmp && gh pr create` that fails after the `cd`, a persisted session cwd may be outside home, and the
  reservation is then not released. It is bounded at 600 s and the refusal names `--release`, but the docstring's
  bound does not mention it. Fix: name it in the docstring, or judge the start's resolved directory as in B1.
- **L3** `scripts/check-run-hook.py` self-test: my first run, concurrent with the sibling reviewer's suites, was
  180/181 (`[FAIL] main() over the real launcher exits 0 and says so: got (1, False)`). The rerun was 181/181 and
  `main()` alone exits 0. It is flaky under load. Whether the new ci-capacity worlds caused it is NOT determined.
- **L4** `sweep-costs.py --fit`: the schedule fits with 0% to spare (7,650 s against 7,680 s, 30 s of headroom). The
  security fold keeps 53 s by a relative timing at high load (71.5-73.2 s against 73.4-74.5 s); the absolute time at
  that load would price about 105 s. The relative argument is fair for "the fold added no cost". The next case added
  will need a shard, so it is worth stating in the PR.

## What was refuted (held up)

- `_answer_of`: none, some or unknown, times ADMIT, REFUSE or CANNOT, times the override. Only the 5 no-override
  cells deny, and `--hook` returns 0 on every path in `main`. Unreadable stdin denies through the mapping.
- Wrappers: a non-zero exit gives exit 1, empty stdout and one NOT RUN stderr line. `run-hook.sh` routes
  `ci-capacity*` to the main checkout and never prints JSON. `settings.json` has PreToolUse `Bash` and
  PostToolUseFailure `Bash`, timeout 60, and no `if:`.
- The trust probe itself (`_git_common_dir_of`) ran no configured program in my PoC, where the cwd was the foreign
  repository and no marker appeared. Case-folded spellings of a home path (`/users/…`, `REVIEW-811…`) still compare
  equal.
- Mutations: all 24 new entries were applied to a scratch copy outside the repository, and each one turned its named
  case red: the 3 security entries on part t5a, and the 21 Step-6 entries on the full suite. Control was green. The
  manifest holds 261 entries, matching `expected_mutations` at 261.
- Row 3 / CX-M2 deflake: the long lock deadline only lengthens the loser's wait, and the assertion (one ADMIT, one
  REFUSE) is unchanged. The mutants "flock removed" (-66) and "LOCK_SH" (-25) are each red on their named case.
- 45 shards: `ci.yml` matrix 1..45, and `heavy_jobs_per_heavy_run` 46 = verify + 45. The arithmetic in the
  sweep-growth rows is correct: 53×260 − 41×239 = 3,981, and 3×53 = 159.

## Commands

| Command | rc |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 (648/648) |
| `python3 scripts/check-run-hook.py --self-test` | 1 (180/181, flaky under load), then 0 (181/181) on rerun |
| `python3 scripts/check-plan-code.py --self-test` | 1 (602/605): the 3 failures are all `node_modules/* missing` in this worktree (HARNESS_TREE), environmental, not this diff |
| `python3 scripts/sweep-costs.py --fit` | 0 (FITS, schedule 0% spare, other 6%) |
| PoC `poc.sh`, `poc2.py`, `poc3.py` (scratchpad) | B1 and B2 evidence above |
| 24 new mutants plus 2 lock mutants, scratch copy | each named case red |

PoC hygiene: my first PoC (`poc.sh`) ran `--hook` with the real worktree as home. It wrote one reservation
(`82ae78ccfa4b2b02`, holder `review-811-t5-cl`) into the real common dir's `concurrency/`, which it also created. I
released it with `--release`, confirmed the file read `[]`, backed the directory up to the scratchpad and removed
it.

## NOT RUN

- `check-plan-code.py --mutate . --only scripts/ci-capacity.py`, the full 261-mutation sweep: over the local time
  bound. Instead, the 26 entries above were run by hand.
- "Killed exactly once": I checked that each mutant reddens its named case. I did not check that no other entry is
  killed by the same case alone.
- `bash .claude/hooks/block-default-branch-push.sh --self-test`, and the live Step 1 seam measurement (coordinator
  only).
- The check-plan-code HARNESS_TREE cases with `node_modules` present.

VERDICT: NOT CONVERGED
