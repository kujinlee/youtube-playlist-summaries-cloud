<!-- codex-review: model=gpt-6.1-terra -->

## Medium

- [scripts/explainer-serve.py:3708](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agent-a3c9e80ebf07b66ad/scripts/explainer-serve.py:3708) — **A cross-site request without Fetch Metadata still starts a query.** A GET for `/goal-tree/since?t=yesterday` with `Host: 127.0.0.1:7391`, no `Origin`, and no `Sec-Fetch-Site` is treated as `same-origin` and launches the child. Thus a cross-site request from a client that omits Fetch Metadata retains the original resource-exhaustion path, although the lock limits it to one child at a time. Require a same-origin signal, such as a custom header sent by the page, and reject requests lacking it. **The gap predates the fold; the fold’s fix is incomplete.**

- [scripts/explainer-serve.py:1741](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agent-a3c9e80ebf07b66ad/scripts/explainer-serve.py:1741) and [scripts/goal-tree.py:3015](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/agent-a3c9e80ebf07b66ad/scripts/goal-tree.py:3015) — **The server and page do not both refuse a non-string `kind`.** For `{"kind":["unread"],"ok":false,"say":"Nothing changed","error":"x"}`, the server’s `since_fault` raises `TypeError` when it uses the list as a dictionary key. Independently, the page’s validator accepts the object: JavaScript coerces `["unread"]` to the property name `"unread"`, and the page displays its `say`. I verified both behaviors. Require `kind` to be a string before lookup in both validators, and test arrays and objects as kinds. The normal server path does not pass this particular response through; the exception instead causes the page’s fetch error path to show NOT read. **Caused by the round-1 fold.**

Both self-tests passed: goal-tree **823/823** and explainer-serve **559/559**. A real `--since-query` for `yesterday` returned a comparison. The repository remained unchanged. I did not run the full mutation sweep or independently execute the new mutants, so their claimed bindings remain unverified.

VERDICT: CONVERGED
