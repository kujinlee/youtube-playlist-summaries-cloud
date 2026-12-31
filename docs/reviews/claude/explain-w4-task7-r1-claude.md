Reviewed head: 5223a021b34311d3dfc26c869f1f172398eafaf6

Diff read: `cb3aebfb4..5223a021b` (five files). Trials ran in scratch copies of the tree with a scratch HOME and page root.

## Findings

### CL-1 (MINOR, claims A and D): `pages_here` misses two spellings of a served page, and all the links stay, silently
- **Place:** `scripts/goal-tree.py`, `pages_here`.
- **Claim:** None is returned only when "`out` is not the page's home, and nothing says where it will be read".
- **True instead:** it compares with `default_out()` alone, by path text. The guard in `main` also counts `default_out({})`, the home folder's page, as served. Run in a project with no runner and none of the four pages:
  - EXPLAINER_SERVE_ROOT set to `pages`, `--page --out <home>/explainers/goal-tree.html`: exit 0, links to `/backlog-table`, `/features`, `/goals` and `/work-lines-archive`, and no "not linked" line. The same file built with the variable unset has none of the four links and the line is printed.
  - The page root spelled in another case (`PAGES/goal-tree.html`, the same file on macOS), with only `backlog-table` and `features` there: the `/goals` link stays and nothing is reported. The absolute and relative spellings are right.
- **Why MINOR:** the plain command and `--page` are right; both cases need an explicit, unusual `--out`.
- **Smallest fix:** treat `out` as home when its name is `goal-tree.html` and its parent is the same folder (`os.path.samefile`) as that of `default_out()` or `default_out({})`; look for the pages in `out`'s parent. Add both spellings to a case.

### CL-2 (MINOR, claims C, G and J): the cases do not hold "our page is the same" for goal-tree links, nor the main checkout's runner
- **Place:** `_cases_1115_c4`; the call in `main`.
- **Claim:** "our page is the same" goes red if an edit reaches a line it should not (the plan: the code before and after, equal bytes).
- **True instead:** the case compares three literals, and two builds by the new code. Two wrong implementations pass the WHOLE suite, 1175/1175, exit 0:
  - `[*beside, "goal-tree"]` changed to `[*beside]`. `key_link(..., view="goal-tree")` then returns None, so `agenda_head_html` and `_shared_html` lose their links on our own page. The fixture has no such link.
  - `runner_tree(root, main_root)` changed to `runner_tree(root, root)`. A worktree whose branch lacks the registration then builds a page with no refresh line, although its main checkout has a runner.
- The code itself is right today: see C under Held.
- **Smallest fix:** give the "our page" fixture an agenda with an order and a shared thread, and require their `/goal-tree#` links; add one build with the runner registered only in the main checkout.

### CL-3 (MINOR, claim C): on the route that builds several pages here, the dropped-link line is lost
- **Place:** `main`'s `not linked, …` line, read by `report` of `scripts/regen-pages.py`.
- **Claim:** a dropped link is reported.
- **True instead:** `report` prints a generator's output only when it failed. `report([{page: goal-tree, rc: 0, tail: "not linked, …"}])` gives only `↻ pages rebuilt: 1 of 1 …`. `regen` starts all generators at once, so after the page root was emptied the goal tree page can be written before `goals`, `features` or `backlog-table` exist. It then lacks those links until its next build, and neither the page nor the printed report says so. Before this change the links were kept and worked once the sibling pages landed. `--page goal-tree` alone does print the line.
- **Why MINOR:** it needs an emptied or new page root, and the next build restores the links. A rebuild that overwrites an existing page opens no such gap in the writers read (`brief-compose.py` writes in place, `gen-features-page.py` uses `os.replace`).
- **Smallest fix:** let `report` repeat a successful page's `not linked` line.

### CL-4 (MINOR, claims B and I): the page's "since" answer still names Refresh where there is no runner
- **Place:** `scripts/goal-tree.py`, the "Nothing changed since" sentence.
- **Claim:** with no runner, nothing tells the reader to use Refresh.
- **True instead:** `--since-query` in a project with no runner answers "(A change since the newest snapshot shows once the next one is taken — Refresh takes one.)". Refresh takes none there. The spec puts the Refresh BUTTON out of scope, not this sentence. The agenda's "(Refresh does not clear this)" also names it, but is not false.
- **Smallest fix:** end the sentence at "is taken" when `runner_tree` is empty.

## Held

- **A:** the plain command and `--page`, in a project with no runner: `regen-pages`, `work-lines`, `backlog #389` and `7391` each occur 0 times, and every page link leads to a page that is there. The backlog link stored in a snapshot is dropped too. Exceptions: CL-1.
- **B:** no empty `xviews` span; the two shortened sentences end properly. Exception: CL-4.
- **C:** with a runner and all four pages, the page built by `cb3aebfb4` and by this head is byte-identical (same fixture, fixed clock). With one page missing, only the links to it go and it is named. The main checkout's page root holds all four pages. Exception: CL-3.
- **D:** absolute, relative and symbolic-link spellings are right. `regen-pages.py` passes the root as an absolute variable, not `--out` (read). Exception: CL-1.
- **E:** `only_pages` restores in a `finally`, with cases for a normal end and an exception; the block holds only `write_page`. `pages_beside` is unchanged for its own caller. `gen-features-page.py --self-test`: 133/133.
- **F:** malformed registration: a guarded direct run exits 2 and writes nothing; a run with REGEN_MAIN_CHECKOUT, or with `--out` elsewhere, exits 0, warns once and builds the page without the refresh line.
- **G:** no case found that depends on the clock, load or order. `goal-tree.py --self-test`: 1175/1175. Gaps: CL-2.
- **H:** `--anchors .` passes, counts equal pins. Each of the five new entries, applied by hand, turns its `expect` case red (cases of this cut only). The two re-bound entries, applied together, turn both of their `expect` cases red. The growth row, 65 s, is 5 x 12.9 rounded up.
- **I:** the changed comments, docstrings and case names are true, except as in CL-1 and CL-4.
- **J:** the departures are right: `pages_beside` serves in place of `page_exists`, and links to the backlog and features pages can be dead as well. One line naming every dropped page carries what one line each would. The byte comparison was replaced: CL-2.
- **K:** not a loosening. The guard in `main` and `runner_tree` are untouched; the new `except ValueError` is reached only by runs the guard already let through.

## Not checked

- A, "answers 200": links were compared with the files in the page root, not fetched from a server; the `/src/…` links of documents that wait on the owner were not opened.
- C: this repository's own page was not built, by the safety rule; the byte comparison used a fixture without an agenda order or shared threads. The order in which a real `regen-pages.py --all` finishes was not measured. How `gen-goals-page.py` and `gen-backlog-page.py` write their final page was not read to the end.
- D: a real run of `regen-pages.py` and the server's Refresh.
- H: the mutation sweep itself; the two re-bound entries one at a time; the five new ones against the whole suite.

VERDICT: CONVERGED
