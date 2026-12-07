<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 82968ef65ad7b57ec887addf1ae16c7cd769d8f4

## Findings

**R1-1 — HIGH — Fork PRs can displace trusted pending runs.** [.github/workflows/ci.yml:61](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/.github/workflows/ci.yml:61) puts every `pull_request` run, including a fork’s, in `ci-heavy`. With `cancel-in-progress: false`, GitHub preserves the running member but replaces the group’s existing pending member when another run queues. Thus, once a fork’s workflows are allowed to run under the repository’s Actions approval settings, repeated fork pushes can cancel pending owner PR or `batch/**` runs. The spec itself records the one-pending-run replacement semantics; this review did not use GitHub or test hosted behavior.

The proposed same-repository condition addresses that cross-trust cancellation, provided fork PRs receive distinct per-PR keys. It also changes the guarantee: fork CI can run alongside `ci-heavy` and still consumes account capacity. To implement it coherently:

- Update the block and its comments, plus the exact allow-list entry in `check-merge-ready.py`.
- Extend the closed expression scanner to recognize the repository comparison and the fork else path. `ci_group_mode` must identify the revised expression as `shared` only after validating its full structure.
- Keep fork runs in the capacity count if they consume the same runners; distinguish “counts as heavy” from “joins the trusted shared group.” Update the drift check and its fixtures to model repository identity and both predicates.
- Add cases and mutations for same-repository PR, fork PR, batch push, master push and schedule, including a fork key collision and a removed or inverted repository comparison. Update the pins and growth record.
- Amend Task 12, its gates and the spec’s §5.5 claims: the shared group serializes trusted PR and batch runs, while fork runs remain outside it. Update the cancelled-run coverage and verification expectations accordingly.

**R1-2 — MEDIUM — The cancelled-run lookup can silently clear a cancelled PR run.** [scripts/check-stalled-work.py:806](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/scripts/check-stalled-work.py:806) indexes PRs solely by head SHA, and line 814 treats *any* later `CI` run on that SHA as a replacement. In the injected probe, a later successful `push` run on the same SHA suppressed the cancelled PR line. Two open PRs with the same SHA also collapsed to the last PR in the dictionary, producing one line for PR 531 and none for PR 530. Associate runs with the relevant PR and event, and only let a later run that can supply that PR’s required check suppress its line. Add both cases.

**R1-3 — MEDIUM — Fork PR cancellations are excluded from the new signal.** [scripts/check-stalled-work.py:1149](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/scripts/check-stalled-work.py:1149) passes `own_prs`, which explicitly drops cross-repository PRs, to the cancelled-run check. Fork runs currently enter `ci-heavy` and can be cancelled there, but their open PRs cannot receive the promised line. Feed a separately validated set of eligible open PRs to this check, with safe rendering and reliable run-to-PR association; test a fork cancellation. If R1-1 is fixed, retain appropriate reporting for fork runs cancelled within their own group.

**R1-4 — MEDIUM — The group-mode scan accepts expressions it cannot establish as the shared configuration.** [scripts/ci-capacity.py:881](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/scripts/ci-capacity.py:881) tests only whether the group text contains `'ci-heavy'`. The executed probe classified a literal `group: 'ci-heavy'` as `shared`, although it puts master and schedule there too; it also classified an expression with an added schedule condition as `shared`. The separate drift parser catches the added schedule condition, and rejects the literal when called, but `ci_group_mode` itself contradicts its closed-scan contract. Validate the complete modeled expression before returning `shared`, and add mutations for an unconditional key and an unmodeled condition.

**R1-5 — LOW — The drift grid can miss a changed group condition.** [scripts/ci-capacity.py:915](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/scripts/ci-capacity.py:915) samples only `batch/x` for the batch prefix. Changing the group prefix to `refs/heads/batch/x` returned an empty drift list in the executed probe even though, for example, `batch/y` no longer shares the group. The separate exact-conditions self-test would catch this particular edit, so it is not an unguarded repository change today. Compare modeled predicates structurally or exercise boundary and counterexample prefixes, and add this case.

**R1-6 — LOW — The workflow comment misstates batch cancellation.** [.github/workflows/ci.yml:55](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t12cx/.github/workflows/ci.yml:55) says a batch push is never cancelled because `cancel-in-progress` is false. A *pending* batch run can still be replaced by a later member of `ci-heavy`. Correct the comment to distinguish running and pending runs.

The requested scan probes returned: reordered keys and an inline comment, `shared`; quoted `"false"`, `CannotRun`; an extra schedule condition, `shared` with drift reported; missing `cancel-in-progress`, two workflow-level blocks, and job-level concurrency without a workflow-level block, `CannotRun`. No tested variant was incorrectly classified as `per-pr`. The exact condition assertion provides an additional guard beyond the sampled drift function.

The injected cancelled-run cases produced a line for a cancelled head, and no line after a later same-SHA CI run, after the head moved, or for a cancelled non-CI workflow. The stalled-work self-test exercised a failed recent-runs read and confirmed a `NOT RUN` note. These are local injected tests; they do not establish hosted rerun behavior.

For the current expression, a master push and schedule both take the formatted workflow/event/ref else key, with distinct event components. A PR takes `ci-heavy`, so the concurrency keys do not make it cancel either run or wait behind either run. They can still contend for available runners.

Commands run, with return codes:

- Inspection commands using `git status`, `git rev-parse`, `git diff`, `rg`, `sed`, `nl`, and the mutation-manifest count: **rc 0**.
- `git archive HEAD | tar -x -C /tmp/review811.kMyDmv`: **rc 0**; mutation edits were made in that external copy.
- `python3 /tmp/probe811.py`: **rc 0**; scanner and drift variants above.
- `python3 /tmp/cancel811.py`: **rc 0**; injected cancellation, replacement, shared-SHA and push cases above.
- `python3 /tmp/mutate811.py`: **rc 0**. Manifest counts matched pins **367** and **180**. Four new mutations each returned **rc 1** and failed their named case: accepting `cancel-in-progress: true`, ignoring the per-PR cancel expression, silently clearing a failed recent read, and skipping the production recent read.
- `python3 scripts/check-stalled-work.py --self-test`: **rc 0**, 287/287.
- `python3 scripts/check-merge-ready.py --self-test`: **rc 0**, 464/464.
- `python3 scripts/ci-capacity.py --self-test`: first **rc 1**, 799/800, with the eight-second post-hook timing case failing during concurrent test load; rerun after the mutation workload finished **rc 0**, 800/800.
- Process-status inspection with `ps` and `rg`: **rc 0**. Final `git status --short` was clean.

## Loosening answers
LOOSENING-CHECK 142c74e182c7: not a loosening
VERDICT: NOT CONVERGED
