Reviewed head: 2e4dd049d571ad7aa88e0df285c6e242d39469bb

# backlog #811 S1b Task 12, round 3 (Claude half): the round-2 fold da8d1f2f..2e4dd049

Subject: H1 (R2-1). `ci_group_mode()` now returns `shared` only if `_require_modeled_conditions(conds)` passes:
no duplicates, nothing outside `GROUP_MODELED_CONDS`, nothing missing (`scripts/ci-capacity.py:866`, `:912`, `:919`).
The `is_heavy` grid still runs after it as a second check.

## Verdict on R2-1

**Closed.** I tried to break the parse with 35 condition-string variants plus a YAML folded wrap. All of them went
through `ci_group_mode` against a copy of the real `ci.yml`. Every variant that is not exactly the modeled set
returns CannotRun. Only the real expression, the two arms swapped and a trailing YAML comment return `shared`.

| Variant | Result |
|---|---|
| real `ci.yml` | `shared` |
| arms swapped (`batch/ || same-repo PR`) | `shared` (the parsed set is identical) |
| trailing YAML comment `# note` | `shared` (YAML drops the comment; `_code` does the same) |
| extra `batchx/z` disjunct (the R2-1 counterexample) | CannotRun: outside the modeled set |
| same-repo arm twice; `batch/` arm twice | CannotRun: given more than once |
| same `batch/` arm twice, second spelled identically after a `||` | CannotRun: given more than once |
| a bare `github.event_name == 'pull_request'` arm (no fork guard) | CannotRun: outside the modeled set |
| an extra bare push or schedule event arm | CannotRun: outside the modeled set |
| `!`-negated `batch/` arm; `!`-negated same-repo arm | CannotRun: not modeled |
| an extra conjunct inside the same-repo parentheses (`&& github.actor == 'x'`) | CannotRun: not modeled |
| an extra conjunct on the `batch/` arm (`(startsWith(...) && ...)`) | CannotRun: group shape |
| `&&` between the arms instead of `||` | CannotRun: not modeled |
| `||` inside the same-repo parentheses | CannotRun: not modeled (the split leaves a fragment) |
| `&& github.actor == 'x'` between the condition group and `'ci-heavy'` | CannotRun: group shape |
| same-repo guard `!=` | CannotRun: not modeled |
| `refs/heads/batch` (no slash); `refs/heads/batch/x` (deeper) | CannotRun: outside the modeled set |
| `'batch/'` without `refs/heads/`; `refs/tags/batch/`; `github.head_ref` | CannotRun: not modeled |
| `contains(github.ref, 'batch')` extra arm | CannotRun: not modeled |
| `pull_request_target` same-repo arm | CannotRun: names an unmodeled event |
| `' || '` inside a string literal | CannotRun: not modeled |
| else-branch `'ci-heavy'` | CannotRun: else-branch |

## Harmless reformats it refuses (finding: none; fix-induced: no)

These refusals all predate this fold (the round-1 `_GROUP_EXPR` and arm regexes). Each one is a loud CannotRun that
names the line it could not read, never a silent pass:

- a YAML folded value (`group: >-` with the expression on the next line). Refused by `ci_concurrency`, which
  predates round 1.
