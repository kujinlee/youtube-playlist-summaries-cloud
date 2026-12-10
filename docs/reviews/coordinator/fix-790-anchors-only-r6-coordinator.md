# Round 6 — `fix-790-anchors-only` — coordinator — one BLOCKER past the cap: the PR is HELD for the owner

```yaml
round: 6
fixes_nontrivial: false
subject: fix-790-anchors-only
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL6-M1, severity: Medium, aim: deliverable, fix_induced: false, component: pre-push-hook, disposition: filed}
  - {id: CL6-M2, severity: Medium, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: filed}
  - {id: CL6-L1, severity: Low, aim: deliverable, fix_induced: false, component: pre-push-hook, disposition: filed}
  - {id: CL6-L2, severity: Low, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: filed}
```

REVIEW GAP: codex — alternation (round 5 was the Codex half).

**This round should not have run.** The round cap (`docs/review-method.md` §0 Q4c) makes round 5 the last. The coordinator
followed `check-review-decision.py`'s ROUND_OWED, which does not apply the cap. The findings were reproduced, so they
are recorded, and round 5's rule is applied to them: all are filed, and a BLOCKER holds the PR until the owner answers.

**Subject:** `a5e558c2`. The review is `docs/reviews/claude/fix-790-anchors-only-r6-claude.md`, VERDICT: NOT CONVERGED.

| Finding | BLOCKER by the three tests? | Why |
|---|---|---|
| CL6-M1 | **yes** | a real push with an unbound anchor passed the hook (`--work-tree=..` from a nested tree); the fix is two lines in a file this branch changes |
| CL6-M2 | not shown | js-yaml and libyaml load the file, but whether GitHub does was not tested, so no false green in CI was reproduced |
| CL6-L1 | no | a correct push is refused; nothing passes that should not |
| CL6-L2 | not shown | the two parsers disagree, and GitHub's was not tested |

**What CL6-M1 can reach:** the hook passes, but CI's `--anchors` step reads the pushed commit and would report the unbound
anchor on the pull request.

**Fix-induced:** recorded as false, NOT established. The reviewer did not check whether an earlier fix caused CL6-M1.

**The question for the owner:** `docs/asks/2026-12-09-790-hook-work-tree.md`.

**Answered 2026-12-10:** the owner chose to land the branch with the gap filed. CL6-M1 and CL6-L1 are backlog #921;
CL6-M2 and CL6-L2 are backlog #922. The review stops here, at the cap.
