# Backlog #1029, a red suite shows its evidence: round 4 ruling (coordinator), the last round

Round 4 alternates, so only the Codex half ran, on head `422ee2151`: NOT CONVERGED (1 MAJOR, 2 MINOR; no BLOCKER).
It found no verdict or exit code that differs from master. This is the fourth bug hunt, so by the round cap what is not a
BLOCKER is filed. Nothing is folded: the reviewed code is the code that merges.

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1029
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX4-1, severity: Major, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: filed, summary: "a suite's line that starts with a workflow command reaches CI's log, and the indent does not stop the runner from obeying it"}
  - {id: CX4-2, severity: Minor, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: filed, summary: "trailing whitespace is dropped, so a stream of only whitespace reads as nothing"}
  - {id: CX4-3, severity: Minor, aim: instrument, fix_induced: true, component: selftest-counts, disposition: filed, summary: "no case notices a report that cuts each problem at 1,000 characters"}
```

All three are backlog #1033 (branch `file-ci-rows-1223`, PR #798). CX4-1 is not a BLOCKER: only a suite that already failed
is printed, so the step is red whatever the runner makes of the text; what can be lost is part of that log, or a false
annotation can be added to it. Not run on a GitHub job, by the reviewer or by me.

**The design review's own test of itself, item (3), came out against it.** It said a round 4 finding caused by the
replacement and not about the budget's size would mean the class was misread. CX4-1 is such a finding: removing the
selection ended the hidden causes, and printing raw text opened a different gap. Rounds 2, 3 and 4 all carry fold-caused
findings in `selftest-counts`, so the decision gate keeps reporting thrashing, and that is not relabelled here. The
reviewer's CX4-1 fix is one non-blank character in front of each line; it is a separate small change, not another redesign.

The reviewer's note that the count parser still joins both streams is right. The round 4 prompt described an exception this
head no longer has, so verdict parsing is as on master, with no exception.

**Thrashing or prose floor?** Neither needs another design review. By `docs/review-method.md`'s test (*can a redesign remove
it?*), CX4-1 survives any shape that prints a suite's text, CX4-2 is one `rstrip`, and CX4-3 is a missing case. These are
fixes, owed by backlog #1033. The gate counts rounds and cannot make that distinction, so it stays red and the merge is
held for a line-by-line check.
