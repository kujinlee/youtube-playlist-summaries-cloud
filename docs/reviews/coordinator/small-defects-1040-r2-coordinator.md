# Small tooling defects: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: small-defects-1040
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the start of Codex
    disposition: declined
    summary: "When the environment, and not the prompt, makes the command line too big, the message still names the prompt."
```

REVIEW GAP: claude — alternation

Codex on 21be27409: CONVERGED, one Minor. The four flagged ids are answered "not a loosening".

**CX2-1, declined.** The exit code is right in both cases: the fault is on this side, so nobody falls back. The message gives the prompt's length, and "4 characters" tells the reader that the prompt is not the cause. An environment over 1 MB does not occur here.

**An exception accepted.** The brief of the fold said that nothing refused today may pass. Of 60,000 generated workflows, 1,379 go from refused to passing. Each was refused only because a line of white space, or a tab and a comment, hid the jobs after it, and each passes on the old code too once that line is gone. Codex looked for such a file that holds an unpinned job and names the job in its probe. The four real workflows give the same answer as before.

**The bet before this round** (no Blocker, no Major) is won.

**Not covered by this round:** each mutation under CI's sweep, and Linux's limit of one argument. The fold's author ran 23 mutations, each killed by the case it names.

**Thrashing or prose floor?** Neither.
