<!-- codex-review: model=gpt-6.1-terra -->

CX-1 — **BLOCKER, §2 item 10 and cut M.** “the features page built here is byte-equal to the one built at the merge base once the build date is masked.” The page also embeds the Git commit and dirty state. A merged implementation has a different commit from the merge base, so masking only the date cannot make the pages equal. Page-file presence can also differ between builds. Evidence: `rg -n 'def provenance|git|commit' scripts/page_chrome.py` finds `provenance` at line 1281; it renders `<when> · <sha>[ · uncommitted changes]`. `ls docs/explainers/{features,goals,goal-tree}.html` found none of those files in this worktree. **Correction:** build both versions with controlled, identical inputs and page-root contents; mask the whole provenance field, and separately assert that provenance remains correct.

CX-2 — **MAJOR, §2 items 3, 7 and 8.** “Each names what makes it FAIL.” Several failure predicates are weaker than their stated observations. Item 3 permits exit 1 or 4; item 7 permits exit 2 or 4 and does not require the area or slug in its failure predicate; item 8 permits exit 2 or other unlisted codes. An implementation returning 2 for both broken trees therefore passes item 7’s stated failure predicate without proving either guard. Evidence: the item text says “exits 2” for item 3 and “exits 1 and names” the problem for item 7, but their respective `FAILS IF` clauses reject only exit 0. **Correction:** test the exact expected exit and message for each observation, and reject every other suite exit.

CX-3 — **MAJOR, §2 item 8 and cut N.** “each of the three `--self-test` runs exits 0 or 4; exit 4 prints every case it did not run.” This can pass a suite that reports every case NOT RUN, or returns 0 after silently skipping cases. It does not enforce the earlier decision that 0 means every case ran, or that the expected NOT RUN list is exact. Evidence: `sed -n '475,482p' docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` says “rc 0 keeps meaning ‘every case ran and passed’” and requires 4 only when the expected list is nonempty. **Correction:** declare the expected case population and exact NOT RUN names per suite, assert counts, and require the corresponding exit code.

CX-4 — **MAJOR, §2 items 5 and 9; §3; §5 cut M.** “Nothing on the page describes this repository, and no link on it is dead.” The specified tests do not establish either claim. HTTP 200 does not check a fragment identifier; a goal page can exist without the linked node. The two-tree test checks selected names and slugs, not the page’s own prose. The shipped page says the regen hook rebuilds it when files change, although that hook is deferred to wave 6. It also describes a repository-specific self-test measurement. Evidence: `sed -n '1290,1335p' scripts/gen-features-page.py` prints both sentences. The scratch build contained the tray and cross-view links; counting its `href`s found four `/goals` and four `/goal-tree` links for its four nodes. **Correction:** test target fragments as well as responses, inspect rendered prose for project-specific claims, and make the hook statement conditional on the installed capability.

CX-5 — **MAJOR, §5 cut M and §7 risk 3.** “A cross-view link is drawn only when its page exists under the page root at build time.” Building features before the other pages permanently omits links until features is rebuilt. Conversely, deleting a linked page later leaves dead links. Wave 6 owns the rebuild hook, so the proposed warning does not repair either state. Evidence: `xview_html` at `scripts/gen-features-page.py:1189` renders links into static HTML, and §3 defers the hook. **Correction:** specify build ordering and a rebuild or runtime mechanism for changes to target pages; test both creation and deletion orders.

CX-6 — **MAJOR, §5 cut L and §2 item 7.** “this is the guard that cut L did not loosen the checker.” The guard never tests the stated `done:` exception. A faulty implementation that skips both goal checks whenever either file is absent can pass items 6 and 7 while accepting an unsupported `done:` claim. Evidence: `sed -n '640,740p' scripts/check-features.py` shows G9 reads the threads through `done_problems`; the draft’s item 7 tests duplicate areas and an unknown thread slug only. **Correction:** add a node with a validly formatted `done:` and absent threads; require exit 2. Also test present, unreadable and malformed files independently.

