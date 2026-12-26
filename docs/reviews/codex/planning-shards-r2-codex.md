<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [sweep-costs.py:533](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/sweep-costs.py:533), `ci_sweep_shape`; [ci-capacity.py:862](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/ci-capacity.py:862), `sweep_ceiling` — claims B and E**

Both checks accept a command whose argument is *not* the ceiling. In a local probe, replacing the real command’s `--plan-shards "$SHARD_CEILING"` with `--plan-shards "$SHARD_CEILING"0` left both readers returning `120`: they test for a substring, not the complete shell argument. With a ceiling of `12`, that command passes `120`, so a valid plan can start ten times the number of shards the readers price. The docstrings’ assertion that the command passes the ceiling is consequently stronger than the check.

Fix the checks to recognize the complete argument and its boundary in the plan command, and add a case for a suffix. Prefer one shared check so the two readers cannot drift.

**CX-2 — MAJOR — [ci-capacity.py:867](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/ci-capacity.py:867), `sweep_ceiling` — claim B**

The readers disagree on an ordinary matrix expansion. I added `os: [ubuntu-latest, macos-latest]` beneath the existing shard dimension in an in-memory copy of `ci.yml`. `ci_sweep_shape` refused the extra dimension, while `sweep_ceiling` returned `120`. A matrix with both dimensions requests twice as many jobs, so capacity is understated. I also checked a duplicate plan job: the shape reader refused it and the capacity reader returned `120`.

Fix the capacity reader to require exactly one plan job and a matrix containing only the expected shard dimension, using the same shape validation as the cost reader.

## Held

- **A:** I did not find a split-changing cost input omitted from the digest. The digest includes the normalized rows and defaults, and `sweep_plan` does not use the shard count to choose the table.
- **C:** The aggregate runs under `always()` on pull requests, rejects a non-successful sweep and an unusable count, and the record reader compares every valid record’s total with the planned count and requires every shard. A failed or skipped plan causes the dependent sweep to be skipped, which the aggregate rejects. A malformed matrix cannot supply a successful complete set of records. I found no route to green with an unrun selected mutation from these paths.
- **E:** The changed fit and duration prose reflects the new variable shard count, apart from the overstatement identified in CX-1.

## Not checked

- **A:** I did not execute end-to-end plan and shard runs across seeds, manual starts, or GitHub re-runs.
- **B:** The probes cover the concrete counterexamples above, not every shell or YAML spelling.
- **C:** GitHub’s actual matrix and failed-jobs-only re-run behavior was not exercised; no workflow was started.
- **D:** I inspected the new and re-bound mutation definitions, but did not run each mutation and its named case individually. I cannot attest that every case goes red without its fix.
- **E:** I did not independently verify the historical timing measurements in the prose.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 481d0d6c42ca: finding: the dynamic plan-output matrix is accepted where master required a literal shard list
LOOSENING-CHECK 70e0788a062e: not a loosening
LOOSENING-CHECK f8319fbd5651: not a loosening
LOOSENING-CHECK ef0d5a88abe7: not a loosening
LOOSENING-CHECK a07741e6b959: finding: the dynamic plan-output matrix is accepted where master required a literal shard list
LOOSENING-CHECK be588beceb05: finding: the dynamic plan-output matrix is accepted without parsing a literal list as master did
LOOSENING-CHECK 78de793b88d3: finding: the dynamic plan-output matrix is accepted without a literal 1..N list
LOOSENING-CHECK 82ddff470088: finding: the dynamic plan-output matrix is accepted without a literal 1..N list
LOOSENING-CHECK 3eacd15bca27: not a loosening
LOOSENING-CHECK 81b4bc66df0c: finding: the shard count is returned from the ceiling for a dynamic matrix that master refused
LOOSENING-CHECK 79eaec35f36e: not a loosening
LOOSENING-CHECK 66bdf7838c35: not a loosening
LOOSENING-CHECK 6b41578892aa: not a loosening
LOOSENING-CHECK 66757dc2c851: not a loosening
LOOSENING-CHECK f6e92d7a6cd4: not a loosening
LOOSENING-CHECK 30944278c7f5: not a loosening
VERDICT: NOT CONVERGED
