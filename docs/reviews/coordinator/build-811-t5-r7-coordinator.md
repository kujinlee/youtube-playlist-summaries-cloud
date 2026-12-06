# Round 7 — `build-811-t5` — coordinator

```yaml
round: 7
fixes_nontrivial: false
subject: build-811-t5
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R7-CL-L1, severity: LOW, aim: deliverable, fix_induced: true, component: repo-trust, disposition: file}
  - {id: R7-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: repo-trust, disposition: file}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 6).

CONVERGED. Scoped to the round-6 fold (b871ec1a). The reviewer built real fixtures for every redirected `commondir`
spelling in the brief (absolute, relative with `..`, CRLF/whitespace, through a symlink, empty, unreadable, a
directory) and for the other record files git consults; in every world where real git leaves home the gate drops the
root, and the hook ran no git/gh with that worktree as cwd and wrote nothing to the foreign `.git`. `Home.of`
recognises all 41 listed worktrees. Both mutations killed by their named row-43 case; pins 303, 58 shards, 59 heavy
jobs, price 101 s; self-test 667/667.

- **R7-CL-L1 (LOW, file)**: the `commondir` comparison is textual, so a case-variant spelling of home's `.git` on
  macOS is a false deny (safe direction). Filed as backlog #831.
- **R7-CL-L2 (LOW, file, pre-existing)**: a `commondir` file inside home's own main `.git` re-points home itself; needs
  write access to home's `.git`, and git agrees. Filed as backlog #832.

Next: open the Task 5 PR; merge on READY.
