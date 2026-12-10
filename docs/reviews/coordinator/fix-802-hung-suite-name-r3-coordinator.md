# Round 3 — `fix-802-hung-suite-name` — coordinator — Claude half CONVERGED; one older macOS defect filed; review finished

```yaml
round: 3
fixes_nontrivial: false
subject: fix-802-hung-suite-name
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: filed}
```

REVIEW GAP: codex — alternation

**Subject:** `c2476f6a` (code unchanged since `f66488d6`). Review: `docs/reviews/claude/fix-802-hung-suite-name-r3-claude.md`.

**CL3-L1 (Low, filed as backlog #917 in the landing branch).** On macOS a suite that times out is usually reported as "the
check itself crashed (PermissionError…)" instead of "did not finish". The suite is still named and the exit code is still 2.
The base does the same. The coordinator confirmed the cause: on this machine, `os.killpg` with SIGKILL on a group whose only
process had already died and was not yet reaped raised `PermissionError`, which `kill_group` does not catch. The review's
suggested fix (catch it there) has not been run.

**NOT RUN, and carried to CI:** Linux, the full 104-suite run, a real 600 s limit, and 32 of the 49 older mutations.
`--changed` was run to a verdict in a small git repository, not in this one.

**Finished:** rounds 2 and 3 are both clean with no non-trivial fix. Next: landing.
