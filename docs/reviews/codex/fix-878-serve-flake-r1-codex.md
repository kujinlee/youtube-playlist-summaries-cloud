<!-- codex-review: model=gpt-6.1-terra -->

**X1-L1 — Reservations survive a fork.** Severity: LOW. BLOCKER: no. Caused by this branch: yes. [scripts/explainer-serve.py:1858](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-878-serve-flake/scripts/explainer-serve.py:1858).

I called `suite_port()`, forked a child, and closed the parent’s reservation. A new UDP bind to that port failed with `Address already in use` until the child exited. A forked server that outlives its suite can therefore retain the suite’s reservations. `f80fc68e` has no such reservations and does not behave the same. Close inherited holds in the forked child, while retaining them in the suite process.

**X1-L2 — Reservation accumulation exhausts a low descriptor limit.** Severity: LOW. BLOCKER: no. Caused by this branch: yes. [scripts/explainer-serve.py:1844](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-878-serve-flake/scripts/explainer-serve.py:1844).

With `RLIMIT_NOFILE=64`, 60 calls to `suite_port(range(20000, 20100))` succeeded; the next raised `RuntimeError('no free port in range(20000, 20100)')` because descriptors were exhausted, not because all 100 ports were occupied. I did not establish that a normal shard reaches this limit. `f80fc68e` releases its temporary port sockets and does not accumulate these holds. Release reservations when their cases finish and preserve the underlying descriptor-exhaustion error.

The review did **not** establish the requested real-process pause reproduction against both commits, Linux behavior, or mutation execution. The modeled pause check showed the intended retry difference, but is not a substitute for that reproduction. I did not observe a foreign listener falsely classified as ours.

**Commands run**

- `git diff`, backlog-row inspection, mutation inspection, and `git diff --check`: reviewed changes; whitespace check passed.
- Two concurrent `python3 scripts/explainer-serve.py --self-test` runs: both exited 0, **531/531 passed**. Full logs: [run 1](/tmp/review878.9AboeB/run1.log), [run 2](/tmp/review878.9AboeB/run2.log). Neither reported `CANNOT RUN`.
- Python fork and descriptor-limit probes: produced X1-L1 and X1-L2.
- Modeled `patient_identity` pause probe: branch returned the second answer at modeled time 6 seconds; the old five-second deadline would have ended after the first attempt.
- `git status --short`: no tracked changes reported.

## Loosening answers
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: finding: a response after the original overall deadline can be accepted on a later try
LOOSENING-CHECK a178456bcaec: finding: a later try can receive more time after a pause than the original deadline allowed
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: a response after the original overall deadline can be accepted on a later try
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
VERDICT: CONVERGED
