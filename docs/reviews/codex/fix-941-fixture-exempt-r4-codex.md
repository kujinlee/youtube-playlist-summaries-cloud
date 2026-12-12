<!-- codex-review: model=gpt-6.1-terra -->

VERDICT: CONVERGED

## Findings

none

The re-bound r1 mutation still removes subscript-store detection, matching its original intent. The fold does not weaken any existing assertion, and the documented seen forms are covered by the scan.

## What I ran

- `git diff 23997e0d1..HEAD -- scripts/ docs/backlog.md` — reviewed the fold and its surrounding implementation.
- `python3 scripts/check-fixture-variation.py --self-test` — passed, 87/87.
- `python3 scripts/check-fixture-variation.py` — passed; 3,217 parameters examined.
- `python3 scripts/check-plan-code.py --anchors .` — passed; all anchors resolve exactly once across 8,843 entries.
- On a scratch copy created with `git archive HEAD | tar -x -C <tmpdir>`, ran the self-test after each isolated deletion:
  - Delete the `cases` walk — exit 1, 86/87; killed by “a re-binding inside a module-level `match` case is refused.”
  - Drop `finalbody` — exit 1, 85/87; killed by the except/finally ordering case and the finally-only re-binding case.
  - Delete the sort — exit 1, 86/87; killed by the except/finally ordering case.
- Called `_duplicate_ratchet_keys` with same-line writes in both orders, a try nested in match, and a write in try’s else — all returned the expected source order and replacement or extension wording.
