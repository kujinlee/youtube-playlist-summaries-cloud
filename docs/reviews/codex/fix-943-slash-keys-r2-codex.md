<!-- codex-review: model=gpt-6.1-terra -->

**CX2-M1 — Medium:** A URL fragment that begins after a query string is treated as a slash-joined key list. For the input `https://example.com/?q=#12/#13`, all three readers classified both `#12` and `#13` as bare references:

- `violations()`: `['#12', '#13']`
- `bare_references()`: `['#12', '#13']`
- `block_keys()`: `['line 1: #12', 'line 1: #13']`

On the same input, `origin/master` reported only `#12`. That existing false positive now anchors the fragment’s next path component, adding a false positive for `#13`. The structural rule in [check-reference-namespace.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-943-slash-keys/scripts/check-reference-namespace.py:138) does not distinguish a key from a fragment beginning after `=`.

The requested self-tests passed: 59/59, 28/28, and 46/46. The unlinked-key sweep completed with 1,128 keys across 44 fragments.

VERDICT: NOT CONVERGED
