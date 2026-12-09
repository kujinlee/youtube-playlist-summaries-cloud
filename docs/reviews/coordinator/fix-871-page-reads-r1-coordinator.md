# Round 1 — `fix-871-page-reads` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-871-page-reads
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CX-M2
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CX-L1
    severity: LOW
    disposition: fix
```

Subject `c230b224`. Halves: `docs/reviews/codex/fix-871-page-reads-r1-codex.md`, `docs/reviews/claude/fix-871-page-reads-r1-claude.md`.

Both halves reproduced the fix's numbers (clean 735/735; a `write_page` that writes nothing: all 735 cases reached, 708 pass)
and found the same class: a guard that maps a missing file to `""`/`False` can hand a case its expected value.

- **R1-CX-M1** (`_wp`, ~5006): a missing FIRST page yields `False`, the expected value; the case passes without the page.
- **R1-CX-M2 = R1-CL-L1** (split-compose, ~8841): a missing `wrap.seen` reads `""`, so the membership check expected
  `False` passes; the Claude half built a mutant (`write_page` ignores `composer`) that this case let through.
- **R1-CX-L1**: backlog row 871 overstates: `_wp`/`_wq` use their own guards, and a missing page could satisfy a case.

Fold: each guarded read whose expected value a missing file could supply gains an explicit existence assertion in the
same case, so a missing page is red on its own; correct row 871's wording.
