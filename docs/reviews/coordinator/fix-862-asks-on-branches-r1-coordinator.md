# Round 1 — `fix-862-asks-on-branches` — coordinator — both halves NOT CONVERGED; one redesign answers most

```yaml
round: 1
fixes_nontrivial: true
subject: fix-862-asks-on-branches
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: goal-tree-page, disposition: rejected}
  - {id: R1-CX-2, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CX-3, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CX-4, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CX-5, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CX-6, severity: MEDIUM, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CL-1, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CL-2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CL-3, severity: MEDIUM, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CL-4, severity: LOW, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R1-CL-5, severity: LOW, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
```

Subject `17267682..5d3420e2`. Halves: `docs/reviews/codex/fix-862-asks-on-branches-r1-codex.md` (CX) and
`docs/reviews/claude/fix-862-asks-on-branches-r1-claude.md` (CL). Both confirmed: self-test 707/707, the 15 new
mutations each red on their named case, pin 674 = rows, no `gh`, no network in the new code.

## Rejected

- **R1-CX-1 (BLOCKER: plan objectives render on the page)** — predates this diff, and the page is not public: it is
  written to `~/explainers/` and `docs/explainers/goal-tree.html` is gitignored (`.gitignore`), served on localhost only.
  The repo-is-public rule is about committed content. CL checked the same point and found privacy held.

## The fold — one redesign, not eleven patches

The root of CX-2, CX-3, CX-6 and CL-4: the reader REBUILDS each ask from history (every blob a commit ever wrote), which
knows neither deletion (CX-6), ancestry (CX-3: an older open commit wins on a skewed clock) nor "this worktree changed it"
(CX-2: a reverted uncommitted copy vanishes because its bytes match an old blob).

1. **Read current state, never history.** Each ref: the files in its TIP tree (`ls-tree`). Each worktree: the files that
   differ from that worktree's own HEAD (uncommitted or untracked). A deleted ask is simply absent.
2. **An answer is permanent** (CL-2; the ask store's own rule: an ask only grows). An ask is ANSWERED if ANY copy read is
   answered; no timestamp decides open vs answered. Time (or a fixed source order) only chooses which open copy LABELS it.
   This retires CX-3's clock question entirely.
3. **Bytes, not text** (CX-4): blobs read as bytes and handed to the ask validator unchanged; invalid UTF-8 → NOT READ.
4. **One deadline** (CX-5, CL-3): the whole discovery pass under one deadline inside the page's budget; blobs read in ONE
   `git cat-file --batch`; worktree filesystem reads bounded the way backlog #815 bounded them; past the deadline → a
   named NOT READ, never a partial "nothing waits".
5. **Unfetched branches** (CL-1): the page already fetches `origin master`; widen that ONE fetch to origin's branch heads
   (same timeout, inside the deadline). A failed fetch → NOT READ "origin branches not refreshed", never silence.
6. **Stray files** (CL-5): a dotfile (`.DS_Store`) in a worktree's `docs/asks/` is ignored; any other non-ask name stays
   NOT READ as before. An ask absent from master's tip (CL-4) is not a problem: it is just not on master.

Each fixed finding gets a case that reproduces the reviewer's construction (red before, green after) and a mutation.
