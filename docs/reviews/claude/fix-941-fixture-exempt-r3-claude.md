Reviewed head: 23997e0d1860e5ac48272becbfad948562693917

# Round 3 — `fix-941-fixture-exempt` — Claude half (adversarial)

**What I ran, against HEAD `23997e0d1`:**
- `python3 scripts/check-fixture-variation.py --self-test`: 83/83 passed, rc 0.
- The plain run: `fixture variation OK — 3217 parameter(s) examined across 122 file(s); 97 known-unvaried ratcheted, 115 exempt`.
- `python3 scripts/check-plan-code.py --anchors .`: every anchor resolves exactly once (116 manifests, 8841 entries).
- 14 write-form probes, plus 5 scratch mutations of `scripts/check-fixture-variation.py`. Both ran on a
  `git archive HEAD` copy under the session scratchpad, never in the worktree.

**The claim holds.** A second module-level write by `=`, `: T =`, an augmented operator, unpacking, a subscript
store or a statement `.update` is reported. That includes writes inside `if`, `try`/`except`/`except*`/`finally`,
`with`, `for`, `while ... else` and `match` bodies (probed one by one). `def`/`class` bodies are skipped, so
`_self_test_body`'s `global EXEMPT, KNOWN_UNVARIED, EXAMINED_KEYS` rebinding (line 2264) causes no false
refusal: the real-file case and the plain run are both green. I found no BLOCKER and no Medium. Three Lows follow.

## Findings

### CL3-L1 (Low) — try/except order: the refusal message lists writes out of source order and can name the wrong "later" kind
`scripts/check-fixture-variation.py:2172-2174` (block order) and `:2209` (`later`).
`_module_stmts` visits `body`, `orelse`, `finalbody`, then `handlers`, then `cases`. In a `try`, Python's order
is body, handlers, else, finally. So `bound[n]` is not in source order, and `bound[n][1:]` (taken as "the later
writes") can be wrong. Probe:

```
try:
    import x
except ImportError:
    EXEMPT = {'a': 1}      # line 4
finally:
    EXEMPT |= {'b': 2}     # line 6
```
gives `EXEMPT: written 2 times at module level (line 6 `|=`, line 4 `=`); one literal per ratchet — a later `=`
silently replaces the earlier copy`. At run time the `=` on line 4 runs first and the `|=` on line 6 extends it,
so the message has it backwards. The refusal still fires, so detection is fine: only the wording and order are
off. This is the CL1-L3 wording contract, broken in a shape r1 did not test. **Fix:** sort `bound[n]` by line
before building the message, or build `blocks` as body, handlers, orelse, finalbody. Add a case with an
except-then-finally pair.

### CL3-L2 (Low) — two walked block kinds the code and backlog row 941 say are "Seen" have no case: `match` cases and `finally`
`scripts/check-fixture-variation.py:2172` (`"finalbody"`) and `:2174` (`cases`). Backlog row 941 "Seen" lists
`try`/…/`finally` and `match` bodies.
Scratch mutations, each run with the full self-test:
- deleting line 2174 (`blocks += [c.body for c in getattr(node, "cases", [])]`): **83/83 passed** (survives);
- `("body", "orelse", "finalbody")` → `("body", "orelse")`: **83/83 passed** (survives);
- controls: deleting the `handlers` line → 82/83, and the Starred branch → `return []` → 82/83 (both killed).

The behaviour is right today: I probed `match` and `finally` writes and both are reported. But two of the stated
"Seen" forms are protected by nothing, so a refactor of `_module_stmts` can drop them silently. `for` and `while`
bodies have no case either. They share the `body` field with `if`, so they are covered by accident, not by
intent. **Fix:** add two cases, a re-binding inside a `match` case and one inside a `finally:`, and pin each with
a mutation (the two edits above) in `scripts/mutations/check-fixture-variation.json`.

### CL3-L3 (Low) — two module-level forms are neither seen nor in the stated bound: `type NAME = …` and a non-statement `.update`
`scripts/check-fixture-variation.py:2159-2166` ("WHAT IS NOT SEEN") and backlog row 941 "Not seen".
- `EXEMPT = {}\ntype EXEMPT = dict\n` → `[]`. A PEP 695 `type` statement (`ast.TypeAlias`) binds the name at
  module level. The local interpreter is Python 3.14.4, where it parses. It is the same kind of thing as the
  bounded "a `def`/`class` NAMED like a ratchet", but it is not listed.
- `EXEMPT = {}\n_ = EXEMPT.update({'a': 1})\n` → `[]`. `.update` is seen only as an expression statement, which
  the comment says. The Not-seen list names "mutating methods other than `.update`" but never says that `.update`
  inside an expression (an assignment value, `or`, a call argument) is missed.

Neither is a way the ratchets are maintained, so per r2's CX2-L1 disposition these belong in the bound, not the
scan. Related cosmetic issue: `EXEMPT['a'] |= …` is labelled `` `[k] =` `` in the message, though the comment
spells it `NAME[k] op= …`. **Fix:** add "a `type NAME = …` alias" and "`.update(…)` other than as a statement" to
the code comment and the backlog row's Not-seen list. Optionally have `_written` keep the operator for a
subscript AugAssign.

## What I tried that did NOT refute it
- False refusal on this file: the `global` rebinding in `_self_test_body` and its fixture literals are skipped (no
  def/class descent), and the self-test and plain run are green.
- Ambient pass: the pasted-twice case derives its block from the real `EXEMPT` AnnAssign and expects exactly one
  message, so it would go red if the file already had a duplicate. The per-ratchet positive cases use disjoint
  keys, so only the rebinding can report.
- The 8 manifest mutations: the anchors resolve. I re-derived by reading that each `expect` case depends on the
  mutated line. The `> 2` threshold kills the pasted-twice case (2 writes). Dropping `AugAssign` kills the `|=`
  case. The bare-annotation edit makes `EXEMPT: dict` a write and kills its case.
- Chains (`EXEMPT = KNOWN_UNVARIED = {}`, one write each), annotated and augmented subscript targets, `except*`
  (TryStar has `handlers`), and `.update` before the first `=`: all behave as stated.

VERDICT: CONVERGED
