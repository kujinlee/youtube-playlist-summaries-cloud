Reviewed head: 6f10c738a7d3a862850189f4efdc32a0bbd906ab

# Explain wave 3, features page, Task 3 (cut K): review round 1, Claude half

Reviewed: `git diff 5d4979cc3..6f10c738a`. Every run was made in a throwaway copy outside the repository, with HOME inside it.

## Findings

### CL-1 (BLOCKER): `--out=~/x.html` writes the page into a folder named `~` and reports success
- **Where:** `scripts/gen-features-page.py`, `write_page` (`page = pathlib.Path(os.path.abspath(out))`).
- **Claim:** the page goes where the run says, as the backlog generator's does (A, D).
- **True instead:** bash does not expand `~` after `--out=`, so the program gets the text `~/z2.html`. The run printed `wrote ~/z2.html`, exit 0, and made `./~/z2.html` and `./~/z2.fragment.html` under the current folder. Nothing was written in HOME. `gen-backlog-page.py --out='~/y.html'` wrote to HOME. The generator at the base commit also placed the page in HOME, because the composer expanded the path, though it then reported FAILED.
- **Reach:** only the `--out=~/…` spelling; with `--out ~/…` the shell expands it. It is graded by the brief's scale (page in the wrong place, and a success line that reads as the right one).
- **Fix:** expand the user folder before `abspath`, for `--fragment-only` too if it takes a path the same way. Add a case that passes a literal `~/…` to both generators.

### CL-2 (BLOCKER): a tray page that arrives during the build is replaced by a page without one
- **Where:** `write_page`, `kept = _keeps_tray(page)` (line 1427) and the trayless `os.replace(built, page)` (line 1454).
- **Claim:** no page that has its tray loses it, with two runs at once included (A).
- **True instead:** `kept` is read once, before the compose of about 1 s, and is not read again before the rename. I used a composer that puts a page with a tray at the output, as another run would, and then fails. The build replaced that page with one without a tray, exit 0; `id="tray"` was then on the page 0 times.
- **Reach:** narrow. It needs no tray page at the start, and one run failing to lift a tray where the other succeeds. Four healthy runs at once on an empty folder all ended with the tray. It is graded by the scale (a tray lost); the owner of the fold may lower it for reach.
- **Fix:** ask `_keeps_tray(page)` again directly before the trayless rename, and end as FAILED if it is now true. A small gap remains between that read and the rename; state it, or take a lock. Add a case with the composer above.

### CL-3 (MAJOR): the one copy command fails unless the user stands at the project's top with `docs/` present
- **Where:** `main`, line 2981: `cp {template} docs/{p.name}`.
- **Claim:** exactly one copy command, which works when run from where the user stands (C).
- **True instead:** the refusal is printed from any folder, but both paths are relative to the project's top. Run from `docs/` or another subfolder, the printed command ends `No such file or directory`, exit 1. It also fails at the top when the project has no `docs/` folder, which is the likely state of a new project. The case runs and copies only from the top with `docs/` made, so it cannot see this.
- **Fix:** print absolute, shell-quoted paths, and make the folder first when it is missing. The plan dictates the relative text, so correct the plan or row 1077 with it, and the wave 3 instrument if it compares the text. Give the case a run from a subfolder and one with no `docs/`.

### CL-4 (MINOR): a page that is a symlink is replaced by a plain file, and its target goes stale
- **Where:** `write_page`, `os.replace(built, page)`.
- **True instead:** the base commit wrote through the link: target updated, link kept. Now the link becomes a file and the target keeps the old bytes, exit 0. When the composer fails, the link and the target are both kept.
- **Fix:** resolve the page's real path before the private folder and the rename are chosen, or state the change.

### CL-5 (MINOR): a private folder left by a killed run stays for good and can be served
- **Where:** `write_page`'s `.features-*` folder; `scripts/explainer-serve.py`, `safe_path`.
- **Claim:** a leftover one is never served (A).
- **True instead:** a run ended with SIGTERM part way left `.features-ge7wkg9q`. The old page was unchanged and the next build worked, but it did not remove the folder. `safe_path("/.features-dead/features.html", root)` resolves to the file, so an exact URL is served. The name is random and the folder is not listed. It was not taken as a tray source.
- **Fix:** refuse a dot-named path part in the server, or remove old `.features-*` folders at the next build. Otherwise narrow the claim.

