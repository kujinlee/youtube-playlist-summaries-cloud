# Round 4 — `explain-w2-seam` — coordinator — Claude half NOT CONVERGED: a replaced `bin/python3` blinds every later run

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w2-seam
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL4-H1, severity: High, aim: deliverable, fix_induced: false, component: world-boundary, disposition: fixed}
  - {id: CL4-L1, severity: Low, aim: deliverable, fix_induced: false, component: world-boundary, disposition: fixed}
```

REVIEW GAP: codex — alternation

**Subject:** `14c79099`. Review: `docs/reviews/claude/explain-w2-seam-r4-claude.md`.

`disposition: fixed` records what the round-4 fold is briefed to do; it is true once that fold lands.

**What this head holds beyond the round-3 document.** Round 3's fold grew after that document was written: the world's
`hook` directory may hold only what it was built with and its log (`676d427c`), and the world's own site-packages path is
closed by empty files named `lib` and `lib64` (`417091dd`, `14c79099`).

- **CL4-H1 (BLOCKER, folded).** It passes the three tests of `docs/review-method.md` §0 Q4c: a concrete input, run through
  the real `acceptance()` with a false "every step MET", and a fix inside `mkt_isolate.py`. The fold records the name and
  target of each link `build_world` made in `bin/`, and `boundary` requires exactly those before every run.
- **CL4-L1 (Low, fixed as one sentence).** From round 4 a Low is filed. This one is a missing sentence in the bound of the
  docstring the fold already rewrites, so it is written there and no row is filed.

**Thrashing or prose floor?** Neither. Per finding: X3-H1 (round 3) is on master; CL4-H1 is on master, at `b627205c` and at
`27d0a17c`. No fold caused either, so the Phase 6 trigger is not armed. Both are in `world-boundary` and have one shape: a
name the world made is not checked for what is at it. The fold is therefore asked to list every name `build_world` makes
and show each is checked, not only `bin/`.

**Next:** round 5, the Codex half, on this fold. It is the last round: findings are filed, and a BLOCKER also holds the
branch for the owner.
