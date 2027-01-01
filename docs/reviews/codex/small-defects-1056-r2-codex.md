<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Blocker.** [scripts/check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/scripts/check-plan-gate-marker.py:168)

Claim A says the exception applies only when the line names another real plan. `on_master` includes Git symbolic-link entries in `ids`, so `names_another` accepts a link to the plan being checked as another plan. A malformed record can therefore pass the gate for the plan it actually names.

I made a scratch repository containing a recorded `docs/superpowers/plans/2026-01-02-demo.md` and an `old/2026-01-02-demo.md` symbolic link pointing to it. A second coordinator round contained the malformed line naming the link. Running both scripts against the same scratch marker produced:

```text
$ HOME=/tmp/plan-review.n9xumH/home python3 /tmp/plan-review.n9xumH/trial.py
master exit 1
NOT FINISHED: '/tmp/plan-review.n9xumH/repo/docs/superpowers/plans/2026-01-02-demo.md'
  - docs/reviews/coordinator/b-r1-coordinator.md has a converged_plan line that does not count: it needs one line `converged_plan: <plan file> <id>` and nothing else on it: converged_plan: docs/superpowers/plans/old/2026-01-02-demo.md x

head exit 0
FINISHED: all 1 plan(s) recorded as converged in their present bytes

link: 120000 blob f904ecf1817c30af4d90a99b476f720c7ba5e867	docs/superpowers/plans/old/2026-01-02-demo.md
points to: ../2026-01-02-demo.md
```

Smallest fix: retain Git entry modes when listing plans and do not apply the exception to symbolic-link or other non-regular entries. Add this link-to-the-checked-plan case through the gate.

**CX2-2 — Minor.** [docs/process-checklists.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1056/docs/process-checklists.md:27)

Claim D says the checklist sentence is true. A marker containing only known `armed:` and `clears when:` lines names no unfinished plan and contains no unknown line, but the check still refuses it:

```text
$ printf 'armed: scratch\nclears when: reviewed\n' > /tmp/plan-review.n9xumH/repo/marker
$ HOME=/tmp/plan-review.n9xumH/home python3 /tmp/plan-review.n9xumH/project/scripts/check-plan-gate-marker.py --marker /tmp/plan-review.n9xumH/repo/marker --root /tmp/plan-review.n9xumH/repo
NOT FINISHED: the marker names no plan (no "plan: " line)
$ echo $?
1
```

Smallest fix: state that the marker must also name at least one plan, or be removed when it has no plan lines.

## Held

- **A:** The generated comparison of 1,909 lines found 1,645 refused by both versions, 174 passed by both, and 90 refused by master but passed by HEAD. It found no new refusals. This does not cover the symbolic-link integration defect above.
- **B:** The generated comparison found no case passed by master and refused by HEAD, including empty, `none`, template and comment variations.
- **C:** With `origin/master` absent, the scratch check refused: `could not determine: git show-ref failed with 128`.
- **D:** The self-test passed its checks for naming the bad record, giving a repair, and refusing an unknown marker line.
- **E:** The scratch copy passed `126/126` self-test cases. All 13 new or changed mutation entries failed their named cases when exercised individually. `python3 scripts/check-plan-code.py --anchors .` reported every anchor resolved exactly once and every manifest count matched its pin.
- **F:** The manifest contains 131 mutations, matching its pin. The self-test reported 126 cases, matching its docstring. Reading the current `origin/master` found zero malformed record rounds, consistent with the backlog statement.
- **G:** The flagged path has the loosening described in CX2-1.

## Not checked

- **A–B:** The generated set is finite; it does not establish the rule for every possible filename or line.
- **C:** I did not separately exercise an available `origin/master` listing no plans.
- **D:** I did not independently exercise every possible repair described by the refusal.
- **E:** I did not run on Linux, as root, or under machine load. The mutation trials selected the named cases in a scratch copy; they were not CI’s full sweep.
- **F:** I did not verify the growth row’s elapsed-seconds estimate.
- **G:** I did not establish that every other branch change preserves every master refusal.

The scratch directory was deleted, and `git status --short` was empty afterward.

## Loosening answers
LOOSENING-CHECK 63894ade3bc9: finding: a malformed record naming a tracked symbolic link to the checked plan passes where master refused it
VERDICT: NOT CONVERGED
