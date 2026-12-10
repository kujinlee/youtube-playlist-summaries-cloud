<!-- codex-review: model=gpt-6.1-terra -->

### X3-H1 — Audit hook writes through a linked parent directory

**Severity:** HIGH  
**BLOCKER:** yes  
**Caused by round 2’s fix:** no; the audit hook already followed the parent directory before the fix.  
**Location:** [mkt_isolate.py:502](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-seam/scripts/mkt_isolate.py:502)

**Input and result:** In a temporary world, I replaced `world/hook` with a symlink to an outside directory containing a copy of `sitecustomize.py` and an `audit.jsonl` containing `BEFORE\n`. Calling `run_isolated` changed the outside file on both Python 3.14 and 3.12. The call subsequently raised `WorldFault` because the measured Python path escaped the world, but the write had already occurred.

`O_NOFOLLOW` protects only the final `audit.jsonl` component. The parent `hook` link is followed, and the Python probe also loads the outside `sitecustomize.py`, whose audit hook appends to the outside log.

**Fix:** Hold and verify directory descriptors for the world and hook directory, open the log relative to the verified hook descriptor without following links, and refuse a replaced hook directory before launching any probe. The audit hook itself also needs a verified destination rather than reopening a subject-controlled path.

### Commands run

- `python3 scripts/check-explain-wave1.py --self-test` — passed, 175/175.
- `python3 scripts/mkt_isolate.py --self-test` — passed, 83/83.
- `python3 scripts/mkt_stage.py --self-test` — passed, 120/120.
- `python3 /tmp/review_x3_probe.py` and `python3.12 /tmp/review_x3_probe.py` — both reproduced X3-H1. An undecodable Python probe answer was correctly refused as `WorldFault`.
- A direct `_drive_record` probe showed that a `start` record missing `tail` is accepted by that reader. I did not establish a complete false-green acceptance run from that input.
- `git status --short` — clean.

Coverage was limited: I did not complete live teardown ownership and PID-reuse probes, a live acceptance run, allow-list necessity checks, or scratch-copy mutations of the new self-tests. The flagged-line answers below are based on reading the changes in context.

## Loosening answers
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
LOOSENING-CHECK b84f461b0ce6: not a loosening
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
