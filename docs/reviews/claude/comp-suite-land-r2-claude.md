Reviewed head: ea52b8bddc0a58fc0895fce475af6c6c26736f74

# comp-suite-land-s1s2 — review round 2, Claude half

Scope: only what changed after round 1 (Codex, at 3c69b829): commit c55434e4 (the edge-set pin in
`scripts/check-shipping-sets.py`), merge cb80cbfb (origin/master 28bf3eed, PR #728, backlog #893-#899), and the
full local CI gate list at ea52b8bd. Mandate: refute.

## Findings

### BLOCKER
None.

### HIGH
None.

### MEDIUM
None.

### LOW

**L1 — `scripts/check-shipping-sets.py`, `_self_test_body`, the pin's history comment names the wrong symbol.**
The new comment says goal-tree.py -> check-goal-status.py exists because goal-tree "loads `parse_status` to read a spec/plan
Status line". goal-tree.py never names `parse_status` (`grep -c parse_status scripts/goal-tree.py` -> 0). It loads the
module through `_CHECK_GOAL_STATUS = _sibling("check-goal-status")` and uses `living_documents`, `STATUS_LINE`,
`HEAD_LINES` and `NEGATED`. `parse_status` is reached only *inside* `check-goal-status.living_documents`. The edge itself,
its count and its hash are right (see below). Only the stated reason is wrong. A reader who trusts the comment and greps
goal-tree.py for the edge's cause will not find it. Fix (optional, docs-only): "it loads the module by stem
(`_sibling`) for `living_documents` and `NEGATED`". This does not block convergence.

## Verified (attempts to refute that failed)

1. **Pin 400 -> 401, only one edge gained, none lost.** I imported the worktree's own `check-shipping-sets.py` from a
   scratch driver, with no file edited, and called `pin_verdict(REPO, edge_pairs(REPO, tracked .py), pinned, [])` twice:
   - old pin `(400, "ac7f199cd1216399")` -> got `401, "04581281c7cda0fd"`, with `edges moved since the merge base with
     origin/master: {gained: ["scripts/goal-tree.py -> scripts/check-goal-status.py"], lost: []}`.
   - new pin `(401, "04581281c7cda0fd")` -> matches (3-tuple, no diagnostic).
   origin/master = merge base = 28bf3eed, so the diagnostic is measured against the base this branch will land on.
   The edge's source is real: `goal-tree.py` `_CHECK_GOAL_STATUS = _sibling("check-goal-status")`, added on this branch by
   S2 Task 4 (commits d1362399 through f01cfd51 in `origin/master..HEAD -- scripts/goal-tree.py`).
2. **The full shipping-sets self-test** at ea52b8bd: `241/241 self-test cases passed` (197 s).
3. **Mutation anchors.** I ran the anchor resolve from `2026-11-24-dashboard-retire.md` -> *The anchor resolve* over 113
   manifests and got `every anchor resolves exactly once`, rc 0. The only manifest entry near the pin, in
   check-shipping-sets.json ("backlog #868 pin_verdict diagnoses a pin that matches"), anchors on
   `if got[:2] == tuple(pinned):` in `pin_verdict`, not on the changed `pinned = (...)` line. No manifest anchors on the
   changed lines.
4. **The backlog merge (cb80cbfb).** I took a three-way line multiset over docs/backlog.md:
   expected = base + (master - base) + (branch - base), minus each side's removals, using base = merge-base(c55434e4,
   28bf3eed), master = 28bf3eed and branch = c55434e4. Against ea52b8bd, 0 lines are missing and 0 are extra. Line counts
   are base 897, master 904 (+7), branch 902 (+5) and head 909 (= 897 + 7 + 5). Rows run 890..904 in order, with
   #893-#899 before #900-#904, and no row id appears twice. Apart from docs/backlog.md, the merge brings in exactly master's
   6 files (`git diff c55434e4 cb80cbfb --stat` equals `git diff <base> 28bf3eed --stat`).
   `gen-backlog-page.py --self-test`: 253/253 passed. `check-features.py`: rc 0.
5. **The decision-log commit ea52b8bd** touches only `docs/reviews/decision-scheme/decision-log.jsonl` (+1 line).
   `check-decision-scheme.py` and its `--self-test` are both rc 0.

## Gate list (every `python3 scripts/check-*` step in .github/workflows/ci.yml, at ea52b8bd)

I ran 94 commands one after another, each under a 280 s alarm. `--base "origin/$GITHUB_BASE_REF"` became `origin/master`.
I left out `check-test-counts --results jest-results.json` (it needs a jest run), `check-review-recorded` (it needs the
PR's context), `check-plan-code --mutate` (the sweep) and `check-shipping-sets --self-test` (I ran it separately, item 2).

- **rc 0: 92 of 94.** This includes `check-plan-code.py --self-test`, which passed in full here: the expected
  node_modules noise did not appear.
- **`check-inventory.py` -> rc 3**, the D1 checkpoint ("FIRED over 29 phase-1 rows ... Stop: Human step H4"). The CI
  step maps rc 3 to a `::warning::` and exit 0, so CI does not treat it as red. Nothing on this branch touches it.
- **`check-selftest-counts.py --jobs 4` -> NOT RUN.** The 280 s alarm killed it (rc 142) while other sessions loaded the
  machine. Treat this as NOT RUN, not as a pass: CI's run is the measurement. Its `--self-test` is rc 0.

No gate is red.

VERDICT: CONVERGED
