# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 2 ruling (coordinator)

REVIEW GAP: claude — alternation: round 2 is the Codex half alone.

```yaml
round: 2
fixes_nontrivial: false
subject: small-defects-1152
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the guard against an exit
    disposition: fixed
    summary: "The guard's docstring says that a command reports CANNOT RUN; --done warns, since it has closed the entry by then."
```

Codex on d921b309a: CONVERGED, one Minor. **Ruled: fixed in the words, and one more round all the same.**

**Why a third round.** The run took under two minutes, and its "Not checked" names most of what was asked: the callers, most ledger commands, the nine mutations, Python 3.12. The one word CONVERGED does not stand for those.

**What I checked of it myself.** Callers: no command line in the repository gives two ledger commands in one call (`git grep` over all files but the reviews, the specs and plans and the mutation manifests). Python 3.12 and 3.14: 246/246. The mutations and the three suites under an odd interpreter path: run in round 1's ruling.

**The bet is held so far:** no Blocker, no Major.

**Flagged lines.** `9b94b56218ba`, `97e88d3aecb0` and `90dff0d38df7`: answered "not a loosening".

**Thrashing or prose floor?** Prose floor: one sentence of the fold's own docstring.
