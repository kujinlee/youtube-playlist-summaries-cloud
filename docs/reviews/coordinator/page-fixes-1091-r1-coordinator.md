# Backlog #1091 and backlog #1085: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: page-fixes-1091
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: gen-goals-page
    disposition: declined
    summary: "the goals page has the same tilde fault, older than this commit and in a file it does not touch; it has its own row, backlog 1092"
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: gen-backlog-page
    disposition: declined
    summary: "an --out that is only a tilde now ends in a traceback, exit 1, nothing written; before, it wrote a file named with a tilde. An empty --out has always ended that way. A folder is not a page name"
```

**The loop is closed at 54b931cd8.** Both halves converged. Each put the old template heading back and saw the new case fail on it, and each saw the one new
mutation killed by the case it names.

The Claude reviewer reported that one of its probes wrote two files named zz-rev1091 into the real home folder and that it deleted them. The coordinator looked: none is there.

Not run: the whole sweep, a whole wave, and Linux. CI covers Linux, and the nightly sweep runs every manifest.
