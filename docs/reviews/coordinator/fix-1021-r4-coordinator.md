# Round 4 — `fix-1021` — coordinator — ⛔ NOT CONVERGED: one BLOCKER (C4-1) folded; five findings FILED

REVIEW GAP: codex — alternation

```yaml
round: 4
fixes_nontrivial: true
subject: fix-1021
halves:
  codex: skipped
  claude: ran
findings:
  - {id: C4-1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: line-readers, disposition: fixed}
  - {id: C4-2, severity: Major, aim: deliverable, fix_induced: false, component: half-job-keys, disposition: filed}
  - {id: C4-3, severity: Major, aim: deliverable, fix_induced: false, component: job-identity, disposition: filed}
  - {id: C4-4, severity: Minor, aim: deliverable, fix_induced: false, component: line-readers, disposition: filed}
  - {id: C4-5, severity: Nit, aim: deliverable, fix_induced: false, component: aggregate-keys, disposition: filed}
  - {id: C4-6, severity: Nit, aim: deliverable, fix_induced: false, component: aggregate-keys, disposition: filed}
```

Claude half on head `1919c0131` (`docs/reviews/claude/fix-1021-r4-claude.md`). The capped hunt (review-method §0 Q4c):
only a BLOCKER is fixed.

**Held:** about 30 YAML forms (block scalars, flow steps, anchors, duplicate keys, matrix, step-level `if`/`shell`,
tabs, lone CR, CRLF, BOM) refused by `--results`; every needs JSON GitHub can produce for a cancelled, skipped,
failed or missing half refused. Self-tests 79/79 and 136/136; two r3 mutations hand-killed with green controls.

**C4-1 — BLOCKER, folded.** The line readers split on `\n` only; U+2028, U+2029 or U+0085 hides an extra
`shell: true {0}` key on a line every reader treats as one, while PyYAML (pure and libyaml) reads the key — the
aggregate step would run `true` and `verify` goes green unchecked. Not fix-induced: it predates round 3's change.
Fix: `workflow_problems` refuses the file as unreadable when `splitlines()` and `split('\n')` disagree; one case
per character. Not verified on GitHub's own parser (if it ignores these breaks, C4-1 is MINOR — fixed anyway,
fail-closed).

**Filed (one backlog row):** C4-2 (a quoted `"continue-on-error"` or a `defaults` shell on a half passes; master
has it too), C4-3 (a second job named `verify`; master has it too), C4-4, C4-5, C4-6 (all fail safe).

**Route:** fold C4-1 only; no round 5 bug hunt (capped) — the fold is verified by its red→green cases and mutation.
