# Round 4 — `fix-952-953` — coordinator (re-check of the final tree)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-952-953
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: archiver-batch-rule, disposition: declined}
```

## REVIEW GAP: claude — alternation (round 3 was Claude; this re-check is Codex's turn)

**Why this round exists.** CI's review-recorded gate refused PR #746: the mutation rebind 3b38405a0 (and the
merge of origin/master, 57e14acb3) came after round 3, so no round had seen
`scripts/mutations/prune-merged-worktrees.json`. The merge gate also held two flagged lines without a
`not a loosening` answer. This re-check covers `d07518e43..HEAD`.

**Codex confirmed the rebind:** on a scratch copy the backwards-ancestry mutant turns the named case
`KEPT reuse: HEAD moved past the merged PR` red, and that case alone kills it. Self-tests 143/143
(archiver) and 784/784 (goal-tree). The merge changed neither reviewed script.

**R4-CX-L1 — declined (accurate, but intended): the loosening is backlog #952's stated purpose.** Both flagged lines are answered
`finding`, and the finding itself says so: a branch with no PR of its own, whose HEAD sits inside a merged
BATCH PR, can now be archived where master kept it for "no merged PR". That is the zombie-row fix. Verified by
hand at `scripts/prune-merged-worktrees.py` (the `if not own:` block and the remote-gone branch), with every
refusal that still stands on that path:

1. the batch clause fires only when HEAD itself is in `landed` (contained in a merged batch head);
2. a commit made on the branch after it was created (`own_commit`, the reflog rule, r2) still KEEPS it;
3. a merged PR not fetched here and merged under 2 h ago still KEEPS it (fail closed, r1 CX-H2);
4. any of those heads merged under 2 h ago still KEEPS it;
5. tracked changes, a running process inside, a previous git refusal at this HEAD still KEEP it;
6. with `origin/<branch>` present, commits not on it KEEP it; with it gone, the LIVE HEAD must still be at or
   under one of the merged heads (batch heads included), so a commit made after the listing is kept.

Archiving moves a worktree into the archive and never deletes it, so a wrong archive is recoverable. Under the
round cap (§0 Q4c) nothing is folded; there is nothing to fold.