### CL-6 (MINOR): the words case checks 22 of this repository's 45 slugs, under a name that claims all
- **Where:** `_HOME_NODES` and the `_cut_k_cases` case ending "no node of the project the generator was written in".
- **True instead:** 23 slugs are not in the list, `platform`, `product`, `review-process`, `needs-you` and `feature-map` among them. If one of those reached the page, the case would pass. The behaviour itself holds: my check over all 45 found only `goal-tree`, which is allowed.
- **Fix:** complete the list, or name what the case checks.

### CL-7 (MINOR): two faults end in a traceback, not one `FAILED` line
- **Where:** `default_out` (catches only the composer's `SystemExit`) and `write_page` (`page.parent.mkdir` is before the `try`).
- **True instead:** with no `--out`, a composer that is absent, raises on import, or lacks `served_root` gives a raw traceback, exit 1 (for the last, `AttributeError: module 'brief_compose' has no attribute 'served_root'`). An output folder that is a file gives a `FileExistsError` traceback. No page is touched. The backlog generator does the same, and row 1077 rule 2 runs these cases with `--out`, so parity holds; claim A's wording does not.
- **Fix:** give both the `FAILED` line, or state the bound.

## Held

- **A.** With `--out`, each of these kept the old page byte for byte, exit 1, with one `FAILED` line naming the page as given and no private folder left: composer absent, raising on import, exiting 0 with nothing written, an empty file, a page without a tray, output that is not UTF-8; output folder not writable. An old page that is not UTF-8 is kept too. An unreadable old page is replaced by a good build that has its tray. Where the page is a directory, the fragment is replaced and the run then ends FAILED, with the directory intact. The suite covers failed renames, and its mutations die.
- **B.** First build in an empty root: page with tray, fragment, exit 0. I logged the composer's calls: two on a first build, two when the seed page itself has no tray, one when the seed page is missing. The last two write the page, say it has no tray, and exit 0.
- **C.** Exit 2 and one command, for either file, and the command works from the top. **After the copy, a project whose own backlog uses other areas** is refused: `REFUSED — G7: the cards' primary open-gap counts sum to 0, but the backlog has 1 distinct open rows…`, exit 1. That does not tell the user what to do. It is not a defect of this task: the spec (F51 and section 4) records that G7 names neither area nor row until the checkers spec is built, and claims no more. A hint in the message ("claim each backlog tag in an `areas:` line") is worth filing.
- **D.** The nine-settings, relative-root and symlinked-`docs/explainers` cases pass, and `--out o/other.html` writes `other.fragment.html`. CL-1 is the exception found.
- **E.** The only strings gone from `gen-backlog-page.py` are the moved notes, the docstring lines and the old stand-ins; no case name is gone, and two were added. The one changed note is "lacks seed_retry". Suite: 353/353. With an ordinary tree the old and new generators print the same lines.
- **F.** The page built from the templates has no hook, `Enforced by`, `check-features.py` or self-test words, and none of this repository's slugs (but `goal-tree`), titles or 31 areas. The marker pin fails when a marker is dropped.
- **G.** I applied all eleven cut K mutations for the features generator: each turns red the case it names. The two re-anchored ones do too.
  - *The two-edit mutation:* `cwd=ROOT` alone and `env=os.environ` alone each pass the suite; together they fail the relative-root case. So it still tests its name, and either half alone is harmless there because the root is made absolute first.
  - *Stale bytecode:* not found. The cache is compiled from the same files the box copies, `copy2` keeps their times, and each `prep` that edits a script writes other text at a new time. A false match needs the same size and the same second; no present case has that. This is by reading, not by a run.
- **H.** Manifests and pinned counts agree: features 119, backlog 157, composer 221, waves 270. Docstring counts match the suites run (113, 353, 353, 353). Shipping-set closure for wave 3: 0 gaps; its self-test 241/241; `--anchors`: every anchor resolves once. `ci.yml`'s W3-2 and `WAVE3_REQUIRED` gain the same nine ids. The features suite took 11.9 s here against the 12 s price. The growth row's 995 s agrees with my sum: 910 s for the features mutations, 62 s backlog, 9 s composer, 14 s controls.

## Not checked

- **A.** SIGKILL (SIGTERM was run); a kill between the two renames; a full disk.
- **D.** I did not run the nine settings myself, only through the suite's case.
- **E.** The one new backlog mutation and the re-anchored backlog mutations were read, not run; the two composer mutations likewise.
- **G.** No case was built to try to force a stale-bytecode match.
- **H.** `check-selftest-counts.py` was stopped unfinished at the brief's time limit, and `check-sweep-growth.py` was not run.
- Known and left alone, as the brief says: the older mutations, `check-explain-waves.py --wave 3 --run`, `w3-links-present-only`, `w3-held-words`.

VERDICT: NOT CONVERGED
