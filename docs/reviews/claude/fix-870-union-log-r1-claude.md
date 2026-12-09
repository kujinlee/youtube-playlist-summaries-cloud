Reviewed head: a6eadc723467e10abf7c2dc71e66f6d2bf93367e

# backlog #870 — check-review-recorded append-only-log rule — round 1, Claude half

Subject: `git diff origin/master...HEAD` on branch `fix-870-union-log` (scripts/check-review-recorded.py,
scripts/mutations/check-review-recorded.json, scripts/mutations/expected_mutations.py).

Mandate: refute "the gate never clears a round that did not see branch-authored guarded content".

## Gates run

- `python3 scripts/check-review-recorded.py --self-test` in the worktree: **302/302 passed**.
- Control: the PR #714 shape (branch appends B, round, master appends C and D, merge resolved as the union),
  built by the fixture harness below and run through `round_tails` with real git:
  origin/master's script gives `['scripts/sweep-growth.jsonl']` (charged); HEAD's script gives `[]`. The
  new rule is load-bearing.
- Three of the eight new mutations, hand-applied to `git archive HEAD` copies under scratch (that copy has
  3 environment-only failures with no mutation, 299/302: the `docs/superpowers/specs/m4/` derivation case
  and the two merge-delta r4 BLOCKER cases, because the archive is not a git checkout):
  - "a branch row the round never saw is not checked" (drops `(now - master) <= seen and `): 295/302; its
    named case `#870: a row the branch added AFTER the round is the branch's, unseen` goes red, plus three more.
  - "the base's own rows are not counted as master's": 298/302; named case
    `#870: a row only the base holds is master's (merge base is older)` goes red.
  - "`_log_side` ignores the round's uncommitted overlay": 298/302; named case
    `#870: a round handed the branch's row UNCOMMITTED saw it (the overlay is read)` goes red.

