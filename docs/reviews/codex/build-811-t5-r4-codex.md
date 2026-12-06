<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 03067437d642445b825ef894e563a81120d4748a

**BLOCKER — a nested bare repository is classified as home** ([scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r4/scripts/ci-capacity.py:2513)). `Home.holds` looks for `.git` entries while walking upward. A bare repository has no `.git` entry, so a bare repository nested inside a home worktree is attributed to the enclosing worktree.

In an isolated scratch fixture, `home.holds("home/foreign.git")` returned `True`, while `git -C home/foreign.git rev-parse --is-bare-repository` returned `true`. Classifying `git push origin feat` with an injected runner then produced, among other calls:

```text
git -C home/foreign.git config --get-all remote.origin.push
git -C home/foreign.git config --get-all branch.feat.merge
```

Thus the hook runs Git against—and reads configuration from—a foreign repository. Detect an intervening bare repository before accepting an ancestor worktree as home, and add a regression case covering a bare repository nested inside home.

| Command or check | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 662/662 passed |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 passed |
| `python3 scripts/sweep-costs.py --fit` | 0 | Fits; schedule has 0% spare |
| Scratch mutation checks, 12 entries | 0 | Each mutant exited 1 and its named case failed, including “the override check is always true” |
| Scratch nested-bare classification | 0 | Reproduced the blocker above |

The existing row 39 fixture covers the listed round-3 scenarios at and below capacity; the nested bare repository case exposes a gap in that coverage.

**NOT RUN:** Network, GitHub, real `gh`, pushes, and a full mutation sweep.

## Loosening answers
LOOSENING-CHECK e45e984eec2e: finding: a ci-capacity hook can start with an unreadable cwd when CLAUDE_PROJECT_DIR is valid
LOOSENING-CHECK 1f319862125d: not a loosening
LOOSENING-CHECK 573e3b1d7893: finding: a ci-capacity hook can start with an unreadable cwd when CLAUDE_PROJECT_DIR is valid
LOOSENING-CHECK 49e58190a11a: finding: a ci-capacity hook can start with an unreadable cwd when CLAUDE_PROJECT_DIR is valid
LOOSENING-CHECK e3eb603b770a: not a loosening
LOOSENING-CHECK db3a3627a6ed: not a loosening
LOOSENING-CHECK ef66fc74f600: not a loosening
LOOSENING-CHECK 075c53883a24: not a loosening
LOOSENING-CHECK 67a5af9d56f5: not a loosening
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 5610409e2592: not a loosening
LOOSENING-CHECK 23dd576cdec4: not a loosening
LOOSENING-CHECK c926f564cb49: not a loosening
LOOSENING-CHECK 470b0d132a74: not a loosening
LOOSENING-CHECK 8afc375614ac: not a loosening
LOOSENING-CHECK 515f0ea0cbc4: not a loosening
LOOSENING-CHECK fc5e65deb3e0: not a loosening
LOOSENING-CHECK d7a71c59f293: not a loosening
LOOSENING-CHECK ea51189a6b45: not a loosening
LOOSENING-CHECK bb5b664d36d5: not a loosening
LOOSENING-CHECK ea393a43bc7e: not a loosening
LOOSENING-CHECK 45e7e2adbc3b: not a loosening
LOOSENING-CHECK 3abddcaad557: not a loosening
LOOSENING-CHECK 92e62c33c570: not a loosening
LOOSENING-CHECK 42f7d5eb3dfe: not a loosening
LOOSENING-CHECK 5c37797b2863: not a loosening
LOOSENING-CHECK 21a2901ea7e8: not a loosening
LOOSENING-CHECK 13eb27bea456: not a loosening
LOOSENING-CHECK 62b19b3678e3: not a loosening
LOOSENING-CHECK a6a1b136fdbd: not a loosening
LOOSENING-CHECK 92c4d7540277: not a loosening
LOOSENING-CHECK e9f24a3d9453: not a loosening
VERDICT: NOT CONVERGED
