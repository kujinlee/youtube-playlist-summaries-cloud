# Wave 4 Task 13 and the small defects as one tree: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: w4-t13-and-defects
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL5-3
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: the self-test cases of the composer
    disposition: fixed
    summary: "One composer case held only inside a git repository, so the control run of goal-tree.py in the mutation sweep would be red."
  - id: CL5-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the self-test cases of the composer
    disposition: fixed
    summary: "Under FORCE_COLOR=1 and Python 3.14 the real child of the first case writes in colour and the case is red."
  - id: CL5-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: declined
    summary: "Five cases no longer see a delay that is written as a loop of short sleeps."
  - id: CL5-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the log that the handoff line reads
    disposition: declined
    summary: "Two malformed git logs that master refused are not refused."
```

REVIEW GAP: codex — alternation

Claude on bd8a95086: NOT CONVERGED, one Blocker and three Minors. The merges lost and doubled nothing, the case counts and prices hold, and all 74 flagged lines are answered.

**CL5-3, fixed.** The case asks for the worktree list in its own small repository and no longer in this checkout. The harness's own control run in a stage without `.git`: red before (1235 of 1236, the reviewer's run), green after (1236 of 1236, rc 0, 87 s).

**CL5-4, fixed.** The real child gets `PYTHON_COLORS=0`. The suite with FORCE_COLOR=1: 1236 of 1236.

**CL5-1, declined.** The same trade as CX2-1 of round 2, now with every place it touches: backlog #906 took these cases off the clock because they failed on a loaded machine, and the docstring of `_clock_races` says what is no longer seen. No production code has such a delay.

**CL5-2, declined.** CX2-2 of round 2 and CX4-3 of round 4 of small-defects-1131. The text is the output of the hook's own git command, and no way is known for git to write either input.

**The nine flagged lines answered as findings** stand for these two. Neither lets a change, a push or a merge through that master refused: the first is what a suite can see, the second an input that git does not write.

**Thrashing or prose floor?** Thrashing in one place: the composer cases came from the repair of backlog #1140 and had a fault in two rounds running (CX1-1 of its own round 1, CL5-3 here). The second came from the way the first was tested, always inside a repository. The harness's own control run is now part of the check of every changed suite before a push.

**A correction to the decision log, made after round 7.** The row of the bet before this round first carried the unit name of the row before round 4, and `check-decision-scheme.py` refuses a second `accrete` on one unit. The unit now carries the words of that row's own prediction: this round examined what round 4 had not. The prediction is as it was written before the round. Round 4's one finding was a wording in two memory notes, so no fix was tried a second time here.
