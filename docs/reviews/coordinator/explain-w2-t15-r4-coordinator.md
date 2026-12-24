# explain-w2-t15 — round 4 coordinator (the round cap, after the Phase 6 redesign)

Reviewed head: 51133f11c9c15005f73365e5d56a2eebbbdcbe61 (redesign build b2b5525c2 + the round-4 decision-log row).
Half run: Codex, `docs/reviews/codex/explain-w2-t15-r4-codex.md` — NOT CONVERGED (2 graded BLOCKER, 1 MEDIUM, 1 LOW).

REVIEW GAP: claude — alternation (round 3 was the Claude half).

## The cap applies

Round 4 is the round cap (`docs/review-method.md` §0 Q4c): a finding is FILED unless it passes all three
BLOCKER tests (`review-method.md`, "A BLOCKER is a finding that passes all three tests"). The reviewer's grade
does not decide it; the three tests do.

| Finding | Test 1: a concrete input gives a false green / data loss / security hole | Test 2: ran and quoted | Test 3: local fix | Disposition |
|---|---|---|---|---|
| CX-1 (graded BLOCKER) item 3 reads `obs["not_run"]` | **No.** The sentinel is set exactly when the tray driver raised `NotRun`, and item 3 then reads NOT RUN, which is the correct word. It is a SHAPE breach of the redesign's §5.3, not a wrong outcome. | No reproduction quoted | yes | **FILED** backlog #1016 (1) |
| CX-2 (graded BLOCKER) outer seam catches `Exception` | **No false green.** A `SystemExit(1)` or `KeyboardInterrupt` escaping exits non-zero, so CI reads red; no input was named that exits 0 wrongly. The masked-judgment half turns a judged NOT MET into CANNOT RUN, rc 2, still red. Both are honesty defects in the outcome word. | No reproduction quoted | yes | **FILED** backlog #1016 (2) |
| CX-3 MEDIUM item 7 says NOT RUN where the spec says CANNOT RUN | No: rc 2 either way, the reviewer says so | — | yes | **FILED** backlog #1016 (3) |
| CX-4 LOW the gen-backlog-page card assertion no longer requires a `/goals` link | No: an intentional product change from Task 13/14 (merged base of PR #793), not this task's diff | — | — | **No action here.** It belongs to PR #793's merge gate, where `check-merge-ready` already asks about it. |

**None passes test 1, so there is no BLOCKER, and round 4 closes the loop: no round 5.**

## Against the redesign's stop condition

The Phase 6 review (`docs/reviews/architecture-review-2026-12-22-t15-acceptance-run.md` §5) named five
observations that would mean the redesign failed:

1. A server alive after `served()` exits, without rc 2: **not found.** Codex: "I did not find … a reproduced unreported surviving server."
2. A new identity lookup in teardown: **not found.**
3. A try/except around an observation, or a sentinel an item reads: **holds in one place** (CX-1). The sentinel decides the right word today; filed rather than folded, because test 1 fails.
4. An exit 1 without an item NOT MET: **holds for an escaping `SystemExit(1)` from a callee** (CX-2). Checked: every `sys.exit` in `check-explain-waves.py` outside `main` sits inside a script string run as a child process, and the borrowed `end_server` (`explainer-serve.py`) has none. Callees further down were not traced. Filed.
5. Any change to `scripts/explainer-serve.py`: **none.** Codex confirms.

Two of the five hold in a narrow form. No reviewer named an input that reaches either, and none was found. That is a residual,
not a second redesign. A second redesign of the same subject would go to the human (`review-method.md`,
"A second redesign of the same subject goes to the human"), and the evidence does not call for one.

## Also confirmed by the reviewer

- The no-`.git` archive self-test passes, 291/291, rc 0. This was the round-3 HIGH (CL-1).
- 6 of the 13 new mutations were applied by hand on archive copies; each went red on a case its `expect` names.

## Filed this round

- backlog #1016: CX-1, CX-2, CX-3.
- backlog #1017: `explainer-serve.py`'s claim comment now names one consumer where there are two (the redesign's stop condition forbade the edit here).
- backlog #1018: one wave-1 case (`closure_fetch`) fails under a long TMPDIR.
- backlog #1019: wave 1's `_stop_ours` is a third teardown mechanism (Phase 6 §4 D3).
