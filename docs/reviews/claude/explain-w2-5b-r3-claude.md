Reviewed head: f8c2bcb494363248752a2b2b052c5272a090bea4

# explain wave 2 Task 5b (the status vocabulary gets a module of its own) — round 3 — Claude half

Subject: what landed after round 2's head `23ab8a8ae`: commit `6b44d3897` (the owner's answer to the D1 ask and
`fired_over` gaining `backlog-vocab`), merge `28446e34e` of `origin/master` (`b2de1b066`), and commit `f8c2bcb49`
(r1's CX-M2 disposition `filed` → `fixed`, a sweep-growth row). Codex's turn is skipped by alternation. Mandate:
refute. Every probe ran read-only against the worktree, or against a `git archive HEAD` copy under the session
scratchpad.

## Findings

| # | Sev | Where | Failure scenario | How verified |
|---|---|---|---|---|
| L1 | LOW | `docs/reviews/coordinator/explain-w2-5b-r1-coordinator.md:42` (the CX-M2 = CL-L4 row of the disposition table) | The YAML header now says `disposition: fixed`, but the table row still reads "**FILED, the owner's.** The ask … is open. `inventory.json`'s `fired_over` was not touched. Behaviour 14 is NOT ticked, and the merge HOLDs on the answer." Every sentence of it is now false. The appended `⟳ 2026-12-19 15:35` section corrects it, but a reader of the table (the part a reviewer scans) gets the old state, and the document contradicts itself between header and table. No script reads the table (the decision reads only the YAML), so no gate is affected. Fix: strike or annotate the row in place ("superseded, see ⟳ below"). | `grep -n "CX-M2" …r1-coordinator.md` → line 21 `fixed`, line 42 `FILED`. |

No BLOCKER, HIGH or MEDIUM.

## What I tried to break and could not

- **The merge lost no line, from either parent.** For each file both sides changed since the merge base
  `2add806e3` (`backlog.md`, `components.json`, `decision-log.jsonl`, `sweep-growth.jsonl`, the wave-2 plan), every
  line of `6b44d3897` and of `b2de1b066` was checked for presence in `28446e34e` (sorted `comm`). Result: 0 missing,
  except (a) `components.json`: master's `"check-docs"` (no trailing comma) became `"check-docs",` because the branch
  appends `"backlog-vocab"` after it, so the value is kept; and (b) the plan: master's five `- [ ]` Task 5b
  checkboxes are `- [x]` on the branch side, which is the branch's own progress, not a loss. No line in the merge is
  in neither parent. `git diff 6b44d3897 28446e34e` touches only `docs/backlog.md` (+1 master row) and master's new
  `architecture-review-2026-12-19-task-order-gate.md`: the ledgers, the map and the plan equal the branch parent,
  which already held master's lines from the earlier merge. `origin/master` (`b2de1b066`) is an ancestor of HEAD.
- **`components.json` holds everything master added.** Master's only change since the base is the subset
  `explain-wave-2` (10 components ending in `check-docs`); the merge holds all 10 plus `backlog-vocab`, and the
  `backlog-vocab` component row. `check-shipping-sets.py --map docs/marketplace/components.json` → rc 0, `0 gaps`.
- **`check-inventory.py` exits 0 for the right reason.** rc 0 on HEAD: "the D1 checkpoint fired over 34 phase-1 rows
  and is answered". Control on an archive copy with only `"backlog-vocab"` removed from `fired_over.phase1` → rc 3,
  "phase-1 rows now also: backlog-vocab". So the 0 comes from the `fired_over` entry, not from an ambient pass. The
  note's "still 22 at >= 3x" agrees with the check (a crossing of the 3x line would also be rc 3).
- **The answer line in the ask is accurate.** The transcript holds the card's answer: "Which bar should phase 1 ship
  to now?" = "A — next project first (recommend)", at 2026-12-19T23:31:54Z = 15:31 PST. The ask's option B is "still
  my next project first", and its Answer says B, cites 15:30, and states the card's lettering ("A — next project
  first") — so the letter mismatch is disclosed, not hidden. The answer was given to the ask's question (34 rows,
  `backlog-vocab` joined), which is what `fired_over` now records.
- **The disposition edit is honest and in vocabulary.** `fixed` is in `ANSWERED = ("fixed", "declined", "refuted")`
  (`scripts/check-review-decision.py:940`). Before hunt `FILED_ANSWERS_FROM = 4`, `filed` counts as OPEN, so the
  old record said r1 left a deliverable defect open. The defect (`check-inventory.py` rc 3 naming `backlog-vocab`)
  is now gone (above), and the commit that removed it (`6b44d3897`) is inside this round's scope, so the change from
  open to answered is reviewed rather than merely asserted. `fixes_nontrivial` was already `true`, so the edit does
  not change the "r1's fixes were non-trivial" branch. `check-review-decision.py --subject explain-w2-5b` → rc 0,
  `ROUND_OWED` (r1 non-trivial, r2 reviewed the fold); it reads only the YAML.
- **The sweep-growth row covers the growth.** `check-sweep-growth.py --base origin/master` → growth 126.0 s,
  allowance 126 s from the branch's two rows (115 + 11), `OK — covered`.
- **Gates run on HEAD `f8c2bcb49`:** `check-inventory.py` rc 0; `check-ask-store.py --base origin/master` rc 0;
  `gen-backlog-page.py --self-test` rc 0, 285/285; `check-docs.py` rc 0, "Documentation integrity OK";
  `check-shipping-sets.py --map docs/marketplace/components.json` rc 0, `0 gaps`.

## Bounds

- The merge check compares line SETS, so it would not see a line moved to a different position or a reordering
  within a ledger. The ledgers in the merge equal the branch parent byte for byte, so no reordering came from this
  merge.
- The owner's answer is RECORDED in the transcript, not proven to be the owner's.

VERDICT: CONVERGED
