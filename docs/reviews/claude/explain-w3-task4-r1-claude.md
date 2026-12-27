Reviewed head: 44ba327aa452fcccd2ee967e1705b932ec3053b7

# Explain wave 3, features page, Task 4 (cut M): review round 1, Claude half

Reviewed: `git diff 257bbccf0..44ba327aa`. Every run was made in a throwaway copy outside the repository, with HOME inside it. Links were extracted from the built pages and checked with the server's own `served_candidate` and `classify`, called as functions; no server was started.

Five findings, all MINOR. No page was lost or misplaced. In every ordinary world tried, no page link was dead.

## Findings

### CL-1 (MINOR): a page that is a symlink to a file outside the page root is linked, and the server refuses it
- **Where:** `scripts/gen-features-page.py`, `main`, `(out.parent / f"{name}.html").is_file()`.
- **Claim:** no built page links to a page that is not there (A), and the printed line names every absent one (C).
- **True instead:** `is_file()` follows the symlink and answers true. The server resolves the path, finds it outside the root and refuses it (`safe_path` gives None, a 403). With `goals.html` as such a symlink, the page of this repository's data held 45 `/goals#...` links that the server refuses, and `goals` was missing from the `not linked` line. A dangling symlink, a loop, a directory, and a symlink to a page inside the root were all handled correctly.
- **Reach:** only someone who places such a symlink by hand. That is why it is MINOR and not MAJOR. A page file with mode 0 is also linked; I would leave that one.
- **Fix:** also require the resolved file to lie inside the resolved page root, the server's own rule. Resolve both sides, so that a root which is itself a symlink keeps working. Add a case.

### CL-2 (MINOR): nothing tests that links are limited when `EXPLAINER_SERVE_ROOT` is unset, which is the default
- **Where:** `scripts/gen-features-page.py`, `_cut_m_cases` (the M6 case) and the changed at-home case in `_cut_j_cases`.
- **Claim:** each behaviour of the cut has a case that goes red without it (H).
- **True instead:** I made `beside` true only when the variable is set (`... and bool(os.environ.get("EXPLAINER_SERVE_ROOT"))`). A user with the ordinary setup then gets dead links again. The suite stayed green, 126 of 126. Both cases that run with the root unset put all three pages in the owner's folder, so neither can see an absent page being linked.
- **The code itself is right:** this is a gap in the cases only.
- **Fix:** one build with the root unset and one page missing, asserting its links are gone and its name is in the printed line. Add the edit above as a mutation bound to it, and price it in the growth row.

### CL-3 (MINOR): no case has a neighbour that exists and is not a file
- **Where:** the same expression as CL-1, and `_cut_m_cases`.
- **Claim:** the test for "the page is there" is held (H).
- **True instead:** changing `is_file()` to `exists()` leaves the suite green, 126 of 126. With that change, a folder named `goals.html` would be linked.
- **Fix:** make one of the absent pages in an existing case a directory. This costs no extra build.

### CL-4 (MINOR): the growth row is smaller than this task's own growth
- **Where:** `scripts/sweep-growth.jsonl`, the 24 s row.
- **Claim:** 24 s covers what the task adds (I).
- **True instead:** `check-sweep-growth.py` prices the task at 24.3 s. Compared with Task 3's tip (257bbccf0) it REFUSES: allowance 24 s, `1 s past its allowance`. Compared with the merge base on master (1a9dbced6) it passes, 1,910.8 s against 1,911 s from seven rows, so only the rounding in earlier rows covers it. 0.2 s is left.
- **Reach:** CI passes if the stacked tasks merge as one. It fails if Task 4 is ever compared with Task 3 alone, and any added mutation will also need a new amount.
- **Fix:** 25 s, or more if CL-2's mutation is added.

### CL-5 (MINOR): one held sentence is untrue in a project whose commits do not end in a PR number
- **Where:** `WAVE3_HELD_WORDS` in `scripts/check-explain-waves.py`, and the legend in `render` in `scripts/gen-features-page.py`: "a commit attaches when the slug, or two of its identifying words, appear in the subject".
- **Claim:** no held sentence is untrue on the first page of an empty project (F).
- **True instead:** `collect` first drops every commit whose subject does not end in `(#N)` (`PR_TAIL`). In a template project, the commit `setup notes first draft` holds both identifying words of the node `setup-notes`, and `subject_matches` says True, but the card shows no change. The commit `setup notes second draft (#7)` did attach. A new project usually has only commits of the first kind, so its reader is told of a match that cannot happen.
- **History:** the sentence is older than this change. What is new is that the check now certifies it for a new project.
- **Fix:** say "a commit whose subject ends in a pull request number attaches when ...", in the page and in the held list. Another place may quote the legend; search for it in the same edit.

