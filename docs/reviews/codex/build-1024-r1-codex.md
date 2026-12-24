<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MAJOR — [pre-ci-gates.py, `gh_reason`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:193)**  
Input: a CI step `run: python3 scripts/ok.py --scan`, where the script contains a GitHub API address spelled `https://github.com/api/graphql`, or invokes an absolute path such as `subprocess.run(['/usr/local/bin/gh', 'api'])`. The source check recognizes only quoted bare `gh` and `api.github.com`. The step is selected despite the documented allow rule. It should be refused unless its mode is explicitly allowed. In a scratch fixture, the API-address case was selected and its harmless marker script ran; `gh_reason` also returned an empty refusal reason for the absolute-path example. An absolute executable path also bypasses the PATH-based `gh` refusal.

**CX-2 — MAJOR — [pre-ci-gates.py, `_one`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:226)**  
Input: the `review recorded` step with `env: {SECRET: test}` and a supplied `--pr-body-file`. The review-script special case returns a runnable step before checking disallowed keys, so it runs a step carrying `env:` instead of listing it NOT RUN. In the scratch fixture, `plan()` returned the review command with a nonempty `argv`. The same ordering bypasses the other plain-key checks on this path.

**CX-3 — MAJOR — [pre-ci-gates.py, `_one`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:248)**  
Input: change the replayed block line from `if [ "$rc" -eq 3 ]; then exit 0; fi` to `if [ "$rc" -eq 3 ]; then exit 1; fi`, with the Python command exiting 3. The prefix check still accepts the block and assigns `(0, 3)` as passing codes. The fixture returned **PASS, rc 3**, although the changed CI block exits 1. The runner should refuse a changed block unless it can establish its complete exit semantics.

**CX-4 — MAJOR — [pre-ci-gates.py, `step_env`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:334)**  
Input: a worktree whose `.git/config` contains a credential helper or credential-bearing configuration. The isolated step retains access to the worktree’s Git configuration; `GIT_CONFIG_NOSYSTEM=1` and an empty HOME do not disable repository configuration. A scratch marker script read the fixture’s `.git/config` successfully. The documented claim that Git is given no credential helper does not hold. The runner should neutralize repository credential configuration or state the actual boundary.

**CX-5 — MAJOR — [pre-ci-gates.py, `run_step`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:386)**  
Input: an allowed Python step that writes a file in its current worktree or an absolute path in another checkout. It runs with the user’s filesystem permissions. The final dirty check only counts Git-reported changes in the current worktree, so ignored files, restored changes, and writes elsewhere can go unreported. The scratch marker scripts demonstrated that allowed steps can write outside their own temporary HOME and TMPDIR. The runner should report this limitation explicitly if it cannot detect those writes.

**CX-6 — MINOR — [pre-ci-gates.py, `_plan_cases`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:805)**  
The self-test passes while the behavior named “a step that sets `env:` does not run” is broken for the review-recorded special case, and while “a replayed block whose exit-code line changed does not run” is broken for a change after the tested prefix. Evidence: the suite reported **84/84**, and the separate fixture inputs in CX-2 and CX-3 reproduced both gaps. The cases should vary the relevant special-case inputs as well as the ordinary ones.

## Held

- The self-test ran and passed **84/84**. Its fixture suite covered failing, timed-out, killed, unstartable, and child-process cases, plus a missing workflow and a nonmatching `--only`.
- The requested diff does not change `batch-ci.py` or `ci-capacity.py`; the flagged paths are identical at the two specified commits.
- The reviewed changes to `ci.yml`, the three check scripts, and `shipping-sets.json` add coverage or inventory entries; I found no loosening in those edits.

## Not checked

- I did not exhaust GitHub-accepted YAML forms, every docstring sentence, unreadable workflows, or every self-test mutation. The findings above are therefore not an exhaustive review.
- I did not run a real CI step, the bare runner, a network command, or `check-plan-code.py --mutate`.

## Loosening answers
LOOSENING-CHECK 1ddb13f4e4ed: not a loosening
LOOSENING-CHECK 63da75cab92d: not a loosening
LOOSENING-CHECK 31bce943df48: not a loosening
LOOSENING-CHECK d0abc6df6056: not a loosening
LOOSENING-CHECK e8b12fd1a06a: not a loosening
LOOSENING-CHECK b2da10704274: not a loosening
LOOSENING-CHECK f0f3cb5ac552: not a loosening
VERDICT: NOT CONVERGED
