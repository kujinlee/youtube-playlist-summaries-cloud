# Round 1 — `fix-924-recheck-rounds` — coordinator — both halves NOT CONVERGED: re-checks can be chained past the cap

```yaml
round: 1
fixes_nontrivial: true
subject: fix-924-recheck-rounds
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-H1, severity: High, aim: deliverable, fix_induced: false, component: round-kind, disposition: fixed}
  - {id: X1-H2, severity: High, aim: deliverable, fix_induced: false, component: round-kind, disposition: fixed}
  - {id: X1-H3, severity: High, aim: deliverable, fix_induced: false, component: cap-decision, disposition: fixed}
  - {id: CL1-H1, severity: High, aim: deliverable, fix_induced: false, component: thrash-gate, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: round-kind, disposition: fixed}
  - {id: CL1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: round-kind, disposition: fixed}
  - {id: CL1-M3, severity: Medium, aim: deliverable, fix_induced: false, component: round-kind, disposition: fixed}
  - {id: CL1-M4, severity: Medium, aim: deliverable, fix_induced: false, component: cap-decision, disposition: fixed}
  - {id: CL1-M5, severity: Medium, aim: deliverable, fix_induced: false, component: cap-decision, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: cap-decision, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: instrument, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: documentation, disposition: fixed}
```

**Q0:** a rule that decides which review rounds count towards the cap; the risk is that it becomes a way around the cap. Instrument:
sequences of rounds in real scratch repositories, old against new decisions over every recorded subject, and the merge gate's own reader.

**Subject:** `ac9157b5`. Reviews: `docs/reviews/codex/fix-924-recheck-rounds-r1-codex.md`, `docs/reviews/claude/fix-924-recheck-rounds-r1-claude.md`.

**What the fold is asked to do** (a fresh agent; `fixed` above is the disposition chosen, and round 2 checks it):

- **Measure from the last bug hunt, not the previous round** (X1-H2, CL1-M1, CL1-M2): the changed lines, and whether a finding was
  left unfixed, are both taken over everything since the last bug hunt.
- **Evidence must exist** (X1-H1, CL1-M3): both commits must resolve before two equal heads count as "nothing moved", only flagged ids
  that no earlier round answered count, and a round that records a new finding on an unmoved tree is a bug hunt.
- **Undecidable is its own kind** (CL1-M4): it uses up the cap, but it does not let `filed` answer a finding.
- **At the cap** (CL1-M5, CL1-L1, X1-H3): `filed` answers a Medium or Low of any round; a Blocking finding that was filed and never
  closed stops a STOP, whichever round filed it; a non-trivial fix of a non-BLOCKER in the last bug hunt is a HOLD.
- **The merge gate** (CL1-H1): a round is left out only if the gate's own reader accepts it.
- **CL1-L2, CL1-L3:** the seven missing cases, and "from the 4th bug hunt" in the other documents.

X1-H3 is older than this branch. It is fixed here because the fix belongs to the same decision.

**Loosening answers.** All six are answered by both halves. `130a6b31c135` is "finding" from the Claude half (CL1-H1), so the
last round is Claude's.

**Next:** the fold, then round 2, the Codex half.
