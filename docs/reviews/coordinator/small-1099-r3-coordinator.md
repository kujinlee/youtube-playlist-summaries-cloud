# Backlog #1099 and #1092, a self-test that left a process behind, and the tilde in --out: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: small-1099
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: gen-goals-page _at_home
    disposition: declined
    summary: "os.chdir(cwd) is the first line of the finally; if the start folder vanished mid-case, the lines after it do not run."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: gen-goals-page _at_home
    disposition: declined
    summary: "Started from a deleted or unreadable folder the suite is red, 117/118, where it was green."
```

REVIEW GAP: codex — alternation

Claude read `d2578421c`: CONVERGED, two Minors, both about a start folder that is deleted or unreadable.

**CL-1, declined here.** The case is the last of its suite, so no case runs with what it leaves, and it goes red by its name.
The reviewer's one-line move is made where this branch is joined with its neighbours; that joined code is reviewed again.

**CL-2, declined.** CI and the harness start a suite in a folder that exists, and the failure is loud and names its reason.

Nothing is folded, so the loop closes here.

**NOT RUN:** anything on Linux; this pull request's CI is the first run there.
