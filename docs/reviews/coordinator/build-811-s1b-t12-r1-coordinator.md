# backlog #811 S1b Task 12 round 1 — coordinator

Subject: origin/master (eef80f27)..82968ef6 (496899d9 Task 12, 82968ef6 sweep-growth row). Both halves ran concurrently on
detached worktrees at 82968ef6. Both: **NOT CONVERGED**. Filed: `docs/reviews/codex/build-811-s1b-t12-r1-codex.md`,
`docs/reviews/claude/build-811-s1b-t12-r1-claude.md`.

Origin of the lead finding: an automated security review of the pushed ci.yml change flagged it; both halves were asked to
confirm or refute it, and both confirmed it.

## Decisions (every finding ACCEPTED; one fold)

| # | Finding (halves) | Sev | Fix to make |
|---|---|---|---|
| F1 | A FORK pull request joins `ci-heavy`; in a group with cancel-in-progress false a newly queued run replaces the pending one, so an outside contributor can keep cancelling the owner's pending PR and `batch/**` runs (codex R1-1, claude R1-1) | HIGH | Only same-repository PRs join `ci-heavy`: add `github.event.pull_request.head.repo.full_name == github.repository` to the PR arm; a fork PR falls to the per-workflow/event/ref key (so each fork PR has its own group). The scan gains this condition kind and returns `shared` only for the full modeled expression. **Decided (coordinator):** the gate KEEPS counting fork runs as heavy — `is_heavy` has no head-repo field and fork runs use the same runners; the drift check declares "fork PR: heavy, not in the group" as a known, stated difference, not drift. Cases: same-repo PR, fork PR, batch push, master push, schedule; mutations: guard removed, guard inverted. Update check-merge-ready's allow-list key, Task 12's block and row-2 wording in the plan, and the spec's P9 / §5.5 text |
| F2 | `ci_group_mode` returns `shared` on a substring test: a bare `'ci-heavy'`, a constant else-branch, an added `pull_request_target` or schedule condition, a job-level `concurrency:` all read as shared (codex R1-4, claude R1-4) | MED | Validate the complete expression (both arms, the else key) before `shared`; anything else → CannotRun. A job-level concurrency block → CannotRun. Mutation rows for an unconditional key and an unmodeled condition |
| F3 | The cancelled-run line is suppressed by ANY later CI run on the SHA (a push run cleared it), and PRs indexed by SHA collapse two PRs on one SHA (codex R1-2) | MED | Only a later `pull_request` run for that PR suppresses the line; index by PR, not SHA. Cases for both |
| F4 | Fork PRs are filtered out (`own_prs`) before the cancelled-run check (codex R1-3) | MED | After F1, fork runs are no longer cancelled by the shared group; state that bound in the check's docstring instead of adding fork reporting (a fork's own group cancels only its own pending runs) |
| F5 | Drift grid samples only `batch/x`; a changed prefix slips (codex R1-5); no row covers plan row 3 (else-branch) or the event half of drift (claude R1-5) | LOW | Exercise boundary prefixes (`batch/`, `batch`, `refs/heads/batchx/`); mutation rows for the else-branch and the event condition |
| F6 | Comments overstate: ci.yml:55 "batch push never cancelled", check-stalled-work.py:77 "shared group never cancels" — a PENDING member is replaced (codex R1-6, claude R1-2) | LOW | Say running vs pending exactly in both places |
| F7 | A cancelled `batch/**` run gets no stalled-work line (claude R1-3) | LOW | Do not build: `batch-ci.py status` already reports it; state the bound in the check's docstring |

Not checkable offline (claude): the repository's fork-approval setting, and whether a run awaiting approval occupies the group.
F1 removes the dependence on both.

Round 2: ONE half (alternation), after the subject's decision-log row.
