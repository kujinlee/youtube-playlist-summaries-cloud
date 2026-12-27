<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — Slice map, “What can be built at the same time”**

The plan says the second concurrent task to merge takes master’s value for the overlapping structures and “adds its own ids to it.” That instruction includes `W3_NOT_YET_REQUIRED`. For that set, the task must **remove** its newly required target IDs. Task 1’s revised target-count case requires the set to equal exactly the IDs not in `WAVE3_REQUIRED`; adding or retaining the second task’s IDs makes the instrument self-test red.

Fix the merge instruction to distinguish the structures: union the new required target IDs and cut scripts, but subtract the task’s IDs from `W3_NOT_YET_REQUIRED`. Give a two-task merge example.

**CX-2 — MINOR — Global Constraints, “Here, nothing a person sees changes”; Tasks 2 and 3**

The plan says the only visible change here is the approved no-goal-tree message. Task 2 also makes `check-features.py --self-test` print every passed case; Task 3 changes `check-anchors.py --self-test` from `  ✓ <name>` to `  ok     <name>`. These are deliberate, spec-approved changes, but they refute the plan’s broader statement and claim F’s literal “no command prints differently.”

Fix the plan’s boundary to name the suite reporter changes as approved exceptions. Preserve the narrower promise that the plain checker’s output and exit status remain unchanged with both goal-tree files present.

## Held

- **R1:** CL-1/CX-1 and CL-2 now have checker suite runs, passed-name collection, caching, and passed-line printing before cut registration. CX-2/CL-5 replace the refused local sweeps with hand demonstrations and CI shards; the split case keeps the mutation-named fixture half. CX-3 now has shared observation helpers and an identity case. CL-3 has the temporary target set, subject to CX-1. CL-4/CX-4 classify L5 as already green. CL-6 gives the goal-tree check an isolated copy of both `docs` and `scripts`. CL-7 names the count and fixture-variation updates. CL-8 separates the two base commits. CL-9 identifies the G2 entry. I did not find an R1 fix that is merely reworded. The declined CX-5 remains outside this plan review.
- **R2:** The proposed cache shares page-suite output with `wave3_suites` and runs each checker separately; checker mutations compare with `WAVE3_CHECKERS_BASE`, while the page scripts and instrument retain `WAVE3_BASE`. The instrument floor moves from eight to twelve relative to that older base. The acceptance helpers receive the acceptance world, tree, and runner; the stand-in is explicitly extended to answer them. The goal-tree step has its own copy. N-F3 and N-P2 now repoint the paths the scripts actually use. Tasks 4 and 5 explicitly use `suite_rc`, which returns 1 when a run case fails even if another is NOT RUN.
- **A:** The plan maps C1–C4 and the approved owner answers to tasks and checks or to the spec’s expressly human/CI observations. I found no unmapped lettered observation.
- **B:** In an isolated temporary tree with the necessary shipped script dependencies, the current checker returned 2 with neither goal-tree file, 0 with both sound files, and 2 with only the answers file, matching the sampled plan outcomes. The current instrument’s base, suite cache, mutation reader, reporter patterns, and relevant callers match the descriptions used above.
- **C:** Task 1 keeps the existing page targets required and adds nine unrequired targets; its revised count case accounts for them. Task 2 requires the three cut-L targets after implementing their behavior. Task 3 requires the anchors world/here pair after converting that suite. Task 4 requires the features pair after Tasks 2 and 4 supply its behavior. Task 5 requires the page pair after converting that suite. Task 6 adds acceptance checks with all nine already required; Task 7 records the run. The concurrent merge instruction needs CX-1’s correction.
- **D:** The corrected plan identifies the relevant case names, suite lists, mutation pins, growth entries, fixture-variation lists, and local versus CI mutation evidence. The goal-tree copy includes the neighboring scripts that `check-features.py` imports.
- **E:** The prescribed `lexists` boundary preserves refusal when either goal-tree path exists; `done_problems` remains ahead of the skipped name checks. `suite_rc` gives failures precedence over NOT RUN. The proposed literal lists and their cap checks address the stated reporting boundary.
- **F:** The plain checker’s two goal-tree reads and summary remain on the existing path when both files are present. Converted cases retain their names, and the split band case retains the mutation-named half. The broader no-output-change claim needs CX-2’s correction.
- **G:** The task prices add to 9.0 hours. The stated minimum growth is approximately 142 seconds: four instrument entries at 30 seconds, two checker entries at 5.055 seconds each, one anchors entry at 0.092 seconds, and one page entry at 12 seconds. Fourteen instrument entries cost 420 seconds. The raised twelve-entry floor is measured against the older page base, which already has instrument growth before these four entries.

## Not checked

- **A:** The proposed cases and targets do not exist yet, so their eventual enforcement cannot be executed.
- **B:** I sampled three goal-tree states; I did not rerun all 46 situations or all spec §3 fact rows.
- **C:** No task was implemented, merged, or run through CI. The page build’s final documents-only merge and G0 remain future work.
- **D:** No mutation sweep or future converted-case kill was run. The split fixture’s eventual implementation still needs the specified hand and CI evidence.
- **E:** No cut-N prototype or full mixed-failure world run was built.
- **F:** I did not compare every command’s future output or run the future page comparison.
- **G:** Future CI sweep times and the argued hours are estimates, not measurements.

## Loosening answers
LOOSENING-CHECK 08b189886428: not a loosening
LOOSENING-CHECK 185a044528c4: not a loosening
LOOSENING-CHECK 315b11ea24c0: finding: a supplied finder returning 7391 then a free port now proceeds past setup on the latter; master refused the first result before building the world
LOOSENING-CHECK f58123870c5f: not a loosening
LOOSENING-CHECK b0f5d92ebeeb: not a loosening
LOOSENING-CHECK 304fa38901ee: not a loosening
LOOSENING-CHECK 41554507c53e: not a loosening
LOOSENING-CHECK 0572680478a8: not a loosening
LOOSENING-CHECK 72a5a8bd08dc: not a loosening
LOOSENING-CHECK fda55157a069: not a loosening
LOOSENING-CHECK c37a9dc5ef4c: not a loosening
LOOSENING-CHECK 82ae5fee872c: not a loosening
LOOSENING-CHECK 140760ad7615: not a loosening
LOOSENING-CHECK 8c68f68a4799: not a loosening
LOOSENING-CHECK aed525a24598: not a loosening
LOOSENING-CHECK 47c5db3dad88: not a loosening
LOOSENING-CHECK d0e13cfce59c: not a loosening
LOOSENING-CHECK 6c1c3e063ae4: not a loosening
LOOSENING-CHECK 0080558c7e75: not a loosening
LOOSENING-CHECK 538ba4b696f9: not a loosening
LOOSENING-CHECK 93010aaad4bd: not a loosening
LOOSENING-CHECK 95690c6aa3c2: not a loosening
LOOSENING-CHECK 48705d6135d4: not a loosening
LOOSENING-CHECK d4d689fb8163: not a loosening
LOOSENING-CHECK 1ef15d876fa7: not a loosening
LOOSENING-CHECK 53ba64738ea5: not a loosening
LOOSENING-CHECK f0c89946aa74: not a loosening
LOOSENING-CHECK f4c06d219336: not a loosening
LOOSENING-CHECK 8bbb8461385c: not a loosening
LOOSENING-CHECK 0bfe361f1a83: not a loosening
LOOSENING-CHECK 8d4ef76948fe: not a loosening
VERDICT: NOT CONVERGED
