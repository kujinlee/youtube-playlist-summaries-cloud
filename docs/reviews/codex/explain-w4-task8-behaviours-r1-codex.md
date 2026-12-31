<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — Snapshot key and `_since_merge`.** The plan says the snapshot’s branch key lets `_since_merge` read the branch from the snapshots it holds. It does not specify what happens when the branch changes. Today, [_since_merge](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:3803) compares `head` values across the entire log. If a snapshot on `master` has head A and the next snapshot on renamed `main` has head B, it can report that `main` moved A → B as a merge, even though A was read from a different branch. If the heads are equal, it can walk across the branch boundary and make the same error at an earlier snapshot. `fingerprint` also includes the new key, so the rename alone can append a snapshot while `changes` has no prescribed branch-change line.

Add: “Treat a change of snapshot branch as a branch change, not evidence of a merge. `_since_merge` must refuse when it cannot establish a merge window within the same branch; `changes` must name the branch change. Test both equal and unequal heads across a rename, including an old snapshot without the key.”

**CX-2 — BLOCKER — Unknown branch represented as `master` in a live snapshot.** The key rule omits `branch` both for known `master` and for a failed lookup, and reads either omission as `master`. [main](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:6820) still derives an incomplete live snapshot on lookup failure and passes it to the page; [render_page](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:6275) uses live data as its head for parts of the page. A reader that applies the specified default to that live snapshot can label an unknown branch `master`. Incomplete snapshots are refused by `append_if_changed`, so this concerns the live page, not a successfully logged failed snapshot.

Change the key rule: “Distinguish a known `master`, an unknown branch, and a legacy snapshot without the key. Never render an unknown branch as `master`.” Add a page case with a previous `main` snapshot and a failed current lookup, asserting the branch labels and the repair.

**CX-3 — MAJOR — `story` loses the handoff boundary.** Task 8 tells `story` to split a `declared on …` line at its first `: ` and use the remainder as the thread. [changes](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:2195) puts the ledger handoff after the thread; [story](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:5609) deliberately also cuts at ` (was in the ledger`. Removing that cut changes the story’s input.

Change the sentence to: “Split at the first `: ` to obtain the heading and remainder, then retain the existing ` (was in the ledger` cut before extracting the thread reference.” Add a `main` handoff story case whose ledger and tracked references differ.

**CX-4 — MAJOR — Lookup failure and fetch failure are conflated.** The proposed failure path gives `errors["merged"]` as the reason to three consumers. But [ask_copies](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:2575) treats `fetch_why` specifically as proof that origin’s branches were not refreshed; [branch_rows](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:3375) also consumes that fetch-specific reason. A successful fetch followed by an unresolved default branch must not produce “origin branches not refreshed.”

Add: “Keep `fetch_why` exclusively for an actual failed fetch. Pass the lookup failure separately to the branch-dependent readers.” Add a working-fetch/failed-lookup case asserting both the default-branch warning and the absence of a fetch-failed warning.

**CX-5 — MAJOR — Reader inventory excludes externally used names.** The suite-ownership rule counts names used only by suite names within a file. A small AST prototype over this tree classified `session-state.py`’s `waits_on_owner` as suite-only, although [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:2071) calls it. The prototype found 29 and 9 matching non-docstring literals respectively after excluding the two module docstrings; the ownership error remains even though this particular function currently has no `master` literal.

Change: “A name is suite-only only if it is not an externally consumed API; determine external use across shipped scripts as well as internal callers.” Add a hand-built cross-file fixture in which a suite-used helper is also imported by another script.

**CX-6 — MAJOR — The stand-in inventory is incomplete.** The table names `fake`, `run_`, `run_br`, `run_ev`, `run_wt`, and named world builders. Search also finds standalone `run` stand-ins in [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:9073), including another at line 9144, and the `session-state.py` `_show` and other lambdas at [line 2275](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/session-state.py:2275). Teaching every fake a successful record can also conceal an unintended lookup on a path that should make none.

Change the step to: “Enumerate every callable passed as `run`, including nested `run` functions and lambdas; record its expected calls. Add a record response only where lookup is expected, and assert unexpected calls fail.”

