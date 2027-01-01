# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1152
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the stand-in programs
    disposition: fixed
    summary: "Three stand-ins put the interpreter's path in shell double quotes: a dollar sign or a backtick in it is expanded. CL1-5 is the same."
  - id: CL1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the guard against an exit
    disposition: fixed
    summary: "--set-after reads check-features.py's parser too, without the guard: an exit with 0 was a silent success."
  - id: CL1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the guard against an exit
    disposition: fixed
    summary: "A function of goal-tree.py that ends the program had no guard."
  - id: CL1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: two commands in one call
    disposition: fixed
    summary: "--add with --migrate-kinds printed a proposal, ended with 0 and did not say that the entry was not added."
  - id: CL1-4
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the guard against an exit
    disposition: fixed
    summary: "Only a plain function was guarded, not one kept in a cache."
  - id: CL1-6
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the mutations
    disposition: fixed
    summary: "The interrupt mutation was wider than its name and reddened a case of another row."
```

Both halves on 73ab560ca. Codex: NOT CONVERGED, one finding, filed as Major. Claude: CONVERGED, six Minors. **Ruled: all fixed, one further round.**

**CX1-1, lowered to Minor and fixed.** True at two sites, and the Claude half named a third. Row #1053 asks for a space, which these three already bore; a dollar sign or a backtick in an interpreter's path is an input nobody here meets, and the result is a red suite, never a false pass. All three now quote with `shlex.quote`. Codex asked for cases as well: none added at the three sites, whose own suites are the case when they run under such a path. I ran all three so, with an interpreter under a folder named ``od'd $x`y``: check-plan-gate-marker.py 129/129, mkt_isolate.py 112/112, check-explain-waves.py: 521/521 self-test cases passed.

**CL1-1, CL1-2, CL1-4.** The guard now hands out goal-tree.py as well, and covers everything that can be called and is no class. `--set-after` says "nothing was written". `--done` reads goal-tree.py after it closed the entry, so there an exit is a warning that the thread was not checked, not CANNOT RUN.

**CL1-3, wider than reported.** Any two ledger commands in one call carried out the first and dropped the rest without a word. Now refused, with nothing done.

**CL1-6.** The interrupt mutation now lets only an interrupt and an exit be caught. The second one named there stays: its extra red cases are about the same defect.

**Mutations run on the fold:** the nine of backlog #1151, five of them new, all red through the cases they name.

**No verdict record for the Claude half.** I committed the fold before recording it, and record-review-verdict.py then refuses, rightly. Its verdict is the last line of its file; the Codex half left a record for the same commit.

**Flagged lines.** `9b94b56218ba` and `90dff0d38df7`: answered "not a loosening" by Codex.
