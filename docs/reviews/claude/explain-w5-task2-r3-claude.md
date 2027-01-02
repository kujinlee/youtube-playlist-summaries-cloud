Reviewed head: 9c999433bf630a73f4753e82267017ca60efd3fb

## Findings

**CL3-1 — Minor — `write_page` in `scripts/gen-goals-page.py` (the second `os.replace`).** A page path that is a symlink is now replaced by a plain file; origin/master wrote through the link.
Evidence, `--out <d>/p-real.html`, a link to `real.html` that holds `OLD`, run with each version's own composer: origin/master leaves the link and `real.html` grows to 111,038 bytes. HEAD prints `wrote <d>/p-real.html`, the link is gone, and `real.html` keeps its old content. A link to nothing: origin/master creates the target; HEAD puts a plain file in place of the link. The `wrote` line is true in both. Nothing is lost, and by reading `scripts/gen-features-page.py:1483` does the same, but neither the docstring nor the ruling says it.
Smallest fix: one sentence in the docstring of `write_page` (a link at the page's path is replaced, not followed), or a line in backlog #1161. No code.

**CL3-2 — Minor — `main` in `scripts/gen-goals-page.py:2502`.** On Python 3.12, the version CI pins, the FAILED line itself ends in a traceback when the page's folder may not be searched (mode 000). `out.is_file()` raises `PermissionError` there; Python 3.14 answers False.
Evidence: `python3.12 scripts/gen-goals-page.py --out <mode 000 folder>/goals.html` gives exit 1 and `PermissionError: [Errno 13]`, with no FAILED line. origin/master prints `FAILED — brief-compose did not write ...` (with the composer's own traceback inside) and exit 1. Under 3.14 HEAD prints one FAILED line. The exit code is 1 in each case, so nothing passes. Few people will meet it.
Smallest fix: `os.path.isfile(out)`, which answers False in every version, here and at line 1149.

## Held

**A. The ruling on CX2-1 holds.**
- Codex's observation is right, and I saw it again with real builds: with `docs/explainers` a symlink and the variable naming it, HEAD refuses from the top folder and follows the link from `sub/`; origin/master refuses from both.
- No starter that I found in this repository runs it from a subfolder of the project it builds. The goals hook goes through `regen-pages.py`, whose `launch` sets `cwd=tree`; the server's Refresh starts that runner; `check-page-links.py:464` uses `cwd=ROOT`. The suite of `regen-pages.py` runs `--print-out` in the folder it was started from, which builds nothing.
- The wave 5 plan and spec have no line with symlink, symbolic link, subfolder, subdirectory, top folder or relative (searched by word).
- The sentence on a relative root is true of the code: with `EXPLAINER_SERVE_ROOT=rel`, a run from the top and one from `sub/` each put page and fragment in the caller's own `rel/`. One remark, not a finding: running the composer from the project's folder is not the only other way. Making the root absolute first would give it one meaning too. The bound in `served_root` carries the ruling alone.

**B. The three reasons are true.**
- CX2-2: by reading, no line of the program removes a file outside its own private folder; the new mutation that does so is killed.
- CX2-3: `w4_run` makes `wrote` and `home` with `sorted(...)` and `calls` with a list slice, so none can be None. An empty `wrote` or `home` is not taken as good where a page is due: `_page_age_faults` and the "no new" clause refuse it. `_file_now` gives None only where no file is, and that is told as "no page". `before` None is compared with the start state.
- CX2-5: the docstring promises a reason for a build that failed, not for a fault in the code.

**C. The FAILED line.** 12 shapes of the page's path x 3 (no injected failure, first rename fails, second fails) through the real `main` and `write_page`, with a quick stand-in for the composer: an earlier pair, a page alone, nothing, a fragment alone, an empty folder, a full folder, a link to a file, to a folder, to nothing, a folder with the fragment's name, a folder that may not be searched, a read-only folder. On Python 3.14 every line was true of the disk. CL3-2 is the exception on 3.12.

**D. Cases and mutations.** The two new and the four re-bound mutations are each killed by the case they name. So are all others of backlog #1147 and backlog #1092 in `gen-goals-page.json`, and the ones of `regen-pages.json` and `explainer-serve.json` that Task 2 added: `selected 25, measured 25, not ok 0`. By reading, the edits of the six break what their names say.

**E. Counts and records.** Suites: gen-goals-page 138/138 (on 3.14 and 3.12), regen-pages 179/179, explainer-serve 579/579, check-explain-waves 540/540. Manifests 53 -> 69 -> 72 -> 74 and 446 -> 470 -> 472 agree with the comments. Growth 804.0 s against the 805 s of the row; its counts add up to the 49 new mutations. Spend log: the two Codex rows equal the start and end times in their verdict files (20:09 to 20:15, 21:42 to 21:48), and the ends of both folds equal their commits (21:09, 21:57).

**F, as far as I came.**
- A composer that lacks only `served_root`: one FAILED line that names the AttributeError, exit 1, for the plain command and for `--print-out`.
- All four targets of wave 5 with `--require`, on Python 3.12: 4 met, 0 not met, 0 not run.
- MET at HEAD: wave 1 `refresh-no-registration`, `refresh-generator-absent`, `refresh-unknown-key`, `refresh-everything-present`; wave 2 `w2-goals-refuses-missing`, `w2-goals-still-reads`; wave 3 `w3-no-runner-refresh`, `w3-closure-generator`, `w3-links-present-only`, `w3-goal-tree-step`; wave 4 `w4-served`, `w4-clone-runner`, `w4-page-links`. The diff changes no fetch or rule of waves 1 to 4 in the instrument.
- The map check and the closure of the five explain subsets: 0 gaps, exit 0. check-docs, check-fixture-variation, check-retired-references, check-ratchet-contract, check-anchors, check-reference-namespace, check-goal-status, check-plan-file-tags: exit 0.

## Not checked

- A: the server's Refresh was read, not run from a subfolder.
- D: the 26 new mutations of `check-explain-waves.json` were not run.
- E: the two Claude-side start times and the build row against anything but the commits near them.
- F: the other targets of waves 2 to 4, and no target was run on origin/master for comparison: the answers above are HEAD's alone.
- `check-selftest-counts.py` runs every suite; I stopped it after some 5 minutes, so it is NOT RUN. `check-guard-coverage.py` and `check-vocabulary-collisions.py` without arguments gave exit 2; I did not look for the cause, so treat both as NOT RUN.

VERDICT: CONVERGED
