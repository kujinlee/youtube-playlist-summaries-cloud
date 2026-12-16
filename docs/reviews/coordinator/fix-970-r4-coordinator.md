# Round 4 — `fix-970` (backlog #970) — coordinator — CONVERGED; past the round cap, the Low FILED

REVIEW GAP: claude — alternation (round 4 runs ONE half; Claude ran round 3).

```yaml
round: 4
fixes_nontrivial: false
subject: fix-970
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: head-read, disposition: filed}
```

Codex re-checked the round-2 fold and round 3's record, and reported **CONVERGED** with one Low.

**L1, filed as backlog #976.** Exit 128 from the path probe is read as "this head has no docs/backlog.md", but a head
whose tree object is missing or corrupt also exits 128. Round 3 noted the same thing as I3.

It is not caused by round 3, which changed no code; the probe came from the round-2 fold. This is round 4, past the
round cap, so a Low is filed rather than folded.
