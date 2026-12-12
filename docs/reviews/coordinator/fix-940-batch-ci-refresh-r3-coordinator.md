# Round 3 — `fix-940-batch-ci-refresh` — coordinator — Claude NOT CONVERGED, one Low; PR 17 now on branch `feat-17`

```yaml
round: 3
fixes_nontrivial: true
subject: fix-940-batch-ci-refresh
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: refresh-e2e-cases, disposition: fixed}
```

REVIEW GAP: codex — alternation (rounds 2+ run one half).

**Subject:** `cf967dd85`. Review: `docs/reviews/claude/fix-940-batch-ci-refresh-r3-claude.md`. Tests only: nothing in
`_refresh` itself turned out to be wrong.

CL3-L1: the head branch of every refreshed member was `pr<N>` (PR 2 on `pr2`, PR 15 on `pr15`, PR 17 on `pr17`), and
`_FakeGitHub.head` reads `refs/heads/<branch>`. So a `_refresh` that pushed to `refs/heads/pr{n}` and bound `f"pr{n}"`,
deriving the branch from the PR number and ignoring `headRefName`, pushed to the right ref inside the fixture. Real
head branches are not named `pr<N>`. In production that mutant would create a stray branch and bind the lease to it,
and the PR's head would not move.

What changed:

- `make_pr` in the land e2e takes an optional `branch`. If none is given it uses `pr<N>`, so every other case runs as before.
- The middle member, PR 17, is now made on `feat-17`. The middle-member case asserts that the bind carries `feat-17`
  and that the push goes to `refs/heads/feat-17`. Its name now says "ITS branch `feat-17`". The two r1 manifest
  entries that name that case were renamed with it.
- New manifest entry (`scripts/mutations/batch-ci.json`, pin 174 -> 175): the push to `refs/heads/pr{n}` and
  `bind(f"pr{n}", c)`. Its `expect` is the middle-member case.
- The EXEMPT reasons for `batch-ci.py:renew.n` and `batch-ci.py:bind.head_branch` now say PR 17 is on `feat-17`. The
  `bind.head_branch` reason now also says that the branch is varied independently of the PR number.
- The self-test case count is unchanged at 247, because no case was added. `check-sweep-growth --base origin/master` reads
  committed manifests. With the mutant committed it asked for 9 s more (45.9 s of growth against an allowance of
  37 s), so one 9 s row was appended to `scripts/sweep-growth.jsonl`.

The mutant, run by hand on `git archive` copies under the session scratchpad:

| Copy | Result |
|---|---|
| Before the fold (`62889ca64` plus the mutant) | **survives**: 247/247, rc 0 |
| After the fold (the fold's tree plus the mutant) | **killed**: 246 passed, 1 FAILED, rc 1. The failing case is the middle-member case: the bind and push went to `pr17`, and it wants `feat-17` |
| After the fold, no mutant (the worktree) | 247/247, rc 0 |

Backlog row 940 and the decision-log row (`rounds_so_far` 3) are updated. This is the last round before the cap.
