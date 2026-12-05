# Round 1 — `build-811-t5` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R1-CL-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R1-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: hook-launch, disposition: fix}
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: override, disposition: fix}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: sweep-cost, disposition: accept}
```

**Both halves found the same structural defect (CL-B1, CL-B2, CX-B2, CX-H1, CL-L2): the trust check is made
ONCE, on the hook input's `cwd`, but the classifier then follows the command's own `cd` and `git -C` / `gh -R`
and runs git there.** So `cd <foreign> && git push` from home makes the HOOK run the foreign clone's fsmonitor
and `ext::` transport (a `git fetch`) before any permission prompt (CL-B1); and a foreign or outside cwd with
`cd <home> && gh pr create` / `git -C <home> push` / `gh -R` gets NO answer, a regression from 05d451e6, which
denied them (CL-B2 = CX-B2). CX-H1: the probe strips `GIT_DIR` but later `deadline_run` calls inherit it, so the
repository checked can differ from the one used. Fix: decide trust PER START, on each start's resolved directory,
at the point it is resolved; a start in a directory outside home makes NO git or gh call and is not gated; a start
resolved to home is gated whatever the input cwd was; every git call the hook makes runs with one sanitized
environment (no inherited `GIT_*`) plus `-c core.fsmonitor= -c protocol.ext.allow=never`, and the repository
identity it uses is the one that was checked. Row 33 gains the reviewers' variants (home cwd + `cd F &&`,
`git -C F`; foreign cwd + `cd home &&`, `git -C home`, `gh -R`), asserting no marker, no argv naming F, and a deny
where home is over the limit.

**CX-B1:** `run-hook.sh` routes a `ci-capacity*` hook to the main checkout OF THE CWD, so a foreign clone's
`.claude/hooks/ci-capacity.sh` is executed. For `ci-capacity*`, resolve the main checkout from
`$CLAUDE_PROJECT_DIR` and never from the cwd. ⚠ The same cwd routing is PRE-EXISTING for every other hook the
launcher starts (master's `run-hook.sh`); that wider defect is filed as backlog #829, not fixed here — it changes
every hook and needs its own review.

**CX-M1:** with the lock disabled in a scratch copy, Codex saw the two race cases (`t4b`, `t4e`) stay green, which
contradicts 05d451e6/33e913a6's reported red-on-break. Re-run the break with the lock removed AND made shared, in a
scratch copy, and make the cases red; report the exact mutation and output. **CL-L3** (check-run-hook flaked under
concurrent load) and Codex's row-44 timeout under load: diagnose as row 3 was, fix the cause, do not lengthen a
deadline the case asserts on. **CL-L1:** the override is a substring match; match it only as an env assignment
prefixing a start. **CL-L4:** 0% schedule spare is known and accepted; the next task that adds cost raises shards.
