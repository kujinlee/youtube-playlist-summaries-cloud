Reviewed head: fc7020ae57a26ecce6b7974942ebd6c1830aab05

# Backlog #811 S1 Task 3, round 1: Claude half (adversarial code review)

Subject: `git diff dd74c779 fc7020ae` (scripts/ci-capacity.py `Start` / `classify` / `decide`, the mutation manifest).
Method: `classify` was driven directly through a probe harness with an injected `run`
(cwd branch `feat`, one open PR #7 head `feat` base `master`, one in-flight heavy run 11 on `feat`;
merge-tree exit 0). Every git behaviour claimed below was MEASURED with git against a local bare remote in the
scratchpad (no network). Under that world, a Start `('push', 'feat', True, {11})` is ADMITTED by `decide` at
the limit, because its only heavy run is the one it "replaces".

## Findings

### B1 BLOCKER: `@` as a refspec is read as a branch named `@`, so it starts nothing
- **Where:** scripts/ci-capacity.py:1228 (`if dst == "HEAD":`) and :1232–1236.
- **Evidence:** `git push origin @` gives `[('push', '@', False, [])]`. Measured with git 2.x on a local bare
  remote: `git push origin @` prints `HEAD -> feat` and updates `refs/heads/feat`. A push to a PR branch
  is classified as starting no run, so `decide` returns ADMIT at any count. (`git push origin @:feat` is read
  correctly, because only `src` is resolved through `rev-parse`.)
- **Fix:** treat `dst in ("HEAD", "@")` alike and resolve both to the current branch. Add a row-25-style case
  for `@`, plus a mutation that drops `"@"`.

### B2 BLOCKER: an unqualified `dst` that git DWIMs (`heads/feat`) is read as a different, PR-less branch
- **Where:** scripts/ci-capacity.py:1232–1236 (only a `refs/` prefix is examined).
- **Evidence:** `git push origin heads/feat` and `git push origin feat:heads/feat` both give
  `[('push', 'heads/feat', False, [])]`. Measured: both print `feat -> feat`. git matches an
  unqualified dst against existing remote refs through `refs/%s`, so `heads/feat` is `refs/heads/feat`.
  The reader reports a push to a PR branch as starting nothing.
