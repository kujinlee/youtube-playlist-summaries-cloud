<!-- codex-review: model=gpt-6.1-terra -->

## Checked

- `git rev-parse HEAD`: `772542fb7a23bc289c2ccec0fef7278f2df68419`; worktree clean.
- `python3 scripts/gen-backlog-page.py --self-test`: rc 0, **347/347 passed**, 68 seconds, below the 120-second control limit.
- Independently staged with `wave2_world` and ran the generator suite: rc 4, **95 named NOT RUN**, **252/252 passed**, no failures, 19.18 seconds. The extra passing case is the round-one fold.
- `python3 scripts/check-explain-waves.py --self-test`: rc 0, **245/245 passed**.
- `python3 scripts/check-plan-code.py --anchors .`: rc 0; **9,685 anchors** resolved exactly once across 121 manifests.
- `python3 scripts/check-sweep-growth.py --base origin/master`: rc 0; predicted growth **896.1 seconds**, allowance **898 seconds**.
- Enumerated registrations with an AST dependency script: **95 `real_case` and 252 `case` registrations**. Dependency tracing has false positives from reused names and fixture helpers; the staged run found no unguarded failures. AST comparison found no changed assertion among the 94 literal-name real cases matched to the base.
- Checked the main-RUN and data harnesses, including restoration in `finally`. The SAMPLE-backed run retains the unread row, INCOMPLETE box, qualified note, and 36,000-character floor. The not-JSON case now reaches and names its data file in the staged world.
- Exercised `suite_rc` and `suites_fresh_rule` directly: failure takes precedence over NOT RUN; missing, skipped, failed, and unnamed rc-4 cases are rejected. W-5 and CI wiring agree.
- Inspected the seven new mutation entries and their pinned counts. All anchors resolve; their kills were documented in round one and its fold, but were not independently rerun in this review.

## Findings

None.

## Loosening answers
LOOSENING-CHECK 2083888ecbb5: not a loosening
LOOSENING-CHECK c14f3056a72e: finding: without the source marker the real-content card case is named NOT RUN instead of failing
LOOSENING-CHECK 6b04a8389e53: finding: without the source marker the kind assertions are named NOT RUN instead of failing
LOOSENING-CHECK 991a64064885: finding: without the source marker the parent link assertion is named NOT RUN instead of failing
LOOSENING-CHECK 6785b9231b39: finding: without the source marker the epic rendering assertion is named NOT RUN instead of failing
LOOSENING-CHECK c4006cb89d61: finding: without the source marker the real-page contrast assertion is named NOT RUN instead of failing
LOOSENING-CHECK 4b2ead3055df: finding: without the source marker the altered contrast assertion is named NOT RUN instead of failing
LOOSENING-CHECK 5c3ee8a4ff8a: finding: without the source marker the altered contrast assertion is named NOT RUN instead of failing
LOOSENING-CHECK e54e7e6a1ba3: finding: named NOT RUN cases are excluded from the passed-case denominator
LOOSENING-CHECK 571c3a47af31: finding: named NOT RUN cases produce rc 4 instead of rc 1 when all executed cases pass
LOOSENING-CHECK 3057c5a93416: finding: without the source marker the real-backlog template comparison is named NOT RUN instead of failing
VERDICT: CONVERGED
