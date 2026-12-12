Reviewed head: 0aed3408ebe9ac382c2b9b0ddff6ffaf643cfbc2

# fix-940-batch-ci-refresh — round 1, Claude half (adversarial)

Subject: `git diff origin/master...HEAD` (89d370245, 0aed3408e), backlog #940. This round was asked to REFUTE the fix.

## What was run (all against 0aed3408e)

| Run | Result |
|---|---|
| `python3 scripts/batch-ci.py --self-test` (branch, unmodified) | `244/244 self-test cases passed`, rc 0 |
| Mutant A, `renew(n)` -> `renew(2)` in `_refresh`, applied to a `git archive HEAD scripts` copy | `243 passed, 1 FAILED`, rc 1. The only failure is `⛔ backlog #940: a renewal refused before PR 15's refresh names PR 15, ...` (got `(1, False, True, 'MERGED')`) |
| Mutant B, `bind(v["headRefName"], c)` -> `bind("pr2", c)` | `243 passed, 1 FAILED`, rc 1. The only failure is `⛔ backlog #940: T7 row 6 for PR 15 ...` (got `--branch pr2`) |
| Mutant C (mine, probing refutation item 1's "LAST member"): `_land_steps` calls `_refresh(run, root, branch, members[-1], v, trees[-1], out, renew, bind)` in place of `m, ..., want` | **`244/244 self-test cases passed`, rc 0. It SURVIVES** |
| `check-plan-code.py --anchors` | every anchor resolves exactly once (116 manifests) |
| `check-fixture-variation.py` | OK, 115 exempt with a written reason |
| `check-sweep-growth.py --base origin/master` | growth 18.4 s, allowance 19 s: OK |
| `gen-backlog-page.py --self-test` | 254/254 |
| batch-ci manifest entries for `scripts/batch-ci.py` | 172, the same as the pin |

## Refutation items

1. **A different hard-coded value.** `renew(14)` / `renew(15)`: the PR 15 case needs `PR #15's` in the STOP line, and the
   older backlog #836 case (`batch-ci.py:3007-3009`) needs `PR #2's`, so a hard-coded number dies in one or the other.
   `bind("pr15", c)` dies on the PR 2 T7 row 6 case (`batch-ci.py:3058-3062`, `--branch pr2`). The new T7 case tells
   PR 14 apart from PR 15 in number (STOP line), branch (bind and push refspec `pr15`), sha (`--sha r15`, the pushed
   head, not `h15`) and first parent (`r15^1 == h15`). **But a POSITIONAL hard-coding is not caught: see CL1-M1.**
2. **Anything else on only one member.** The positional gap (CL1-M1). Also the second parent, for every member (CL1-L1).
3. **Ambient reasons.** None found. The refusal comes only from `renew`, the one place that writes `PR #N's refresh was
   not pushed` (`batch-ci.py:1285`). The fake gate (`fake_gate`, `batch-ci.py:2309-2326`) answers `--release` with rc 0
   whatever `gate["rc"]` is, so `_give_up` does not raise and the rc 1 is the ask's. `gh.on_ready` and `gate["rc"]` are
   reset right after (`batch-ci.py:3266`). The batch's members are asserted to be `[14, 15]`. Mutants A and B each fail
   ONLY the case their manifest entry names (table above). The reworded EXEMPT reasons
   (`check-fixture-variation.py:1627-1629`) are true: the suite refreshes PR 2 on `pr2` and PR 15 on `pr15`, and each
   mutant is killed by a backlog #940 case. They are true about the VALUES; they do not claim position is varied.
4. **Pin, count, sweep row, closure note.** Pin 170 -> 172 equals the 172 manifest entries. 240 -> 244 equals the four
   new `case(` calls (fixture, refusal, T7 row 6, re-run) and the measured 244/244. The sweep-growth row's 19 s covers
   the measured 18.4 s. The backlog #940 closure note is accurate for its own FAILS IF (PR number or branch), which
   now holds.

## Findings

### CL1-M1 (Medium) — every refreshed member is the LAST member of a two-member batch, so a positional hard-coding passes

`scripts/batch-ci.py:1345` (the `_refresh` call in `_land_steps`); fixtures at `batch-ci.py:2826-2829` (main batch
`[(1, h1), (2, h2)]`, PR 2 refreshed) and `batch-ci.py:3263` (`[14, 15]`, PR 15 refreshed).

Both refreshes in the suite happen at index 1 of 2, which is also `members[-1]` and `trees[-1]`. Mutant C replaces the
current member and its tree with the last member's (`members[-1]`, `trees[-1]`), and the full self-test stays
244/244, rc 0 (run above). In a batch of three or more whose middle member turns DIRTY, that code would build a commit
whose first parent is the LAST member's head and whose tree is the whole batch's, and push it to the MIDDLE member's
branch (`v` is still the current member's view, so the push goes to `v['headRefName']`). That is an outward write of
wrong content to a PR branch. `tree != want` cannot stop it, since `want` would be `trees[-1]` too.

This is the class backlog #940 was filed for, a land refresh tested at only one sample, here on the position axis
rather than the number/branch axis. The brief's refutation item 1 asks exactly this ("the LAST member's number instead
of the current one"), and the answer is yes. It is outside the row's own written FAILS IF, which is why this is Medium
and not High.

**Fix:** refresh a member that is NOT the last: a three-member batch whose middle member turns DIRTY after the first
lands, with the same STOP-line, bind, push and first-parent assertions. Add a mutant at the `_refresh` call site
(`members[-1]` / `trees[-1]`) that its case must kill. If it is deferred, file it as a backlog row and say in the two
EXEMPT reasons that values are varied but position is not.

### CL1-L1 (Low, pre-existing) — the refresh's SECOND parent (origin/master) is asserted for no member

`scripts/batch-ci.py:1417` (`commit-tree tree -p m["head"] -p master`). `grep '\^2' scripts/batch-ci.py` finds nothing,
and no manifest entry targets `"-p", master`. The cases check the first parent and the tree only. If the second
parent were dropped or wrong, the tree assertion would still hold, and the commit would no longer say it merged master.
This is older than this branch. File it.

VERDICT: NOT CONVERGED
