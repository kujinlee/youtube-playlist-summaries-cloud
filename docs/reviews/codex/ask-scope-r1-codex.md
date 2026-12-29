<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — Ignored session data is inside an allowed directory.**  
[scripts/ask_answerer.py:414](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:414)

For a run using the main checkout, the generated `Read(//…/docs/**)` rule covers `docs/explainers/.remember/tmp/start-context.cache` and `docs/explainers/.remember/logs/hook-errors.log`. Neither name matches `NEVER_READ`. These ignored files could contain session context or secrets; their contents were not opened, so I cannot establish that either currently contains a secret. The prompt’s statement that untracked files are refused is also false.

Evidence: main-checkout `git ls-files -o -i --exclude-standard --directory` and name-only `ls -a`; `git ls-tree HEAD docs`; and inspection of `readable`. The same recursive rule covers `docs/explainers/questions.md`, another ignored file that could contain reader-supplied secrets.

Fix: construct an allowlist from the actual files the answerer needs, or isolate copies of those files in a separate read-only tree. Do not grant recursive access to tracked top-level directories.

**CX-2 — MAJOR — A pattern character in the repository path widens the allowlist.**  
[scripts/ask_answerer.py:415](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:415)

Input facts `{"repo": "/tmp/r*", "tree": ["docs/"]}` produce `/tmp/r*/docs/**`. The repository prefix is inserted into a permission pattern without validation or escaping, so the `*` can match another directory, such as `/tmp/rother/docs/`. The top-level-name filter does not protect the prefix. A space is passed in JSON as part of the path, but brackets and other pattern syntax likewise need an explicit treatment.

Evidence: called `readable` with those exact facts and observed `('/tmp/r*/docs/**', '/tmp/r*/.claude/inflight.jsonl')`. I did not run the real CLI to verify its matching of this particular rule.

Fix: use a documented literal-path escaping mechanism, or reject repository paths containing permission-pattern metacharacters before starting the run and report the failure.

**CX-3 — MAJOR — A CLI that ignores settings fails silently.**  
[scripts/ask_answerer.py:480](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:480)

Input: a stand-in executable that ignores all arguments and returns a valid success result. `run_headless` accepts the result, and `answer_one` can publish it as an answer without warning the reader that the restrictions were ignored. I ran this with a fake in a temporary directory outside the repository; its marker was written and `run_headless(...).ok` was `True`.

Fix: enforce the boundary independently of the CLI, or require a reliable, fail-closed verification of the effective restrictions before publishing an answer. A settings-rejecting CLI that exits without a result does produce a failed-question reason; an ignoring CLI does not.

**CX-4 — MAJOR — Missing Git silently removes repository access.**  
[scripts/ask_answerer.py:561](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:561)

With Git missing, `repo_facts` returns an empty tree and `readable` returns no repository rules. The run still starts. A reader can receive an incomplete answer, perhaps with a refused-read warning, rather than a clear failure that repository access could not be established. An empty tree has the same result, including loss of the in-flight ledger rule.

Evidence: called `repo_facts` with an empty `PATH` in a throwaway directory and observed `tree: []`; traced that value through `readable`, `answer_one`, and the page stamp.

Fix: distinguish a successful empty tree from a failed `git ls-tree`, and fail the question visibly when the repository rules cannot be constructed.

**CX-5 — MAJOR — The new prompt gives the model a false restriction.**  
[scripts/ask_answerer.py:530](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/ask_answerer.py:530)

For an ignored file under `docs/`, such as `docs/explainers/questions.md`, the prompt says files the repository does not track are refused, although the recursive `docs/**` rule allows it. The model may decline to read relevant material based on that instruction. The shared document’s “what the repository tracks” description is similarly incomplete.

Evidence: traced `repo_facts` → `readable` → `read_settings`, and checked the main-checkout names. Fix the boundary as in CX-1 and describe its actual scope in both texts.

## Held

- `python3 scripts/ask_answerer.py --self-test` completed: **142/142 passed**. Its executable guard restricts suite calls to the fake under its temporary bin directory.
- Normal and linked served folders become the child’s resolved working directory; a fetched page is placed below that directory in `.ask/tmp/`. Repository directories and the ledger are passed separately through `readable`. These traces depend on the CLI honoring the stated working-directory and rule semantics.
- `claude --help` describes `--setting-sources` and inline JSON for `--settings`; it does not establish the complete precedence or matching behavior requested here.
- The other headless entry point is [scripts/codex-review.py:1419](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ask-scope/scripts/codex-review.py:1419): it starts `codex exec` at the reviewed checkout with `danger-full-access`. This is outside the diff, not a finding against it.
- No tracked file was changed.

## Not checked

- I did not run real Claude, connect to the live server, read real secret contents, or use the network. Consequently I could not independently verify deny precedence, case handling, symlink resolution in either direction, managed settings, inherited environment overrides, or actual page reads.
- I did not execute each new mutation individually. The new tests compare generated values and fake-call arguments; they do not exercise real permission enforcement.
- The name-only inspection identifies files that **could** contain secrets, not proof that a currently readable file contains one. The blocker threshold for a confirmed secret leak therefore remains unverified.
- The repository-path wildcard consequence depends on the CLI’s interpretation of the generated pattern; the unsafe generated value itself was observed.

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: finding: a repository prefix containing a wildcard can allow a matching sibling path outside the checkout
LOOSENING-CHECK bb38527b09a1: finding: a repository prefix containing a wildcard can allow a matching sibling path outside the checkout
LOOSENING-CHECK b7459e2a4dd0: not a loosening
LOOSENING-CHECK 5d21e41be14b: not a loosening
LOOSENING-CHECK a0a2e96636bf: not a loosening
LOOSENING-CHECK 6327afb197dc: not a loosening
LOOSENING-CHECK 10edeca3ff16: not a loosening
LOOSENING-CHECK ae3cc216ed01: not a loosening
LOOSENING-CHECK 07ae49352b79: not a loosening
LOOSENING-CHECK 558aa643978d: not a loosening
LOOSENING-CHECK 273fc6277072: not a loosening
LOOSENING-CHECK 973de92271a9: not a loosening
VERDICT: NOT CONVERGED
