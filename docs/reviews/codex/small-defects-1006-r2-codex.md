<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major** — [scripts/check-plan-task-order.py:187](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:187) — Claim A says a fenced interface example does not affect the answer. A fence nested in a list is not recognized when its markers are indented four spaces. Its example is charged to the preceding unreadable heading, so a sound plan is refused.

In the scratch copy, I wrote a plan with an ordinary Task 1 interface, followed by this subsection:

````markdown
#### Task 1b: note

- example

    ```md
    **Interfaces:**
    - Consumes: `later(): void`
    ```
````

The trial produced:

```text
$ python3 scripts/check-plan-task-order.py list-sample.md
CANNOT RUN: list-sample.md: line 6 `#### Task 1b: note` names a task in a spelling this check cannot read, so the interfaces under it would be lost or read as another task's; write it `### Task N:` or `### Task Nb:`. TREAT THIS AS NOT RUN.
$ echo $?
2
```

The shared fence reader accepts at most three leading spaces and does not account for list indentation. Teach the scan to recognize fenced blocks in list containers, and add this example as a regression case.

**CX2-2 — Major** — [scripts/check-plan-task-order.py:245](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:245) — Claim D says a multiple-plan invocation answers for each plan and returns the worst exit code. It stops at the first plan with no parsed interfaces. In the scratch copy, `first.md` had a readable heading and no interfaces; `second.md` had a readable heading and a Produces interface:

```text
$ python3 scripts/check-plan-task-order.py first.md second.md
CANNOT RUN: no Interfaces blocks parsed from first.md — the plan's shape changed or the parser is broken. TREAT THIS AS NOT RUN.
$ echo $?
2
```

There is no answer for `second.md`. The early return also existed on master, so this is a failure of the stated claim, not a newly loosened gate. Continue to the next path after recording an rc 2, then return the worst result after all paths are processed.

## Held

- **A:** Ordinary three-mark backtick and tilde fences with language labels did not hide the exercised heading fault. The list-contained example fails in CX2-1.
- **B:** In those two fence trials, the diagnostic correctly named the unreadable heading on line 3.
- **C:** In the scratch copy, comparing each of the 115 on-disk plans against the copied origin/master script gave `PLANS 115 exit differences []`. Both scripts ran without a Git repository in that scratch directory.
- **D:** The self-test passed its cases for heading faults before the no-interfaces stop and for the general no-interfaces sentence. The multiple-plan claim fails in CX2-2.
- **E:** The scratch self-test returned `38/38 self-test cases passed`. Applying each of the 24 manifest mutations separately produced a failure for every full case name in its `expect` list: `MUTATIONS 24 bad []`. `python3 scripts/check-plan-code.py --anchors .` reported `126 manifests, 11693 entries read under .`.
- **F:** The anchor command confirmed the manifest counts and pins. The self-test count is 38.
- **G:** For the three task-order lines, the change adds heading refusals ahead of the existing forward-reference check; the exercised comparisons found no refusal turned into a pass.

## Not checked

- **A:** Longer fences, mixed fence kinds, multiple consecutive fences, and every permitted indentation and language combination were not exhaustively tried.
- **B:** Line numbers after every fence shape were not checked.
- **C:** Generated plans were not compared exhaustively, and the on-disk comparison used an empty scratch repository export set rather than the worktree’s exports.
- **D:** All argument orderings and combinations of rc 0, 1, and 2 were not tried.
- **E:** Linux, root, a loaded machine, and whether every case fails *only* for its stated reason were not checked.
- **F:** Every docstring and `_TASK_LIKE` shape, the growth-row timing, and both backlog rows were not independently verified in full.
- **G:** The additional flagged IDs in the second list were not reviewed individually. They belong to files outside this branch’s diff from `w4-t13-and-defects`; I cannot substantiate answers for them. Their missing answers leave the merge gate on HOLD.

## Loosening answers
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
VERDICT: NOT CONVERGED
