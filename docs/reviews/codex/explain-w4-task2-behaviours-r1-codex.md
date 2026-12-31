<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — Task 2, “the explicit `--out` … is still refused”; “What the guard keeps.”**  
The row tests only the exact spelling printed by `--print-out`. It does not keep the existing guard against alternate spellings. In [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6710), both paths are resolved; the existing backlog #610 cases exercise `..` and a symlink. An implementation using lexical equality would pass the new row and allow a stale checkout to overwrite the served page through either alias.

**Add case:** `explain wave 4 cut 1: aliases of the served path are refused` — with a registered runner and no `REGEN_MAIN_CHECKOUT`, run `--page --out` once with `..` and once through a symlink to the served path; assert exit 2, the refusal, unchanged page bytes, and no new snapshot.

**CX-2 — BLOCKER — Task 2, server case and its “Fails for one reason” column.**  
The proposed HTTP case can pass while `goal-tree` is absent from `SERVED_ROOT_PAGES`. [resolve_page](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/explainer-serve.py:1449) resolves `/goal-tree` against the server’s `ROOT` today. `SERVED_ROOT_PAGES` instead changes `generated_page`, used for the generator’s location and failure markers. Thus the case passes for a different reason from the one named and does not protect the moved marker.

**Change case:** `explain wave 4 cut 1: the server reads the goal tree page from the page root` — retain the HTTP assertion, but also assert that `generated_page("goal-tree")` is the page-root path with a distinct home directory. Add a failed-rebuild assertion that the marker lands beside that page, `/_stale` reports failure, and no marker lands beside the old home copy.

**CX-3 — MAJOR — Task 2, files and cases; generated side fragment.**  
A successful build also writes `goal-tree.fragment.html` beside the page: [write_page](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6579). `git check-ignore -v` shows that `docs/explainers/goal-tree.html` is already ignored, as are the backlog and features fragments, but `goal-tree.fragment.html` is not ignored. When the page root is this repository’s `docs/explainers`, the moved HTML remains ignored while its generated fragment appears as untracked. The task’s file list and cases omit it.

**Add case:** `explain wave 4 cut 1: both generated goal tree files stay out of git` — build at a fixture repository’s `docs/explainers`, assert that both the HTML and its fragment exist and are ignored, and add `docs/explainers/goal-tree.fragment.html` to `.gitignore` in the same task.

**CX-4 — MAJOR — Task 2, page-root cases.**  
Neither the plain-build row nor the runner row specifies the missing project-root state. `served_root` expressly permits a missing `<cwd>/docs/explainers`, while refusing other missing roots; the runner has separate caller-side creation logic because it builds in a clone. A wrong implementation that requires every root to exist could pass the listed cases using existing directories.

**Add case:** `explain wave 4 cut 1: a fresh project page root is created` — from the fixture project root, set `EXPLAINER_SERVE_ROOT` to its absent `docs/explainers`; test both a plain build without registration and a registered runner build. Each successful build must put both generated files there. Separately assert that an absent non-project root is refused and remains absent.

**CX-5 — MAJOR — Task 2, flag combinations and early dispatch.**  
The table tests `--snapshot --print` with a bad root, but not the other early or combined paths. Today [main](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6657) dispatches `--self-test`, `--landed`, `--since-query`, and `--owed-idle` before the default page mode; `--agenda` must be alone; `--record-agenda` and `--tick-agenda` suppress the implicit page. Conversely, `--out` alone does **not** suppress the implicit snapshot and page. A parser default that eagerly calls `default_out()`, or a test for “any argument supplied,” can pass the twelve rows while changing these behaviours.

**Add cases:**

- `explain wave 4 cut 1: non-page modes do not inspect the page root or registration` — exercise `--landed`, `--since-query`, `--owed-idle`, `--agenda`, `--record-agenda`, and `--tick-agenda`, with a bad root and malformed registration; preserve each mode’s existing result and side effects.
- `explain wave 4 cut 1: --out alone retains the live build` — with and without a registered runner, build a preview at a distinct explicit path and check its snapshot and page.
- `explain wave 4 cut 1: combined page modes keep the guard` — exercise `--snapshot --page`, including with `--record-agenda`, with and without `REGEN_MAIN_CHECKOUT`; a refused run must neither log nor record the agenda.
- `explain wave 4 cut 1: --print-out is read-only with other flags` — specify and test its precedence or refusal when combined with each writing mode and `--agenda`; in every accepted `--print-out` invocation, no page, snapshot, or agenda is written.

**CX-6 — MAJOR — Task 2, registration errors and runner exemption.**  
The malformed-registration row covers invalid JSON and wrong shape only. In the scratch copy, `register_pages` returned `None` for an absent registration and raised `BadRegistration` for a directory, empty file, dangling link, and `[]`. It also clears or updates module-global registration tables on successful calls. The plan does not say whether malformed registration is inspected when `REGEN_MAIN_CHECKOUT` is set, or when writing an explicit preview. A guard that catches all exceptions as “no runner,” or unnecessarily blocks previews and runner builds, can pass the listed cases.

**Add case:** `explain wave 4 cut 1: registration filesystem failures are not absence` — test a directory, empty file, dangling symlink and an actually unreadable file, asserting named, traceback-free refusal and no writes for a guarded served-path build. Separately specify and test the registration lookup’s precedence for a preview and for the runner exemption; check that a read-only probe does not leave unexpected server registration globals changed in a shared process.

