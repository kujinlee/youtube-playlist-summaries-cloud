<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — deadline case, [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t5/scripts/goal-tree.py:10536).** Claim B says the case rejects a second timeout fixed just under the full limit. It does not. In a scratch copy, I replaced the second run’s timeout with `COMPOSE_TIMEOUT - 0.02` and invoked `_cases_1115_c2` with a case-reporting callback:

```text
$ HOME=<scratch>/home EXPLAINER_SERVE_ROOT=<scratch>/pages TMPDIR=<scratch>/tmp \
    python3 <scratch>/trial.py constant
PASS explain wave 4 cut 2: the second run has what is left of the one time limit
got:  ([False, True], True, True, True, [], (0, True))
want: ([False, True], True, True, True, [], (0, True))
```

The constant passes because the assertion only requires a timeout at least 0.01 seconds below the full limit. If the first run consumes more than 0.02 seconds, the constant gives the second run more than the remaining budget. The smallest fix is to control the monotonic clock in the case and assert the actual remaining timeout for more than one elapsed duration.

## Held

- **A:** The shared helper’s new note tells the reader to restore the named seed file and rebuild. The search found the three production wrappers and no active copy of the old complete note; the old wording remains in the historical round 1 review.
- **B:** The narrowed exception guard failed under the composer-load case’s own name. Restarting the full timeout failed under the deadline case’s own name. The unmodified goal-tree suite passed: `1165/1165 self-test cases passed`.
- **C:** I did not establish a reachable project state that overturns either declined finding.
- **D:** The existing cases check one box and no warning on a first build, distinguish seed and page-root trays, and check that marked seed-page content does not carry over.
- **E:** `python3 scripts/check-plan-code.py --anchors .` reported: `every mutation anchor resolves exactly once ... 126 manifests, 11444 entries`. In a scratch copy, each of the two new mutations failed its named case. The pin and growth row account for two added entries.
- **F:** **Not a loosening** within the requested `aabce22ca..HEAD -- scripts` Task 5 diff. Against `origin/master`, the earlier cut does loosen the flagged direct-write refusal when neither tree registers a runner; the required answers below identify that separately.

## Not checked

- **A:** I did not exercise every generator end to end with a missing seed.
- **B:** I did not establish whether clock resolution or case order can independently make either repaired case fail.
- **C:** I did not exhaust all possible file-system or interpreter states between the child run and parent load.
- **D:** I did not independently test a second build, question-record naming, or tray preference using this repository’s actual page root.
- **E:** I did not run the mutation CI sweep; the two new entries were tried individually in a scratch copy.
- **F:** The master comparison in the flagged answers is based on the guard and its surrounding code, not a live write to the served page.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct write to the default served page passes when neither the running tree nor its main checkout registers a page runner, which master refused
LOOSENING-CHECK 2ee3a62ea535: finding: a direct write to the default served page passes when neither the running tree nor its main checkout registers a page runner, which master refused
LOOSENING-CHECK ba6e3033008f: finding: a direct write to the default served page passes when neither the running tree nor its main checkout registers a page runner, which master refused
LOOSENING-CHECK e625d61f4336: finding: a direct write to the default served page passes when neither the running tree nor its main checkout registers a page runner, which master refused
LOOSENING-CHECK 10f1d57f7a89: finding: a direct write to the default served page passes when neither the running tree nor its main checkout registers a page runner, which master refused
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
