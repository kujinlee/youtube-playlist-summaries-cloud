# Round 2 — `fix-1016-t15-residuals` — coordinator — NOT CONVERGED (Codex); folded

REVIEW GAP: claude — alternation

Subject: backlog #1016, the three residuals of the explain-w2-t15 Phase 6 redesign, in `scripts/check-explain-waves.py`.
Codex (`docs/reviews/codex/fix-1016-t15-residuals-r2-codex.md`) reviewed head `e1eaa8985` and reported NOT CONVERGED
with 1 MEDIUM. The Claude half did not run this round: rounds 2 and later alternate. Fold commit: `30b0b8e00`.

```yaml
round: 2
fixes_nontrivial: false
subject: fix-1016-t15-residuals
halves:
  codex: ran
  claude: alternation
findings:
  - {id: CX-1, severity: Medium, aim: instrument, fix_induced: true, component: check-explain-waves, disposition: fixed}
```

**Is this round thrashing?** Not yet. CX-1 was caused by round 1's fix (Codex: "Cause: round-1 fold — yes"). The r1
CL-1 fold made `served()` attach the teardown leftover to a KeyboardInterrupt as a note, and nothing printed that note.
This is one fix-induced round. Thrashing needs two consecutive fix-induced rounds in one component, so a fix-induced
finding in round 3 would arm Phase 6.

## Rulings

### CX-1 (MEDIUM) — the outer seam dropped the teardown note carried by a Ctrl-C — FIXED

`accept_main()`'s `BaseException` handler now joins each entry of the exception's `__notes__` onto the CANNOT RUN line,
separated by `; `. rc stays 2. The output is still one line and still goes through `_printable`.
**Test first:** the new case "backlog #1016 r2 CX-1: a KeyboardInterrupt carrying the teardown's leftover as a note
ends the acceptance rc 2 with the CANNOT RUN line naming the note …" drives `accept_main` over an acceptance that
raises `KeyboardInterrupt` with the note `the teardown: port 12345 still answers`.
- Before the fix it was red, 294/295: got `(2, ['CANNOT RUN: KeyboardInterrupt'])`.
- After the fix it is green, 295/295, with
`CANNOT RUN: KeyboardInterrupt; the teardown: port 12345 still answers`.

## Verification (at `30b0b8e00`)

| Check | Result |
|---|---|
| `--self-test`, worktree (temp HOME) | 295/295 |
| `--self-test`, `git archive` copy with no `.git` (the unmutated control) | 295/295, rc 0 |
| new mutation "backlog #1016 r2 CX-1: the outer seam drops the exception's notes", archive copy | KILLED, 294/295, red case = its named case only |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once |
| `check-selftest-counts.py --only check-explain-waves.py` | verified (docstring 294 -> 295) |
| `check-ratchet-contract.py`, `check-docs.py` | OK |

Counts: self-test 294 -> 295; mutations 240 -> 241 (`expected_mutations.py` bumped).
