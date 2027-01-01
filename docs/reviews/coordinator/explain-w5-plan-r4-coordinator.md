# Explain plugin wave 5, the plan: round 4 ruling (coordinator)

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w5-plan
halves:
  claude: gap
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: Task 3
    disposition: filed
    summary: "Two commits of one second with one pull request number have no newest under %ct, so the older one's words can be shown."
```

Codex says NOT CONVERGED, for one Major. It is not a Blocker, so under the round cap it is filed: backlog #1158.

**Why it is no Blocker.** The wrong thing would be the words of one pull request line, not a damaged page or a build that
cannot work. It needs two different numbered commits for one pull request in one second. This repository's history of specs and
plans holds 171 numbered commits and no such pair. Round 3 saw the same limit of `%ct` (CL3-6), and its repair was for the test
worlds only. The line that brought `%ct` is from round 1's fold.

**What goes to the builder.** The brief of Task 3 names backlog #1158, because the change is on the lines that task writes.

**The bet is won:** no Blocker and one Major, and no line of round 3's fold that cannot be built.

**What no review did.** Codex ran few trials in its four minutes. Not run by any review: M20, M22 as a simulation task by task,
M23, M25, M27, M29 and M30; Task 5 as a whole; the two used worlds built from the example format; any wrong build against a
target, since no target exists yet. Each of these is first met in the task that builds it, whose own review sees it.

**Thrashing or prose floor?** Not armed. Majors by round: ten, four, one, one. Round 3's fold caused none of them.

**The plan is done with its reviews.** It goes up with the spec and its page after PR #837 is merged.
