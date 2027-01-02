<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX1-1 — Major — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:333): the newest same-second commit can be discarded before comparison.** Claim D and backlog #1158 say the newer commit wins. In a scratch history with a merge, Git returned the older commit first, and `prs_from_log` deduplicated it before `thread_prs` could ask `is_ancestor`.

Command: `git -C /tmp/explain-review.UDyCL6/history2 log --format='%H%x01%as%x01%ct%x01%s' --follow -- spec.md`, passed to `prs_from_log`.

```text
log: ['Older (#7)', 'Newer (#7)']
dedup: [('Older (#7)', 1790000000)]
thread: ['Older (#7)']
```

Keep all candidate commits until the timestamp and ancestry comparison has selected one. Reopen backlog #1158 and add this merged-history case.

**CX1-2 — Major — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:2643): a Git error is reported as “no commit yet.”** Claim B requires those words to describe a project with no commit. A scratch `git` returning exit 128 and “detected dubious ownership” produced:

```text
wrote fragment /tmp/explain-review.UDyCL6/no-git.html
Generated from the node tree · no commit yet · no commit yet
derived from git at no commit yet
```

The command was the generator’s `--fragment-only` run with the scratch failing `git` first on `PATH`. Distinguish an unborn repository from other nonzero Git results; report the latter as unknown or unreadable.

**CX1-3 — Major — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:860): an unreadable status on the spec disappears when its plan has a readable status.** Claim B and row W5 say the card names a status line it cannot read. The renderer selects the plan before examining the spec.

Command: call `render_threads` with a paired spec containing `**Status:** Draft` and a plan whose state is `current`. Output:

```html
<summary><span class="st st-current">🟠 current</span> x ...
```

The rendered thread contains neither `Draft` nor “status line not understood.” Retain the plan’s summary state, but also report an unreadable status for each affected document.

**CX1-4 — Major — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:547): a quoted example is reported as an unread header and removed from the no-anchor count.** Claim C excludes documents that only quote a header. The scratch probe put `Here is an example: **Anchor:** \`alpha\` in prose.` near the start of a document.

Command: `HOME=/tmp/explain-review.UDyCL6/home python3 /tmp/explain-review.UDyCL6/probe.py`.

```text
unread: ['docs/superpowers/specs/a#b.md', 'docs/superpowers/specs/quoted.md']
```

A subsequent `build` with those two documents said `0 more under docs/superpowers/specs and /plans declare no anchor`; the quoted-example document has no declaration. Restrict this page’s unread-header list to header-shaped claims, and count prose-only examples as documents without an anchor.

**CX1-5 — Major — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:850): “no commit subject ends in (#N)” overstates what Git searched.** Claim B requires the sentence to be true. In a scratch repository, the merge commit was `Merge pull request (#42)`, but the path history omitted it:

```text
$ git -C /tmp/explain-review.UDyCL6/history log --format='%s' --follow -- spec.md
initial
edit doc
$ git -C /tmp/explain-review.UDyCL6/history log -1 --format='%s'
Merge pull request (#42)
```

A depth-one clone of the second scratch history likewise showed only `Merge`, while the full history had `Older (#7)` and `Newer (#7)`. Qualify the sentence as the result of the inspected history and indicate when history is shallow; update W7 with the wording.

**CX1-6 — Minor — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:560): an unread-header link does not open filenames containing URL delimiters.** Claim C says the links open. The same scratch probe emitted:

```html
<a href="/src/docs/superpowers/specs/a#b.md">docs/superpowers/specs/a#b.md</a>
```

Command: `python3 -c "from urllib.parse import urlsplit; print(urlsplit('/src/docs/superpowers/specs/a#b.md'))"`.

```text
SplitResult(scheme='', netloc='', path='/src/docs/superpowers/specs/a', query='', fragment='b.md')
```

Percent-encode the path components before HTML-escaping the URL.

**CX1-7 — Minor — [gen-goals-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/gen-goals-page.py:1183): a failure after the page rename makes the new FAILED sentence false.** Claim G and the architecture review say a FAILED build did not put a page in place. A scratch run injected an `OSError` on leaving the folder-lock context, after both renames:

```text
$ HOME=/tmp/explain-review.UDyCL6/home python3 /tmp/explain-review.UDyCL6/after-rename.py
FAILED — this build put no page at /tmp/explain-review.UDyCL6/pages/after-rename.html: simulated close error
exit: 1 old page preserved: False
```

This is an injected cleanup error; a naturally occurring instance was not observed. Make the post-rename outcome distinct from a failed placement, including an error from closing the lock descriptor.

**CX1-8 — Minor — [sweep-growth.jsonl](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-t2/scripts/sweep-growth.jsonl): Task 3’s allowance is rounded down.** Claim I says the growth row covers the change.

```text
$ HOME=/tmp/explain-review.UDyCL6/home python3 scripts/check-sweep-growth.py --base 1e18ee7cb
growth           412.1 s
allowance        412 s
REFUSED — this branch raises the sweep's predicted cost by 412.1 s, 1 s past its allowance.
```

