<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 8dcedfaf95f43ca160f9f011957eaec40e9af405

Findings: none in the scoped diff.

| Probe | Result |
|---|---|
| Unmutated capacity suite | 668/668 passed. |
| Targeted worktrees-directory mutant | 667/668 passed; only the new row-43 case failed. Its result changed from `[True, False]` to `[True, True]`, with both pointer checks true. |
| New fixture’s pointers | The copied record’s back-pointer names the worktree’s `.git`, and its `commondir` names home’s common directory. |
| Fixture cleanup | An independent reconstruction confirmed Git listed the worktree before cleanup; after removal and `git worktree prune`, neither the registration nor its original record remained. |
| Mutation anchors | All 7,798 edit anchors in `scripts/mutations/*.json` occur exactly once in their target files. |

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 668/668 passed |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 passed |
| `python3 scripts/check-selftest-counts.py --only scripts/ci-capacity.py` | 0 | Count verified |
| `python3 scripts/check-selftest-counts.py --only scripts/check-run-hook.py` | 0 | Count verified |
| Mutated `python3 scripts/ci-capacity.py --self-test` | 1 | Expected failure: only the new case |

NOT RUN: full CI and the full mutation sweep; the requested targeted mutant and anchor audit were run.

## Loosening answers
LOOSENING-CHECK e45e984eec2e: not a loosening
LOOSENING-CHECK 1f319862125d: not a loosening
LOOSENING-CHECK 573e3b1d7893: not a loosening
LOOSENING-CHECK 49e58190a11a: not a loosening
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
VERDICT: CONVERGED
