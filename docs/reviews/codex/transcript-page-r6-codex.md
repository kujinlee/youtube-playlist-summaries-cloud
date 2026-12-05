<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — a file swap after containment can execute code outside `scripts/`.** [scripts/explainer-serve.py:1566](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r6/scripts/explainer-serve.py:1566)

Input: a regular synthetic module inside `scripts/`, replaced with a symlink to an outside synthetic module after `_resolved_inside` returned and before the loader opened the path. Observed: the outside module executed and `_transcript_module()` returned it without an error.

Fix: open the module securely relative to an already-open `scripts/` directory, refuse symlinks, verify the opened descriptor is a regular file, and compile the bytes read from that descriptor.

**BLOCKER — the loader can execute bytecode outside `scripts/`.** [scripts/explainer-serve.py:1577](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-tp-r6/scripts/explainer-serve.py:1577)

Input: a contained synthetic `.py` file and a matching-timestamp, matching-size `.pyc` in an outside directory reached through a symlinked `scripts/__pycache__`. Observed: the loader returned the value from the outside bytecode, rather than the source file.

Fix: compile the securely opened source bytes directly, without consulting Python’s bytecode cache.

Both round-5 hand reversions went red: reverting the load-time containment check failed both outside-symlink regression cases; reverting the index containment check also failed both cases. A prepopulated `sys.modules` entry was reused; that probe required control of the running process. The wave-1-only install started with rc 0, had no transcript module, returned `404 not installed: transcripts`, and stopped with rc 0.

The 65→70 change also changes the sweep harness budget through the existing YAML alias. The scheduled limit remains 130. The synthetic self-tests passed the nonce, POST Origin, DNS-prefetch and ignored-output checks; I did not find a separate loss of those properties.

| Command | rc |
|---|---:|
| `python3 scripts/explainer-serve.py --self-test` | 0 |
| `python3 scripts/transcript_browser.py --self-test` | 0 |
| `python3 scripts/check-explain-wave1.py --self-test` | 0 |

NOT RUN: A browser-driven probe through the real transcript module and real handler; no GitHub or network calls.

## Loosening answers
LOOSENING-CHECK eeea4276a067: finding: registrations containing both runner and transcripts now pass where master refused the extra key
LOOSENING-CHECK 005385d936d2: finding: registrations containing both runner and transcripts now pass where master refused the extra key
VERDICT: NOT CONVERGED
