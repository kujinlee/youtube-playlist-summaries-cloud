# Backlog #1024 (pre-CI gates in one command): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-1024
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: workflow-reader
    disposition: fixed
    summary: "some valid YAML was read wrongly and the step reported PASS"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: plan
    disposition: fixed
    summary: "the mutation-sweep NOT RUN reason claimed that slices run here"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: self-test
    disposition: fixed
    summary: "six behaviours could be broken with every case green"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "most changes a step makes were not reported, and no bound said so"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: step-environment
    disposition: fixed
    summary: "git kept the credential helper in the repository's own config"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: gh-filter
    disposition: fixed
    summary: "common spellings of a gh call were not seen"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: runner
    disposition: fixed
    summary: "SIGTERM left running steps alive with no limit"
  - id: CL-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: runner
    disposition: fixed
    summary: "the counts step could not finish inside the default limit"
  - id: CL-9
    severity: Low
    aim: deliverable
    fix_induced: false
    component: gh-filter
    disposition: fixed
    summary: "the gh_is_data rule did nothing"
  - id: CL-10
    severity: Low
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "a green run did not say that check-review-recorded was left out"
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: gh-filter
    disposition: fixed
    summary: "a github.com address or an absolute gh path in a script was not refused"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: workflow-reader
    disposition: fixed
    summary: "the review-recorded special case skipped the key check"
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: workflow-reader
    disposition: fixed
    summary: "a replayed block was compared by prefix only, so a changed exit line passed"
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: step-environment
    disposition: fixed
    summary: "the repository's git config still supplied a credential helper"
  - id: CX-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "writes outside the worktree or to ignored files go unreported, with no stated bound"
  - id: CX-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: self-test
    disposition: fixed
    summary: "the cases did not vary the special-case inputs"
```

Both halves: NOT CONVERGED. All sixteen findings are answered at 462b41a5f.

- CL-1, CX-2, CX-3: the partial reader is gone. `STEP` must match every raw line of a step, and a replayed step's whole
  text must equal its recorded text. Anything else is NOT RUN with a reason.
- CX-1, CL-6, CL-9: `gh` as a word, or github.com, in any string of the script refuses the step unless `names_gh` holds
  that exact command. `gh_is_data` is deleted. A name built from parts, or in an imported file, stays a stated bound.
- CX-4, CL-5: an empty `credential.helper` is read last, and git may use only the `file` transport. A program that opens
  `.git/config` itself stays a stated bound.
- CX-5, CL-4: a change to the worktree is reported. Writes that git cannot see are a stated bound, not a guarantee.
- CL-2, CL-10: the reason is corrected; the last line names the review check when no PR body was given.
- CL-7, CL-8: SIGTERM ends the steps; a step's own `timeout-minutes` is its limit.
- CL-3, CX-6: new cases and mutations for the behaviours the reviewers broke.

Checked by the coordinator at 462b41a5f: the script read against each finding; self-test 102/102; anchors, the self-test
count, docs, sweep-growth and the ratchet contract pass. NOT RUN: the mutation sweep. The fold agent's own report did not
arrive, so its red-green evidence for the new cases is not recorded here; round 2 is asked to check it.
