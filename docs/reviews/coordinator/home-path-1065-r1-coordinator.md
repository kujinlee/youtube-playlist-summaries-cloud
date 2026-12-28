# Backlog #1065: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: home-path-1065
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: check-plan-code
    disposition: fixed
    summary: "A replacement that is not text, or a target the tokeniser cannot take, crashes --anchors with a traceback instead of a refusal, and hides the other problems (Claude CL-3 is the same, graded Minor)."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: pre-push
    disposition: fixed
    summary: "When only a home path is wrong, the push hook's last line still says the anchors did not all resolve."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: check-plan-code
    disposition: fixed
    summary: "The --help text and docs/process-checklists.md still describe --anchors by its old rule and its old time."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: check-plan-code
    disposition: fixed
    summary: "A mutant that scans only the first entry in --anchors survives, because every new case puts the home path in the first manifest."
```

Both halves read 3726ee05a. They agree that `--mutate` refuses what it refused before and that `--anchors` covers the same targets and replacement texts. Codex ruled NOT CONVERGED on the crash; Claude saw the same crash and called it Minor, because the exit code stays 1 and nothing passes wrongly. It is graded by the stricter half.

Every finding is to be fixed in this branch by a fresh builder; round 2 goes to Codex. "fixed" above is the decision; round 2 checks that it is true.

The failures both halves saw in the self-test of their own copies (740 and 741 of 744) came from copies without `node_modules` or git data; the builder's runs in the worktree and in a staged tree passed 744 of 744.
