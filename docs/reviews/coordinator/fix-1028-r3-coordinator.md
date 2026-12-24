# Backlog #1028 and #1025 (quoted tilde, brace words): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1028
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL3-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: heredoc-body
    disposition: fixed
    summary: "a mutation on the git-data proof's heredoc clause survives, because a newer check answers first"
  - id: CL3-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: lexer
    disposition: fixed
    summary: "a for variable evaluated as arithmetic inside an array subscript runs a command and is read as data"
  - id: CL3-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: assigns-ahead
    disposition: declined
    summary: "for PATH in a directory is not seen as an assignment"
  - id: CL3-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: heredoc-body
    disposition: declined
    summary: "a plain braced HOME in an unquoted heredoc body is refused though bash only prints it"
```

Reviewed head: b16b4508f5ad78fd5bdf3d1de3fe7e3cfb4bf1c2 (Claude half).

REVIEW GAP: codex — alternation

Rounds 2 and 3 both carry fix-induced findings in `heredoc-body`, so this is thrashing. The design review it calls for is
`docs/reviews/architecture-review-2026-12-24-heredoc-body.md`. Its cause: four readers each know a different part of what
bash expands in an unquoted body.

REDESIGNED → fix-1028-open-body

The redesign, by removal: an unquoted heredoc body holding `$` or a backtick is not proven data. "Fixed" and "declined"
above are the redesign's answers, built on this branch after this record and reviewed under the new id:

- CL3-1: the shadowed clause and its mutation are deleted, so there is one place left to test.
- CL3-2: `${...}` is read through a closed allow-list.
- CL3-3 is declined: the planted program can already be run directly with no trigger text, so closing the `for` spelling
  removes nothing. The stated bound names it.
- CL3-4 is declined: the refusal becomes the stated bound. The review saw it in 0 of 1,540 real commands; the
  rephrase is to quote the delimiter.
