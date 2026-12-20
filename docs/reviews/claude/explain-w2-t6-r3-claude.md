Reviewed head: c59eaf14a

# explain-w2-t6, round 3, Claude half (adversarial)

Subject: wave-2 plan Task 6 with its dated amendments, and the amended Task 9. Round 2's fold is `22cac364e..c59eaf14a`
(R7 `READERS_STAGE` + decoy, R8 the tightened goals refusal). Codex sits out by alternation.

## What was run (at c59eaf14a, in the worktree, read-only except this file)

| Check | Result |
|---|---|
| `check-explain-waves.py --self-test` | 226/226, rc 0 |
| `check-explain-waves.py --wave 2 --run` | 5 met, 8 not met, 0 not run, rc 1. The 5 MET are home-page-unchanged, epic-still-refused, g3-still-reads (`named w2-stale-root`), goals-still-reads (`backlog #987654 · survives` in card goal-product), group-claims-still-reads. The 8 are red for their own reasons, as in round 1 |
| manifest length vs `expected_mutations.py` | 151 = 151 |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once (121 manifests, 9603 entries) |
| the 8 new or re-bound mutations (manifest indices 138, 140, 141, 142, 146, 148, 149, 150; found by diffing the manifest against `22cac364e`), each applied in memory, with the whole self-test run per mutant | **8/8 killed.** For each, the case its `expect` names is among the failures (fails per mutant: 2, 9, 4, 3, 1, 3, 1, 1) |
| `check-sweep-growth.py --base a68e18ce7` | 900.0 s growth, 900 s allowance, OK |
| **the self-test with `READERS_STAGE = "data"`** (Task 9's edit, made in memory, as plan Task 9 says to make it) | **219/226: 7 FAIL** (see M1) |
| `goals_refuses_rule` on six outputs written to probe it | see L2 |

## Findings

### M1 — MEDIUM — Task 9's "one edit" turns 7 self-test cases red, and the plan does not say so. Fix-induced (R7).

`scripts/check-explain-waves.py:2707-2718`. In `_plant_location_cases`, the r1 R1 cases call `g3_sites(tree)`,
`goals_sites(t, "a-node")` and `group_sites(t, 1)` with no `stage`. Since R7, a missing `stage` means the module
constant `READERS_STAGE` (`plant_sites`, line 1877). These cases encode the **literals** stage's behaviour: a plant
goes into every location present. The R7 pin case (line ~2810) also asserts `READERS_STAGE == "literals"`.

**Measured.** I loaded the script with `READERS_STAGE = "data"` swapped in and ran `--self-test`: **219/226**.
- Six r1 R1 cases fail. For each guard, the "literals only" state gives `got (0, (False, None), True) want (1, (True, None), True)`, and the "both" state gives `got (1, (False, True), True) want (2, (True, True), True)`.
- The pin case fails too.

Plan Task 9 (Files, line 907) and the Task 6 amendment (line 797ff) both present the flip as "the one edit". Task 9
lets `check-explain-waves.py` change only at that line, and otherwise "only if" the closure re-measure moved.

**Failure scenario.** The Task 9 builder sets the stage as row 11 says, and gets a red suite that the plan never
predicted. The cheapest way back to green is to revert the flip. That leaves the three guards planting into both
locations through Tasks 9–10, which is exactly round 2's HIGH (CX2-H1). The other way out is to rewrite the R1
expectations to stage-data values, outside the plan's scope.

**Fix-induced:** yes. R7 made `plant_sites` depend on the module default, and these cases relied on that default
without saying so. Component `wave2-data-guards`. Round 2's HIGH there was also fix-induced (by R1). If the
coordinator agrees this one is fix-induced, that makes two consecutive fold-caused rounds in one component, which is
the THRASHING arming condition.

**Fix (small):**
- Pass `stage="literals"` explicitly in `_plant_location_cases`'s three guard lambdas and in `zero()`. They test that stage.
- Have the plan name the pin case as the one case Task 9 updates along with the constant.

Then flipping the constant moves exactly one case, and that case's failure is the intended signal.

### L1 — LOW — Nothing mechanical catches a Task 9 that never flips the stage. Not flipping is the green path.

Brief question (2): row 11 (plan line 945) is a real check only if someone runs it, because the row performs the flip
itself. If Task 9 skips it, everything stays green:
- the pin case pins `"literals"`;
- the guards plant into both locations, so a file reader reaches the plant and they are MET.

What still covers that gap:
- Task 9's own mutations, "point … at the old location", one per reader, killed by each reader's suite;
- Task 9 row 9, the no-read-of-the-generator text check.

After Task 10 the stage stops mattering, because with no literal there is nothing to decoy. So exposure is limited to
the Task 9→10 window. Combined with M1, forgetting the flip is easier than doing it. Once M1 is fixed, the pin case is
still a soft tie at most. Not blocking.

### L2 — LOW — R8's word rule: a non-refusal can still pass, and some natural correct refusals fail.

`scripts/check-explain-waves.py:1652,1664`. I probed `goals_refuses_rule` directly:

| rc | output | verdict | should be |
|---|---|---|---|
| 1 | `reading roots from docs/backlog-page.json` / `error: git exited 128` | **MET** | NOT MET (same class as CX2-M1: a line naming roots and the file, then an unrelated failure) |
| 1 | `gen-goals-page: 3 roots, no stray keys` / `fatal: not a git repository` | **MET** | NOT MET (`\bno ` matches) |
| 2 | `REFUSED: key 'roots' not found in the data file` | NOT MET | MET (a correct refusal) |
| 2 | `REFUSED: the data file has neither ROOTS nor DEPENDS` | NOT MET | MET (a correct refusal) |
| 2 | `REFUSED: docs/backlog-page.json lacks roots` + an unrelated `⚠ CANNOT RUN — git log failed` | NOT MET | arguably MET |

What limits this:
- The Task 9 note (plan line 960) spells out the accepted words, so a builder who reads it writes a MET refusal.
- In today's `collect`, `parse_roots` (gen-goals-page.py:519) runs before `_load_status_parser` (:528) and the git
  calls, so a refusal there exits before any unrelated `CANNOT RUN` could print.

A word list is inherently approximate. Recorded so the coordinator knows the residual, not as a defect to chase.

### L3 — LOW — In Task 9, one program now handles the same condition with two idioms.

Task 9 says:
- Behaviour 2 (G3) and behaviour 8 (group claims): key missing → rc 2 `CANNOT RUN` naming the key.
- Behaviour 6 (goals, file missing): "the refusal it prints today for a missing generator, renamed". Today that is
  `print("CANNOT RUN — docs/features.md, docs/goal-threads.md or scripts/gen-backlog-page.py is missing …")` (gen-goals-page.py:1947).
- Behaviour 5 (goals, key missing): per the new note, must NOT be a `CANNOT RUN` line.

The natural implementation is one loader that refuses "file missing or key missing" with one message. That turns
`w2-goals-refuses-missing` NOT MET permanently. The note does make the plan consistent: it is explicit, and it agrees
with behaviours 2/5/8 as amended. But it asks gen-goals-page alone to break the project's missing-input idiom.

**Alternative:** let R8 accept a `CANNOT RUN` line that names `backlog-page.json` together with roots or depends. That
still refuses Codex's `CANNOT RUN — cannot load ROOTS parser: missing dependency`, which names no data file, and keeps
the three readers uniform. A design choice, not a defect.

### L4 — LOW — The goals decoy reuses the planted root, so a reader that takes ROOTS from the literal goes unseen.

`scripts/check-explain-waves.py:2046`. The decoy's literal edit plants the same `slug` as a ROOTS key, with a
different DEPENDS row. In gen-goals-page, the band is built from `depends` alone (`:575`: `[(i, rel) for i, rel, root
in depends if root == r["slug"]]`). `roots` feeds only the stray warning (`:519-523`, printed at `:598`).

So a Task 9 gen-goals-page that reads DEPENDS from the file and ROOTS from the literal is MET:
- the plant chip is shown and the decoy chip is not;
- there is no stray warning, because the literal holds `slug` too.

A distinct decoy root that is not a node, like g3's `w2-decoy-root`, would make such a reader print `⚠ ROOTS keys
outside the goal nodes … w2-decoy-…`, and that is observable. Task 9 row 9's text check covers the gap.

Verified by reading the code. The stand-in `goals_out` also ignores roots, which correctly mirrors `:575`. The
improvement itself was not run (UNVERIFIED).

## The brief's other questions, answered

- **(1) Walking Tasks 8 → 9 → 10 at the stage the plan sets:**
  - *Task 8* (stage literals, both locations): the plant goes into both and the readers read the literal, so MET. The old-location mutation is not yet meaningful.
  - *Task 9* (stage data, both): the plant goes into the file only and the decoy into the literal.
    - A file reader is MET.
    - A literal reader is NOT MET by two independent routes: the plant is never named, and the decoy is named.
    - A union reader (file plus a literal fallback) is NOT MET only through the decoy check. That is the case where the decoy is load-bearing.
  - *Task 10* (stage data, file only): the plant goes into the file, with no decoy. A reader pointed at the deleted literal cannot name the plant, so NOT MET.
  - No state makes the decoy unreachable while a literal exists.
  - The decoy differs from the plant in text that each real reader prints:
    - g3: the slug in G3's problem line;
    - goals: the row number in `backlog #N · rel` (gen-goals-page.py:936/939);
    - group claims: the title in `'<title>': 1 open member(s)` (check-group-claims.py:115).
  - Exception: L4's ROOTS half.
  - Caveat: the decoy has never met a real reader, because no data file exists yet. Row 11 is its first live run.
- **(3) The stand-in readers.** Each is close enough:
  - `g3_out` (flags a `w2-` prefix) stands in for G3's "not a current node" check;
  - `goals_out` (chips from depends only) matches `:575`;
  - `group_out` (flags a `W2 ` prefix) stands in for MIN_OPEN.
  - The stand-ins `exec` the namespace, while G3 and `parse_roots` read the text by regex (`ROOTS_KEY`, `DEPENDS_ROW`). The decoy lines have the same shape as the plant lines, and today's live run shows the real regex readers parse those (MET, named). No finding.
- **(5) "`w2-no-foreign-content` needs no stage": I could not refute it.**
  - `foreign_rule` is MET only if no marker shows on either page and every page was written (rc 0). A refused build is `a page was not written`, so NOT MET, never vacuous.
  - Planting more locations cannot hide a leak. Any repository content reaching the page is a defect, whichever location it was read from.
  - The in-memory count of planted keys (from `ctx.src`'s data file) is honest. When the data file is not shipped and the literals are gone, the world holds no repository content, and the spec's "ship the data file" mutation writes the planted copy.
- **(6)** All re-verified. See the table above.

No BLOCKER or HIGH. One MEDIUM (M1): measured, fix-induced, with a two-line fix. Four LOW.

VERDICT: NOT CONVERGED