CX-7 — **MAJOR, §2 item 2 and §5 cut J.** “the root from `brief-compose.py`’s `served_root`” is not fully specified by checking one configured root. `served_root` has distinct behavior for an unset or blank variable, a missing project `docs/explainers`, invalid paths and symlinks. `--out` must also bypass the default-root lookup. Evidence: `sed -n '90,135p' scripts/brief-compose.py` shows those branches; `rg -n 'EXPLAINER_SERVE_ROOT|Path.home|explainers' scripts/gen-features-page.py` finds the separate `DEFAULT_OUT` at line 71. **Correction:** carry over the wave-2 root tests, including invalid roots and explicit `--out`, and check both page and fragment output paths.

CX-8 — **MINOR, §9 closure commands.** The table gives `--expect <c>` and then says to use the same command with `--subset explain-wave-2`. The tool requires one of those options, not both; `--expect <c>` also expects only the named component even though the closure contains 10 or 11. Evidence: running both options printed the usage line `(--subset NAME | --expect ID,ID,...)`. Running with `--subset` alone produced the stated component totals and outside lines. **Correction:** give the actual separate commands, with the full expected closure if using `--expect`.

CX-9 — **MINOR, §4 finding 5 and §8 Q4.** “Six dead links on a three-node page” and “Six dead links on the smallest possible page.” Six follows from three rendered nodes, not from the smallest possible valid tree. Evidence: `xview_html` generates two links per node; the scratch tree had four parsed nodes, including its trunk, and produced eight cross-view links. **Correction:** describe the measured fixture precisely and state two links per rendered node; do not call it the smallest possible page.

## Held

The three repository suites returned **80/80**, **132/132**, and **38/38**. Both plain checkers exited 0. The three component closures returned **11, 10, 10** with the stated hours; the hook closure returned **27**. A simulated cumulative subset reported **0 gaps**, while also listing unresolved loads.

In the scratch copy of the 14 components, the generator wrote under scratch `HOME`, ignored the separate page root, and included tray markup. The checker returned 2 for each missing goal file in turn and 0 after both were supplied. With no project docs, the first two suites raised `FileNotFoundError`; the anchors suite returned **37/38**. The anchors command returned 2 without its data file, then 1 for missing directories and the floor, and 1 for the floor alone after directories were created.

The flagged preflight refusals were moved into `world_refusal`; the teardown now uses an owned claim and reports leftovers. The tray placeholder was replaced with the driver. The repository was left unchanged, and the scratch copy was removed.

## Not checked

I did not run an acceptance or mutation, contact port 7391, or drive a browser. I did not exhaustively verify every cited symbol, owner-question cost, page literal, or all possible new-project inputs. The scratch fixture had four parsed nodes, so it did not independently reproduce the draft’s exact three-node link count.

## Loosening answers
LOOSENING-CHECK e7bedd3b40e9: not a loosening
LOOSENING-CHECK 9200db5c42d0: not a loosening
LOOSENING-CHECK acc94faed2fb: not a loosening
LOOSENING-CHECK 1fee8bd65d34: not a loosening
LOOSENING-CHECK b4ccdffbcd58: not a loosening
LOOSENING-CHECK 8b7ae6ef3b55: not a loosening
LOOSENING-CHECK b5625f6d6a8f: not a loosening
LOOSENING-CHECK 9d22ff349489: not a loosening
LOOSENING-CHECK d51e44a3b949: not a loosening
LOOSENING-CHECK 7de58335b2b5: not a loosening
LOOSENING-CHECK 5c33609f8ab0: not a loosening
LOOSENING-CHECK c1b73e671309: not a loosening
LOOSENING-CHECK 157366719da6: not a loosening
LOOSENING-CHECK 10591c5e5d89: not a loosening
LOOSENING-CHECK 5b3a385b8621: not a loosening
LOOSENING-CHECK 89b5db0a2827: not a loosening
LOOSENING-CHECK 143410033ada: not a loosening
LOOSENING-CHECK 3f8f2cba3a70: not a loosening
LOOSENING-CHECK b001f9e0a566: not a loosening
LOOSENING-CHECK 1eb4a0d5b358: not a loosening
LOOSENING-CHECK 286927f071e0: not a loosening
LOOSENING-CHECK c288fadbf002: not a loosening
LOOSENING-CHECK 2bfa0140c60a: not a loosening
LOOSENING-CHECK 4140c14830f9: not a loosening
LOOSENING-CHECK 9f2ab16fe162: not a loosening
VERDICT: NOT CONVERGED
