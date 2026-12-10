<!-- codex-review: model=gpt-6.1-terra -->

**X2-M1 — MEDIUM. BLOCKER: yes. Caused by this branch: yes.** [scripts/mkt_isolate.py:424](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1210c/scripts/mkt_isolate.py:424)

In a fresh world, I placed `example-1.0.dist-info/METADATA` in the world root with `Name: example` and `Version: 1.0`, then ran Python from that root. HEAD passed the measured boundary and returned rc 0 with `1.0`; `f80fc68e` refused the same input because an installed distribution was importable. The probe now runs from `hook/`, so it misses distributions visible from the root. This is a false green for the stated distribution check, and I did not find it in an open backlog row. The new docstring accurately states the bound, but documenting it does not restore the check.

Fix: safely inspect distributions visible from the world root as well as those visible from the protected probe directory, without executing subject-controlled imports, and add a targeted regression case.

The other round 1 fold statements checked out: the deletion-only hook bound follows from the unconditional anchor check; #910’s two issues remain open in #921; #912’s transferred issues remain open in #922, with its other two items retained; and the changed landing wording names this branch. The timing change was requested by #914 and preserves identity verification.

**Commands run**

- `git status --short`, the specified branch diffs, and targeted `git show`, `rg`, and `sed` reads: inspected the changed paths and fold; the working tree was clean at the end.
- In-memory Python comparisons loading each revision with `git show`: the root distribution was refused on `f80fc68e` and accepted on HEAD.
- In-memory timing comparison with a shortened patience and a delayed first attempt: `f80fc68e` returned `None` after one call; HEAD returned the second identity answer after two calls.
- Backlog search for isolation, distributions, and the affected rows: found no open row covering the root-distribution gap.
- Counted the scratch answers: **61 answers, 61 unique IDs**, matching the 61 flagged IDs. Deleted the scratch file. No long self-tests were run.

## Loosening answers
LOOSENING-CHECK 69cbec3b63d0: not a loosening
LOOSENING-CHECK be9f7eea1822: not a loosening
LOOSENING-CHECK c121c404dc1d: not a loosening
LOOSENING-CHECK ca2995261953: not a loosening
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: finding: a delayed successful identity response after the old deadline is accepted; backlog #914 asked for this
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: a delayed successful identity response after the old deadline is accepted; backlog #914 asked for this
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
LOOSENING-CHECK 899175edf2d9: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK b84f461b0ce6: finding: an installed distribution in the world root passes the measured boundary although master refused it
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening
VERDICT: NOT CONVERGED
