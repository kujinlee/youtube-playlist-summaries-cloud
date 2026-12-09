# Round 2 — `fix-807-doc-selection` — coordinator — Codex half; NOT CONVERGED

```yaml
round: 2
fixes_nontrivial: true
subject: fix-807-doc-selection
halves:
  claude: gap
  codex: ran
findings:
  - id: R2-CX-H1
    severity: HIGH
    disposition: fix
  - id: R2-CX-H2
    severity: HIGH
    disposition: fix
```

REVIEW GAP: claude — alternation

Subject `e51541fe`. Half: `docs/reviews/codex/fix-807-doc-selection-r2-codex.md`. Self-test 617/617; M8–M11 each red on
their named case. Both findings attack the r1 fold's NARROWED rule (an allow-list of docstring-read spellings, a
display exemption, and a bare-name scope rule), which the coordinator accepted for its measured cost (3/20 FULL vs
20/20 under r1's written rule).

- **R2-CX-H1**: `argparse.ArgumentParser(description=__doc__)` STORES the value; `DOCS / p.description` then opens
  the file the docstring names. The display exemption dropped the target, and through the import closure its
  importer too. A keyword argument is not display-only.
- **R2-CX-H2**: introspection the spelling list does not know (`inspect.getmembers(f)` matched by `endswith("doc__")`,
  and reassigning `__doc__` from it) reaches a function docstring; the bare-name scope rule kept none.

**The class, not the instances:** an ALLOW-LIST of the ways a docstring can be read is unsound by construction —
Python has unbounded introspection spellings. The fold must invert it: blank a module's docstrings only when its
code (docstrings already blanked) shows NONE of a conservative DENY-LIST of introspection signals, and say in the
docstring which spellings remain outside the bound (e.g. exec of a computed string). The display exemption
survives only where the stored value provably cannot be read back. Fix is to be MEASURED on the same 20 commits;
if the sound rule costs materially more than 3/20, the trade-off goes back to the coordinator, never a narrowed
rule shipped silently.
