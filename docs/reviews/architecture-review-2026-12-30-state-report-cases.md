# Architecture review: the cases of cut 8 in `scripts/session-state.py` (subject `explain-w4-task11`, backlog #1115)

Reviewed head: `75a725e19`. Armed by thrashing: rounds 2 and 3 each have a finding in "cases of cut 8" that came from the fix before (CX2-3, CL3-2). Ran on macOS, Python 3.14, 2026-12-30. Every trial ran on a copy outside the repository; the unchanged copy gives 205 of 205 in 18 s.

## Verdict: REDESIGN, a small one, in this task

Make the shared stand-in `fake` refuse a command it was not written for. It is 4 more lines in the self-test, no new case, no new mutation, 0 s of sweep. The count stays 205. The rule itself (`has_nightly_sweep`, the `nightly` line of `collect`) and the helper `_sweep_lines` stay as they are. The five other stand-ins that answer everything are older than this task and go to a backlog row.

## Do the two findings share a cause?

Partly. They are two mechanisms, and one of them is still open.

- **CX2-3** (the new cases waited for a real git). The cause was that a case could give `collect` a main checkout only through `run`. Round 2's fix closed it: `_sweep_lines` takes git's answer as a plain value (`return answer if cmd[0] == "git" else fake(cmd, cwd, timeout)`), so no case of cut 8 starts git. A different shape cannot remove more.
- **CL3-2** (older cases kept the lines because the main checkout was unknown). The cause is that `fake` answers ANY command. Its last line gives the list of PRs to whatever is not `gh api` or `gh issue list`. So git got a list of PRs, `main_checkout` refused it, and nobody had chosen that. Round 3 gave `fake` an answer for git. It did not change the shape, and no case holds the new answer (trial A).

## What I ran

| Trial (one copy each, whole suite) | Result |
|---|---|
| A. Round 3's fix removed: `fake` has no branch for git | **205 of 205.** CL3-2 is back and nothing is red |
| B. The fixture root loses its workflow (`_workflows(root, …)` deleted) | 4 red, all older `collect` cases. The ruling says three; I count four |
| A and B together | **205 of 205** |
| C. `fake` raises on a command it has no answer for | 205 of 205, 18 s |
| C and A together | red at once: `[FAIL] the suite ended early: a raise outside any case … the stand-in fake has no answer for ['git', 'rev-parse', …]` |
| E. C applied to the base `212a57b56`, before this task | the same red. `fake` already answered git with PRs there, at 4 call sites |
| F. Every stand-in answers an unexpected command with exit 97 in place of a raise | 204 of 205, and the one red is my wrapper's own (it skipped a counter). An odd exit code is read as "git failed", which is a real state. So a refusal must raise |

**Trial A is the next finding of the same kind.** It is a third finding in this component that comes from the fix before: the fix of CL3-2 can be deleted and all 205 cases pass. Trial C closes it without a new case.

**Trial E answers "would it have caught CL3-2 when it was written?"** Yes, and earlier. A refusing `fake` goes red on the day `collect` first asks git, which was before this task. The author must then choose git's answer. BOUND, inferred: had they chosen "git fails" on purpose, round 2's fix would still have changed why the older cases pass. A refusal removes the accident, not a wrong choice.

**The count today.** I wrapped every stand-in and recorded each command it has no branch for. 6 call sites, 14 such answers: `NO_GIT` given to `collect` (2 sites, the three `gh` questions each), the lambda of "fetch … asks git itself" (`gh pr list`), the lambda of "a gh TIMEOUT" (git), the lambda of "a gh list holding a non-object" (git and two `gh` questions), and the lambda of "main() PRINTS the block" (git twice and two `gh` questions). With a raise in each, these 6 cases turn red today. I read their assertions: none names a sweep line, so none passes for a wrong reason about cut 8 now. `fake` itself gets no such command at this head.

## Is the decision apart from the fetching?

No. `has_nightly_sweep(checkout)` reads files only and needs no stand-in, but no case calls it directly. The two clauses that caused rounds 1 and 2 (either tree is enough; an unknown main checkout keeps the lines) are one expression inside `collect`, between `main_checkout(root, run)` and the `gh` calls. A case reaches them only through `collect` with a stand-in.

I do not propose moving them into a function of their own. The cases must also show which `gh` questions were asked ("no line and no call"), and that needs `collect` and a stand-in for `gh` in any shape. `_sweep_lines` already hands git's answer in as data. The move would save nothing that is still a risk, and it would re-bind the mutations anchored on that line (15 entries of the manifest name `nightly`).

## The exact edit

In `_self_test_body`, replace the last line of `fake`

```python
            return 0, json.dumps(red if cmd[:3] == ["gh", "issue", "list"] else [pr])
```

with

```python
            if cmd[:3] == ["gh", "issue", "list"]:
                return 0, json.dumps(red)
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, json.dumps([pr])
            raise AssertionError(f"the stand-in `fake` has no answer for {cmd[:3]}")
```

No entry of `scripts/mutations/session-state.json` holds the text of the old line, `def fake`, or the head of a `gh` command, so no anchor moves. Two entries hold `rev-parse`; I did not open them.

**Backlog row (older than this task):** the stand-ins of the self-test of `session-state.py` answer every command; make `NO_GIT` and the four lambdas above refuse what they were not written for, 6 call sites.

## What would show this wrong

- A mutation of the manifest that makes `collect` send `fake` a new command. It would then go red through "the suite ended early" and not through the case it names. I found no such entry by text; I did not run the sweep.
- A finding in round 4 that an older `fake` case passes for a reason the raise cannot see. Then the cause is the choice of answer, not the missing refusal, and the bound above was the larger part.
- Evidence that nobody edits `fake` again. Then trial A is a risk nobody meets, and the edit is tidiness.

## Not checked

- `check-plan-code.py --mutate` and CI. `check-selftest-counts.py` and `check-plan-code.py --anchors .` on the edited copy.
- Linux, and Python 3.12.
- Whether round 3's change of `fake` altered why any case outside cut 8 passes, apart from the four of trial B.
- Older cases that do wait for a real git under the 10 s bound (`gh_only`, and `main_checkout(…, _run)`). They are the kind of CX2-3, they need a real worktree, and they are not cases of cut 8.
- A pin by text in place of the raise. One attempt (`"NOT READ" in out`) did not turn red under trial A, and I did not look for the right text.
