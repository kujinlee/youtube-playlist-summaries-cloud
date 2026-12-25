# Backlog status: which value does each listed row take?

Two of the plan's open questions come first, because the answers below rest on them.

1. **The word map, as applied:** CLOSED, DONE, FIXED, MERGED, RESOLVED, SHIPPED → done; FILED, OPEN, PENDING, REOPENED → open; DEFERRED, PARKED → parked. It has already been applied to the rows it settles; changing an entry later is an ordinary edit of the rows that carry that word.
2. **The Item severity that replaced a tick:** a row whose Item cell leads with ✅ loses the tick and takes back a severity — the one its `(was …)` records when there is exactly one, else the one you name.

Measured at 073c40b33: 930 rows read. Settled by the rule: open 528, parked 3, needs-you 0, done 307. Left to you, by first reason: unmapped 56, contradicted-by-tick 25, done-word-reads-open 2, needs-you-candidate 0, item-tick-without-severity 9.

decision: backlog #471

**Decide:** how should the rows the rule could not settle be settled?
- answer the listed rows, any subset, one line each [recommended]
- change the word map first

No row is needs-you unless you answer it so; a row you do not answer stays as it is.

### First reason: unmapped (56)

| Row | Status now | Proposed | Reasons | Item |
|---|---|---|---|---|
| backlog #17 | `**SPEC WRITTEN, NOT CONVERGED — deferred pending ADR-0006 (2026-08-05).** 'docs/` | open | unmapped |  |
| backlog #20 | `**SCOPE NARROWED 2026-08-04** — the *concurrent* half is closed by the condition` | open | unmapped |  |
| backlog #23 | `**SPEC + PLAN COMPLETE 2026-08-24, both gated. Slice A only; B → backlog #60, C ` | open | unmapped |  |
| backlog #31 | `*(was #17 until 2026-08-11 — '17' had been assigned TWICE; renumbered because th` | done | unmapped |  |
| backlog #39 | `⟳ **2026-08-27 — THREE MORE INSTANCES IN ONE DAY, and one of them was created by` | open | unmapped |  |
| backlog #54 | `**FUNCTION HALF CLOSED, TABLE-VERB HALF STILL OPEN — filed 2026-08-19, split out` | open | unmapped |  |
| backlog #56 | `⟳ **NARROWED 2026-08-24** — the milestone half shipped in '/goals'; the reconcil` | open | unmapped |  |
| backlog #60 | `**BLOCKED on #22 / M5** — split from #23, 2026-08-23` | open | unmapped |  |
| backlog #64 | `half (1) ✅ 2026-08-24; half (2) at #59` | done | unmapped |  |
| backlog #78 | `🔵 **HALF (1) SHIPPED 2026-09-01 — half (2) still open, so this row stays 🟠.** Br` | done | unmapped |  |
| backlog #86 | `**FIX OPEN IN PR #210 — filed and fixed the same day, 2026-09-02.** The durable ` | open | unmapped |  |
| backlog #149 | `🟡 **TIER 1 DONE 2026-09-21 (F7 closed); TIER 2 DEFERRED (F3 open).** 'log_line' ` | open | unmapped |  |
| backlog #177 | `🟠 **PARTLY ADOPTED 2026-09-24 (PR #345) — §6 and §7 now GOVERN from 'docs/proces` | open | unmapped |  |
| backlog #196 | `🟠 **PARTLY CLOSED 2026-10-01 — the HOOK half is done, the POPULATION half is unt` | open | unmapped |  |
| backlog #208 | `⟳ **2026-10-25 PARTLY DONE — the inner-loop half is BUILT: '--mutate . --only <s` | open | unmapped |  |
| backlog #291 | `✅ **BUILT 2026-10-16**, '353dcef1'. Filed 2026-10-15 from round 4's Claude half ` | done | unmapped, item-tick-without-severity | item required (proposed none) |
| backlog #306 | `🟠 **PARTLY CLOSED 2026-10-24 — THE BACKFILL IS DONE AND THE INSTRUMENT STILL SAY` | open | unmapped |  |
| backlog #307 | `🟠 **PARTLY CLOSED 2026-10-19 — THE OVERFLOW IS FIXED, THE KEYING QUESTION IS UNT` | open | unmapped |  |
| backlog #318 | `🟡 **PARTLY CLOSED 2026-10-24 — 'refuted' IS IN THE VOCABULARY; 'ship-src-root-al` | open | unmapped |  |
| backlog #339 | `⟳ 2026-10-24: PARTLY — shipped: 'check-review-rounds'' round 2+ solo-half failur` | open | unmapped |  |
| backlog #347 | `owner question (answered 2026-10-28 through backlog #339) — filed 2026-10-24; ch` | open | unmapped |  |
| backlog #360 | `🟢 **BUILT 2026-12-03 — branch 'step-caps-360'; FALSIFIER PASSED** (throwaway dra` | open | unmapped |  |
| backlog #363 | `✅ **BUILT 2026-10-28** (branch 'goal-tree-log') — the owner's choice of 2026-10-` | done | unmapped |  |
| backlog #405 | `✅ **SUPERSEDED by backlog #481 (2026-11-02) — the METHOD was proven wrong; the G` | done | unmapped |  |
| backlog #408 | `🟠 **FIX BUILT 2026-11-07, branch 'regen-fresh' — not yet live.** Re-measured 202` | open | unmapped |  |
| backlog #444 | `✅ (was 🟡) **DECIDED 2026-11-27 02:45** — the trigger fired: 'regress.py' (run 11` | done | unmapped |  |
| backlog #465 | `✅ **BUILT 2026-11-02 on 'build-465'.** A command the simple parser rejects is sp` | done | unmapped |  |
| backlog #498 | `✅ built in this PR — filed 2026-11-04 from scoped-sweep r4 ('docs/reviews/codex/` | done | unmapped |  |
| backlog #507 | `✅ built in this PR` | done | unmapped |  |
| backlog #509 | `🟡 PARTLY DONE 2026-11-05 — PR #509: items (1)–(4), each step's goal, the NOW and` | open | unmapped |  |
| backlog #517 | `✅ built in this PR` | done | unmapped |  |
| backlog #518 | `✅ built in this PR` | done | unmapped |  |
| backlog #519 | `✅ built in this PR` | done | unmapped |  |
| backlog #520 | `✅ built in this PR` | done | unmapped |  |
| backlog #521 | `✅ built in this PR` | done | unmapped |  |
| backlog #522 | `✅ built in this PR` | done | unmapped |  |
| backlog #523 | `✅ built in this PR` | done | unmapped |  |
| backlog #533 | `✅ built in this PR — filed 2026-11-06` | done | unmapped |  |
| backlog #536 | `✅ built in this PR (PR #526) — filed 2026-11-06` | done | unmapped |  |
| backlog #537 | `✅ built 2026-11-06` | done | unmapped |  |
| backlog #688 | `🟡 **X2 FIXED 2026-11-24, X1 OPEN** on branch 'usage-hook-r4-findings': both exit` | open | unmapped |  |
| backlog #739 | `✅ **MOOT 2026-11-26** — '_master_ci', 'RUN_LIST_LIMIT' and 'post_cutover' were d` | done | unmapped |  |
| backlog #811 | `🟡 **S1b-2 (Task 12) BUILT 2026-12-07, not yet merged** — branch 'build-811-s1b-t` | open | unmapped |  |
| backlog #836 | `✅ 2026-12-10 (branch 'fix-836-batch-ci-lows'): 'land' asks the CI capacity gate ` | done | unmapped |  |
| backlog #837 | `✅ 2026-12-10 (branch 'fix-836-batch-ci-lows'): 'plan' no longer makes a local 'b` | done | unmapped |  |
| backlog #839 | `✅ 2026-12-10 (branch 'fix-836-batch-ci-lows'): the release after a failed send h` | done | unmapped |  |
| backlog #840 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): the runs of the recent query t` | done | unmapped |  |
| backlog #841 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): past the deadline the call clo` | done | unmapped |  |
| backlog #842 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): the age was never printed: it ` | done | unmapped |  |
| backlog #871 | `✅ **REVIEW DONE** (2026-12-09, 'docs/reviews/architecture-review-2026-12-09-871-` | done | unmapped |  |
| backlog #878 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): the self-test took a port and ` | done | unmapped |  |
| backlog #888 | `Build option O2 on a branch, test-first from the three probes; estimated about 6` | open | unmapped |  |
| backlog #889 | `Reap by pid after checking each command line; record the count before and after.` | open | unmapped |  |
| backlog #890 | `Wait for the trigger; then build O3 with a case for a live concurrent run that m` | open | unmapped |  |
| backlog #895 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): the scan compares the list's o` | done | unmapped |  |
| backlog #914 | `✅ 2026-12-10 (landed by the branch 'land-1210c'): 'patient_identity' spent its 5` | done | unmapped |  |