**CX-7 — MAJOR — The 10-second lookup bound is not defined across both calls.** The interface permits a local symbolic-ref call followed by `ls-remote`, each using the caller’s timeout. Passing 10 seconds independently can consume approximately 20 seconds, plus process drain time. [_run](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/session-state.py:189) enforces a bound per call, not across a sequence. This matters for `--done` and the no-build print paths; the added call is not part of session-state’s SessionStart `collect`, so it does not by itself change `COLLECT_BOUNDS`.

Add: “The timeout is one deadline for the entire lookup, including both calls and drain; the second call receives only remaining time.” Add a fake clock case where the first call consumes nearly the full budget and assert total elapsed time and the second timeout.

**CX-8 — MAJOR — Missing tests for branch parsing and actual outputs.** The two parser cases cover simple `main` and `trunk` only. They can pass a parser that truncates `feature/release`, rejects Unicode, accepts a SHA-only `HEAD` as a branch, or guesses after an empty successful response. The “every git argument” case does not include `read_merged_log`’s failure message, `merged_log_reach`’s shallow-history message, `derive_thread`’s ledger detail, or the page’s header and timeline. The “no reader holds the literal” case cannot detect an incorrect branch constructed without a `master` literal.

Add cases for `release/é`, detached SHA-only HEAD, empty remote, malformed/non-HEAD records, and complete rendered output from two different default branches. Assert exact git arguments, warnings, and snapshot labels, not just absence of `master`.

**CX-9 — MAJOR — Stale-record repair depends on translated Git text.** The stale-record case expects the English substring `couldn't find remote ref`. The actual failed fetch is external Git output, which may be localized; the plan does not define how the repair is attached independently of that text. The same case can fail solely because Git’s language differs.

Change the case to assert nonzero fetch status, the original diagnostic preserved, and the repair, using an injected non-English diagnostic as well as real Git. Specify the condition for adding the repair without parsing English stderr.

**CX-10 — MAJOR — A shipped component still assumes `master`.** The `explain-wave-4` subset includes `backlog-status` in [components.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/docs/marketplace/components.json:842). [backlog_status.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/backlog_status.py:426) fixes `LANDING_REF` to `origin/master`; `landed_state` always reads it first, and `_git_show` raises if the ref cannot be resolved. Its instructions at line 809 also name `origin/master`. Task 6 touches that script for three cases and one entry, explicitly “no rule”; it does not own this correction.

Add a scoped case for the shipped backlog-status operation on a `main` project with no `origin/master`, and assign the correction to a task or explicitly report the spec conflict. The plan’s one-rule constraint requires reuse of the chosen branch rule rather than another fallback.

**CX-11 — MINOR — Byte-for-byte and call-count claims are too broad.** Task 8 requires one additional local Git lookup on every build, and [clone_tree](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/regen-pages.py:346) gains a symbolic-ref write. These change Git call count and order even on this repository. The existing goal-tree suite’s fakes and regen-pages call-order assertions make the distinction observable. The plan also directs a new branch key to enter the fingerprint for non-`master` projects.

Replace “nothing changes, byte for byte” with: “For this repository on `master`, user-visible messages, page bytes, and logged snapshots remain unchanged; the stated lookup and clone setup add Git calls.” Add explicit call-order cases.

**CX-12 — MAJOR — Mutation coverage is not established by the named cases.** The 14 entries are descriptions rather than concrete mutations with `expect` names. In particular, “four git arguments” is not mapped one-to-one to the argument case, and the `read_merged_log` reason mutation is assigned to a literal scanner rather than a runtime error case. A scanner can reject the literal even if the failure message is never exercised; conversely a dynamically constructed wrong name can evade it. The list cannot establish that every mutation is killed for its named behavioral reason.

Replace the entry paragraph with a table of all 14 concrete edits, exact `expect` case names, and each observed red line. Add runtime failure-message cases before assigning mutations to them.

