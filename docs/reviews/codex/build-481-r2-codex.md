<!-- codex-review: model=gpt-6.1-terra -->

No new defect was established in the round-1 fold. The review is **incomplete**, however: the search did not establish whether any reviewed manifest mutation falls within the documented dynamic-name or indirect stop-read limits, and I did not independently rerun the round-1 argv attack through the full harness.

The round-1 dispositions supported by this review are:

- **H1:** Closed for the demonstrated `os.execv` attack. The real-suite self-test reproduces the stopped false kill and verifies that routing selects the full-run survivor verdict.
- **H2 and H3:** The reported CI failures are closed. Both scoped count checks pass; inventory now returns the checkpoint rc 3 accepted by CI. The suite-stop row’s `SHIP / argued` grade is allowed by the inventory rules for an unmeasured library imported by an argued entry point.
- **M1:** Closed for the demonstrated sequential-edit case; the new case verifies the second edit’s actual location.
- **M2:** The documented `sys.argv` spelling is routed, and the nonce explanation is corrected. I verified the routing case, but did not independently rerun its stopped-versus-full harness demonstration.
- **XM1 and L1:** Closed for the requested case: a mutant introduces the duplicate into a valid suite, and the real-harness self-test checks both verdicts.
- **L2:** Closed for the listed alias forms by opt-in refusal.
- **L3:** Closed for the demonstrated swallow followed by a re-raise: it returns rc 2.

The remaining limits are stated beside [stop_routing](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-481/scripts/check-plan-code.py:2915): dynamically constructed process-ending names and stop reads that do not spell a routed name can escape the rule. No production guard currently opts in. Searches found no clear manifest example within those limits, but they cannot prove semantic absence.

All five new mutation rows were applied individually in an archive copy outside the repository. Each exited rc 1 and failed its named case; the H1 row failed both named cases. The archive lacks a Git tree, so unrelated Git-dependent self-test failures in that copy were not counted as kills.

| Check | rc | Result |
|---|---:|---|
| `suite_stop.py --self-test` | 0 | 31/31 |
| `check-plan-code.py --self-test` | 0 | 577/577 |
| `check-selftest-counts.py --only suite_stop.py` | 0 | Pinned suite verified |
| `check-selftest-counts.py --only check-plan-code.py` | 0 | Pinned suite verified |
| `check-inventory.py` | 3 | Permitted checkpoint exit |
| Five individual scratch mutations | 1 each | Each named case failed |
| Scratch mutation driver | 0 | Completed all five applications |

**NOT RUN**

- The prohibited full `check-plan-code.py` mutation sweep.
- An independent stopped-versus-full rerun of the round-1 argv attack.
- A semantic audit of every reviewed manifest mutation for the documented limits.
- The full CI suite and PR-only gates.

## Loosening answers
LOOSENING-CHECK e4cee151796a: not a loosening
VERDICT: NOT CONVERGED
