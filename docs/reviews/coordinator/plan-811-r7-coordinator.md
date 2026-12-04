# Round 7 — `plan-811` — coordinator — the proof list's stop condition fired; proofs cut to read-only gh and batch-ci.py; unread reserves nothing (P19)

```yaml
round: 7
fixes_nontrivial: true
subject: plan-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: F1, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
  - {id: F2, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
  - {id: F3, severity: Low, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 7 is the Claude half).

Claude reviewed `49269c09`: `docs/reviews/claude/plan-811-r7-claude.md`, 2 BLOCKER, 1 Low, NOT CONVERGED. Both BLOCKERs pushed a real branch to a local bare origin:
F1 a commit message piped from `git log` into `sh` in a later segment (proof (b) checked one pipeline only; fix-induced by P18's proof list);
F2 `GIT_EDITOR=sh git commit --amend` (`--amend` was in round 6's closed option set; fix-induced by R6-1's fold). F3 (Low; fix-induced, R6-1: the audit method could not falsify its claim) is removed with the git proofs.

**The second Phase 6's STOP CONDITION fired** (failure (1) twice through the proof list). Fold `d496e17b` (Opus) executed it: the proofs are a closed
read-only `gh` allowlist and `batch-ci.py` without `--push`, and a proof holds only if no segment of the WHOLE command can execute text.

**Measured price** (prototype, one owner's corpus, counts only): `unread` 1,289 of 3,325 trigger-bearing commands (38.8%), up from 148 (4.5%).
**Coordinator decision P19** (owner AFK, owner may revisit; `f8aa981f`): take P18's stated alternative — an `unread` command is refused AT the limit and
writes no reservation below it (P6's shape). The spec's own doubt list (§5.4) is read by the precise reader and still reserves. Accepted cost, stated in
P19 and Bounds: two wrapper-hidden starts below the limit are not reserved until their runs appear; §5.1 puts starts inside wrappers out of scope.
