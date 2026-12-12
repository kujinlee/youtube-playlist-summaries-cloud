Reviewed head: cf967dd856138eb177502481820faf1c84dd14c4

# Round 3 — `fix-940-batch-ci-refresh` — Claude half

Scope: `git diff origin/master...HEAD -- scripts/ docs/backlog.md`, read after the r1 and r2 coordinator documents. I did
not re-argue their dispositions. Every mutant ran on a `git archive HEAD` copy under the session scratchpad, never in
the worktree.

## Runs

| Run | Result |
|---|---|
| `python3 scripts/batch-ci.py --self-test` (worktree, unmutated) | 247/247, rc 0 (4m55s) |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves exactly once, 116 manifests, 8837 entries |
| `git status --short` after both | clean |
| Mutant A: `_refresh` pushes to `refs/heads/pr{n}` and calls `bind(f"pr{n}", c)` instead of using `v["headRefName"]` | **SURVIVES**: 247/247, rc 0 |
| Mutant G (control): the `if tree != want` STOP in `_refresh` disabled | killed: 245 passed, 2 FAILED (R1-F7, backlog #836) |

These alternatives were not run, because reading the code shows a case that kills each one:

- **The member that was first unlanded when the run started (`members[k]`, `trees[k+1]`) instead of member `i`.** In
  the re-run of b10, k equals i, so the middle-member case cannot tell them apart. The refused run is different: k=0
  while PR 17 (i=1) is refreshed, so `n` would be 16. `merge_into` would then produce PR 16's tree, which is not
  `want`, and the run would stop at "PR #16's refresh has tree" before `renew`. "PR #17's refresh was not pushed"
  would then be missing from `lines[-1]`, so the case fails.
- **The next member (`members[i+1]`) or a stale `want` (`trees[i]`, `trees[-1]`).** `_refresh`'s own
  `tree != want` STOP fires and nothing is pushed, so the push and bind lists in the PR 17 case come out empty.
  Mutant G confirms that STOP is itself pinned.
- **Master read at the wrong time.** In both PR 17 runs the master that `land` read at its start is already the
  post-16 master, so `_refresh`'s `rev-parse` and `_land_steps`'s `master` agree. Swapping them would be an equivalent
  mutant here, not a gap. A master that `land` read and then moved fails `land`'s own `master_tree != trees[k]` STOP.
- **The wrong lease.** The bind is asserted against `gate["ids"][-1]`, the id from the renewal.

The two new manifest entries match the code: each anchor resolves, and each `expect` names the middle-member case
string exactly. r1 and r2 already recorded both mutants as killed by hand, and I did not re-run them.

## Findings

### CL3-L1 — Low — the refreshed branch is always `pr<N>`, so deriving the branch from the PR number passes

- **Where:** `scripts/batch-ci.py:2261-2274` (`make_pr` always uses branch `f"pr{n}"` and sets `gh.prs[n]["branch"]`
  to it), and `_FakeGitHub` reports `headRefName` from that field (`scripts/batch-ci.py:2167, 2182`).
  The code that is not pinned is `_refresh` at `scripts/batch-ci.py:1421-1422`.
- **Evidence:** in Mutant A, `_refresh` pushes to `refs/heads/pr{n}` and calls `bind(f"pr{n}", c)`. It gives 247/247,
  rc 0. All three refreshed members (PR 2, 15, 17) have the head branch `pr<N>`, and `gh.head(n)` reads
  `refs/heads/pr{n}`. That mutant therefore pushes to the right ref inside the fixture. In production, head branches
  have arbitrary names (`fix-940-batch-ci-refresh`). The mutant would create a stray branch `pr17` and bind the lease
  to it. The PR's head would not move, so the re-run would find the member still DIRTY and refresh it again.
- **Why it matters for this branch:** the edited EXEMPT reason for `batch-ci.py:bind.head_branch`
  (`scripts/check-fixture-variation.py:1629`) says "the values ARE varied". They are varied only together with the PR
  number. The branch value is never varied on its own, and the push destination and bind branch are its consumers.
  The literal claim, that "a value hard-coded to one PR … is seen", holds; this is a near miss in the same class as
  the row's subject, not a falsified reason. Severity is Low: this branch introduces no wrong refresh, and the mutant
  is a plausible but not likely edit.
- **Suggested fix:** let `make_pr` take an optional branch name, and give one refreshed member a branch that is not
  `pr<N>`. The middle member is cheapest: PR 17 on `feat-17`, with the bind and push assertions naming `feat-17`.
  Add a mutation: `v["headRefName"]` -> `f"pr{n}"` in the push and the bind, killed by that case. Then reword the
  `bind.head_branch` reason to say the branch name is varied independently of the PR number. If this is not folded,
  file it as a follow-up row under backlog #940's area.

No loosening lines were flagged in this diff, so there is no Loosening answers section.

The request was to refute that the suite pins the refresh to the right member. That holds for member position, tree,
parents, lease and PR number. The one gap left is CL3-L1, a branch name derived from the PR number. It is Low and not a
BLOCKER. r3 is the last round before the cap, so it can be folded or filed without blocking convergence of the
member-position fix this row is about.

VERDICT: NOT CONVERGED
