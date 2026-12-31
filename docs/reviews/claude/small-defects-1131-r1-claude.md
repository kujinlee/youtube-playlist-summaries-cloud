Reviewed head: 2a1002da2739cf86dc833fd92d52a6df9018efe0

Subject: `git diff b658cdffc..HEAD` (backlog #1131, backlog #1132, backlog #1135). Every trial ran on a scratch copy with a scratch HOME.

## Findings

### CL1-1 — MINOR — two first builds at the same time: one page is lost without a word
- Place: `scripts/goal-tree.py`, `main`, the call `other_project(a.out, main_root)`, and the later `write_page(...)`.
- Claim: with no page root set, a direct run never replaces the page of another project in silence.
- True instead: the question is asked once, before the snapshot is collected (seconds), and not again before the write. Two new projects A and B, no page in the home folder, both started together, three times (`subprocess.Popen` of both, then the last line of the page):
  - round 0: A rc 0, B rc 0, both print `goal tree page ->`, neither prints CANNOT RUN; the page is B's.
  - rounds 1 and 2: the same; the page is A's.
  The last writer wins. The loser was told that its page was built, and learns of the loss only from the refusal of its next run.
- Why no more than Minor: it needs two projects that have no page there yet (or a page that names no project) and build within the same few seconds. The lost page can be built again, and the next run says what happened. Where a page with a name is already there, the other project is refused as intended.
- Smallest fix: ask `other_project` again directly before `write_page` when `direct and shared` and no page root is set. The window left is then the write itself.

## Held

- **A.** Old and new `_prompt_text` were given one table. The same: arguments with tags, with line breaks, with `</command-args>` or a nested `<command-args>`; a name with a colon; an empty message; two commands in one text; a paste in the arguments. Different, as the row asks: a message that is not the name, a name without a slash or with a space, a paste in the message (old dropped the notice, new keeps it), a paste in the name. In 1446 real transcripts, 12 command messages and 6 plain ones: no difference. The installed harness (2.1.358, scratch HOME, unreachable API address) wrote `/bar one <b>two</b>`, `/ns:foo x`, `/mcp__zed__hey q`, `/zed:hey (MCP) q` and `/context` all with message = name without its slash and no space in the name, so all read as before.
- **B.** Project B is refused (rc 2) with A's page kept and nothing logged. A is never refused: second run, subfolder, a path through a link, a path in other capitals, and a folder named ``it's a --> b & $HOME `x` "q" é #1 %41;``. A page built by the version before is replaced (rc 0) and then names the new project. A page built with `REGEN_MAIN_CHECKOUT` set names its project. A real `git worktree` and its main checkout: main, worktree, main again are rc 0, 0, 0, and the page names the main checkout. The exception is CL1-1.
- **C.** Both printed ways out were pasted as printed, with the odd folder name above: the first (bash, from `/`) built the page in the project's own docs/explainers and left the home page alone; the second (zsh) removed only `goal-tree.html`, and the build after it gave rc 0. A moved project: refused, then rc 0 after the printed `rm`.
- **D.** Old and new code, same project, same clock: page root set, `--out` preview and `--print` are identical; page root = the home folder, the runner's marker, and no root differ by the last line only. Printed text and fragment are the same in every mode. A composer that will not load gives the same rc and the same kind of end in old and new, also with the marker and `--out` (a traceback in both, so not of this change). regen-pages.py never passes `--out`. No reader in explainer-serve, brief-compose, page_chrome, page_markup, ask_answerer or check-explain-waves needs the page to end in `</html>` (read, not run). One difference by design: `--out` that names the home folder's own page is refused for another project too.
- **E.** The folder is in an HTML comment, the last line of the home folder's page: visible in the page's source and to whoever is given the file, not in the rendered page. It is absent from previews and from pages in a project's own root. The folder path holds the account's name; the page is served on this machine only, so it stays fit for that place.
- **F.** With `raise RuntimeError` or `raise SystemExit` in place of the first build of the time-limit case, only that case is red and all 17 cases of the two functions ran. With the guard narrowed to `SyntaxError`, the case it names is red.
- **G.** Each of the ten mutations was applied to a scratch copy: every anchor occurs once, and the named case goes red. `check-plan-code.py --anchors .` is clean (126 manifests; 1221 and 215 entries). compaction-state's suite: 247/247. goal-tree: the two touched functions run 9 + 8 cases, all green, against 9 before, so 1211 + 8 = 1219 as declared.
- **H.** `failure_path_flags` over this diff gives three ids, all in `scripts/goal-tree.py` (old lines 10844 to 10846): the three lines moved into a `try` whose `except` turns the exception into a value that the case below fails on (shown in F). No gate call is removed, no declared count falls. The refusals in `main` are added, none is taken away.

## Not checked

- The whole goal-tree suite in one run: its total is derived as above. The full mutation sweep (not allowed here).
- The flag list that `--flagged-block` prints in this worktree is read against a newer origin/master, so it lists lines this change does not touch; only the three ids of `b658cdffc..HEAD` were judged.
- A real build through `regen-pages.py`'s private clone: only its environment marker was used.
- The page in a browser, and the question tray on it. Linux, and a path that is not UTF-8.

## Loosening answers
LOOSENING-CHECK ead1c18b7f1a: not a loosening
LOOSENING-CHECK 6a72e5a01604: not a loosening
LOOSENING-CHECK f4a824d5c9ae: not a loosening

VERDICT: CONVERGED
