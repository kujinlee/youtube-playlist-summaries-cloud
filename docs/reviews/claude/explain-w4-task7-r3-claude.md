Reviewed head: 0948788bf3caca7de4341bbf0171d574cb52ce04

Explain wave 4 Task 7 (cut 4), round 3, Claude half. "Before" is 397b928d6. Every trial ran in scratch clones with a scratch HOME, TMPDIR and page root.

## Findings

### CL3-1 (MINOR, claims D and H): no case holds either half of "the page's home"

- **Place:** `scripts/goal-tree.py`, `pages_here`: `if p.name == h.name and _same_folder(p.parent, h.parent)`; the case `explain wave 4 cut 4: a page written elsewhere keeps every link` in `_cases_1115_c4`.
- **Claim:** `pages_here` says the page's home is `goal-tree.html` in the page root or in the home folder, and a page anywhere else keeps every link.
- **True instead:** the code does this, but the cases do not hold it. The only page written elsewhere in the cases is `p.html` in a folder that is not the page root, so its name and its folder both differ. Two wrong implementations each pass the whole suite:
  - `if p.name == h.name`: exit 0, `1184/1184 self-test cases passed`. A page `goal-tree.html` in any folder would lose its links.
  - `if _same_folder(p.parent, h.parent)`: exit 0, `1184/1184 self-test cases passed`. A preview `preview.html` in the page root would lose its links.
- **Why MINOR:** today's code is right for both inputs (run: no `not linked` line, exit 0), and only an explicit `--out` reaches them.
- **Smallest fix:** in that case, also build `--out <base>/other/goal-tree.html` and `--out <page root>/preview.html`, and expect every link and no `not linked` line.

## Held

**The ruling on CX2-1: its reason holds.** I repeated the comparison with this repository's own data in place of a small fixture: the real threads, features tree, backlog and agenda log, and the last 12 snapshots of the goal tree log. The clock was fixed; `gh` and `git fetch` were faked. Each page was built by the code before and the code after.

| State | Tried by the ruling | Before and after |
|---|---|---|
| all four pages in the page root | yes, on its fixture | same bytes, 1,151,962, sha256 9c34248bad8f |
| only the archive there, the runner's pages not written | yes, on its fixture | same bytes, 9c34248bad8f |
| `EXPLAINER_SERVE_ROOT` unset, page in the home folder | no | same bytes, 9c34248bad8f |
| a worktree that lacks the registration | no | same bytes, 9c34248bad8f |
| a build by hand, `--page --out p.html` | no | same bytes, 1,113,388, sha256 0b03d28aca11 |
| an emptied page root | no | one line differs: the archive sentence with its two links is gone, and the run prints `not linked, no such page in …: work-lines-archive` |

The last state is what the change is for: no runner builds the archive, so before the change that link led to a page that was not there. The comparison found no fault that the suite's literals miss.

- **A:** held, by the table. The one page link lost was dead. Links to `/goals` (45), `/features` (77) and `/goal-tree` (3) are the same in all six states. Links to the backlog table differ only by the one inside the archive sentence.
- **B:** held. In one process, with one shared `explainer-serve` module, three trees were asked in turn: `a` registers `goals, goal-tree`, `c` registers `features`, the third registers nothing. The calls were `(a,a)`, `(c,a)`, `(none,c)`, `(none,none)`, `(none,a)`, `(a,c)`. Each answer was the right tree's own pages, and the first answer's list was unchanged at the end.
- **C:** held, no finding. With `EXPLAINER_SERVE_ROOT` elsewhere, `goals` is still written to the home folder, so `/goals` is linked with no `goals.html` in the page root. Before and after both draw it (run). By reading only: a refused or failing page of the runner is the same kind, since its link was always there.
- **D:** the code held; its cases are CL3-1. Absolute, relative, `..`, a link to the folder, a page root that is itself a link, another case of the name, the home folder with and without `EXPLAINER_SERVE_ROOT`, and a link to the file were all taken as the home. The two inputs of CL3-1 were not.
- **E:** held, unchanged. The same eleven spellings with a runner registered gave the same exit code before and after. Another case of the folder name (`PAGES/`) passes the guard on macOS, and it did before.
- **F:** held. The page of a project with no runner has no link and names none of `/features`, `/goals`, `/backlog-table`, `/work-lines-archive`. Its Refresh button remains, which the plan puts out of scope. `check-page-types.py` reads the open-rows line from `render_tree_html` called directly, outside the link limit, so it still sees the wording with `/features`.
- **G:** held, by its cases and by reading. `report` repeats the line only for a page that was rebuilt; a failed page keeps its one line. The edit hooks use `--page`, which does not go through `report`; `regen-pages.sh` prints the output whole.
- **H:** in the worktree `goal-tree.py --self-test` printed 1184/1184 and `regen-pages.py --self-test` 174/174, at a load of 7.5 (read from the last line; the exit code was behind a pipe). Letting any registered runner count for every page turns a case red. The gap is CL3-1.
- **I:** held. `--anchors .` resolves every anchor and every pin (126 manifests, 11,452 entries). The eight new entries, each applied by hand to a scratch copy with cut 4's cases run, all turned their `expect` case red; the unedited copy had none red. Growth row: 8 x 12.9 s = 103.2 s, written as 104.
- **J:** not a loosening. The guard in `main` gives the same answers (E), and the check of anchors and pins passes.

## Not checked

- **A:** a real run of `regen-pages.py --all` with its clone and parallel builds; the runner's states were made by hand.
- **B:** two threads calling `runner_of` at once.
- **C:** links asked of a running server; they were judged by the files in the page root.
- **D, E:** a file system that tells upper and lower case apart.
- **F:** the "since" answer was not run by hand in this round; its case is in the suite that passed.
- **G:** no real merge hook was fired.
- **H:** another machine, another clock or another order of the cases.
- **I:** the two re-bound entries were checked by anchor only, not applied; the sweep itself was not run, as the brief forbids it.
- **J:** nothing left out that I know of.

VERDICT: CONVERGED