The default check against `origin/master` currently passes: 1,216.1 seconds of growth against 1,217 seconds in two rows. Increase the Task 3 row to 413 seconds.

## Held

- **A:** On this repository’s documents, both commits’ anchor and goal-status checks passed with the same reported counts. The synthetic tokenizer probe preserved both backticked claims on one line and the 18-line boundary. Readers found were `parse_header`, `check-goal-status`’s `living_documents`, and the generator’s `unread_headers`; `anchored_slugs` and the audit use the parser.
- **B:** The generator suite passed 148/148 on Python 3.14 and 3.12. The escaped-markup status case passed. CX1-2, CX1-3 and CX1-5 limit the broader claim.
- **C:** The suite covers a valid header, two malformed forms, an ADR and a document without a header. CX1-4 and CX1-6 refute the broader claim.
- **D:** The scratch same-second mutation made both the integration case and the `is_after` case red: 146/148 passed. A separate mutation of the Git return-code test made its named case red: 147/148 passed. CX1-1 remains.
- **E:** `w5-page-words` reported MET for five bare pages. The real page’s five count patterns matched, and adding `9 documents` produced `['9 documents, not 0']`. The instrument self-test passed 545/545.
- **F:** With both generators run over the same head checkout, the diff contained the build-time line, four unread-status notes, and the G4 footer rewrites. Separate builds at the requested commits took 26.58 seconds and 24.62 seconds respectively; that single comparison does not establish a slowdown.
- **G:** Both Python versions passed the writer’s generator suite. CX1-7 shows the injected post-rename exception. A search found the old “kept as it was” contract in the features-page instrument and historical review, rather than as a goals-writer consumer.
- **H:** The two ancestry mutations described under D killed their named cases. The full instrument suite passed.
- **I:** Mutation anchors and count pins resolved; the default growth check and sweep fit passed. CX1-8 limits the growth-row claim.

## Not checked

- **A:** I did not run both complete gates on every requested synthetic document or prove that no input refused by `origin/master` can now pass. The independent pattern copy was inspected, but its ability to disagree was not mutation-tested.
- **B:** I did not exhaustively test every ADR state, repeated status line, long status line, or document-derived field.
- **C:** I did not exhaustively test duplicate listings, every ADR/count overlap, or serve the generated links over HTTP.
- **D:** I did not measure repeated build timings, test a rename history, or exhaustively test ancestry-command failures. The shallow-clone observation is in CX1-5.
- **E:** I did not individually break every plan-table clause or run every wave 2–5 target.
- **F:** I did not perform the HTTP `/goals` check.
- **G:** I did not independently repeat every requested filesystem state on both Python versions, including a genuinely locked page and an unsearchable directory. CX1-7 used an injected error.
- **H:** I did not run every new or rebound mutation. I did not run `check-plan-code.py --mutate`.
- **I:** I did not independently audit every spend-log entry, plan tick, or backlog assertion.

Scratch cleanup was rejected by the command guard because it classified the removal as an `rm -f` style command. Following the requested safety rule, I left the directory intact at `/tmp/explain-review.UDyCL6`. The worktree had no reported changes before that cleanup attempt.

## Loosening answers
LOOSENING-CHECK cc2f536c2e1b: not a loosening
LOOSENING-CHECK 55a1cfe379cc: not a loosening
LOOSENING-CHECK 09db86327bce: not a loosening
LOOSENING-CHECK d58524756171: not a loosening
LOOSENING-CHECK c94eb0939a14: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK f045345806f2: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK 82209d723c47: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK 542a2295dbc1: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK f0103dfb1e98: not a loosening
LOOSENING-CHECK a7565e097abe: not a loosening
LOOSENING-CHECK aac660b36e3c: not a loosening
LOOSENING-CHECK 7d103dba5d97: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK c86a45e45421: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK a76a93ecb2ba: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK 4ede46ff2105: not a loosening
LOOSENING-CHECK 2f2fbf4162bc: not a loosening
LOOSENING-CHECK 435e20dbdb2f: not a loosening
LOOSENING-CHECK 9b43bf229e1a: not a loosening
LOOSENING-CHECK 188be4ed416a: not a loosening
LOOSENING-CHECK ea729382383d: not a loosening
LOOSENING-CHECK f17cd6676b21: not a loosening
LOOSENING-CHECK 7d3b95f32a6e: not a loosening
LOOSENING-CHECK e01a13b5a98b: not a loosening
LOOSENING-CHECK 9a78ba5e0502: not a loosening
LOOSENING-CHECK bc3bcec00a40: not a loosening
LOOSENING-CHECK b0749ca77488: not a loosening
LOOSENING-CHECK c5aa830f22ef: not a loosening
LOOSENING-CHECK 32992bd0bd77: finding: the goals runner may create a missing project docs/explainers directory where master expected none
VERDICT: NOT CONVERGED
