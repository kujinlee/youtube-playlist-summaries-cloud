# Round 1 — `goal-tree-running-815` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-running-815
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: running-now-join, disposition: fixed}
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: worktree-list, disposition: fixed}
  - {id: R1-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: worktree-measure, disposition: fixed}
  - {id: R1-CL-M1, severity: Major, aim: deliverable, fix_induced: false, component: worktree-measure, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: running-now-join, disposition: fixed}
  - {id: R1-CL-L1, severity: Minor, aim: deliverable, fix_induced: false, component: running-now-join, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: worktree-list, disposition: fixed}
  - {id: R1-CL-N1, severity: Nit, aim: deliverable, fix_induced: false, component: worktree-list, disposition: fixed}
  - {id: R1-CL-L2, severity: Minor, aim: docs, fix_induced: false, component: backlog-row, disposition: fixed}
  - {id: R1-CL-L3, severity: Minor, aim: deliverable, fix_induced: false, component: running-now-join, disposition: fixed}
```

**Subject:** backlog #815 at `bbbdac38` (`git diff dd74c779 bbbdac38`): /goal-tree's Running now reads every
checkout from `git worktree list`, lists an undeclared active one as UNDECLARED, and says CANNOT RUN when git fails.
Both halves reviewed `bbbdac38`, both NOT CONVERGED. Neither ran the full mutation sweep (about 65 min locally; CI
runs it). The later commit `3f2ececa` (a case rename and a reference fix) was not reviewed; round 2 covers it.

**The shared root.** Each finding is a way active work can still be invisible or the page can stall, with no
CANNOT RUN — the one thing #815 exists to stop.

- **R1-CL-B1 (BLOCKER), declared-but-not-shown.** A checkout is treated as declared whenever ANY live ledger entry
  names it, even when that entry never reaches the page (its only thread merged; or it waits on the owner,
  line ~1371). Claude measured it: a checkout changed 5 min earlier, Running now "nothing running". **Decision:**
  join on the worktrees the LISTED items carry, inside `agenda_digest`, not on the raw ledger; a case for each of
  the two routes.
- **R1-CX-B1 (BLOCKER), prunable dropped.** A `prunable` record is omitted although its folder can still exist and
  be edited. **Decision:** keep a prunable record whose directory exists and measure it; drop only a path shown gone.
- **R1-CX-B2 (BLOCKER) + R1-CL-M1 (Major), no time bound on the measuring walk.** 7.8 s for 43 real checkouts,
  serially, with no deadline; one stalled filesystem holds the page. **Decision:** a total time budget for the pass;
  a checkout not measured in time is listed as NOT READ (never dropped, never "nothing running"). The walk must not
  enter `node_modules` (a symlink into the main checkout) or `.git`.
- **R1-CX-M1 + R1-CL-L1, path identity.** `normpath` neither anchors relative ledger paths nor resolves symlinks
  (`/var` vs `/private/var`): a declared checkout shows UNDECLARED, and one is measured twice. **Decision:** resolve
  ledger paths against the main checkout and compare `realpath`s; keep the original for display.
- **R1-CX-M2 + R1-CL-N1, the main checkout by position.** `[1:]` after filtering a bare record drops the first
  real checkout. **Decision:** identify the main record by path (the main checkout's toplevel), never by position.
- **R1-CL-L3, an undeclared checkout with a future or unreadable time** is counted as running, while a declared one
  in the same state is Owed. **Decision:** treat both the same way — NOT READ, shown and not counted as running.
- **R1-CL-L2, row 815 says +15 mutations; the manifest grew by 20.** Fix the text.

Each half's hand reverts of existing lines went red (Codex 3, Claude 8), so the existing cases hold; the defects are
inputs no case built.