### First reason: contradicted-by-tick (25)

| Row | Status now | Proposed | Reasons | Item |
|---|---|---|---|---|
| backlog #90 | `**OPEN — filed 2026-09-03 at the user's request, explicitly "later".** The taggi` | done | contradicted-by-tick |  |
| backlog #105 | `**OPEN — filed 2026-09-08 at the user's instruction.** Raised by the fork that h` | done | contradicted-by-tick |  |
| backlog #111 | `pending — filed at the user's instruction, 2026-09-10, out of PR #287's r1 revie` | done | contradicted-by-tick |  |
| backlog #120 | `pending — found 2026-09-15 on PR #302, at the user's instruction to file ⟳ 2026-` | done | contradicted-by-tick |  |
| backlog #122 | `pending — found 2026-09-15 during PR #295 round 1 — ✅ **CLOSED 2026-09-16 — 17 e` | done | contradicted-by-tick |  |
| backlog #124 | `pending — found 2026-09-15 by PR #295 r5 ✅ **SUPERSEDED 2026-10-26 (audit)** — '` | done | contradicted-by-tick |  |
| backlog #125 | `pending — found 2026-09-15 by PR #295 r8; PR #295 is PARKED behind this ✅ **SUPE` | done | contradicted-by-tick |  |
| backlog #127 | `pending — found 2026-09-15 by PR #295 r8; travels with the parked restart featur` | done | contradicted-by-tick |  |
| backlog #152 | `🟠 **OPEN — a guard that reports a warning when it could not look** ⟳ re-rated 20` | done | contradicted-by-tick |  |
| backlog #174 | `🟡 **OPEN — filed 2026-09-23 at the user's request; the prior conclusion that it ` | done | contradicted-by-tick |  |
| backlog #189 | `🟡 **OPEN — filed 2026-09-26 at the user's request.** Sibling of backlog #174, wh` | done | contradicted-by-tick |  |
| backlog #213 | `🔴 **OPEN - filed 2026-10-01 after the FOURTH instance.** ⚠ Severity is 🔴 not for` | done | contradicted-by-tick |  |
| backlog #218 | `🟡 **OPEN - filed 2026-10-02.** Nothing is broken and no page has been lost; the ` | done | contradicted-by-tick |  |
| backlog #253 | `🟠 **OPEN — filed 2026-10-07** from PR #367 round 2 (Codex Medium 1), under the f` | done | contradicted-by-tick |  |
| backlog #255 | `🟡 **OPEN — filed 2026-10-07** from PR #367 round 2 (Codex Low 2), under the fili` | done | contradicted-by-tick |  |
| backlog #301 | `🟠 **OPEN — filed 2026-10-18.** The live instance is worked around by hand (senti` | done | contradicted-by-tick |  |
| backlog #305 | `🟡 **OPEN — found 2026-10-19 by the Phase 6 review, finding F1.** Cheaper than ba` | done | contradicted-by-tick |  |
| backlog #312 | `🔴 **OPEN — the INSTANCE is fixed and pushed; the CLASS has no mechanism.** ⚠ Thi` | done | contradicted-by-tick |  |
| backlog #322 | `✅ FILED 2026-10-20 from docs/reviews/architecture-review-2026-10-20-decision-rou` | done | contradicted-by-tick, item-tick-without-severity | item required (proposed none) |
| backlog #326 | `✅ FILED 2026-10-20 from docs/reviews/architecture-review-2026-10-20-decision-rou` | done | contradicted-by-tick, item-tick-without-severity | item required (proposed none) |
| backlog #350 | `🟢 **OPEN — filed 2026-10-24.** Not launch-relevant; the shipped cases close back` | done | contradicted-by-tick |  |
| backlog #351 | `🟢 **OPEN — filed 2026-10-24.** ✅ **FIXED 2026-10-24 on 'stub-gaps-and-fg-cycle'*` | done | contradicted-by-tick |  |
| backlog #354 | `🟠 **OPEN — filed 2026-10-25.** ✅ **FIXED 2026-10-26 on 'backlog-354-ts-gates'** ` | done | contradicted-by-tick |  |
| backlog #544 | `OPEN — filed 2026-11-07 from the merge of PR #522. ⟳ 2026-11-08 MEASURED TWICE M` | done | contradicted-by-tick |  |
| backlog #619 | `🟠 **FILED 2026-11-12** (Phase 6 of backlog #618) ⟳ 2026-11-13 **AMENDED by the P` | done | contradicted-by-tick |  |