- the whole value quoted as a YAML string;
- a double space after `||`, or no spaces around `||`;
- an extra pair of parentheses around the same-repo arm;
- the same-repo arm's two operands swapped. A case pins this as CannotRun (`T12 r2 H1: the pull_request arm's operands
  swapped ...`).

Reordering the two arms is accepted, which was the decision's stated requirement. I am not filing these refusals,
because a closed scan is designed to refuse what it does not model. Anyone who reformats the real expression gets a red
`--status` and a message naming the line.

## Findings

**L1 — LOW — fix-induced: yes. The event filter in `_group_parts` no longer affects `ci_group_mode`'s answer, and the
row re-pointed at it is named for something that no longer happens.**
`scripts/ci-capacity.py:946` (`if (ev or same) and (ev or same).group("v") not in _GROUP_EVENTS`): after H1, any
`("event", x)` or `("same-repo-event", x)` other than `pull_request` is rejected by `_require_modeled_conditions`
first. Mutating the line to `if False:` changes only the CannotRun message, not the verdict. The row
`t12-r1-F2 a condition naming an unmodeled event is accepted` (`scripts/mutations/ci-capacity.json:4906`) still goes
red, but only on a direct call to the helper `ci_group_conditions` asserting the message prefix
(`T12 r2 H1: the parse itself refuses ...`). Under that mutant the behavioural case
`T12 r1 F2: an added pull_request_target condition ... is CannotRun` stays green. Nothing is "accepted", so the row's
name is false.
The row is not hollow: it still proves the line exists and pins its message. The fold's own expected_mutations note
says the row was re-aimed for this reason. The defect is only the row's name.
Fix: rename the row (for example `t12-r1-F2 the parse's unmodeled-event message is lost`), or delete the line and the
row, since the structural check now owns that refusal.
Reproduce: apply that row's edit to a copy of `scripts/ci-capacity.py` outside the repo, then run
`python3 <copy> --self-test --part t12`. It gives rc 1, and exactly one FAIL, the `parse itself refuses` case. The
`r1 F2 pull_request_target ... is CannotRun` case passes.

No other findings.

## Item 3: the two re-pointed rows (each applied by hand to a copy outside the repo)

- `t12-r1-F2 the shared mode does not check the else-branch key`: the anchor is found once. rc 1, and 2 FAILs: the
  `'other'` else-branch case (the named one) and the `'ci-heavy'` else-branch case. The row is still meaningful,
  because neither `heavy_group_drift` nor the structural check reads the else-branch, so only this line refuses it.
- `t12-r1-F2 a condition naming an unmodeled event is accepted`: rc 1, and 1 FAIL (the named case). It now pins a
  redundant line; see L1.

## Item 4: the four new H1 rows (each applied by hand to a copy)

| Row | rc | Named case(s) red |
|---|---|---|
| the cardinality check removed | 1 | both: `batch/ arm given twice`, `same-repository pull_request arm given twice` |
| the extra-disjunct refusal removed | 1 | `extra branch-prefix disjunct ... (batchx/z)` |
| the missing-arm refusal removed | 1 | `the structural check alone refuses a set missing an arm` |
| the structural check skipped | 1 | both named (`batchx/z`, `batch/ arm given twice`), plus the same-repo duplicate |

The unmutated copy gives rc 0. Manifest count: 380 `scripts/ci-capacity.py` rows, which equals
`expected_mutations.py`'s 380.

## Item 5: fix-induced

- L1: fix-induced **yes**. H1 made the line in `_group_parts` redundant as a decider.
- The reformat refusals: fix-induced **no**. They come from round 1 and earlier.

## Commands run

| Command | rc |
|---|---|
| `git rev-parse HEAD` (review worktree) | 0: 2e4dd049d571... |
| `git diff da8d1f2f..2e4dd049 -- scripts/` | 0 |
| probe: 35 condition variants plus a YAML folded wrap through `ci_group_mode` (module loaded from the worktree; `ci.yml` copied to scratch) | 0 |
| mutation runner: 6 rows applied to `ci-capacity.py` in an rsync copy outside the repo, `--self-test --part t12` each | 1 for each mutant (red), 0 for the unmutated copy |
| `python3 scripts/ci-capacity.py --self-test` | 0: 822/822 |
| `python3 scripts/check-stalled-work.py --self-test` | 0: 290/290 |
| manifest row count vs `expected_mutations.py` | 0: 380 = 380 |

Probe and runner scripts: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r3-811-t12/probe.py`,
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r3-811-t12/mut.py`.

VERDICT: CONVERGED
