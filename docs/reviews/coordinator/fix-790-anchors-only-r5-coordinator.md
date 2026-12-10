# Round 5 — `fix-790-anchors-only` — coordinator — Codex CONVERGED: one LOW, no BLOCKER

```yaml
round: 5
fixes_nontrivial: false
subject: fix-790-anchors-only
halves:
  claude: gap
  codex: ran
findings:
  - {id: X5-L1, severity: Low, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: declined}
```

REVIEW GAP: claude — alternation (round 4 was the Claude half).

**Subject:** `a7c63217`, the r4 fold. The review is `docs/reviews/codex/fix-790-anchors-only-r5-codex.md`, VERDICT: CONVERGED.

**What the reviewer ran:**
- The self-test passed 658/658, and `--anchors .` passed.
- Real pushes to a throwaway remote passed from the main checkout, a subdirectory, a linked worktree, a symlinked path and a separate git dir. The nested-copy `GIT_DIR` attack was refused.
- All six new mutations died by the case each one names.

**X5-L1 — declined under the round cap (not a BLOCKER).** A plain value continued on a second line, such as `runs-on: ubuntu-` then `latest`, is accepted, while the documentation says continuation lines are unreadable. The reviewer's probe did not show a CI run passing with an unbound anchor. The documentation claim is wider than the code, so the next docs batch files it as a backlog row, with CL4-L1 and CL4-L2.

**Thrashing check:** no finding in `pre-push-hook` this round, and the one finding is not fix-induced. The r4 answer (a missing branch, not a wrong mechanism) held.