- **Fix:** any dst that is not `refs/heads/...` and contains a `/` whose first component is
  `heads`, `tags` or `remotes` (git's ref_rev_parse_rules) is doubt, or strip `heads/` the same way
  `refs/heads/` is stripped. Simplest and closed: an unqualified dst that contains `/` and is not a known open
  PR head counts as doubt.

### B3 BLOCKER: `-c` and environment config change WHAT `git push` pushes, and the reader skips them
- **Where:** scripts/ci-capacity.py:1263 (`-c` skipped as a value), :1104 (`_skip` passes `NAME=value`), and
  :1213 (`if not specs:` reads only the current branch and upstream).
- **Evidence (classifier):**
  - `git -c push.default=matching push origin` gives `[('push','feat',True,{11})]`;
  - `git -c remote.origin.push=refs/heads/other:refs/heads/other push origin` gives the same;
  - `GIT_CONFIG_PARAMETERS="'push.default=matching'" git push origin` gives the same.
- **Evidence (git, measured):** the first pushes `feat -> feat` AND `other -> other`. The second pushes ONLY
  `other -> other`. The same holds without `-c` when the clone's config sets `push.default=matching` or
  `remote.origin.push` (measured: `git push origin` on branch `side` pushed `feat` and `side`).
- **Effect:** a start the reader believes is a pure replacement is admitted at the limit, and it starts a
  heavy run on another PR's branch.
- **Fix:**
  - in `_read_git`, a `-c`/`--config-env` whose key starts with `push.`, `remote.`, `branch.` or `url.`
    is doubt;
  - in `_read`, an assignment before `git` whose name starts with `GIT_` is doubt;
  - in `_read_push` with no refspecs, OR with refspecs lacking `:`, read the effective `push.default` and
    `remote.origin.push` (`git config --get`) and return doubt unless `push.default` is unset, `simple`,
    `current` or `upstream`, and `remote.origin.push` is unset.

### B4 BLOCKER: directory and repository changes the reader does not model keep the OLD cwd
- **Where:** scripts/ci-capacity.py:1605 (`_next_cwd` changes cwd only for a literal `cd`; every other segment
  keeps it), and :1104 (an env prefix is skipped).
- **Evidence:**
  - `pushd ../clone2 && git push` and `builtin cd ../clone2 && git push` each give
    `[('push','feat',True,{11})]`. The push runs in `clone2`, whose current branch can be another PR's
    head, but it is resolved in the ORIGINAL directory, so it reads as the replacement and is admitted at
    the limit.
  - `export GIT_DIR=/other/.git; git push origin HEAD` and `GIT_DIR=/other/.git git push origin HEAD` give the
    same Start: the `HEAD`/tip is read from the wrong repository.
- **Fix:** `_next_cwd` should keep cwd only across segments whose command word is in a closed set that cannot
  move the directory or the git environment (the `_INERT` words except `cd`, plus a plain `cd <dir>`). Any
  other segment sets cwd to None (doubt). `pushd`, `popd`, `builtin`, `export`, `source`, `.` and
  assignments are among those. An assignment of `GIT_*` before `git` is doubt (as in B3).

### H1 HIGH: the replace exception's reservation clause has no case and no mutation
- **Where:** scripts/ci-capacity.py:188.
- **Evidence:** a scratch copy with `if not reservations and all(` changed to `if all(` passed
  **403/403**. No entry in scripts/mutations/ci-capacity.json targets it.
- **Effect:** the clause can be deleted silently. Its deletion admits a replacing push at the limit while
  another start's reservation is held, so the count grows past the limit.
- **Fix:** add a row-8-style case: limit 1, heavy = [own run], one reservation, a push replacing the own run →
  REFUSE. Add the mutation with that case as its expect.

### H2 HIGH: `pos[0] != "origin"` has no case and no mutation
- **Where:** scripts/ci-capacity.py:1207.
- **Evidence:** a scratch copy with the line changed to `if False:` passed **403/403**.
- **Effect:** with it deleted, `git push upstream feat`, or another remote name that points at the same
  GitHub repository, is read as an origin push and can be admitted as a replacement.
- **Fix:** add a case `git push gh feat` → `[doubt push]`, and a mutation.

### M1 MEDIUM: an interpreter's heredoc body is never read, even when its output is piped to a shell
- **Where:** scripts/ci-capacity.py:974 and :1625–1628.
- **Evidence:**
  - `python3 - <<'X' | sh` with body `print("gh pr create --fill")` gives `[]`, so it is admitted below
    and at the limit, with no count. The body is literal outer-command text.
  - The same program as `python3 -c 'print("gh pr create")' | sh` gives `[('unread', ...)]`.
  - The two spellings disagree. The plan does bound interpreter scripts (§5.4), so this is not a BLOCKER.
    But here the trigger is typed in the outer command, and P20's intent is that a literal spelling is seen.
- **Fix:** keep the body out of `_read`, but do not subtract skipped bodies from the whole-text trigger. A
  triggered skipped body makes the command `unread`, which is refused only at the limit and reserves nothing
  (P19), so the price is small.

### L1 LOW: the `--git-dir` clause is dead code
- **Where:** scripts/ci-capacity.py:1257.
- **Evidence:** a scratch copy with `w.startswith("--git-dir")` removed passed 403/403. Any `--git-dir…`
  already falls to the `w.startswith("-")` doubt two branches down. A mutation of it would be equivalent.
- **Fix:** delete the clause or comment that it is redundant, and never manifest it.

### L2 LOW: `replaces` keys on head branch name, not pull request
- **Where:** scripts/ci-capacity.py `_push_start` (`r.branch == dst`).
- **Evidence:** an in-flight `pull_request` run of a CLOSED PR (or a fork PR) with the same headBranch is
  counted as replaced. ci.yml's group is `...-${{ github.ref }}` (refs/pull/N/merge), so a push to the new PR
  does not cancel it.
- **Effect:** narrow, because a second OPEN head already refuses.
- **Fix:** when the run carries a PR number (`gh run list --json` has none, but the run's `headSha` can be
  matched against the PR's head history), require that match. Otherwise state the bound.

### L3 LOW (pre-existing, not Task 3): one manifest entry mutates the self-test
- **Where:** scripts/mutations/ci-capacity.json, "trigger scan the self-test reads only *.yaml workflow files".
- **Evidence:** it edits `wfs = sorted(...)` at ci-capacity.py:1917, inside `_self_test_body`. It is a
  mutation of test code. It was present at dd74c779.

## Breaking lines by hand (scratch copy outside the repository; full `--self-test` per break)

| Line broken | Result |
|---|---|
| step 6 `got = [_unread()]` → `got = []` (:1594) | RED, 311/403 |
| failed fetch counts True → False (`_push_start`) | RED, 402/403 (`row 15: a failed fetch counts`) |
| decide `not reservations and` removed (:188) | **GREEN 403/403** (H1) |
| `pos[0] != "origin"` → `if False:` (:1207) | **GREEN 403/403** (H2) |
| `--git-dir` clause removed (:1257) | GREEN 403/403 (equivalent, L1) |

## Probes that held

- These were read as doubt or `unread` (counted):
  - substitution: `git $(echo push)`;
  - alias: `git -c alias.p=push p`;
  - a query-string path: `gh api -X PUT '…/update-branch?x=/merge'`;
  - `| sh`, `| bash`, a bash heredoc, `eval`;
  - backticks;
  - `--all`, `--mirror`, `--push-option`;
  - an unknown gh global option, a gh alias (`gh co`);
  - `gh pr edit` and `gh pr close && gh pr reopen`.
- These were read as starts:
  - `-C`, `cd x &&`, `nohup … &`, `env`, `GH_REPO=`;
  - a newline, `;`;
  - `+refspec`, `main:feat`, `feat~0:feat`;
  - `-R`/`--repo=`.
- `gh pr merge --auto` and `gh workflow run` start no heavy run (the spec: a merge is never refused, and a
  `workflow_dispatch` event is not heavy).
- A random fuzz of 20,000 token soups with randomized `run` results raised **0** exceptions.
- `decide` holds otherwise:
  - the exception fires only when `at` holds;
  - every in-flight heavy run must be in `replaces`, and `replaces` is in-flight `CI`/`pull_request` on the
    pushed branch with exactly one open head;
  - so, H1 aside, it admits no run that grows the count past the limit.

## Commands

| Command | rc |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 (403/403) |
| `python3 scripts/check-plan-code.py --self-test` | 0 (605/605) |
| scratch-copy line breaks (5) | see the table above |
| classify probe harness / fuzz | 0 / 0 exceptions |

**NOT RUN:**
- `check-plan-code.py --mutate --only scripts/ci-capacity.py`, the full manifest sweep (the brief's 270 s bound);
- Linux bash 5 for rows 44/45;
- any GitHub call.

VERDICT: NOT CONVERGED
