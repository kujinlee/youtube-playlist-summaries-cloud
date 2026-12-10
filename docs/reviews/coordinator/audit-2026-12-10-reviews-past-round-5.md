# Audit: why reviews went past round 5 after the 10-31 cap

**Written 2026-12-10** by a read-only audit agent, for the owner's decision of that day: a re-check of changed code does not
count as a review round (`docs/superpowers/specs/2026-10-19-rounds-to-convergence-is-rising-design.md`). It is a lead: the
coordinator has not re-derived its counts. Its scripts were in a session scratch folder and are not kept.

**Verdict: the claim is only partly right.** Most rounds past 5 are re-checks (40 of 69, 58%), and 34 of those 40 recorded nothing. But one re-check found a real BLOCKER (`push-hook-quoted` r8), and two found Mediums. The other 29 rounds are not re-checks. Do not drop re-checks as a class.

**The set.** origin/master `f80fc68e` gives 31 subjects and 69 rounds at r6+. The page's 25 is the same rule on its older master, `eef80f27` (56 rounds). Six subjects landed later: `fix-848`, `fix-863-redesign`, `land-1208`, `land-1208b-shards`, `comp-suite-s3-types`, `explain-w2`. 11 of the 69 rounds ran before the cap shipped (PR #457, 10-31 23:36).

| Group | Rounds | Before / after cap | Subjects |
|---|---|---|---|
| A. Re-check | 40 | 6 / 34 | 24 (17 have only A rounds past r5) |
| B. Checking a BLOCKER (or High) fix | 17 | 4 / 13 | 9 |
| C. Small findings fixed, not filed | 4 | 0 / 4 | 3 |
| D. Redesign under the old name | 3 | 0 / 3 | 3 |
| E. Owner approved | 2 | 1 / 1 | 2 |
| F. Cap not followed | 3 | 0 / 3 | 3 |
| G. Cannot tell | 0 | | |

## Every round, with a deciding line per cluster

| Group | Rounds | Deciding line |
|---|---|---|
| A, merge or rebase | `stalled-work` 6, 9; `guards-cannot-run` 6; `false-hold-judgment` 6; `sweep-pin-select` 6-8; `regen-fresh` 6, 8; `dirty-no-ci` 6; `memory-shape-check` 6, 7; `explainer-port-631` 7, 8; `land-1208` 6; `hook-master-guard` 10; `marketplace-inventory` 7 | "exists only because `d71e8bb5` merged origin/master" |
| A, CI fix | `stalled-work` 7, 8; `held-pins-head` 6; `idle-stop-guard` 6; `stalled-work-prompt-skip` 6; `build-811-t5` 8; `fix-848` 7; `fix-863-redesign` 6, 7; `land-1208` 7, 8 | "two commits made after round 7 to fix CI" |
| A, flagged lines | `suite-cost-b` 6; `regen-fresh` 7; `held-pins-head` 7; `stop-hook-warning-label` 6; `push-hook-quoted` 8, 10 | "Only a later round of the same half can clear them" |
| A, cost table, comment or count | `idle-stop-750` 6; `explainer-port-631` 6; `land-1208b-shards` 6; `transcript-page` 7; `hook-master-guard` 9; `derived-mutation-total` 10 | "counts the cost table as guarded code that no round had seen" |
| B | `derived-mutation-total` 6-9; `mutation-early-stop` 6; `hook-master-guard` 6, 8; `push-hook-quoted` 6, 9; `rm-backup` 6-8; `dashboard-retire-spec` 7; `decision-buttons` 6; `transcript-page` 6; `build-811-t5` 6, 7 | "Rounds 4-8 ran past the cap on BLOCKERs" |
| C | `push-hook-quoted` 7; `comp-suite-s3-types` 6, 7; `explain-w2` 6 | "both Lows are FIXED rather than filed" |
| D | `hook-master-guard` 7; `dashboard-retire-spec` 6; `build-811-t9` 6 | "the BLOCKER removed by a redesign" |
| E | `marketplace-inventory` 6; `fix-848` 6 | "the one extra half the owner approved" |
| F | `marketplace-inventory` 8; `comp-suite-s3-types` 8; `explain-w2` 7 | `explain-w2`: "The code is unchanged since ce17a31f" |

**Group B against the three BLOCKER tests** (my reading of the records; nothing re-run). Of the 13 after the cap:
- **Met, 9:** `hook-master-guard` 6, 8; `push-hook-quoted` 9; `rm-backup` 6-8; `decision-buttons` 6; `build-811-t5` 6, 7.
- **Not met, 3:** `push-hook-quoted` 6 (the fix added a script), `transcript-page` 6 (Phase 6 later found no BLOCKER), `dashboard-retire-spec` 7 (a spec).
- **Unclear, 1:** `mutation-early-stop` 6 (the feature was withdrawn).
- Even those that met the tests broke the cap as written: a round 5 BLOCKER should HOLD the PR for you, not be folded. These rounds earned their cost, since `hook-master-guard`, `rm-backup` and `build-811-t5` each found another BLOCKER.

## Group A: can these rounds be dropped?