**CX-13 — MINOR — Task 8 has a separable, green first cut.** It changes two production readers, a runner clone, snapshot compatibility, failure propagation, two large fake inventories, three suites, and 14 mutation entries. Split it into: first, add and test `default_branch` and its isolated parser/deadline contract without routing production callers; second, route `session-state`, goal-tree, snapshots, and the runner together, with the end-to-end `main` cases. The first cut can merge green without changing behavior. Keep the second atomic where snapshot and reader compatibility require it. The slice map already prevents Task 8 running beside Task 11 or another goal-tree cut.

## Held

- **A:** The AST prototype detected f-string text parts and the current literal sites; it also demonstrated the external-call ownership hole in CX-5. The existing `ASK_SKIP_REFS` includes `origin/HEAD`, which is branch-dependent behavior even though that string does not contain `master`.
- **C:** In scratch local repositories, a normal clone’s symbolic record returned `refs/remotes/origin/main`; `ls-remote --symref` returned the `main` symref and SHA. After detaching the bare remote’s HEAD to a SHA, `ls-remote` returned only the SHA, while the clone’s old local record still returned `main`. An empty bare remote returned success with no HEAD output. These observations support refusing an unrecorded detached or empty HEAD and show why a local record can become stale.
- **D:** `fetch_why` has other consumers beyond the three described paths, as detailed in CX-4. A failed lookup must not be forwarded as a failed fetch.
- **E:** [check-stalled-work.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/check-stalled-work.py:857) reads the goal-tree log outside goal-tree.py and validates snapshots through `is_snapshot`. Failed source reads are refused for logging; the live incomplete snapshot still reaches page rendering.
- **F:** The extra lookup changes calls. SessionStart’s `COLLECT_BOUNDS` applies to session-state’s `collect`; `thread_handoff` is reached by `--done`, so the new lookup is not automatically an extra SessionStart call.
- **I:** The split in CX-13 preserves a green first merge. The hardcoded shipped backlog-status rule remains outside Task 6’s stated scope and needs an explicit owner or a spec decision.

## Not checked

- **A:** I did not prove the absence of every indirect branch dependency, template, page script, regular expression, joined string, or imported constant. The prototype was a throwaway AST approximation, not a completed implementation of `branch_literals`.
- **B:** I did not exhaustively trace every shipped hook, command, and script. The existing `.claude/commands/goal-tree.md` names `master`; Task 10 owns replacing the command file. CX-10 identifies one additional shipped component, not a complete inventory.
- **C:** I did not run the two-remotes, non-`origin` remote, absent-ref record, slash/Unicode, shallow, partial-clone, credentials-prompt, or localized-message scenarios. The described rule deliberately names `origin`; whether another remote should be supported needs a spec decision. The stale-record behavior is explicitly acknowledged by the plan.
- **D:** I did not execute every `None` path through `_pr_state`, `_blocker`, `eval_done_when`, and all page keys. Their complete propagation remains open.
- **E:** I did not run an older goal-tree script against a new log. Its treatment of the new key and its rendered branch labels remain unverified.
- **F:** I did not run a timed build, hook, or `--done` in a scratch project, so I cannot claim an observed hook timeout or suite failure.
- **G:** I did not individually falsify all 21 cases or apply all 14 mutations. CX-8 and CX-12 identify concrete gaps; the remainder still requires the requested case-by-case review and mutation runs.
- **H:** I searched named definitions and representative lambdas, but did not enumerate every callable passed as `run`.
- **I:** I did not verify every interaction with the remaining tasks or measure builder/reviewer time. The split is a scoping recommendation, not a measured capacity result.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct page build to the served default path proceeds when neither this tree nor its main checkout registers a runner, where master refused it.
LOOSENING-CHECK 2ee3a62ea535: finding: a direct page build to the served default path proceeds when neither this tree nor its main checkout registers a runner, where master refused it.
LOOSENING-CHECK ba6e3033008f: finding: a direct page build to the served default path proceeds when neither this tree nor its main checkout registers a runner, where master refused it.
LOOSENING-CHECK e625d61f4336: finding: a direct page build to the served default path proceeds when neither this tree nor its main checkout registers a runner, where master refused it.
LOOSENING-CHECK 10f1d57f7a89: finding: a direct page build to the served default path proceeds when neither this tree nor its main checkout registers a runner, where master refused it.
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
