# Transcript titles (backlog #973, #974, #975): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-transcript-lows-1224
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "a build that fails after the title pass answers 500 and says nothing of the titles made and the calls spent"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the 409 says a pass ran and titles were saved when the child refused to start or made none"
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the same as CX-2, and the report's note is dropped"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the same as CX-1"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: pass-span
    disposition: fixed
    summary: "a child that starts slower than the slack makes a call that the parent kills; the docstring does not say so"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refresh-answers
    disposition: fixed
    summary: "the button promises 140 s at most, and a build in the way can make it longer"
```

The Claude half passed the suite 146/146 twice. The Codex half had case 4.21 red once, under load, and green alone.
Both halves found the same two defects. Round 1, so no finding is fix-caused.

**CX-1 and CL-2 are one defect: High.** It is older than this branch, but it is what row #974 is about, on the path next
to the one that was fixed: calls were spent and the page does not say so.

**What the fold must do.**

1. One function gives the account of a pass whose titles are not on the page, and both the 409 and the 500 use it. The
   500 keeps its error text and adds the account when a pass was run.
2. The account is true for every report: a child that refused to start did not run a pass; "the titles it saved are
   kept" only when the number made is above 0 or unknown; the report's note is carried along; when sections failed, it
   says that another press calls them again.
3. `child_span`'s docstring says what follows when the start takes longer than the slack: a call can be started that the
   parent ends at the limit, so it is spent and lost. The code stays: the parent's limit holds in every probed case, and
   the start took 0.45 to 0.99 s at a load near 113 against a slack of about 8 s.
4. The button's text says that it can take longer while another build has the page.

**Loosening.** 25e28ada3d22 is what row #975 asks for (a duration in place of a wall-clock end), with the cost stated in
point 3. af7ee4d018ad and 5088c969183f are what row #974 asks for: after a pass, the Refresh waits for the page for a
stated time before it refuses.
