<!-- codex-review: model=gpt-6.1-terra effort=high -->

No findings.

## Held

- **A.** The group-coverage case passed on the current tree and failed in targeted probes when `_self_test_wave4` was removed or called twice. The other hand-written group and part lists inspected include the new group.
- **B.** The existing group-removal mutation made its expected case fail in a targeted probe. `python3 scripts/check-plan-code.py --anchors .` exited 0: 126 manifests and 11,376 entries checked.
- **C.** The comment matches the plan’s update point. The literal equals the local `origin/master` and merge base, `024d25dbc…`; no mutation list at that commit contains `explain wave 4 cut`.
- **D.** The Wave 4 section follows the Wave 3 section’s form. The requested spend-log command exited 0 with **0 refusals**.
- **E.** The subset case failed in a probe removing the ten additions from both the subset and component records. CI runs the whole self-test in `verify-2`, whose result feeds the `verify` aggregate. The runner reports a red case, an unrun case, a missing part or an unusable part as nonzero. The comment counts the goal tree plus nine others: ten.
- **F.** The extracted wave 3 subset comparison retains the previous expression. A targeted probe also made the newly added W4-1 mutation fail its expected pin case.

## Not checked

- **A–B:** I did not run the full self-test or mutation sweep; the case and mutation probes were targeted.
- **C:** The base was checked against the local ref and history, without network access.
- **D:** The current round’s review time is not yet available to the spend log.
- **E:** I did not run CI or repeat the closure command against the scratch map. The CI conclusion is based on the workflow and runner code plus the targeted subset probe.
- **F:** This review cannot establish that no other defect exists in the whole change.

## Loosening answers
LOOSENING-CHECK aa344b387dbc: not a loosening
LOOSENING-CHECK 26bbf4ff38f2: not a loosening
VERDICT: CONVERGED
