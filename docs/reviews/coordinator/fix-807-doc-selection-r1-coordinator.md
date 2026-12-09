# Round 1 — `fix-807-doc-selection` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-807-doc-selection
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-H1
    severity: HIGH
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: accepted
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: filed
```

Subject `fa5407ab`. Halves: `docs/reviews/codex/fix-807-doc-selection-r1-codex.md`,
`docs/reviews/claude/fix-807-doc-selection-r1-claude.md`. Both: self-test 612/612 on Python 3.12 and 3.14; case (a) red
on origin/master's behaviour; every new mutation killed by its named case; the 20→3 FULL count reproduces (Claude) /
three commits replayed match (Codex). Claude half CONVERGED; Codex NOT CONVERGED on H1.

- **R1-CX-H1**: `_code_text` blanks every syntactic docstring, but a docstring is a runtime value: a target that reads
  `__doc__` and builds a path from it is dropped when another target also names that path (no FULL fallback). Fix:
  a module whose code reads `__doc__` (an `ast.Name`/`ast.Attribute` named `__doc__`, in the blanked text) keeps its
  docstrings — blank comments only. Case: Codex's fixture (`Path(__doc__)` under `docs`), red on fa5407ab; a mutant
  that ignores `__doc__` reads is killed by it.
- **R1-CL-M1**: the 20→3 counts FULL sweeps, not cost — a `docs/backlog.md`-only PR still selects 79 of 111, and the
  FULL cut-off is 53 named vs a 55.5 threshold. ACCEPTED as the row's status, not a code change: backlog #807 stays
  OPEN at landing (🟡, lever C done, the `docs` directory clause is the remaining cost), with that measurement.
- **R1-CL-L1**: a source containing a bare `\r` raises `IndexError` in `_code_text` or blanks a real code line (a
  dropped target). Unreachable through the file readers (they normalise `\r`), but the "errs toward MORE" comment is
  false there. Fix: a source containing `\r` is returned unchanged; case for both shapes.
- **R1-CL-L2**: `check-review-recorded.py`'s self-test depends on the scripts `check-schema-gates.sh` names, a link no
  selection rule sees (older than this change; it was hit only through a docstring). FILED as its own backlog row at
  landing.
