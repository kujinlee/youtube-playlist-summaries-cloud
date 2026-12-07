<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 52dac4a7221ca5353438d0f95192bb1237324d71

**MEDIUM** — [scripts/goal-tree.py:6285](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-speed-cx/scripts/goal-tree.py:6285): Case 721 can pass without reaching the delayed ref listing it is meant to test. If an earlier Git call consumes the new 0.4-second budget, the reader exits before listing refs; the assertions still see zero `cat-file` calls and the expected deadline warning. In an isolated copy, removing the post-listing deadline guard made the case fail normally, but adding a 0.45-second delay to the preceding `git refs verify` made the broken implementation pass all 735 cases. Reproduce the prepared copies with:

```sh
python3 /tmp/review862-late.tfNQMJ/scripts/goal-tree.py --self-test
python3 /tmp/review862-masked.OvI59A/scripts/goal-tree.py --self-test
```

The first reports the named case failed; the second reports 735/735. The case should establish that it reached the delayed listing before accepting its result.

The early-stop wiring routes each comparison through `State.record`; a named case must fail before it can trigger a stopped result. The unmutated full suite passed with the expected count and exit code. The fast-import fixture creates branch refs from the master tip with distinct ask files, and the row 331 anchor points to the sweep around the suite body. The shipping-set self-test had not finished when this review ended.

Commands and results:

- `git diff 05f581aa..52dac4a7` — rc 0.
- `python3 scripts/goal-tree.py --self-test` — rc 0, 735/735.
- `python3 scripts/suite_stop.py --self-test` — rc 0, 31/31.
- Isolated copy with an unbounded worktree join — rc 1; case 720 failed.
- Isolated copy with the post-listing deadline guard removed — rc 1; case 721 failed.
- Isolated copy with that guard removed and a 0.45-second preceding delay — rc 0, 735/735.
- `python3 scripts/check-shipping-sets.py --self-test` — still running; no result obtained.

## Loosening answers
LOOSENING-CHECK 82f5825eba24: not a loosening
LOOSENING-CHECK f8831db405e3: not a loosening
LOOSENING-CHECK f2f342611f37: not a loosening
LOOSENING-CHECK c5c865e09236: not a loosening
LOOSENING-CHECK 1bb11b791fba: not a loosening
LOOSENING-CHECK 6a89dc894a54: not a loosening
LOOSENING-CHECK 10a57f3abe28: not a loosening
LOOSENING-CHECK c53894591593: not a loosening
LOOSENING-CHECK 57baf0378b50: not a loosening
VERDICT: NOT CONVERGED
