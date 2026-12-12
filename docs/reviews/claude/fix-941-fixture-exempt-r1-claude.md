Reviewed head: 2de232fc5968540b611fb68f76ca24ebde58165f

# fix-941-fixture-exempt — round 1, Claude half (adversarial)

Subject: `git diff origin/master...HEAD` (0fbabd68d, 2de232fc5). Backlog #941: a second module-level
assignment to a ratchet name in `scripts/check-fixture-variation.py` replaced the first copy without any warning.

## What was run

All runs used a clean extract of HEAD (`git archive HEAD`) in the scratchpad. The shared worktree was not
usable for this: while the Codex half was running, its untracked probe files `scripts/.review941-*.py` were
in `scripts/`, and the population case reported them as discovered but not pinned. That run gave
**72/73, rc=1**. The cause was the environment, not the branch. The files are gone now.

| Run | rc | Last line / failing cases |
|---|---|---|
| `--self-test`, clean HEAD | 0 | `73/73 passed` |
| plain invocation (ci.yml:864), clean HEAD | 0 | `fixture variation OK — 3217 parameter(s) examined across 122 file(s); 97 known-unvaried ratcheted, 115 exempt with a written reason` |
| fix reverted (the #941 block in `_duplicate_ratchet_keys` deleted) | 1 | 68/73: the three per-name cases, the `\|=` case, the pasted-module case. The bare-annotation case passes, as it should, because it is a negative |
| mutation 1 (`> 1` → `> 2`) | 1 | 68/73: exactly the 5 cases its `expect` names |
| mutation 2 (AugAssign dropped) | 1 | 72/73: only the `\|=` case |
| mutation 3 (bare annotation counted) | 1 | 72/73: only the bare-annotation case |

Manifest entries: 45, and `expected_mutations.py` says 45. The docstring says `# 73 cases`, and the suite counts
73. The backlog #941 closure note says six cases, five red on the old code, and three mutations. All of it matches what I measured.

## Refutation item 1: bindings the guard does not see

I ran `_duplicate_ratchet_keys` from HEAD directly on each form, with `EXEMPT = {}` first:

| Second binding | Reported? |
|---|---|
| `EXEMPT = X = {...}` | yes |
| `del EXEMPT` then `EXEMPT = {...}` | yes (counted as 2; acceptable) |
| `EXEMPT, Y = {...}, 2` / `[EXEMPT] = [...]` | **no** |
| `(EXEMPT := {...})` | **no** |
| inside a module-level `if True:` / `try:` | **no**. The loop walks `tree.body` only, so it never enters `If`/`Try` bodies |
| `for EXEMPT in ...` / `with ... as EXEMPT` | **no** |
| `def EXEMPT` / `class EXEMPT` / `from x import EXEMPT` | **no** |
| `globals()['EXEMPT'] = ...` | **no** |
| `EXEMPT.update({...})` / `EXEMPT['k'] = v` | **no** |

How realistic each is for this file: the defect being fixed was a paste of a whole literal block at column 0.
That is a top-level `AnnAssign`, and the guard catches it. The pasted-module case shows this on the real file.
A paste that ends up inside an `if`/`try` would need re-indenting. Tuple, walrus, for/with, def/class, import and
`globals()` are not ways anyone extends a ratchet dict. The file has no module-level `if`/`try` holding a ratchet.
Only module-level assignments are ratchet names; the `EXEMPT = ...` lines at 2415-2480 are inside self-test functions.

## Findings

- **CL1-L1 (Low)**: `scripts/check-fixture-variation.py:2149-2157`. Augmented `|=` counts as a second binding, but
  the two equivalent ways to override a key do not: `EXEMPT.update({...})` and `EXEMPT['k'] = v`.
  Failing input: `EXEMPT = {'a.py': 'r'}\nEXEMPT['a.py'] = 's'\n` returns `[]`, and the later value wins.
  The repeated-key scan does not see it either, because it is not in a literal. The `|=` clause was chosen on the grounds that "it
  overrides the first copy's keys", and that argument covers these two forms just as well. Nobody writes this today. Fix: either count
  module-level `Subscript` assignments and `.update` calls on a ratchet name, or state the bound in the comment.
- **CL1-L2 (Low)**: `scripts/check-fixture-variation.py:2149`. The binding scan does not enter module-level
  compound statements. Failing input: `EXEMPT = {}\nif True:\n    EXEMPT = {'a': 1}\n` returns `[]`. The
  `MODULE BODY ONLY` comment explains why the scan skips function bodies. It does not say that top-level `if`/`try`
  bodies, which Python still runs at import, are also skipped. Unrealistic for a paste (see above). Fix: state it as a bound in the comment.
- **CL1-L3 (Low)**: `scripts/check-fixture-variation.py:2163`. The message says "the last silently wins" for `|=`,
  but `EXEMPT |= {'b.py': 's'}` with disjoint keys only adds; nothing is discarded. Refusing it is a defensible
  policy (one literal per ratchet). The wording is wrong for that form. Wording only.
- **CL1-L4 (Low)**: `scripts/mutations/check-fixture-variation.json:590`. The commit removed the file's trailing newline
  (master ends `]\n`). `json.load` does not care. Cosmetic.

Refutation item 2 (false refusals): none. The plain CI invocation and the self-test both pass on clean HEAD. The
one bare annotation pattern is tested negative, and no `del`/`|=` on a ratchet exists in the file.

Refutation item 3: confirmed in full (table above).

VERDICT: CONVERGED
