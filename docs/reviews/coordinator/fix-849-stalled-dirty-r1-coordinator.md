# Round 1 — `fix-849-stalled-dirty` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-849-stalled-dirty
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-H1, severity: High, aim: instrument, fix_induced: false, component: check-shipping-sets-edge-pin, disposition: fixed}
  - {id: R1-CL-H2, severity: High, aim: instrument, fix_induced: false, component: check-plan-code-498-witness, disposition: fixed}
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CX-H3, severity: High, aim: deliverable, fix_induced: false, component: hook-block, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: ledger-read, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: hook-block, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: builder-pass, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: hook-block, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: builder-pass, disposition: declined}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: hook-block, disposition: declined}
```

Header note (aim, fix_induced and component added after the fact; `accepted` written as `declined`): CL-L3 and CL-L4
are real and kept as stated bounds, not fixed, which is what `declined` means in the header grammar. CL-H1 and CL-H2
are pins and witnesses in OTHER scripts' self-tests (`check-shipping-sets.py`, `check-plan-code.py`) that this branch's
new import edge broke, so each is `aim: instrument`.

The subject is `9c6f2a02`. The two halves are `docs/reviews/codex/fix-849-stalled-dirty-r1-codex.md` and
`docs/reviews/claude/fix-849-stalled-dirty-r1-claude.md`. Both ran the self-test at 288/288, both took the master
control red, and both hand-applied mutations were killed.

Two pairs are the same finding: CX-H1 = CL-L1 (symlink) and CX-H3 = CL-L2 (the cap). Each pair takes the higher
rank. The decisions below are binding on the fold.

- **CL-H1.** Re-pin the edge set in `check-shipping-sets.py`, the way the earlier ⟳ notes there do: the count and
  hash, the gained pair named (`agent-watchdog`, `session-state`), and "Lost: 0". Change ONLY those pin lines. A
  parallel branch (backlog #868) edits that file, and the coordinator merges the two at landing.
- **CL-H2.** The real-tree witness for the backlog #498 mutation in `check-plan-code.py` rests on a premise this
  branch makes false. Rebuild it on a script pair that still takes only the FILENAME hop. Prove the case goes red
  under the #498 mutant and green without it. Keep the manifest's `expect` names exact.
- **CX-H1 / CL-L1.** Resolve the worktree path with `os.path.realpath` before the walk.
- **CX-H2.** A worktree path is "gone" ONLY when `os.lstat` raises FileNotFoundError. Any other failure (permission,
  not a directory) gives a `builder-unread` NOT READ note.
- **CX-H3 / CL-L2.** STRANDED sorts FIRST in its tier, ahead of DIRTY-NO-CI, so the cap never hides it while any line
  is shown. NOTE lines stay uncapped. That is the stated bound: a note is a CANNOT-RUN, and hiding one is worse than a
  long block.
- **CX-M1.** The activity walk excludes ONLY `.git` (the dir or its pointer file) and `node_modules`, as designed.
  Do not reuse a walk that prunes `.next` or anything else. Use a pruning set owned here, or a parameter.
- **CX-M2.** A missing ledger gives a `builder-unread` note ("ledger absent — builders NOT CHECKED"). It is never read
  as empty.
- **CL-M1.** The builder pass gets its own `b.share(...)` deadline, as `capacity_facts` does. A slow pass costs
  per-builder NOT READ notes and leaves the main thread its time. Add a case for it with a stub that is slow per
  worktree.
- **CL-M2.** Builder facts survive a gh `CannotRun`. The hook prints the STRANDED lines AND the CANNOT RUN line,
  fail-soft like capacity (#811 T8 R1-CL-M2).
- **CL-M3.** If the newest mtime is more than 60 s in the future, give a `builder-unread` note ("a file is stamped in
  the future") instead of silence.
- **CL-L3 (accepted).** A builder that only commits is reported STRANDED. This is advisory, and it costs nothing to
  dismiss. State it as a bound in the (f) docstring.
- **CL-L4 (accepted).** A withheld path still prints the `--done <id>`, so the operator can find the worktree.

Every fixed finding gets a case that is red on 9c6f2a02 and green after the fold.
