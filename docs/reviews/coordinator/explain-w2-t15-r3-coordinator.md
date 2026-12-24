# Explain wave 2 Task 15: round 3 ruling (coordinator) — THRASHING ARMED

Reviewed head: d6538e905a5ecbb59410dece51c55c66a2219a67

REVIEW GAP: codex — alternation (round 3 is the Claude half)

## The arming condition fired

Two consecutive rounds carry findings caused by the previous round's own fix, in one component
(`scripts/check-explain-waves.py`, Task 15's acceptance run):

| Round | Fix-caused findings | Caused by |
|---|---|---|
| 2 (Codex) | CX-2 teardown after a failed start; CX-4 OSError paths | round 1's CX-4 / CL-3 fixes, incomplete |
| 3 (Claude) | CL-1 module-level `_shipped_suites(REPO)` (self-test tracebacks in a no-`.git` tree, so every mutation is unmeasurable); CL-2 `page or ""` turns NOT RUN into NOT MET; CL-3 teardown's own-directory guard uncovered; CL-4 `started = True` whatever the start rc | round 2's fold |

`check-review-decision.py --subject explain-w2-t15` answers CANNOT RUN (the coordinator documents
carry no yaml header), so this ruling is by hand against `review-method.md` → *The stop condition*.

## Can a redesign remove it? — per finding

| Finding | Redesign removes it? | Kind |
|---|---|---|
| r1 CX-4 → r2 CX-2 → r3 CL-3, CL-4: stopping the server the run started | **Probably yes.** The run starts a daemonising server through its CLI and stops it by an identity the daemon writes; every round has found another window where that identity is missing or wrong. A run that OWNS the process (its own process group, killed and waited for) would dissolve the class. | mechanism — the redesign question |
| r1 CL-3 → r2 CX-4 → r3 CL-2: a failure path reads as the wrong outcome word | Possibly: one place that maps an exception or missing input to NOT RUN, instead of per-call handling. | branch coverage under a missing seam |
| r3 CL-1: suite list computed at import | No — one misplaced call. | editorial; fix regardless (it would put the CI sweep red) |

The next round is therefore a **design review** of the acceptance run's process ownership and
outcome mapping (Phase 6, `docs/reviews/architecture-review-2026-12-22-t15-acceptance-run.md`),
not another defect hunt. CL-1 is fixed in whatever fold follows, whichever shape wins.

CL-5 (the "20 cases" figure did not reproduce; 1 old wave-1 case fails at long TMPDIRs) and CL-6
(0- vs 1-based mutation numbering in notes) are LOW, not fix-caused, carried to the next fold.