## Held

- **A.** Apart from CL-1, no dead page link and no `None` or empty `href` in any world: an empty root; one, two and three other pages; only the backlog page; a directory; a dangling symlink; a loop; a symlink inside the root; an empty file; a root that is a symlink; the variable set, unset and relative. The other addresses are `/src/...`, which is a server route this change does not touch, links to the page itself, and one URL an author typed in a text.
  - `regen-pages.py --all` builds in alphabetical order, so on an empty folder the features page is built before the goals and goal-tree pages and links to them only from its next build. The spec says a new page is picked up by the next build, so this is a known bound and not a finding.
- **B.** The visible text of the page built in an empty root equals that of the page with all three neighbours, apart from marks explained here. `goals` and `goal-tree` stay in every node heading. The one extra "no such backlog row" mark is for row 221, named inside another row's text, and that row really does not exist.
- **C.** The line named exactly the absent pages in every world but CL-1's. It was not printed with none absent. It comes after a successful write, so a refused build and `--fragment-only` do not reach it. Making it never print, always print, or print before the write each turned cases red.
- **D.** With the three pages present, with `--out`, and with `--fragment-only`, the HTML equals what the generator at 257bbccf0 writes, apart from the build time and commit. `--out` naming the page root's own `features.html` also draws every link, as documented.
- **E.** `only_pages` is the only code that sets the list. Removing the restore, removing the `try/finally`, and restoring to None instead of the earlier value each turned a case red. The other four callers never set the list, and with no list `key_link` behaves as before.
- **F.** I read all 45 entries. Apart from CL-5, none is about this repository and none is meaningless on a first page.
  - **The sentence the builder doubted is true, and I would keep it:** "Two of the six sources are keyword matches, and are lower bounds." Reviews are matched by file name and commits by subject, in any project. The six are the tree, the backlog, the decisions, the specs and plans, the reviews and git.
  - The check goes red both ways: dropping either half of the comparison turned 2 cases red.
  - It reads only the two first pages, so it cannot see text shown in other states. I read those texts: the "does not validate" warning, the "git could not be read" warning, the note for a node with no fragment, and the paragraph shown where the refresh hook is installed. None is about this repository today, but a later edit to one would pass unseen.
- **G.** ci.yml's W3-2 list and `WAVE3_REQUIRED` hold the same ids. Over all manifests `expect` is either a text (4,210) or a list (6,701), and 44ba327aa handles both. Undoing its flattening turned its case red. By reading, `w3_mutations_rule` still reports a cut whose mutation is missing. An entry with no `expect` would crash the target; none exists.
- **H.** Apart from CL-2 and CL-3, every behaviour I removed by hand turned a case red, in both files. Task 2's case for an unset root still tests what its name says: it goes red when the default folder moves and when an unset root empties the list. No case name claims that the line is absent from a build that did not write.
- **I.** The suites pass with the pinned counts: `page_markup.py` 340, `gen-features-page.py` 126, `check-explain-waves.py` 355. Every anchor resolves once (`check-plan-code.py --anchors .`). The re-bound mutation, "a non-numeric backlog key becomes a link", goes red through the case it names.

## Not checked

- **A.** Links in a real browser, and the running server: the server's path functions were called directly. Links that the tray's script adds after a click were not exercised.
- **B, D.** Compared on this repository's data only.
- **E.** The four other callers' pages were not built and compared before and after in one process. That part rests on reading the code and on the "one process" case.
- **F.** The check itself was not run against its worlds (`--run` was not allowed); I built a first page from the templates by hand and read it.
- **G.** `w3-mutations-grew` and the other targets were not run end to end, for the same reason. The time W3-2 needs under its 15 minute cap is unmeasured.
- **H, I.** The mutation sweep was not run. I made the mutations by hand in the copy, one at a time.

VERDICT: CONVERGED
