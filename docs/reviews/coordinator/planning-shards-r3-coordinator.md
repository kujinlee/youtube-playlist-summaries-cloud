# CI shard plan (backlog #1071): round 3 ruling (coordinator), thrashing, Phase 6 convened

```yaml
round: 3
fixes_nontrivial: true
subject: planning-shards
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 3 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: ci-capacity.py
    disposition: fixed
    summary: "an inline comment on the matrix line makes the capacity reader refuse the workflow"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: ci-capacity.py
    disposition: fixed
    summary: "an option moved between the ceiling and the output path makes both readers refuse the workflow"
```

REVIEW GAP: claude — alternation

**Severity.** Codex filed both as MAJOR; I rule them MINOR. Each is a loud refusal of a harmless edit, in the pull request that makes the
edit, and no mutation goes unrun.

**Thrashing or prose floor? Thrashing.** Round 2's CX-1 came from the round 1 fold (a substring check). Both findings here come from the
round 2 fold (a longer literal, and a whole-block comparison). All three are in the text readers of the ceiling. None is about wording: each
is an input with a wrong answer. *Can a redesign remove it?* Yes.

**Phase 6 convened:** `docs/reviews/architecture-review-2026-12-26-sweep-ceiling-readers.md`. Its answer is accepted: the ceiling leaves
`ci.yml` and becomes `SHARD_CEILING` in `scripts/check-plan-code.py`, the program that sizes the list. Nothing is left to match, so the checks
of "does the job use this number" are deleted, not repaired.

**What I checked myself before accepting it.**
- `sweep-red-alert.py: check_records` reports a problem when the records' `total` differs from the plan's count, and `main` always passes that
  count. Its step in `mutation-sweep-complete` runs on every pull request; the condition leaves out only `batch/**` pushes and a dispatch
  off master.
- `planned_shards` takes `min(ceiling, len(pool))` first, so the plan cannot answer more than the ceiling.
- `ci-capacity.table_drift`, the caller of `ci_heavy_jobs`, is called only in that script's self-test, so no hook loads another script.

Not checked: GitHub's behaviour, until the first CI run. "Fixed" above means fixed by the redesign, which is built next and reviewed in round 4.
