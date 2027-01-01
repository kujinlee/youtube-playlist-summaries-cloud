<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major** — [check-plan-task-order.py:238](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:238) — Claim A says duplicate keys name both headings and their lines. The no-interfaces check runs first, so a duplicate-only plan gets a generic message instead:

```text
$ python3 .../check-plan-task-order.py .../duplicate-empty.md
CANNOT RUN: no Interfaces blocks parsed from duplicate-empty.md — the plan's shape changed or the parser is broken. TREAT THIS AS NOT RUN.
$ echo $?
2
```

The scratch file contained `### Task 5: one` and `### Task 5: two` on consecutive lines. Check heading faults before returning for missing interfaces.

**CX1-2 — Major** — [check-plan-task-order.py:113](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:113) — Claim B says an unreadable task heading with interfaces is refused. `### Task No. 2: second` is a plausible spelling that `_TASK_LIKE` misses. In the scratch plan, that task consumes `lateThing()`, which only Task 3 produces; its interface is lost:

```text
$ python3 .../check-plan-task-order.py .../spelling.md
spelling.md: 2 tasks produce, 0 consume — ✅ no forward references
$ echo $?
0
```

Extend the task-like recognizer to cover the `Task No. N` form and add a forward-reference fixture for it.

**CX1-3 — Major** — [check-plan-task-order.py:194](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:194) — Claims B and D: an honest task subsection with no interface of its own is refused if it contains a fenced interface *example*. The search uses raw `lines`, so the example is charged to the subsection:

```text
$ python3 .../check-plan-task-order.py .../fenced-interface.md
CANNOT RUN: fenced-interface.md: line 8 `#### Task 1a: implementation` names a task in a spelling this check cannot read, so the interfaces under it would be lost or read as another task's; write it `### Task N:` or `### Task Nb:`. TREAT THIS AS NOT RUN.
$ echo $?
2
```

The only interface after that heading was inside a fenced `md` example. Search unfenced text when deciding whether an unreadable heading has interfaces.

**CX1-4 — Major** — [check-plan-task-order.py:182](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1006/scripts/check-plan-task-order.py:182) — Claims B and D: a readable task heading inside a fence can hide a fault. A scratch plan had unreadable `#### Task 2: use later thing`, then a fenced `### Task 8: example`, then Task 2’s interface consuming `lateThing()`; Task 3 produces it. The fenced heading terminates the unreadable-heading scan and the parser attributes the consumption to Task 8:

```text
$ python3 .../check-plan-task-order.py .../fence-hidden.md
fence-hidden.md: 2 tasks produce, 1 consume — ✅ no forward references
$ echo $?
0
```

Replacing only the fenced heading with `an example` changes the result:

```text
$ python3 .../check-plan-task-order.py .../no-fence-heading.md
CANNOT RUN: no-fence-heading.md: line 6 `#### Task 2: use later thing` names a task in a spelling this check cannot read, so the interfaces under it would be lost or read as another task's; write it `### Task N:` or `### Task Nb:`. TREAT THIS AS NOT RUN.
$ echo $?
2
```

Do not let fenced headings delimit the search for an unreadable heading’s interfaces; ensure the parser and validation agree on fence boundaries.

## Held

- **A:** A duplicate with parsed interfaces is refused by the exercised self-test. The broader diagnostic claim fails in CX1-1.
- **B:** The tested unreadable heading with a bare `- Consumes:` bullet was refused. The broader claim fails in CX1-2 through CX1-4.
- **C:** A scratch comparison ran each of the 115 on-disk plans against the branch, its stated base, and origin/master, comparing exit code, stdout, and stderr with the same repository exports:

  ```text
  base plans 115 differences 0
  master plans 115 differences 0
  ```

  The change adds refusals after the existing parse and before forward-reference reporting; I found no path in this change that turns a master refusal into a pass.
- **D:** The exercised fenced-interface and fenced-heading cases do not hold; see CX1-3 and CX1-4.
- **E:** `python3 scripts/check-plan-code.py --anchors .` reported: `126 manifests, 11689 entries read`. In a scratch folder without `.git`, each of the 20 manifest mutations was applied separately and failed every case named in its `expect` list by the full case name. The unmutated suite reported `33/33 self-test cases passed`.
- **F:** The self-test count is 33, and the anchor check confirms manifest counts match their pins. The backlog’s unconditional description of unreadable headings is broader than the observed behavior in CX1-2 through CX1-4.
- **G:** The three flagged lines belonging to this change preserve master’s refusal path; answers are below.

## Not checked

- **A:** Every possible invocation mode and every ordering of multiple plan arguments.
- **B:** Whether the choice to accept an unreadable heading with no interfaces, independently of the fenced-heading interaction in CX1-4, hides another fault.
- **C:** An exhaustive search of all possible plans.
- **D:** All combinations of longer fences, tildes, indentation, and unclosed fences.
- **E:** Linux, root, and a loaded machine; whether every case can fail *only* for its stated reason.
- **F:** The growth row’s timing on the intended measurement machine.
- **G:** The later list’s IDs outside this change belong to the separately reviewed starting branch; they were not reviewed here, as directed by the first flagged-lines instruction.

## Loosening answers
LOOSENING-CHECK 6e6e6be7d0b2: not a loosening
LOOSENING-CHECK 217a44539ad8: not a loosening
LOOSENING-CHECK ffcd4421c7b7: not a loosening
VERDICT: NOT CONVERGED
