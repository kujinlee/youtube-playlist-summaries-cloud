<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MINOR — `scripts/check-merge-ready.py`, `final_verdict`; `.claude/hooks/block-default-branch-push.sh`, HOLD message — claim F.** The edited rule in `docs/dev-process.md:37–39` says a HOLD verified false may merge. The checker and hook still say a HOLD goes to the owner. I compared those texts with `rg`; the round-2 ruling correctly says the conflict remains, and records its deferral as backlog #1081. Fix the messages to distinguish a verified-false HOLD from a real one.

**CX-2 — MINOR — `docs/process-checklists.md:343`, Writing Plans entry — claim F.** The checklist still directs a new plan to `docs/implementation-plan.md`; `docs/dev-process.md:89` directs it to `docs/superpowers/plans/<date>-<slug>.md`. The round-2 ruling correctly says this remains and records it in #1081. Fix the checklist path.

## Held

- **A.** Round 2 reported a full parent comparison. I identified the files changed on both sides of first-parent merges and inspected selected merge diffs, but did not repeat that full comparison; the files are listed below.
- **B.** The post-round-2 code diff changes the `sweep-costs.py` declaration from 66 to 67; its self-test passed 67/67. The edge measurement is `(485, 57abc78048316dc7)`, matching the round-1 correction. The manifests contain 10,874 mutations; their per-file pins agree and all anchors resolve. Both `DATA_PATHS` holder inventories agree with their measured sets: 66 for the backlog and 124 for explainers. The two new cost entries declare 63 and 27 mutations, matching their manifests. `sweep-costs.py --fit` passed, with five seconds of modeled non-nightly headroom.
- **C.** In separate copies of `ci-capacity.py`, I planted a red case in each of t12, t3b, t4c, and t5a. Each full parent run relayed the planted failure, reported 1126/1127, and exited 1. Smaller parent-runner probes also went red for t12, t3a, t3b, and t4c.
- **D.** The full-suite probes exercised the joined split runner. The dispatch-related event rewrites in the flagged paths were read in context; I did not run a workflow.
- **E.** For command text `find <numbered session scratchpad> -delete`, master raised `Refuse` and HEAD returned an empty backup plan. This confirms the round-2 correction that the numbered layout is newly exempt. No delete was executed. The known pre-existing unprotected forms are recorded in backlog #1068 and were outside this join review’s scope.
- **F.** The round-2 ruling accurately records the two remaining text conflicts above and their deferral. The post-round-2 code correction is the one-digit count change; its other changes record the review, ruling, decision, and backlog item.

The loosening answers below include intentional changes, including the owner-approved numbered scratch exemption and the dispatch event transition. They answer the detector’s literal comparison with master; they do not by themselves assert a new join defect.

## Not checked

- **A.** I did not complete individual merge-parent comparisons for `.github/workflows/ci.yml`; `scripts/ci-capacity.py`; `scripts/brief-compose.py`; `scripts/check-plan-code.py`; `scripts/check-selftest-counts.py`; `scripts/check-shipping-sets.py`; `scripts/check-merge-ready.py`; `scripts/sweep-costs.json`; `scripts/sweep-growth.jsonl`; `docs/marketplace/components.json`; `docs/marketplace/inventory.json`; or `docs/marketplace/shipping-sets.json`. I also did not complete them for these files under `scripts/mutations/`: `ask_answerer.json`, `backfill-work-lines.json`, `backlog_status.json`, `batch-ci.json`, `begin-plan.json`, `brief-compose.json`, `check-decision-scheme.json`, `check-explain-waves.json`, `check-explainer-inventory.json`, `check-inventory.json`, `check-page-types.json`, `check-plan-gate-marker.json`, `check-plan-progress.json`, `check-plan-task-order.json`, `check-publishability.json`, `check-reference-namespace.json`, `check-review-recorded.json`, `check-rm-backup.json`, `check-selftest-counts.json`, `check-spend-log.json`, `check-stalled-work.json`, `check-transcript-references.json`, `check-unlinked-keys.json`, `check-usage-pace.json`, `ci-capacity.json`, `codex-review.json`, `compaction-state.json`, `expected_mutations.py`, `explainer-serve.json`, `fixture_git.json`, `gates-for-pr.json`, `gen-backlog-page.json`, `gen-work-lines.json`, `goal-tree.json`, `mkt_isolate.json`, `page_chrome.json`, `page_markup.json`, `pre-ci-gates.json`, `prune-merged-worktrees.json`, `push-command.json`, `regen-pages.json`, `start-full-sweep.json`, `suite_parts.json`, `sweep-costs.json`, `sweep-red-alert.json`, and `transcript_browser.json`.
- **B.** The full population of declared self-test counts was not run. The selected count check confirmed `sweep-costs.py`, but `check-shipping-sets.py` did not finish within its 600-second limit and was reported NOT CHECKED. The edge count and hash were measured separately. Cost-entry durations were not re-timed, and I did not independently measure every other inventory or historical number.
- **C.** Red cases were not planted in every part. The four full-suite probes above completed; they do not prove every possible failure path.
- **D.** GitHub dispatch, credentials, marker upload, and remote workflow behavior were not exercised. No mutation sweep was run.
- **E.** I did not repeat round 2’s full set of symlink, variable, prefix, and traversal probes, nor test other delete forms.
- **F.** I did not reread every part-6 instruction or regenerate `docs/available-skills.md`.

