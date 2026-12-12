# Round 1 — `fix-941-fixture-exempt` — coordinator — Codex NOT CONVERGED, Claude CONVERGED; the write scan walks module-level compound statements and unpacking

```yaml
round: 1
fixes_nontrivial: true
subject: fix-941-fixture-exempt
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: write-scan, disposition: fixed}
  - {id: CX1-L1, severity: Low, aim: deliverable, fix_induced: false, component: write-scan, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: write-scan, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: write-scan, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: refusal-message, disposition: fixed}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: mutation-manifest, disposition: fixed}
```

**Subject:** `2de232fc5`. Reviews: `docs/reviews/codex/fix-941-fixture-exempt-r1-codex.md`,
`docs/reviews/claude/fix-941-fixture-exempt-r1-claude.md`.
**Fold:** `bac61dd76` (+ sweep-growth row `71eb41a8b`, 143 s).

One policy, stated in the code: **one literal per ratchet.** `_duplicate_ratchet_keys` now reports every module-level
WRITE to `EXEMPT`, `KNOWN_UNVARIED` or `EXAMINED_KEYS` after the first, not only a top-level re-binding. The comment
above the scan lists exactly what is seen and what is not.

- **CX1-M1 (Medium) = CL1-L2 → FIXED.** A new helper `_module_stmts` yields the module body and, recursively, the
  bodies of module-level `if`/`elif`/`else`, `try`/`except`/`else`/`finally`, `with`, `for`/`while` (and their
  `else`) and `match` cases. It does not enter a `def` or `class` body, because those are not module bindings, and
  this file's own `_self_test_body` rebinds `EXEMPT` under `global`. The repeated-key scan reads the same statements.
  Cases: a re-binding inside an `if`, inside a `try`'s `except` handler, and inside a `with` nested in an `else:`;
  a repeated key in a literal inside an `if`; an assignment in a `def` and in a `class` that must NOT count. All four
  positives were red before the fix.
- **CX1-L1 (Low) → FIXED.** `_written` reads an unpacking target: a tuple, list, starred or nested target that holds
  a ratchet name counts as a write. Case: `EXEMPT, Y = {}, 1` and `X, *EXEMPT = 1, 2, 3` after `EXEMPT = {}` report
  three writes. Red before the fix.
- **CL1-L1 (Low) → FIXED, by COUNTING them.** `EXEMPT[k] = v` (also `EXEMPT[k] op= v`) and an expression statement
  `EXEMPT.update(...)` now count as writes. The reason: they override a key exactly as `|=` does, and `|=` was
  counted on that ground. Declining them would make "one literal per ratchet" true of one spelling and false of the
  other two. Cases: the subscript store, the `.update` call, and a negative, `EXEMPT.get('a')`, which is a read and
  does not count. **Bound, stated in the code:** `del EXEMPT[k]`, other mutating methods (`setdefault`, `pop`,
  `clear`, `__setitem__`) and writes through an alias are not seen.
- **CL1-L3 (Low) → FIXED.** The message names each write and what a later one does, per kind. It no longer says "the
  last silently wins". Each write is listed as `line N` plus its kind. A later `=` "silently replaces the earlier
  copy"; a later `|=`, `[k] =` or `.update()` "silently extends or overrides its keys". When both kinds come later,
  the message names both. Cases: the `|=` case now expects the extend wording, and a further case has a `|=` and
  then a `=` after the first copy.
- **CL1-L4 (Low) → FIXED.** `scripts/mutations/check-fixture-variation.json` ends in a newline again, and keeps its
  `\uXXXX` escapes, so the diff against master touches only the #941 entries.

**What is still unseen, stated in the code comment:** a walrus `(EXEMPT := …)`, `globals()`/`vars()`/`setattr` on the
module, `import EXEMPT` / `from x import EXEMPT`, a `def`/`class` named like a ratchet, a `for EXEMPT in` or
`with … as EXEMPT` target, and anything inside a `def`/`class` body. None of these is a way this file's ratchets are
maintained (both reviews say so).

Self-test: 73 → 83 cases (10 new); 13 failed before the fix, counting the message rewording of the five earlier
positives. Mutations (5 new, 2 re-anchored, plus the unchanged `> 1` entry, each run by hand against a scratch copy of the tree):
8 of 8 KILLED by the case they name. 5 kill exactly their named cases. Three also turn other cases red, which the
harness allows, because it requires each `expect` case to be red, not only those: the `> 2` threshold (the r1 positives too), dropping
`AugAssign` (the replace-and-extend case too), and entering def/class bodies (the real-file and function-body cases
too). Manifest 45 → 50 (`expected_mutations.py` pinned).
Round 2 alternates: Codex half; Claude half is the gap.
