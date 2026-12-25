# Six small checker fixes (backlog #995, #990, #965, #945, #946, #955): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-checker-lows-1224
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: url-key
    disposition: fixed
    summary: "a bare key after a URL that punctuation closed is no longer reported (Claude half CL-1 is the same)"
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: answer-line
    disposition: fixed
    summary: "a later answer whose row number is padded to seven digits is ignored and the earlier answer is written (Claude half CL-3 is the same)"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: url-key
    disposition: fixed
    summary: "the key reader is quadratic on a line of many keys while its docstring says linear (Claude half CL-2 is the same)"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: answer-line
    disposition: fixed
    summary: "the comment on MAX_DIGITS claims a bound for every number read from a file, and three are not bounded"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: url-key
    disposition: fixed
    summary: "the docstring of check-reference-namespace.py states 76 cases and the suite runs 77"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-clock
    disposition: filed
    summary: "the Refresh button of explainer-serve.py starts its timeout from the system clock, as regen-pages.py did"
```

Both halves passed all seven suites. Round 1, so no finding is fix-caused. They disagree on two levels.

**CX-2 / CL-1: High.** Codex gave BLOCKER, Claude MINOR. A check now passes a line it refused, which is the unsafe
direction. No such line exists in the repository (Claude: 120,029 lines, 21 keys went, all 21 real URL fragments), so
nothing has been let through and it is not Blocking. It is fixed before the merge.

**CX-1 / CL-3: Medium.** Codex gave BLOCKER, Claude MINOR. The value written is one the ask holds, and the ignored line is
reported, but the owner's last word loses to an earlier one. The fix is one small change to a pattern.

**What the fold must do.**

1. **CX-2, CL-1.** A `#` is a URL's fragment only when it is inside a URL whose QUERY has begun: a scheme (a letter, then
   letters, digits, `+`, `.` or `-`) before `://`, then only characters that do not close a URL in our texts, with a `?`
   among them (the `#` straight after that `?` included). Whitespace, quotes, a backtick, `<`, `>`, `(`, `)`, `[`, `]`,
   `|`, `*`, `,` and `;` close it. So `https://x.com=#12`, with or without tags or marks around the address, is a key.
   First list the 21 real lines and show that each stays silent; if one needs a wider rule, stop and report it. The bound
   in the docstring says which way the rule errs: toward a false key.
2. **CX-3, CL-2.** The scan is linear again: the URL's state is carried along or found once per text, not searched for each
   key. One case bounds the work by counting it, not by the clock.
3. **CX-1, CL-3.** Leading zeros do not count toward the six digits, in the two answer patterns and in `_row_number`, so
   `#0000001` is row 1 everywhere. A number that is too long without its zeros can be no row and stays unreadable. If
   `gen-backlog-page.py` refuses a padded row for its own reasons, leave `_row_number` as it is and say so.
4. **CL-4.** The comment claims row numbers and answer lines only, and the docstring of `row_states` names the record.
5. **CL-5.** The count in the docstring is what the suite runs.

**CL-6, filed as backlog #1056.** The defect is in a file another branch is changing, and it was read, not run.

**Backlog #965, part 2, is moot.** It asks for a stronger case 5.18. The plan deleted that case, its probe and
`--probe-copy` in its Task 6, and no script holds them today. The row can close on part 1.

**Loosening.** One answer is a finding: `_now` returns a no-status value for a row with too few cells instead of raising.
That is what backlog #990 asks for, and `--apply` still says CANNOT RUN and writes nothing (Claude half, claim B).

**Not verified by the Codex half:** most of claims C to H. The Claude half ran them all.