## Loosening answers
LOOSENING-CHECK 5116ece1dff0: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK 6363c1e719ff: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK de5af615efcd: not a loosening
LOOSENING-CHECK 16b94d45396a: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK 8c6a53ca575f: finding: numbered session scratch folders are newly exempt from backup
LOOSENING-CHECK ad149546ec01: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK b46847a18f5a: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 356030be08ec: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 46b25a215b7f: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 775ea60e354d: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK b0e5abc75c9a: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK fbe4485ad529: finding: plain find deletes in numbered session scratch folders are newly allowed
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK cdbe096dd63f: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK 8aff44e8da09: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK e505ac682d2c: finding: a workflow_dispatch max-parallel expression is accepted where the schedule-only reader refused it
LOOSENING-CHECK dc6ddb21252e: not a loosening
LOOSENING-CHECK 5df73c162d23: not a loosening
LOOSENING-CHECK 7b27c74df403: not a loosening
LOOSENING-CHECK 592f9b841230: not a loosening
LOOSENING-CHECK a224489da769: not a loosening
LOOSENING-CHECK 164f04d19d4e: not a loosening
LOOSENING-CHECK 8425e4289f15: not a loosening
LOOSENING-CHECK e056f506200d: not a loosening
LOOSENING-CHECK cad08e654ccb: not a loosening
LOOSENING-CHECK 54543be67923: not a loosening
LOOSENING-CHECK 57fed6a5bc4b: not a loosening
LOOSENING-CHECK 4fa18f2dbaba: not a loosening
LOOSENING-CHECK f8558af162d1: not a loosening
LOOSENING-CHECK ebb7ac27d11d: not a loosening
LOOSENING-CHECK 24a3f1908601: not a loosening
LOOSENING-CHECK 810ec1aa1ab2: not a loosening
LOOSENING-CHECK c74ae5366472: not a loosening
LOOSENING-CHECK aeee4917625c: not a loosening
LOOSENING-CHECK 230fe8bbfd19: not a loosening
LOOSENING-CHECK 80e6342e82c1: not a loosening
LOOSENING-CHECK 85373b9d1d01: not a loosening
LOOSENING-CHECK f3c7b33135f9: not a loosening
LOOSENING-CHECK 4f68235b0b36: not a loosening
LOOSENING-CHECK 144700c267b3: not a loosening
LOOSENING-CHECK 591c59ccd880: not a loosening
LOOSENING-CHECK d6125fd1c3c0: not a loosening
LOOSENING-CHECK c514030f7773: not a loosening
LOOSENING-CHECK 50a8487aee10: not a loosening
LOOSENING-CHECK ba4d5b316b76: not a loosening
LOOSENING-CHECK fc3970b5484d: not a loosening
LOOSENING-CHECK 185d542d8ca4: not a loosening
LOOSENING-CHECK bae3036a3233: not a loosening
LOOSENING-CHECK cf62be72a2e3: not a loosening
LOOSENING-CHECK ae34913015b6: not a loosening
LOOSENING-CHECK 3da01f59a89b: not a loosening
LOOSENING-CHECK b072a96653ef: not a loosening
LOOSENING-CHECK 5accedc007a1: not a loosening
LOOSENING-CHECK b0e3a92ede7c: not a loosening
LOOSENING-CHECK 256915843077: not a loosening
LOOSENING-CHECK cb6194b25dde: finding: this case no longer checks the light-run label for a schedule event
LOOSENING-CHECK d18811e2ebab: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK a97b94f9424c: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK b6a5e5fa6b70: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK d753ec8a11de: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK fe9b138f8790: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK 1b477853972b: finding: the overlap case no longer rejects a response that exceeds the old real-time bound solely because of elapsed wall time
LOOSENING-CHECK 0a0b5f014d42: finding: the escaped-descendant case no longer checks the former five-second wall-clock bound
LOOSENING-CHECK 54328c8c1ec5: finding: valid directory-list audit events are now accepted and incorporated into opened paths
LOOSENING-CHECK b6e291fe7751: finding: valid directory-list audit events are now accepted where master refused them
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: finding: the workflow_dispatch seed-condition shape is accepted where the schedule-only shape reader refused it
VERDICT: NOT CONVERGED
