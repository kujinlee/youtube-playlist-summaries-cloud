Reviewed head: 3e78f835fa42547deaa72857a04994607731af7b

My evidence is from the real `main` of goal-tree.py, in real processes over the self-test's fake project and fake remote, with a scratch HOME. The composer was replaced where a line says it was slowed.

## Findings

**CL3-1 — Major (narrow reach) — `in_home_folder`, scripts/goal-tree.py — claims A and B.** The home folder's page under another spelling of its folder is not known as that page. `in_home_folder` compares `resolve()` strings, and on a disk that ignores capitals `resolve()` keeps the capitals it was given. A build with `EXPLAINER_SERVE_ROOT=~/Explainers`, or `--out ~/Explainers/goal-tree.html`, writes the same file with no lock and leaves the owner file naming the other project.
Evidence, real processes: A builds and holds the lock (composer slowed to 12 s). Project B with root `~/explainers`: rc 2, "another build is writing". Project B with root `~/Explainers`: rc 0 while A was still building, so two builds wrote the same two files at once. With no build beside it: B with root `~/Explainers` rc 0, owner file still names A; then A's plain build is rc 0 and replaces B's page without a word, and B's plain build is refused because "the page is the one of the project A". `--out ~/Explainers/goal-tree.html` and `--out ~/explainers/Goal-Tree.html` do the same.
Reach: only someone who types the folder in other capitals. Each write is still a rename, so no page is torn. The runner check above it (`a.out.resolve() in [...]`) has the same gap, and had it at b658cdffc. Smallest fix: in `in_home_folder`, compare the parents with `_same_folder`, as `pages_here` already does, and the files with `os.path.samefile` where both exist.

**CL3-2 - Minor - scripts/goal-tree-conventions.md, "A folder for the pages of this project".** It still says of the shared folder "the page of one project then replaces the page of another". A direct build of the second project is refused now (rc 2). This change did not touch the file. Smallest fix: say that the second project's build is refused, and how to get a page.

## Held

- **E:** 1457 transcripts: 198 of 198 human texts have `promptSource`, 0 of 4 human commands, 0 of 73 queued human (none a command); 12 records begin with a command tag, all read the same as at b658cdffc; `owner_items` over all 274 prompts: 0 differ.
- **A (several builds):** 12 real processes of two projects at once, writes slowed: 0 overlaps, rc 0 x10 and 2 x2.
- **C:** ENOSPC at the rename of fragment, page, owner, with owner same / none / other: old page kept in all but the owner step (new page there), rc 2, no traceback, next build of A and B works or `rm` way out works.
- **B (kill):** `kill -9` in 30 runs (lock taken, owner file removed, before/in/after the rename of fragment, page, owner; owner before: same, none, other): the page is the old or the new one, whole; the next build of either project gives rc 0, or rc 2 and rc 0 after the printed `rm`.
- **A (lock file):** folder, dangling link, looping link, fifo, mode 0400, folder without rights, folder r-x: rc 2, one line, no traceback, direct and runner. Held lock: rc 2, one line. Holder killed with -9 while its composer child lived on: next build rc 0.
- **D:** 14 forms (plain, runner, --print, --snapshot, --page, --out, serve root, bad root ...) old against new: same rc, files and output but for the checkout path left out of the plans note.
- **G:** what was refused at b658cdffc and passes now: nothing found. What was let through and is refused now: a direct build over another project's home page, over an unreadable page or owner file, beside a build that holds the lock, or in a home folder that cannot be written. Changed without a gate: an OSError on the shared page is one line and rc 2 in place of a traceback; typed command tags are shown as typed; the plans note no longer holds the checkout's path. The runner refusal (backlog #610) is unchanged.
- **B (ways out, lockout):** both printed ways out work when obeyed: the first also in a project with no `docs/explainers` (the composer makes that folder when the build runs from the project's top), the second after `rm`. A link to the project and its name in other capitals: rc 0. A moved checkout: rc 2, then rc 0 after the `rm`. A name with an accent, quotes and `$`: rc 0 twice, and the other project is refused. A name with a line break: rc 2 at b658cdffc too.
- **D (more):** self-tests on a full copy: regen-pages.py 174/174, explainer-serve.py 575/575. By reading: `.project` and `.lock` are not in `SERVABLE`. Both files are in `.gitignore`; neither is tracked.
- **F:** self-tests on a full copy: goal-tree.py 1231/1231, compaction-state.py 248/248, as declared. By hand, each red in the case it names: goal-tree mutations 1221 (lock not taken), 1237 (lock file removed), 1239 (owner written first); compaction-state 212, 216, 217. `check-plan-code.py --anchors .`: all anchors resolve once, and counts equal pins (1214 to 1242, 212 to 218). `check-sweep-growth.py`: OK, 2,428.8 s of 2,429 s for the whole branch.

## Not checked

- A: the runner's bound for this page is 60 s (`REGEN_TIMEOUTS`), and the lock wait may take 45 s of it. By reading, a runner build that waits long and then composes slowly is killed by the runner; not run.
- A: two users of one machine, and a home folder on a network disk.
- B: a folder name with bytes that are not UTF-8 (only the self-test's case covers it).
- C: a disk that is really full; the OSError was raised at the rename.
- D: a request for the two small files to a running page server; a new project whose `~/explainers` links to its own `docs/explainers` has no ignore lines for them unless it copies this `.gitignore`.
- F: the other 28 of the 34 new mutations, by hand.

VERDICT: NOT CONVERGED
