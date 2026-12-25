# Backlog #1028 and #1025 (quoted tilde, brace words): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1028
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: write-target
    disposition: fixed
    summary: "the mutation for an unsafe >& target survived the case it names"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: lexer
    disposition: declined
    summary: "a harmless $[1] or quoted parameter default beside held trigger text is refused"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: heredoc-body
    disposition: fixed
    summary: "an escaped substitution in an unquoted heredoc body was refused though bash prints it"
```

Reviewed head: 560c0d9b33b97de01d65a7f977c40c3166c1c612 (Codex half).

REVIEW GAP: claude — alternation

Codex: NOT CONVERGED, three MINOR, none of them a command let through. The fold agent reproduced all three.

Fixed at a639773e2:

- CX-1: a new case where only the other segment holds the trigger; the mutation is bound to it.
- CX-3: `$(`, `${`, `$[` or a backtick behind an odd run of backslashes is data; an even run still counts.
- CX-2 is declined: telling the harmless forms apart needs a reader of arithmetic and of `${…}`, and a refusal is the
  safe direction. The bound is stated in `_Lexer._dollar`.

The coordinator then checked nine spellings with a backslash-newline beside the `$`, the backtick or the backslashes,
against /bin/bash with a marker, and three controls. Every one bash ran, the reader counts. `\$` + newline + `(sh)` is
refused though bash runs nothing: the safe direction.

As the fold agent reported it: self-test 1099/1099, 451 mutations, anchors OK. NOT RUN: the mutation sweep, and any bash
other than the local one.
