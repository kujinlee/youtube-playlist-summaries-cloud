# Round 8 — `build-811-t5` — coordinator

```yaml
round: 8
fixes_nontrivial: false
subject: build-811-t5
halves:
  claude: skipped
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; Claude ran round 7).

CONVERGED. Scoped to the two commits made after round 7 to fix CI on PR #704 (`9ab27319..8dcedfaf`): ef378942
(`check-run-hook.py` declares 187 cases) and 8dcedfaf (a row-43 world where a live linked worktree's `.git` names a
record copied OUTSIDE home's `worktrees/`, back-pointer and `commondir` both leading home, so only the worktrees/
clause can drop it — the R5-CL-B1 mutation had survived CI's sweep shard 40 because round 6's `commondir` check made
its old world redundant). Codex applied that mutation in a scratch clone: 667/668, only the new case fails; the
fixture's pointers are real and its cleanup leaves no registration; all mutation anchors resolve once; self-tests
668/668 and 187/187, both counts verified. No findings.
