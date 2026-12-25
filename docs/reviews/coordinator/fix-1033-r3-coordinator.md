# Backlog #1033, #1034 and #1035: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: fix-1033
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-evidence
    disposition: fixed
    summary: "a suite that closes both its streams and then hangs is reported as having printed nothing; the docstring now states this bound"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: self-tests
    disposition: fixed
    summary: "no case cuts a stream that holds carriage returns, so two broken versions of the cut stay green"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: self-tests
    disposition: fixed
    summary: "the round 2 case names a runner command but holds only one of its two forms"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: changed-paths
    disposition: declined
    summary: "a --base holding a glob character is taken by git for a path pattern and passes as nothing to check"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: inventory-exit
    disposition: fixed
    summary: "two behaviours with a closed stream are not in check-inventory's docstring"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: CONVERGED, 5 Low; it ran all three suites green: 127 of 127, 376 of 376, 391 of 391.

Rulings:

- CL-1: fixed by stating the bound. The suite must close both streams and stay alive, which none here does.
- CL-2, CL-3: fixed, a case each. The code was right in both; the tests could not see it break.
- CL-4: declined in this change, and filed as backlog #1040. It comes from backlog #402 and not from this change, and no git
  branch name can hold such a character, so only a mistyped value reaches it.
- CL-5: fixed, one clause each in the docstring.

The round 3 bet HELD: nothing above LOW, and no value reaches the output raw.

CL-3 is on a line of the round 2 fold, and round 2's CX-2 (component `self-tests`) came from the round 1 fold. That is two
rounds running with a fix-caused finding in one component, so the script may ask for an architecture review; its answer is
followed, not argued with.

Every fix is a test or a sentence, and none changes what a script does. The PR body names them in a `NO-REVIEW:` line.
