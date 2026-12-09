# Round 2 — `fix-849-stalled-dirty` — coordinator — Claude half; NOT CONVERGED (one bad ledger line per hook note)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-849-stalled-dirty
halves:
  claude: ran
  codex: gap
findings:
  - {id: R2-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: ledger-read, disposition: fixed}
  - {id: R2-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: hook-block, disposition: fixed}
  - {id: R2-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: ledger-read, disposition: fixed}
```

Header note (aim, fix_induced and component added after the fact): R2-CL-M1 is `fix_induced: false` because its review
says the one-note-per-line producer predates round 1's fold (the fold only wrote the bound it breaks); a reader who
counts the uncapped-notes bound as the defect would say `true`. R2-CL-L1 (the CANNOT RUN path now carries STRANDED
lines, R1-CL-M2) and R2-CL-L2 (the absent-ledger note, R1-CX-M2) are text that round 1's fold added, so `true`.

REVIEW GAP: codex — alternation. The Codex half takes round 3.

The subject is `f5921da3`, and the review is `docs/reviews/claude/fix-849-stalled-dirty-r2-claude.md`. Every claim
the fold made held when re-run:
- self-test 297/297; edge pin 397 / c8d15be86cd06996; mutation pin 190 = 190;
- the walk survives a symlink loop and stops at its deadline on 20,000 files;
- the builder share stays inside the total deadline;
- a CannotRun inside the builder pass becomes a note;
- the #498 witness still tests loading by filename.

## Decisions — these bind the fold

- **R2-CL-M1 (MEDIUM).** The ledger read gives one hook note per unreadable line (`:1222`), and notes are printed
  uncapped (`:969`). With 32,000 bad lines under the 64 KiB limit, the reviewer saw 32,002 lines (about 5.5 MB) go into
  every prompt. The fold's own bound (`:89`) says each note is a check that did not run. A ledger read is ONE check.
  - **Decision:** the ledger read yields at most ONE note. It gives the count of unreadable lines and shows the first
    few, using the same cap `session-state.py` uses. Import that script's `PROBLEMS_SHOWN` if it can be imported
    cleanly; otherwise define the constant once here and name the other in a comment.
  - **Case:** 1,000 bad lines give exactly one note, and that note carries the count. It is red on f5921da3.
  - **Mutation:** a mutant that emits one note per line must die.
- **R2-CL-L1 (LOW).** The CANNOT RUN header (`:950`) says the lines below "come from git or gh". Correct it, because
  it now also carries the builder pass's STRANDED lines. Say in the docstring whether those lines are capped in that
  path; if they are not, cap them like the normal path does.
- **R2-CL-L2 (LOW).** The absent-ledger note must say how to clear it, in one clause: the command that creates the
  ledger, as `session-state.py` names it. Keep the binding CX-M2 decision: the note stays.
