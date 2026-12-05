<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 6ef67b3f248d8adb46dfab49c4dbfcc952612574

**R4-CX-B1 — BLOCKER — [scripts/ci-capacity.py:1224](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t3-r4-cx/scripts/ci-capacity.py:1224)**

`_repo_key` uses `strip()` on Git’s output, so it treats distinct absolute local paths as the same repository when one ends in whitespace.

- **Input and observed output:** With origin’s fetch URL `/tmp/home.git`, push URL `/tmp/home.git ` (one trailing space), and an in-flight run 101 for `feat`, `classify("git push origin HEAD", …)` returned a push for `feat` with `replaces=frozenset({101})`. A real Git push using those URLs updated the separate repository at `/tmp/home.git `; `/tmp/home.git` remained untouched.
- **fix_induced:** no; the preceding implementation also stripped the output.
- **Fix:** Remove only the single record-terminating newline emitted by `git remote get-url`, preserving path whitespace. Reject ambiguous multiple records, and add a case with two real bare repositories whose paths differ by trailing whitespace.

The 15 new mutation entries each targeted production code and each named a case that failed when its mutation was applied. Three additional hand breaks—separator-chain tracking, the CDPATH guard, and the port guard—each made the scratch-copy self-test fail.

| Command or check | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` | 0 — 526/526 passed |
| `python3 scripts/check-plan-code.py --self-test` | 1 — 602/605 passed; `node_modules/typescript` and `node_modules/markdown-it` are missing |
| Local Git push to the whitespace-suffixed repository | 0 |
| Three scratch-copy hand-break self-tests | 1 each |
| Fifteen individual mutation self-tests | 1 each |

**NOT RUN**

- Full mutation sweep.
- Network or GitHub checks.

VERDICT: NOT CONVERGED
