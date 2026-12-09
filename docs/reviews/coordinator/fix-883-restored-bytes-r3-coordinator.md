# Round 3 — `fix-883-restored-bytes` — coordinator — Claude; CONVERGED (two LOWs filed as backlog #885)

```yaml
round: 3
fixes_nontrivial: false
subject: fix-883-restored-bytes
component: check-review-recorded
fix_induced: false
halves:
  claude: ran
  codex: "GAP: alternation — Claude took round 3"
findings:
  - id: R3-CL-L1
    severity: LOW
    disposition: file
  - id: R3-CL-L2
    severity: LOW
    disposition: file
```

REVIEW GAP: codex — alternation

The subject is `70a82a1e`. The review is `docs/reviews/claude/fix-883-restored-bytes-r3-claude.md`. It was asked to refute four things, and none held up:

- **The acceptance of R2-CX-H1 stands.** No cheap extra condition separates Codex's repro from a stacked squash-merge. A child that branched from its parent, or merged it as a fast-forward, has the same graph and the same trees as the repro. The reviewer prototyped the most plausible test (master's entry counts only if it came in through a merge): it refuses both stacked shapes too, and the self-test drops to 363/365, which is R1-CL-H1's false refusal coming back. The stated bound stays where it is written: the `round_held_master` docstring and the SCOPE text.
- **R2-CX-M1's wording is true** on 10 built combinations of rounds.
- **The new mutation** turns only its named case red, and the control case stays green.
- **Every gate passes:** 365/365 under both Pythons, sweep-growth 27.3 s within 28 s, namespace, docs, ratchet, counts, and 145 anchors exactly once.

Both LOWs predate round 2's fold, and neither is a wrong verdict. They are filed rather than folded, because a fold would cost another round for message text: backlog #885.
- R3-CL-L1: a branch cleared by the history bound gets the generic pass line, not one naming the bound.
- R3-CL-L2: the FAILS IF line still says "committed after it", and the mutation pin's history note is missing.
