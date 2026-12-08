# Round 4 — `fix-849-stalled-dirty` — coordinator — Claude half (the cap round); CONVERGED, four findings FILED

```yaml
round: 4
fixes_nontrivial: false
subject: fix-849-stalled-dirty
halves:
  claude: ran
  codex: gap
findings:
  - {id: R4-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: scratch_for, disposition: filed}
  - {id: R4-CL-L1, severity: Low, aim: instrument, fix_induced: false, component: builder-pass, disposition: filed}
  - {id: R4-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: hook-block, disposition: filed}
  - {id: R4-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: hook-block, disposition: filed}
```

REVIEW GAP: codex — alternation. Round 4 is the cap; the Claude half took it.

The subject is `8416ac40`, and the review is `docs/reviews/claude/fix-849-stalled-dirty-r4-claude.md`. The reviewer:
- confirmed the round 3 fold deviation is safe: an entry with no `worktree` key is never a builder, and the 8 live
  entries without one are owner waits and routines;
- found the hook's output bounded (about 7 note lines, each cut to 500 characters);
- ran the self-test (305/305);
- answered the one flagged id, `142c74e182c7`, as not a loosening (a docstring edit).

## Thrashing — answered: not thrashing

R4-CL-M1 is the `scratch_for` layout mismatch, which predates this branch (the fold only made it visible). R4-CL-L1 and
L2 are test gaps, and L3 is a merge-time conflict. None was caused by round 3's fold changing behaviour wrongly.

## Decisions — all FILED (cap round, no BLOCKER)

- **R4-CL-M1:** `scratch_for` derives `<tmp>/claude-<uid>/<project slug>/<session>/scratchpad`, which does not match the
  harness's `claude-<uid>/s/<id>/scratchpad`, so every prompt carries a true "NOT CHECKED" note, and its suggested
  command repeats the missing path. Backlog row at landing.
- **R4-CL-L1:** a `worktree` of `null` or `""` is handled but unpinned by a case. Backlog row.
- **R4-CL-L2:** `note_lines` drops an unknown note code silently. Backlog row.
- **R4-CL-L3:** this head conflicts with master's PR #723 note (`recent-unread:`). Handled at landing: after the merge,
  run the self-test and the all-manifest anchor resolve, check the pin, and confirm all four note prefixes survive.
