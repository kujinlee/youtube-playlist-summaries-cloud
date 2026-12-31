<!-- codex-review: model=gpt-6.1-terra effort=high -->

No defect was reproduced in the change under review.

## Held

- **A.** In scratch clones, `python3 scripts/check-explain-waves.py --wave 4 --run --only w4-missing-input-R7` reported `1 met, 0 not met, 0 not run` at HEAD with both Git 2.49 and 2.56. At `85386b85a` with Git 2.56, it reported `0 met, 1 not met, 0 not run`, including `couldn't find remote ref refs/heads/master`.
- **B.** After replacing `default_branch` in the scratch copy with a function returning `master`, the same command reported `0 met, 1 not met, 0 not run` with each Git version.
- **C.** A scratch project renamed both branches to `main` and fetched with Git 2.56. Its local record remained `refs/remotes/origin/master`. Running `goal-tree.py` returned 2 and printed `origin has no branch master` and the `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>` repair. Setting the record to `refs/remotes/origin/main` made the next run return 0 and build the page.
- **E.** **not a loosening** at `scripts/check-explain-waves.py:_w4_only_main`. The added command repairs the scratch project’s default-branch record; the row’s expected result and checks remain in place.

## Not checked

- **D.** The universal claim about *every* other target and case was not exhaustively checked across both Git versions. With Git 2.56 first on `PATH`, `session-state.py --self-test` reported `221/221`, `regen-pages.py --self-test` reported `175/175`, and the goal-tree default-branch cases reported `17 / 17 passed`. Those results do not establish version independence for every target.
- The mutation sweep was not run, as requested. The scratch directory was deleted; the repository worktree remained clean.

## Loosening answers
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
LOOSENING-CHECK b0c03c175500: not a loosening
LOOSENING-CHECK d747dc7c1b47: not a loosening
LOOSENING-CHECK ddb5bdef08c1: not a loosening
LOOSENING-CHECK 42beb9bcb97c: not a loosening
LOOSENING-CHECK f97d37d4ed9c: not a loosening
LOOSENING-CHECK a75c4d23ed82: not a loosening
LOOSENING-CHECK fbf83759ad7e: not a loosening
LOOSENING-CHECK 34618ab169c1: not a loosening
LOOSENING-CHECK 8be5b0ef258a: not a loosening
LOOSENING-CHECK f06a69b6dd0c: not a loosening
LOOSENING-CHECK 184c4765f15f: not a loosening
LOOSENING-CHECK d64149c7f733: not a loosening
LOOSENING-CHECK aca89ba668aa: not a loosening
LOOSENING-CHECK fd9ace6d06ac: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 51b4297a145c: not a loosening
LOOSENING-CHECK 7b1954458791: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK 669177e3d501: not a loosening
LOOSENING-CHECK 708e41ab0dc2: not a loosening
LOOSENING-CHECK 0312ef9241e1: not a loosening
LOOSENING-CHECK 5797d67e1062: not a loosening
LOOSENING-CHECK b8e6da8a39a2: not a loosening
LOOSENING-CHECK d9400964149e: not a loosening
LOOSENING-CHECK 0effd2b36bdf: not a loosening
LOOSENING-CHECK 390f06b65a80: not a loosening
LOOSENING-CHECK 1950b49f2e44: not a loosening
LOOSENING-CHECK 0245acf53598: not a loosening
LOOSENING-CHECK b1955b070ac7: not a loosening
LOOSENING-CHECK 7d0aa9d71823: not a loosening
LOOSENING-CHECK 8725555b392c: not a loosening
LOOSENING-CHECK 899c06a9709a: not a loosening
LOOSENING-CHECK d913f7aca02e: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK a7641441291c: not a loosening
LOOSENING-CHECK 16ecf4461e7a: not a loosening

VERDICT: CONVERGED
