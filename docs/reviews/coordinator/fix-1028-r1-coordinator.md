# Backlog #1028 and #1025 (quoted tilde, brace words): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1028
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: write-target
    disposition: fixed
    summary: "a quoted ~ after >& writes under HOME in bash 3.2; the reader placed it under the cwd"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: write-target
    disposition: fixed
    summary: "a quoted substitution in a >& target runs; the reader called it data"
  - id: CL-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: lexer
    disposition: fixed
    summary: "a backslash-newline between $ and ( hides a substitution"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: write-target
    disposition: fixed
    summary: "no case refused an unsafe >& target"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: write-target
    disposition: fixed
    summary: "the _scratch_file docstring was false for >&"
```

Reviewed head: aefa4e4f2c520f0db8b77b3f52ac035419ad1d4c.

Claude: NOT CONVERGED, three MAJOR. Codex: CONVERGED, no findings, on a sampled comparison and the suite. Claude's
three were each reproduced against /bin/bash 3.2.57 with a stand-in, so they stand.

Fixed at 23fa8663f (WIP), 6c3c9098c, 137dfa56a and 48d3b3b08. The fold went past the five findings:

- one operator reader, `_op`, for redirections and separators: `&\⏎>` is `&>` to bash, and was read as data;
- a redirection with no command word, and a heredoc with no command before it, are kept and judged. The heredoc form
  came from an automated security pass on the fold; it was already open at d0270c5f7;
- a descriptor number of any length is a descriptor. The fold itself had limited it to nine digits, which let
  `awk 0000000001>/dev/null '…'` be read as an argument. The same pass caught it before round 2;
- `${…}` holding a quote, backslash, backtick, `(` or `{`, and `$[…]`, count.

A later security pass found one more, fixed at d83932246 before round 2: an unquoted heredoc body holding `$(sh)` or a
backtick can run text held as data elsewhere in the command. Three pipe spellings were open on master too; three that
write the text to a file first were counted on master and lost on the backlog #1022 branch. Self-test 1096/1096; its mutant and
the neighbouring one were killed by hand.

As the fold agent reported it: the new harmful cases are red on d0270c5f7, except the long-descriptor inputs, which are
red on 23fa8663f only; 132,917 session commands, no verdict changed. Self-test 1095/1095.
NOT RUN: the mutation sweep, and any bash other than 3.2.57.

The fold is large for a five-finding round, so round 2 reads the whole fold diff and not only the named fixes.
