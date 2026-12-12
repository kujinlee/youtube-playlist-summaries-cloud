# Round 3 — `fix-941-fixture-exempt` — coordinator — Claude CONVERGED with three Lows; all three folded

```yaml
round: 3
fixes_nontrivial: true
subject: fix-941-fixture-exempt
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: exempt-write-scan, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: deliverable, fix_induced: false, component: exempt-write-scan, disposition: fixed}
  - {id: CL3-L3, severity: Low, aim: deliverable, fix_induced: false, component: exempt-write-scan, disposition: fixed}
```

REVIEW GAP: codex — alternation (rounds 2+ run one half).

**Subject:** `23997e0d1`. Review: `docs/reviews/claude/fix-941-fixture-exempt-r3-claude.md` (verdict CONVERGED).

- **CL3-L1 (Low) → FIXED.** `_module_stmts` visits a `try`'s `finalbody` before its handlers, so the refusal listed
  the writes out of source order and could call the later write by the wrong kind. The collected writes are now
  sorted by line before the message is built. New case: an `=` in `except` then a `|=` in `finally`, which asserts
  the order (line 4, then line 6) and the "extends or overrides" wording. Separately, `EXEMPT[k] |= …` is now
  labelled `` `[k] |=` `` instead of `` `[k] =` ``, with a case of its own.
- **CL3-L2 (Low) → FIXED.** The `match` case walk and the `finalbody` walk had no case. Two cases were added, in each
  of which the second write sits ONLY in that block, and two mutations in `scripts/mutations/check-fixture-variation.json`
  name them (pin 50 -> 52, one `scripts/sweep-growth.jsonl` row of 58 s).
- **CL3-L3 (Low) → FIXED (text).** A `type NAME = …` alias and `.update(…)` used other than as a statement are now in
  the code's "WHAT IS NOT SEEN" comment and in backlog row 941's "Not seen" list. Neither is a way the ratchets are
  maintained, so per r2's CX2-L1 disposition they belong in the stated bound, not the scan.

Self-test 83 -> 87 (four new cases).

## Mutant results, before and after

Each mutant ran on a scratch copy (`git archive HEAD | tar -x` plus the working edits), with the full self-test, never in
the worktree.

| Mutant | Before (r3 review, HEAD `23997e0d1`) | After (this fold) |
|---|---|---|
| delete the `cases` walk line | 83/83, SURVIVED | 86/87, KILLED by "a re-binding inside a module-level `match` case is refused" |
| `("body", "orelse", "finalbody")` -> `("body", "orelse")` | 83/83, SURVIVED | 85/87, KILLED by "a re-binding inside a module-level `try`'s finally block is refused" (and the except-then-finally case) |
| delete the new sort by line (control for CL3-L1) | not applicable (no sort) | 86/87, KILLED by the except-then-finally case (got line 6 `|=` first and the "replaces" wording) |

The `[k] |=` label change moved the line that r1's subscript-store mutation anchors to. That anchor is re-bound to
`return [(t.value.id, f"[k] {kind}")]` -> `return []`, and its `expect` now also names the new `[k] |=` case. On a
scratch copy it goes 85/87, KILLED by both cases.

Round 3 was a fold with non-trivial fixes (`fixes_nontrivial: true`).