### First reason: done-word-reads-open (2)

| Row | Status now | Proposed | Reasons | Item |
|---|---|---|---|---|
| backlog #822 | `🟢 fixed on branch 'explainer-serve-speed' (2026-12-05)` | open | done-word-reads-open |  |
| backlog #845 | `🟢 **FIXED 2026-12-08 — branch 'fix-845-readonly-refused'.** Cause: 'classify' ad` | open | done-word-reads-open |  |

### First reason: item-tick-without-severity (9)

| Row | Status now | Proposed | Reasons | Item |
|---|---|---|---|---|
| backlog #13 | `**✅ CLOSED — SHIPPED 2026-07-24** ('9a0806e', PR #13). 'app/dev-login/page.tsx' ` | done | item-tick-without-severity | item required (proposed none) |
| backlog #231 | `✅ **DONE 2026-11-15** — MEASURED: the first master sweep after PR #590 (backlog ` | done | item-tick-without-severity | item required (proposed 🟠) |
| backlog #335 | `⟳ **CLOSED, REOPENED THE SAME DAY BY ITS OWN FALSIFIER, RE-CLOSED** — r6 CLAUDE ` | done | item-tick-without-severity | item required (proposed 🟠) |
| backlog #382 | `✅ **FIXED 2026-10-27 (branch 'wrap-every-selftest').** Measured first, on 'd6783` | done | item-tick-without-severity | item required (proposed none) |
| backlog #392 | `✅ **FIXED 2026-12-14** on branch 'goal-tree-changed-since' — the served goal-tre` | done | item-tick-without-severity | item required (proposed none) |
| backlog #434 | `✅ **SHIPPED — PR #457.** The cap is written once in 'review-method.md' §0 Q4c; '` | done | item-tick-without-severity | item required (proposed none) |
| backlog #589 | `✅ **DONE 2026-11-09 on 'prune-merged-worktrees'** (PR #551; redesigned at its r1` | done | item-tick-without-severity | item required (proposed none) |
| backlog #610 | `✅ **DONE 2026-11-11** — PR #561` | done | item-tick-without-severity | item required (proposed none) |
| backlog #961 | `✅ **FIXED 2026-12-13** on branch 'fix-747-sweep-reprice'` | done | item-tick-without-severity | item required (proposed none) |