**CX-7 — MAJOR — Task 2, mutation re-binding and existing self-tests.**  
Re-binding only the wave 3 server entry is insufficient. Replacing `DEFAULT_OUT` and editing the guard invalidates these existing [goal-tree mutation entries](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/mutations/goal-tree.json):

- `backlog #610: a direct run writes the served page again (the guard is gone)`
- `backlog #610: the guard ignores the clone marker, so regen-pages' own build is refused`
- `backlog #610: the guard refuses an explicit --out preview too`
- `backlog #610 r1: the guard compares the path's spelling, not its destination`

The first, third and fourth contain `DEFAULT_OUT` in their edit anchors; the second must be checked against the rewritten condition. Their named cases also depend on the old guard fixture, which monkey-patches `DEFAULT_OUT` at [goal-tree.py:17196](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:17196). Removing that constant without adapting the fixture breaks the suite. The new preview, alias, runner and refusal cases must still kill the corresponding mutations.

**Change step and cases:** explicitly re-bind and show each of those four existing entries red, retain their names and counts, and adapt their existing named cases to provide a registered runner and a replaceable `default_out`. Keep the stated wave 3 server re-bind; it is necessary. The inspected `regen-pages` marker mutation uses an unrelated page `p493`, so its named case is not made false merely by adding goal-tree.

**CX-8 — MINOR — Task 2, “Here” column.**  
The explicit-served-path row says it holds today, but its input depends on the new `--print-out`, which today exits 2 as an unrecognized argument. More substantively, with a distinct `EXPLAINER_SERVE_ROOT`, today’s guard compares against the **home** path, not the served-root path. The scratch run confirmed the home-path refusal while the root was set elsewhere. The server HTTP row does hold today, but, as CX-2 explains, for a reason unrelated to the set the row intends to protect. The runner row’s expected success also needs a complete snapshot or a live snapshot build in its fixture; `--page` alone refuses when the log is empty.

**Change rows:** mark the explicit served-root-path row as **does not hold today** for a distinct root; state the runner fixture’s snapshot and arguments; and split the server HTTP and `generated_page` assertions as in CX-2.

**CX-9 — MAJOR — Task 2, stale old copy and callers.**  
Moving the writer does not remove the old `~/explainers/goal-tree.html`. A server whose root remains `~/explainers` can still serve that file through `/goal-tree` or `/goal-tree.html`: `resolve_page` searches its configured root, and `decide` serves local bytes in preview or no-checkout mode. An already running server also retains its old configuration and code. The new-root HTTP case cannot detect this. The slash command [goal-tree.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/.claude/commands/goal-tree.md:12) invokes the runner then links `/goal-tree`; which copy it opens depends on the server’s root. [goal-tree-answers.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/docs/goal-tree-answers.json:2) also describes the old location.

**Add case:** `explain wave 4 cut 1: the intended server and command use the moved page` — put distinguishable stale and fresh bytes in the old and new roots; exercise the command’s configured server and link, and assert that the linked page is the fresh one. Explicitly decide how the old-root server and old file are retired or identified; update the command and current location documentation accordingly. Historical records should remain historical rather than being rewritten as current instructions.

## Held

- **A / B:** An absent registration really returns `None`; a directory, empty file, dangling link, and invalid shape raised `BadRegistration` in the isolated probe. The probe loaded copied scripts with scratch `HOME` and `EXPLAINER_SERVE_ROOT`; its temporary directory was deleted.
- **B:** `register_pages` validates the runner’s literal tables without executing the runner, but it does mutate its server module’s globals. I found no direct `components.json` read in the server and its direct imports. That does not establish the entire new subset’s transitive closure.
- **C:** Today’s plain command and `--page` refused the home destination in the scratch probe; `--print-out` was unrecognized. The probe used an injected main-checkout result and did not establish successful live-build rows.
- **E:** The wave 3 `SERVED_ROOT_PAGES` mutation named in the task does need re-binding. The `regen-pages` mutation named above retains its unrelated-page premise.
- **F:** The SessionStart hook calls `--owed-idle`, the CI step calls `--self-test`, and `check-plan-progress.py` calls `--landed`; these are early modes, not plain builds. They depend on preserving the dispatch behaviour in CX-5. The checked-in `.gitignore` already names `goal-tree.html`, but not its fragment.
- **G:** With a distinct new root, the updated server’s ordinary root lookup does not itself fall back to the old home folder. The stale copy remains reachable when a server is configured for that old root.

## Not checked

- **A:** I did not run the full cross-product of flags, runner states, environment settings, filesystem permissions, and path aliases. In particular, the unreadable-registration case was not run.
- **B:** I did not build the proposed `explain-wave-4` subset or prove the absence of every transitive import cycle or missing file. The cut is not implemented.
- **C:** I did not run all twelve “Here” rows or the three complete suites. The successful runner and worktree rows were not reproduced.
- **D:** The counterexamples above are reasoned from current control flow; I did not implement and run each mutant.
- **E:** I inspected the named anchors and relevant marker cases, but did not run the mutation harness or prove that no other entry’s named case changes after the eventual edit.
- **F:** I searched the principal scripts, hooks, commands, CI and location references, but cannot claim an exhaustive inventory of every historical document or indirect caller.
- **G:** I did not start a server or make an HTTP request. The stale-copy conclusion is from the resolver and decision code.

VERDICT: NOT CONVERGED
