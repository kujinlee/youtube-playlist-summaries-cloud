# Round 3 — `fix-1021` — coordinator — ⟳ NOT CONVERGED (Codex half); ACCRETE, top-level keys held to an allow-list

REVIEW GAP: claude — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1021
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R3-1, severity: Major, aim: deliverable, fix_induced: true, component: workflow-shape-check, disposition: fixed}
```

Codex half on head `76250448f` (`docs/reviews/codex/fix-1021-r3-codex.md`).

**Held:** gates-for-pr 73/73, check-python-pin 114/114, compaction-state 135/135; anchors; the check-python-pin mutation
slice 53/53 killed and attributed; every YAML form the brief listed except the one below.

**R3-1 — a quoted top-level key.** `"defaults":` with `run: shell: true {0}` prepended to ci.yml passes
`split_problems`, `aggregate_problems` and `ci_runs_real_time`; GitHub applies the shell to the results step, which then
succeeds without running `--results`. `anchors_ci_problems` flags it UNREADABLE, but its own CI step runs under the
same default shell. **Fix-induced:** `workflow_problems` (round 2, C2-2) matched the key spellings it named — a
deny-list of key names again. **Route:** every non-blank, non-comment line at column 0 must be one of an allow-list of
unquoted top-level keys (`name`, `run-name`, `on`, `permissions`, `concurrency`, `jobs`); anything else — a quoted
key, an alias, a `---`, an unknown key — is UNREADABLE. The same rule for the keys of the aggregate job and of each of
its steps (unquoted, allow-listed spellings only).

**Loosening answers:** the three lines marked *finding* (batch-ci: a failed aggregate beside a non-succeeding half
gives NO VERDICT, not red; an empty needs list counts zero jobs) describe the designed behaviour from round 1
(C1-M1): the aggregate's failure is derivative of its halves; a half that FAILED gives red on its own row, a half
cancelled/skipped gives a re-run. The empty-needs case is refused by `split_problems` before batch-ci reads it — the
fold adds a case proving so.

**Phase 6 arming:** round 3 carries one fix-induced finding; round 2's MAJOR (C2-1) was not fix-induced, so this is
not two consecutive fix-induced rounds. Next round is the 4th bug hunt: findings are FILED unless a BLOCKER.
