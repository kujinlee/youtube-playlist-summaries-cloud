# Guard fixes (backlog #909, #911, #991): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: build-guard-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: typed-span
    disposition: fixed
    summary: "the refusal of a line that two years can hold says both put the Start within the past year, when the later one can lie in the day after now"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: hook-bound
    disposition: fixed
    summary: "the bound names core.worktree as the only way git finds a top inside a git directory, and GIT_WORK_TREE is another"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — each finding names its own fix, and both fixes change words only.

Codex ran both suites (44/44 and 84/84), killed all 52 spend-log mutations by the case each names, and compared 119,889
generated lines with the base: the same lines are accepted. It answered all five loosening questions "not a loosening".

**What the fold did.**

1. **CX-1.** The refusal now says "within the past year or the day after now". What is refused is unchanged. The existing
   case pins the words before the changed ones, so it still passes (44/44).
2. **CX-2.** The comment in the hook names both settings. No line that runs changed.

`fixes_nontrivial` is false: one message and one comment, no condition, no input accepted or refused differently. No
fourth round is owed for them.

**Thrashing or prose floor?** Prose floor: both findings are about words older than the round 2 fold.
