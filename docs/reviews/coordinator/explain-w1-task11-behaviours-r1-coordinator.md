# Explain wave 1 Task 11 behaviours — review round 1, coordinator fold

**Subject:** the Codex review of plan Task 11's behaviour table, the acceptance command
(`docs/reviews/codex/explain-w1-task11-behaviours-r1-codex.md`). It was filed before the S7 build and never folded.
**Folded by:** the S7 review round 1 fold agent, 2026-12-01 (PR #676, backlog #762).

REVIEW GAP: claude — not invoked on the behaviour table. Both halves reviewed the code built from it in explain-w1-s7 round 1 (`docs/reviews/claude/explain-w1-s7-r1-claude.md`, `docs/reviews/codex/explain-w1-s7-r1-codex.md`).

## Disposition

The S7 build commit **`096eb8ef`** ("the acceptance command runs steps 1-7 in one isolated world") addressed all
eleven findings. The command `git log -S"<case text>" --reverse -- scripts/check-explain-wave1.py` names
`096eb8ef` as the commit that first added each case below.

| Finding | Addressed by (case in `scripts/check-explain-wave1.py`, added in `096eb8ef`) |
|---|---|
| BLOCKER — step 2 has no negative case | "step 2: for EACH suite, rc 0, a missing NOT RUN line, an extra one and a wrong one are each NOT MET, rc 1 (Codex BLOCKER)" |
| MAJOR — step 3 has no negative case | "step 3: a composer with a nonzero rc, and one at rc 0 that wrote no page, are each NOT MET (Codex)" |
| MAJOR — step 5 has no negative case | "step 5: a contract running a command the set lacks is NOT MET naming it; all present is MET (Codex)". S7 r1 adds the empty-contract side (Claude L3) |
| MAJOR — row 2: one fixture changes both rc and output | "step 1: for EACH suite, a nonzero rc alone and a NOT RUN line alone are each NOT MET, rc 1 (Codex row 2)" |
| MAJOR — row 3: step 4 tests only the body | "step 4: a failed start, a non-200 GET, a body with no qbox, a failed --stop and no pid are each NOT MET …". S7 r1 adds the held-port case (Claude M1) |
| MAJOR — row 7: call order and repository-absence not recorded | "behaviour 7: ONE build_world on an empty root, ONE preflight with the chosen port, both before the repository is written; every run_isolated after it …" and "behaviour 5: a preflight reason is rc 2, CANNOT RUN naming it — no repository, no isolated step" |
| MAJOR — row 8: per-call `world.env` belongs to the stub | "behaviour 8 (stub): the world's env is exactly ENV_KEYS at EVERY isolated call (Codex row 8)" and the small-world "behaviour 8: the page root and port reached the composer and the server from inside the world …" |
| MAJOR — row 9: the driver has no seam | "behaviour 9 (stub): a pid alive after the driver is NOT MET from the outside check alone …" and the small-world "behaviour 9: a driver that skips --stop and says its wait succeeded is step 4 NOT MET …" |
| MAJOR — step 7's env and copied-file checks have no negatives | "step 7: a world env value and a copied file holding this repository's path are each NOT MET, named …" |
| MAJOR — row 5: absent library, no free port and setup failure are not covered | "behaviour 5: build_world refusing, mkt_isolate absent, no free port, port 7391 — each rc 2, CANNOT RUN …". S7 r1 adds two more: a non-git source and an `OSError` from the world's setup (Codex H2, Claude L5) |
| MINOR — step 6's report is not checked | "step 6: each name the set lacks is reported with its count, a repeated one counted, and judges nothing" |

**Subsumed by S7 round 1:** nothing is left open from this review. Where S7 r1 found further survivors in the same
steps (step 4's port half, step 5's empty contract, the base-prefix rc, and the precondition catches), they are folded
in `docs/reviews/coordinator/explain-w1-s7-r1-coordinator.md`.
