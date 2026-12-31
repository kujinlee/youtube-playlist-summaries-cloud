Reviewed head: bd3e7595ee26a4e608c1561a009bc08c4d15629d

Subject: `git diff 039052ce8 bd3e7595e`, Task 2 of `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`
(backlog #1115, cut 1). Every run that could write used scratch copies of both commits, a scratch home folder and a
scratch page root.

## Findings

### CL-1 (MINOR): no case holds that the project's own page root is made only when the page is ready
- **Place:** `scripts/goal-tree.py`, `_cases_1115_c1`, the case "the project's own page root is made on the first build".
- **Claim:** the plan says "The project's own missing page root is made only when the page is ready to be written, as
  `gen-features-page.py` does it."
- **What is true:** the code does this, but no case can show the opposite. I put
  `a.out.parent.mkdir(parents=True, exist_ok=True)` just before `if refused:` (for a run that is not refused) and ran
  the 16 cases, then a first build whose pull-request read fails:

  ```
  goal-tree.py cases red: [] | failed collection: rc 2 | folder made: False
  gt_early.py  cases red: [] | failed collection: rc 2 | folder made: True
  ```

  This is a wrong implementation that passes all 16 new cases (question G).
- **Smallest fix:** in that case, first run the build with a failing collection and assert that `docs/explainers` does
  not exist.

### CL-2 (MINOR): in a project with no runner and no page root set, the plain command replaces another project's page in the home folder
- **Place:** `scripts/goal-tree.py`, the guard in `main` (`default_out({})` and `runner_registered`).
- **Claim:** "an explicit --out ... does not replace what the owner opens. Where none is registered, a direct run is the
  only builder" (the comment above the guard).
- **What is true:** "none registered" is asked of the running project only. With `EXPLAINER_SERVE_ROOT` unset, a second
  project on the same machine writes `~/explainers/goal-tree.html`, whoever built the file there. In a scratch home
  whose page held `OWNER'S PAGE OF ANOTHER PROJECT`:

  ```
  == unset, home page belongs to another project rc 0 ['home/explainers/goal-tree.html']
  <!doctype html><meta charset=utf-8><meta
  ```

  The old code refused this run. On this machine `~/explainers` is a link to this repository's `docs/explainers`.
- **Why not a Blocker:** it is not a direct run in this repository; the plan chose this home ("the home is the features
  page's rule"), and the features and backlog pages already behave so; the runner rebuilds the page.
- **Smallest fix:** say it in the comment and in the wave's instructions for a new project (set the page root first).

### CL-3 (MINOR): `--prin`, `--pri` and `--pr` no longer mean `--print`
- **Place:** `scripts/goal-tree.py`, the new option `--print-out`.
- **Claim:** the plan says `--print` is unchanged.
- **What is true:** argparse accepts a unique start of an option, and `--print-out` makes these ambiguous:

  ```
  old | prin | rc 2 | CANNOT RUN — no snapshot to print (.claude/goal-tree-log.jsonl is empty).
  new | prin | rc 2 | goal-tree.py: error: ambiguous option: --prin could match --print, --print-out
  ```

  The full `--print` still works. A search of the tracked files finds no caller that uses a short form.
- **Smallest fix:** none needed; a sentence in the pull request is enough.

## Held

- **A.** The two commits were compared run by run in a scratch project with the registration. Refused by both, with both
  pages still holding `OWNER` and no log made: no option; the variable empty; `--page`; `--snapshot --page`; `--pag`;
  `--record-agenda <file> --page`; `--out` through a relative path with `..`, through `~`, and as `--ou=`; the home
  page while the page root is elsewhere; the working directory `/`; a git worktree. Refused by the new code as well:
  an absolute, a relative and a linked page root, the real path behind a linked page root, and `--out` through a link
  to the page. A different letter case in `--out` (`Explainers`) passes the guard in both commits, so it is an old
  hole and not a regression. `scripts/explainer-pages.json` is tracked, so a worktree of this repository has it. I
  found no run in this repository that the old code refused and the new code lets through.
- **B.** With no registration, `main` was driven with a stand-in for `git` and the pull-request reader. It built the
  page with the page root missing (the project's own, from its top folder), absolute, and unset. A mistyped page root,
  and the project's own missing one from another folder, are refused (exit 2) with nothing written or logged. A
  malformed threads file ends with exit 1 and makes no folder.
- **C.** Read in `regen-pages.py` (`launch`, `make_own_root`) and `explainer-serve.py` (`generated_page`): the variable is
  passed on only when set, and as an absolute path, so all three resolve a relative one against the same folder. The
  two suite cases cover the page, the fragment, the marker and `/_stale`, and both go red under their mutation.
- **D.** With the variable unset `--print-out` prints `<home>/explainers/goal-tree.html`, the old path. No settings file,
  hook or command of the repository sets the variable.
- **E.** The seven modes that write no page give the same exit code and output with a bad page root and a malformed
  registration; the mutation "every mode asks for the page root" goes red. No importer of `goal-tree.py`'s
  `DEFAULT_OUT` is left; `gen-goals-page.py` keeps its own, which this task does not touch.
- **F.** The page root is asked only of `served_root` and the registration only of `register_pages`. `explainer-serve.py`
  is loaded only after the path is known to be a served one (0.56 s). A bad `EXPLAINER_SERVE_PORT` does not break the
  guard: exit 2 with the refusal.
- **G.** Suites in the worktree: `goal-tree.py` 1154/1154, `explainer-serve.py` 575/575, `regen-pages.py` 173/173; each
  equals the count its docstring states. The #610 cases kept their strength: all four rebound mutations go red by the
  case they name, on whole-suite runs. The wrong implementation that passes is CL-1.
- **H.** `check-plan-code.py --anchors .`: exit 0, 126 manifests, 11386 entries, every count equals its pin. Applied by
  hand in scratch copies, all 9 new `goal-tree.py` entries, the 4 rebound ones, the 2 of `explainer-serve.py` (1 new,
  1 rebound) and the 1 of `regen-pages.py` turn the case in `expect` red, beside a green control. The growth row's sum
  is right: 9 x 12.9 + 83.0 + 11.7 = 210.8, stated as 211.
- **I.** The docstring, the comments, `docs/goal-tree-answers.json` and `.gitignore` match the code. The old home is named
  only in dated records (`docs/backlog.md` row 610, `docs/dashboard-entries.md`). `.agents/skills/needs-you/SKILL.md`
  line 107 says the plain command prints NEEDS YOU; it was already refused here before this change.
- **J.** Not a loosening for this repository: the refused set here is the old one plus the page root's own page. The one
  place where a run refused before is now allowed is a project with no registration (`runner_registered` in the guard),
  which is what the plan asks for; its cost is CL-2.
- `check-docs.py`, `check-fixture-variation.py` and `check-ratchet-contract.py`: exit 0.

## Not checked

- **NOT RUN:** `check-vocabulary-collisions.py` and `check-guard-coverage.py` need Docker, which is stopped (exit 2).
- **NOT VERIFIED:** `check-selftest-counts.py` ended with exit 2 on this loaded machine, naming a suite that printed
  nothing; I kept only the end of its message, so I do not know which suite. I stopped a second run. The three suites
  this task changes were counted directly (G).
- `check-sweep-growth.py` was not run; the row was checked by arithmetic only.
- **B, C:** no live run of the new-project build against a real pull-request service, and no live server or real
  `regen-pages.py` build outside the suites. A relative page root was resolved, not built to.
- **H:** the mutation harness itself was not run, as the brief forbids it; the mutations were applied by hand.
- **G:** the suites were not run under a changed clock or a heavy load on purpose.

VERDICT: CONVERGED