Fixture harness: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev870/fx.py` (HEAD
script) and `fx2.py` (same fixtures, also runs origin/master's script). Every fixture starts from the
control: base `{A}`, branch `{A,B}` + round, master `{A,C,D}`, merge resolved `{A,B,C,D}`; then one extra
commit on the branch after the round. Rows are `{"row": "<X>"}`.

| Fixture (after the round) | origin/master | HEAD |
|---|---|---|
| F1 duplicate the branch's own reviewed row B | charged | **cleared `[]`** |
| F2 duplicate master's row C | charged | **cleared `[]`** |
| F10 copy master-TIP row E onto the branch without merging | charged | **cleared `[]`** |
| F3 delete master's merged-in row C | charged | **cleared `[]`** |
| F3b merge resolved "ours" (drops C, D), no later commit | cleared | cleared |
| F4 edit own row B -> B2 | charged | charged |
| F5 reorder all rows | charged | cleared |
| F6 chmod 100644 -> 100755 | charged | **cleared `[]`** |
| F7 insert a blank line | charged | cleared |
| F8 `--base` a stale ref (before C, D) | charged | charged |
| F9 `--base` a ref that does not exist | charged | charged |
| F11 round on an uncommitted overlay `{A,B}`, HEAD commits `{A,B,X}` | charged | charged |
| F12 log replaced by a symlink whose target text is a seen line | charged | charged |

## Findings

### R1-CL-B1 — BLOCKER — the set rule clears an unreviewed duplicate row, and the consumer pays it out as allowance

`scripts/check-review-recorded.py:977` (`return (now - master) <= seen and seen <= now`) over
`scripts/check-review-recorded.py:1312` (`frozenset(...)`), justified by the STATED BOUND at
`scripts/check-review-recorded.py:970`: *"a branch line byte-identical to one of master's, or a duplicate of
a line the round saw, is not seen as new ... an identical line adds nothing a reviewer did not read."*

That justification is false against the file's only consumer. `scripts/check-sweep-growth.py:275`
`allowance()` is a **multiset** difference (`collections.Counter`), and its docstring at
`scripts/check-sweep-growth.py:56` says so: every extra copy of a row is one more row the branch adds, and
its `seconds` are summed into the allowance.

Fixtures F1, F2, F10 above: each is charged on origin/master and cleared on HEAD. What the consumer does with
the same rows (its pure `allowance`, run directly):

```
fork rows [A]; head [A, B(600), B(600)] -> 1200     # F1: the reviewed row duplicated doubles the allowance
fork rows [A,C(900)]; head adds dup C   -> 900      # F2: a copy of master's spent row is new allowance
```

F10 is the same shape through the tip: the base tip's lines count as master's in this gate, but
check-sweep-growth measures from the FORK point, where the copied row is absent, so it is the branch's
allowance there.

So after a converged round a branch can append a byte-copy of any row (its own or master's), raise the
mutation sweep's predicted cost by that row's seconds, and pass both gates with no round having seen the
allowance it is spending. This is exactly the contract the mandate states, broken, and a regression from
origin/master, which charged all three. **Fix:** compare as multisets (`collections.Counter` of the lines,
which is what the consumer uses): branch-authored = `Counter(now) - Counter(onto) - ...` in a way that does
not let a master copy cover a branch copy, and require it to be `<=` `Counter(seen)`; add F1 and F2 as
cases (they go red on the current `frozenset` rule). Then delete or correct the STATED BOUND.
Note for the fix: taking `max(onto, base)` per line as master's count, not `onto + base`, or a row present on
both master sides counts twice and covers one branch duplicate.

### R1-CL-M1 — MEDIUM — deleting a master row after the round clears; the gate relies on a different gate to catch it

`scripts/check-review-recorded.py:977`, the `seen <= now` arm, and its docstring at
`scripts/check-review-recorded.py:968` ("A DROPPED LINE CHARGES"). Only lines the round SAW are protected
from deletion. Fixture F3: after the round the branch deletes master's merged-in row C; HEAD clears (`[]`),
origin/master charged. A deletion is branch-authored guarded content the round never saw.

Downstream mitigation, verified by reading not by running: `check-sweep-growth.py` `allowance()` refuses
"a row on the base was edited or removed" when a fork-point row is missing at HEAD, and after the merge C
is on the fork point, so CI would refuse F3 there. That makes this MEDIUM, not HIGH — but this gate's own
docstring promises the drop charges, and it does so only for seen lines. Either state the bound ("a
master row the branch deletes after the round is left to check-sweep-growth") or require
`onto_lines <= now` as well (master's merged-in rows must all survive), which is cheap and keeps the
gate's claim self-contained. F3b (the merge itself resolved as "ours") is cleared by BOTH scripts, so it
is pre-existing and not charged to this PR.

### R1-CL-L1 — LOW — an executable-bit flip on the log after the round now clears

`scripts/check-review-recorded.py:943` (`if p in logs: return True`) bypasses the tree-ENTRY comparison
that `_final_entries` exists to make (its docstring records an r2 Blocking for exactly a mode-only change).
`_log_side` reads blob text only. Fixture F6: chmod +x after the round; origin/master charged, HEAD clears.
Harmless to the consumer (a 100755 blob is still a regular file to `snapshot()`), so LOW; a symlink or
submodule swap is still charged (F12; a non-blob `cat-file blob` fails to `None`). Cheapest fix: in
`_log_side`, clear only when HEAD's entry mode equals the round's (or is `100644`).

### R1-CL-L2 — LOW — reorder and blank-line edits after the round now clear

F5 and F7: cleared on HEAD, charged on origin/master. Both are inert for the consumer
(`allowance` is order-free; `parse_ledger` skips blank lines), and the docstring states the order bound,
so this is noted, not a defect. The blank-line clear is not stated anywhere; one clause in the docstring
would close it.

## Mandate items with no finding

- Edit of an existing row (F4): charged — the edited line is new and the old one is dropped.
- Stale or unknown `--base` (F8, F9): charged; an unreadable master side only adds branch lines.
- Shallow clone / no merge base: `onto=None` makes the merge-base side `None` (read as no lines), and
  `main` refuses first via `changed_paths`; covered by the existing `#426 trap 3` case. Not separately
  fixtured.
- Uncommitted overlay (F11): the overlay blob is what the round saw; a committed line it lacked charges.
- Paths outside `APPEND_ONLY_LOGS`: `_log_side` skips them before any git call and `round_tail`'s new early
  return fires only for members of `logs`, so `same()` is unchanged for them; the self-test's
  `scripts/rows.jsonl` twin stays charged in both real-git cases. Not checked byte-for-byte against
  origin/master's output on a large corpus.
- "The decision log is prose": `is_prose("docs/reviews/decision-scheme/decision-log.jsonl")` is `True`;
  `is_prose("scripts/sweep-growth.jsonl")` is `False`.

## Not checked

- The full mutation sweep (`check-plan-code.py --mutate`) and the remaining five new mutations; only three
  were hand-applied, and in a `git archive` copy, not a checkout.
- That `expected_mutations.py`'s 109 -> 117 count matches the manifest (not counted).
- The two edited pre-existing mutation anchors (`master_side(head, onto, guarded),\n`) resolve exactly once —
  inferred from the self-test passing, not run through the harness.
- `main()` end to end with a real `--base origin/master` on this repository; fixtures drive `round_tails`.
- CRLF / non-`\n` separators: `_blob_lines` splits on `\n` only while the consumer uses `splitlines()`; no
  fixture showed a clear from the difference, but it was not searched exhaustively.

VERDICT: NOT CONVERGED
