# Small guard fixes (backlog #909, #911, #991): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-guard-lows-1224
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: ended-early-cases
    disposition: fixed
    summary: "one new mutation entry goes red but the harness reads a different case name from its output, so CI would not count it as killed"
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: typed-span
    disposition: fixed
    summary: "the refusal says a Start is within the past year while one of the two years it names puts it in the future (Claude half CL-3 is the same)"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: typed-span
    disposition: fixed
    summary: "on the last day of year 9999 a line that was refused raises OverflowError"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: hook-bound
    disposition: fixed
    summary: "the hook's comment says git names no top inside a git directory, which is untrue when that directory records its work tree"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: ended-early
    disposition: fixed
    summary: "the docstring does not state that a decorated body, or cases written inline in the block, are located at the wrapper or the helper (Claude half CL-5 is the same)"
```

Both halves passed all five suites. Codex compared 50,000 generated dates and Claude 400,000 lines with the old reader:
the same verdicts and spans, except CL-4. Round 1, so no finding is fix-caused.

**What the fold must do.**

1. **CL-1.** `_located` in the suite of `fixture_git.py` never returns the child's raw line: with no location it returns a
   short fixed text. Then every entry of `scripts/mutations/fixture_git.json` and of check-spend-log's manifest is read
   through the harness's own `parse_fail_names`, not by eye, and gives exactly one name equal to its `expect`.
2. **CX-1 and CL-3.** The refusal gives a reason that is true for each year it names. The existing case's second row moves.
3. **CL-4.** The comparison does not overflow: such a line gets the refusal it had. One row in an existing table is enough.
4. **CL-2.** The comment limits itself to a git directory that does not record a work tree (`core.worktree`).
5. **CX-2 and CL-5.** `ended_early`'s docstring states one bound for both shapes. The code does not change.

**Loosening.** Codex answered all four flagged lines "not a loosening", and the Claude half's 400,000 lines agree.