### How to answer

Answers are APPENDED over as many visits as you like; nothing above them is ever edited. At the first visit add a line that is exactly `## Answers so far` at the end of this file (it leaves this ask open), then one line per answer under it, each naming one listed row (or the word map):

    - backlog #N: <open|parked|needs-you|done>
    - backlog #N: item <🔴|🟠|🟡|🟢|none>    (a row marked item required also needs this)
    - backlog #N: <value>; item <🔴|🟠|🟡|🟢|none>    (both halves on one line)
    - backlog #N: other <your own words>    (none of the four: recorded, never applied)
    - backlog #N: item other <your own words>    (the Item's own Other: recorded, never applied)
    - word map: <answer the listed rows|change the word map first>

A row may get its value and its item in different visits. To change an answer before `--apply` has written its row, append a new line: the LATER line wins. Once `--apply` has written the row it is decided and this ask no longer writes it: change it by editing docs/backlog.md. To correct an answer before the apply that wrote it has merged, for each row the gate names, and only those rows: replace that row's line in `docs/backlog.md` with its line in `git show $(git merge-base HEAD origin/master):docs/backlog.md` (the PR's merge base), and in `scripts/backlog-status-migration.json` delete that row's `decided` entry and put back its `pending` entry, pin and all, from `git show $(git merge-base HEAD origin/master):scripts/backlog-status-migration.json`, leaving `asks` and every other entry untouched — the restore replaces the row's WHOLE line, so before it copy any change to that line other than its answer (`git diff $(git merge-base HEAD origin/master) -- docs/backlog.md` shows it), and make each copied change again after the `--apply`; then run `python3 scripts/backlog_status.py --apply --ask <its ask>` again. A line that cannot be read is reported by `--apply` and on the page, never dropped: append a corrected one. `--apply` writes only the rows whose answer is complete and reports the rest as waiting. When every listed row is answered, or you say the rest stay as they are, append a line that is exactly `## Answer`: that line closes this ask. A row it leaves not decided is reported loudly, and `--ask --followup <this ask>` asks it again in a new ask. Any other line under either heading is a note.

