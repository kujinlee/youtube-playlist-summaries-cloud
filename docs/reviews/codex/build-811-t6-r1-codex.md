<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: f317bdfb39151dedc443630188fe142da5932a5d

**BLOCKER — [scripts/ci-capacity.py:2215](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t6-cx/scripts/ci-capacity.py:2215)** — Equal creation timestamps make the queue-rule decision depend on the order returned by `gh`. In a real local repository with conflicting branches, a completed green run followed by a completed red run at the same timestamp produced “PR #1 is green and conflicts”; reversing those same rows produced no line. The first result can therefore assert that the latest run is green when its ordering is unresolved. Use a documented reliable tie-breaker, or emit a queue-rule NOT RUN line when tied latest runs disagree.

| Probe | Input and observed output |
|---|---|
| Task 6 behavioral cases | Real local branches and injected `gh` responses: 8/8 passed, including conflict, clean merge, missing object, older green/newer red, light-run counts, and advice on admit and refusal. |
| Tied latest runs | Conflicting branches, green and red at the same creation time: green-first printed a queue-rule line; red-first printed none. |
| Merge-tree failures | Injected timeout and exit 2 each printed a queue-rule NOT RUN line. The Task 6 case for a missing object also passed. |
| Light-read failure | Injected `gh` exit 1: both ADMIT and REFUSE advice printed `light runs NOT RUN` with the failure. |
| Mutations | In a scratch clone, each of the seven Task 6 mutants and the renamed row-9 mutant exited 1 and its named case reported failure. |
| Pins and exemptions | The manifest and cost inputs specify 310 mutations, 60 shards, 61 heavy jobs and 107 seconds. Fixture variation passed after the two exemptions were removed. |

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 676/676 passed |
| `python3 scripts/ci-capacity.py --self-test --part t6` | 0 | 8/8 passed |
| `python3 scripts/check-fixture-variation.py` | 0 | 2,939 parameters examined |
| `python3 scripts/sweep-costs.py --fit` | 0 | Schedule and other runs fit |
| Scratch-clone mutation probes | 0 | All eight named cases failed under their respective mutations |
| Independent tie and merge-tree failure probes | 0 | Results above |

**NOT RUN:** An independent end-to-end probe of a foreign working directory and runner cwd; independent probes of another event or workflow and an in-progress run beyond the bundled Task 6 cases; an end-to-end failure of the PR-run read. The bundled cases and code inspection do not substitute for those requested probes.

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
VERDICT: NOT CONVERGED
