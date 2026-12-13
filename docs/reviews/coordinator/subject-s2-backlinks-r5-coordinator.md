# Round 5 — `subject-s2-backlinks` (backlog #475 slice S2) — coordinator

```yaml
round: 5
fixes_nontrivial: false
subject: subject-s2-backlinks
halves:
  claude: ran
  codex: gap
findings:
  - {id: R5-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: backlog-rows, disposition: fixed}
  - {id: R5-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: backlog-rows, disposition: fixed}
  - {id: R5-CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: gen-backlog-page-subject-cases, disposition: filed}
```

REVIEW GAP: codex — alternation (round 4 was Codex; round 5 is Claude's turn).

Claude: CONVERGED on the retreat (a5bbaf98c). No title residue in code; the name is escaped on every path to
both pages; the cap, fstat refusal and subject reader are untouched and still killed. Hand kills: the
"reader lists the `<title>`" mutant reddens 1.30, 3.11 and 4.10 on 3.14 and 3.12; "drop `escape(name)`" reddens 1.11.
page_markup 150/150 and gen-goals-page 47/47 on a scratch copy; anchors resolve; sweep growth 93.1 s of 106 s.

- **R5-CL-L1 / L2 — fixed (text only).** Backlog #958 still cited the deleted title reader; #959's Fix told the
  next builder to reuse the frame round 4 falsified. Both rows corrected; #959 now names the quote attack.
- **R5-CL-L3 — filed as backlog #960.** 3.7 lost its key-bearing input with the title (fix-induced), and that
  exposed an older defect: a refused name drawn as a `<span>` gets a link injected by the final pass. The plan's
  three stale lines (279, 355, 527) are marked retired in this fold; the code fix and its case are #960.

**Thrashing is over** by the architecture review's own *Stop condition* (5): this round's findings are not in
`page-markup-title`, which no longer exists. The fold is text in `docs/` only.
