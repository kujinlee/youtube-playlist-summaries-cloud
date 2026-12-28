# Explain wave 3 checkers, Task 1: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-checkers-task1
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Blocking
    aim: deliverable
    fix_induced: true
    component: suite rules
    disposition: fixed
    summary: "A case whose name ends in a total, printed last, stands in for the missing total of a suite."
  - id: CX2-2
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: situations and step rules
    disposition: declined
    summary: "Situation row 3 reads met when the right area is named for another fault."
```

REVIEW GAP: claude — alternation

Codex read `7f6f0affd..c29023895`. Its own list says that claim C (no right output is refused) and most of A and F were not checked, so round 3 (Claude) takes those first.

**CX2-1, to be fixed.** `_passed` finds the total at the end of any last line, so `  ok     case 38/38 passed` reads as one. All three suites print the total alone on its line (the last `print` of the self-test in `check-anchors.py`, `check-features.py` and `gen-features-page.py`). `_suite_read` is to want a last line that is a total and nothing else. `_passed` itself also serves required targets and is not changed.

**CX2-2, declined.** C2 of the approved spec says what a run must print, row by row, and row 3 is `1; billing`. Each situation puts ONE fault into a project that is otherwise in order, so an answer that names the area for another fault means that the checker judges wrongly, not that it is silent in a project with no goal tree, which is C2's question. Which fault each function names is held by the checker's own suite, run here (C4 (a)) and in the world (C3). To demand more words is a change of the spec.

The bet for this round (no Blocker, at most two findings about outputs still accepted) lost by one Blocker.