## Answers so far
- word map: answer the listed rows
The owner's answers, selection cards 2026-12-19 08:2x PST: unmapped rows → A, accept the proposals; contradicted-by-tick → done, after a git check found all 25 fully closed (each fixing branch merged: PR #395, PR #397, PR #402, PR #404, PR #406, PR #543, PR #580; or closed as duplicate/superseded); done-word-reads-open → checked in git, both merged (backlog #822 by PR #703, backlog #845 by PR #725) → done; item severity → the recorded one, else none.
- backlog #17: open
- backlog #20: open
- backlog #23: open
- backlog #31: done
- backlog #39: open
- backlog #54: open
- backlog #56: open
- backlog #60: open
- backlog #64: done
- backlog #78: done
- backlog #86: open
- backlog #149: open
- backlog #177: open
- backlog #196: open
- backlog #208: open
- backlog #291: done; item none
- backlog #306: open
- backlog #307: open
- backlog #318: open
- backlog #339: open
- backlog #347: open
- backlog #360: open
- backlog #363: done
- backlog #405: done
- backlog #408: open
- backlog #444: done
- backlog #465: done
- backlog #498: done
- backlog #507: done
- backlog #509: open
- backlog #517: done
- backlog #518: done
- backlog #519: done
- backlog #520: done
- backlog #521: done
- backlog #522: done
- backlog #523: done
- backlog #533: done
- backlog #536: done
- backlog #537: done
- backlog #688: open
- backlog #739: done
- backlog #811: open
- backlog #836: done
- backlog #837: done
- backlog #839: done
- backlog #840: done
- backlog #841: done
- backlog #842: done
- backlog #871: done
- backlog #878: done
- backlog #888: open
- backlog #889: open
- backlog #890: open
- backlog #895: done
- backlog #914: done
- backlog #90: done
- backlog #105: done
- backlog #111: done
- backlog #120: done
- backlog #122: done
- backlog #124: done
- backlog #125: done
- backlog #127: done
- backlog #152: done
- backlog #174: done
- backlog #189: done
- backlog #213: done
- backlog #218: done
- backlog #253: done
- backlog #255: done
- backlog #301: done
- backlog #305: done
- backlog #312: done
- backlog #322: done; item none
- backlog #326: done; item none
- backlog #350: done
- backlog #351: done
- backlog #354: done
- backlog #544: done
- backlog #619: done
- backlog #822: done
- backlog #845: done
- backlog #13: done; item none
- backlog #231: done; item 🟠
- backlog #335: done; item 🟠
- backlog #382: done; item none
- backlog #392: done; item none
- backlog #434: done; item none
- backlog #589: done; item none
- backlog #610: done; item none
- backlog #961: done; item none
## Answer
Every listed row is answered above (92 rows: 67 done, 25 open); the owner, selection cards 2026-12-19.

## Answer
2026-12-25 09:38, on the status page: the owner asked for each listed row to be read for its meaning in context, not matched on keywords, with only the rows still unclear after that coming back. Two independent readings of all 92 rows agreed on 90, the other two were settled by reading the rows and their pull requests, and none is left for the owner. 82 rows keep the word they had. Ten change:

- backlog #17: parked
- backlog #23: done
- backlog #60: parked
- backlog #86: parked
- backlog #149: done
- backlog #360: done
- backlog #408: done
- backlog #509: done
- backlog #688: parked
- backlog #888: done

Each row's Status cell says why. The ten were all rows still marked open although finished or waiting.