| What changed since the previous round | Rounds | Found |
|---|---|---|
| A branch file, fully explained by a clean merge of master | 3 | nothing |
| Only manifests or cost tables | 4 | 1 Medium (`explainer-port-631` 7) |
| A branch file, with a hand resolution or new code | 26 | 1 Medium (`land-1208` 8: a test row that cannot fail); 2 rounds with notes only |
| No guarded file; flagged answers only | 6 | 1 BLOCKER (`push-hook-quoted` 8), 1 Low |
| Rebase (`hook-master-guard` 10) | 1 | nothing |

- 33 of 40 touched a file the branch changes. Only the 3 clean merges look safe to drop; the other 26 can be made cheaper by reviewing only the delta.
- `push-hook-quoted` 8: an option of about 1.1 MB made the push hook silently allow what master denies. The fault was older than round 7, so a review of only what changed would have missed it.
- A re-check can also miss: `stalled-work` 6 passed a merge with a duplicate settings key, which CI then caught.

## What would have prevented each group

- **A:** merge master and run CI before the last round; let the other half clear a flagged finding.
- **B:** enforce the HOLD at round 5, or decide that a BLOCKER fix always gets one scoped check.
- **C:** let `filed` count as answered from round 4. `check-review-decision.py` counts it as OPEN, so it contradicts the cap. Two subjects' records (`comp-suite-s3-types`, `explain-w2`) say this is why they fixed or declined instead.
- **D:** refuse a round after a redesign unless it uses the `-redesign-r1` name.
- **F:** the checker wants two clean rounds in a row. Replayed today, it still says ROUND_OWED after `comp-suite-s3-types` r7 and `explain-w2` r6. `marketplace-inventory` 8 came from a `NO-REVIEW:` HOLD.

## Which test separates a re-check from a bug hunt?

| Test | Hunts wrongly excused (of 29) | Re-checks missed (of 40) |
|---|---|---|
| Git only: nothing changed beyond what master explains | 5 | 31 |
| Record only: the previous round folded nothing | 4: `build-811-t9` 6, `fix-848` 6, `comp-suite-s3-types` 8, `explain-w2` 7 | 3: `marketplace-inventory` 7, `transcript-page` 7, `land-1208b-shards` 6 |
| **Best:** previous round folded nothing, AND a branch file moved or this round answers flagged lines | **1:** `fix-848` 6 | **4:** those 3 plus `hook-master-guard` 10 |

"Folded nothing" must mean no `fixed` finding AND `fixes_nontrivial: false`; an unreadable record counts as a hunt. I fitted the test to these same 69 rounds, so expect it to do worse on new ones.

**Ways around the cap:**
- **File it, then fix it anyway.** `fix-848` 6: round 5 deferred everything, then about 149 changed lines followed.
- **Redesign after an all-filed round.** `build-811-t9` 6 is caught only because its verdict names a commit from another tree; with the right commit it would be excused.
- **Call new logic a "CI fix" or "merge".** `land-1208` 6 carried 34 new cases. `transcript-page` 5 (outside the set) was a CI fix that held a BLOCKER, and this test would not count it.
- **Trust `fixes_nontrivial` alone.** It was `false` on rounds that did fix findings, which would excuse `push-hook-quoted` 7 and `comp-suite-s3-types` 6.
- **Merge master first.** That would turn a repeat hunt like `explain-w2` 7 into a "re-check" if the merge touches a branch file.

**Suggested guards:** the script decides, never the author; a re-check names its base and head commits; any fold after it makes the next round count; a BLOCKER found in a re-check still follows the BLOCKER rule; a size limit. At 60 changed lines the test excused no hunt but missed 13 re-checks.

## What counts rounds today, and what each needs

| Place | Today | Needs |
|---|---|---|
| `check-review-decision.py` | No cap. `converged` and `thrashing_component` read the last two rounds; `sequence_error` needs 1..N with no gaps | A derived round kind; the cap on hunts only; skip re-checks in the last-two logic; `filed` answered from r4. Keep one number series |
| `check-review-recorded.py` | Counts no rounds; asks whether a round saw the final tree. `master_explains` already excuses clean merges | Keep accepting re-check verdicts. Best home for the git half of the test |
| `check-review-rounds.py` | Both halves or a `REVIEW GAP:` per round; owns the file names | Nothing if re-checks keep `-rN-` names; a new name needs its parser changed |
| `check-decision-scheme.py` | Counts every round in its medians and `rounds_at_termination` | Count hunts only, and re-derive the pinned median of 4 the same way, or old and new will not compare |
| `check-merge-ready.py` (not on your list) | A finding clears only by a higher round number of the same half; thrashing reads the last two records | Re-checks must keep rising numbers. An empty re-check must not hide thrashing |
| `docs/review-method.md` §0 Q4b, Q4c | "6+ never"; "Round 4 is the tree-identity round as well as the BLOCKER round, never one of each" | Both lines rewritten, the test defined once. Pointers in `dev-process.md`, `plugins.md` and `process-checklists.md` checked |

## Could not be determined

- **How many subjects would still pass the cap** under the new rule: I did not sort rounds 1-5.
- **What the checker said at the time:** I replayed today's version. It cannot read `push-hook-quoted`'s records at all (`aim='adjacent'`).
- **Exact deltas for `derived-mutation-total` 7-10:** r7 and r9 have no verdict commit. For r10, git shows r8's fold, which r9 had already reviewed.
- **Arguable placements:** `derived-mutation-total` 8 and `rm-backup` 7 could be D; `push-hook-quoted` 8 is a re-check by cause but ran as a full hunt.
