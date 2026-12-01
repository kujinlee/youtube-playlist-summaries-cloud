<!-- codex-review: model=gpt-6.1-terra -->

No findings.

The widened runner case caught the tested table edits: a missing source key, nonexistent source, unwatchable directory, extra key, unjustified empty list, and missing or changed timeout. All four new mutations returned rc 1, and `check-plan-code.parse_fail_names` attributed each to its named case.

Both `unwatchable()` and the `/_stale` handler call the same `watchable()` predicate. The mutation count increased from 63 to 67; four mutations at the recorded 11.868 seconds each account for the rounded +48-second sweep-growth row. I found no stale case-name references outside the historical review records. Backlog #776’s FAILS IF specifies a reproducible malformed-registration condition and matches the recorded failure.

Both worktree suites passed: server **417/417, rc 0**; runner **128/128, rc 0**. No code or GitHub content was changed.

VERDICT: CONVERGED
