<!-- codex-review: model=gpt-6.1-terra -->

## Checked

Reviewed HEAD `a6d4c02ee9d63267fb715546e20a927f75f7f9b6`. The worktree remained unchanged. All commands that read HOME used a temporary HOME.

1. **Root paths and failed markers.** Ran `gen-backlog-page.py --print-out` with absolute, trailing-slash, symlink, relative, and unset roots. The first three named the expected paths; the relative root printed `root/backlog-table.html`; unset printed the temporary `HOME/explainers/backlog-table.html`. `explainer-serve.py --self-test` passed its case that writes a backlog failure marker under the served root and receives `failed` from `/_stale`; `regen-pages.py --self-test` passed its relative-root and marker cases. **Not verified end to end:** a real generator failure followed by success for each requested root form, including marker clearing.

2. **Regressions and refusal.** `regen-pages.py --self-test` passed 165/165, including the non-backlog generated-directory and unset-variable cases. A direct `launch('gen-backlog-page.py', ...)` probe with a missing relative `docs/explainers` returned `(2, "brief-compose: EXPLAINER_SERVE_ROOT names no directory: …")`. The owner’s normal no-variable setup was covered by the suite, but a full real regeneration in that setup was not independently verified.

3. **Hook.** Inspected `ask_page`, `stale`, and the trigger arms: capture is stdout-only; named arms ask after matching, and the mtime arm asks only after finding the backlog. The existing suite passed its stderr-noise and no-backlog cases. A local `/usr/bin/time` probe measured `--print-out` at 0.44 s and bare Python at 0.07 s under concurrent test load; this does not contradict the comment’s explicitly unloaded measurement. Failure and empty-output handling inside both arms were not independently exercised in this round.

4. **Mutations.** In separate `git archive` copies, applied the three new `explainer-serve.json` mutations and ran `explainer-serve.py --self-test`. Each returned rc 1 and its named case went red. The two `regen-pages.json` mutations and the two manual hook mutations were started but had not finished when checked; their results are **not verified**.

5. **Counts and pins.** `check-plan-code.py --anchors .` returned rc 0: 121 manifests and 9,665 entries resolved. `check-sweep-growth.py --base origin/master` returned rc 0: 644.4 seconds of growth against a 645-second allowance. `check-selftest-counts.py --jobs 4` was still running; its final result is **not verified**.

Other requested runs:

- `regen-pages.py --self-test`: rc 0, 165/165.
- `explainer-serve.py --self-test`: rc 0, 573/573.
- `gen-backlog-page.py --self-test`: rc 0, 325/325.
- `check-explain-waves.py --self-test`: rc 0, 244/244.
- `check-explain-waves.py --wave 2 --run`: rc 1, 10 met and 3 not met; the page-under-project-root target was met.

## Findings

No BLOCKER, HIGH, or MEDIUM finding was verified. The incomplete end-to-end and mutation checks above limit this conclusion.

## Loosening answers
LOOSENING-CHECK ed3db0bc824f: not a loosening
LOOSENING-CHECK 3a5c92246fc9: not a loosening
LOOSENING-CHECK 5715213ac100: not a loosening
LOOSENING-CHECK ba4cc6db6381: not a loosening
LOOSENING-CHECK 6df4cf4d41d6: not a loosening
LOOSENING-CHECK d3cf08eda2ef: not a loosening
LOOSENING-CHECK ed2197b34ac3: not a loosening
LOOSENING-CHECK 029f1cb20b95: not a loosening
LOOSENING-CHECK b794b648ab30: not a loosening
LOOSENING-CHECK c00fab252e3d: not a loosening
LOOSENING-CHECK 95f57d638914: not a loosening
LOOSENING-CHECK 6e3784e9f7da: not a loosening
LOOSENING-CHECK 029715cb7912: not a loosening
LOOSENING-CHECK 8651d3e0b47d: not a loosening
LOOSENING-CHECK 4d43d6ce2373: not a loosening
LOOSENING-CHECK 3c94523e2e60: not a loosening
LOOSENING-CHECK e60231dc4b5f: not a loosening
LOOSENING-CHECK 8632682e6fcc: not a loosening
LOOSENING-CHECK 352db7112988: not a loosening
LOOSENING-CHECK 0b831788de95: not a loosening
LOOSENING-CHECK 5d21ec0a80a1: not a loosening
LOOSENING-CHECK 32a708bcc6d8: not a loosening
LOOSENING-CHECK 611c928472e9: not a loosening
LOOSENING-CHECK 690467360d57: not a loosening
LOOSENING-CHECK 3ea5ffe2e258: not a loosening
LOOSENING-CHECK 8d8ed4130108: not a loosening
LOOSENING-CHECK 53ff4d812729: not a loosening
LOOSENING-CHECK 2b2db24fd3bd: not a loosening
LOOSENING-CHECK 2ebbadedd350: not a loosening
LOOSENING-CHECK 1e14aeb76b0d: not a loosening
LOOSENING-CHECK 00601de61451: not a loosening
LOOSENING-CHECK 5b44b0c6412d: not a loosening
LOOSENING-CHECK 4eebde43e199: not a loosening
LOOSENING-CHECK f2ec69452553: not a loosening
LOOSENING-CHECK dbc7d98a966a: not a loosening
LOOSENING-CHECK 6c09bcc0cbb0: not a loosening
LOOSENING-CHECK 91aa557fc1b6: not a loosening
LOOSENING-CHECK f1831576e421: not a loosening
LOOSENING-CHECK 90def6e58990: not a loosening
LOOSENING-CHECK 9ce3ad305472: not a loosening
LOOSENING-CHECK 386b38e7339c: not a loosening
LOOSENING-CHECK 184f829dfb68: not a loosening
LOOSENING-CHECK b829857d7833: not a loosening
LOOSENING-CHECK 6c924eba2c61: not a loosening
LOOSENING-CHECK 4e053f3e9039: not a loosening
LOOSENING-CHECK c5b5da3516fa: not a loosening
LOOSENING-CHECK 53763efe134c: not a loosening
LOOSENING-CHECK 201c4cf3d5ad: not a loosening
LOOSENING-CHECK 3b954ae862de: not a loosening
LOOSENING-CHECK 2299f01d0be2: not a loosening
LOOSENING-CHECK edc42864913f: not a loosening
LOOSENING-CHECK 18502b0cb46c: not a loosening
LOOSENING-CHECK 285dcb39a991: not a loosening
LOOSENING-CHECK bbd6b5997523: not a loosening
LOOSENING-CHECK 775350e6e9dd: not a loosening
LOOSENING-CHECK db90bfda0feb: not a loosening
LOOSENING-CHECK af36e0e9e679: not a loosening
LOOSENING-CHECK 3e70045dceef: not a loosening
LOOSENING-CHECK fa15df2a88a1: not a loosening
LOOSENING-CHECK 3912e39310c5: not a loosening
LOOSENING-CHECK d64f5b8ac91d: not a loosening
LOOSENING-CHECK cc58ecfff4a9: not a loosening
LOOSENING-CHECK bdb5ef1c16c8: not a loosening
LOOSENING-CHECK 5ef4a7079957: not a loosening
LOOSENING-CHECK f945b7a9b7fd: not a loosening
LOOSENING-CHECK 09a3680cb4be: not a loosening
LOOSENING-CHECK 6febe25aabe4: not a loosening
LOOSENING-CHECK 6f77197ba1ee: not a loosening
LOOSENING-CHECK b21181fae6a4: not a loosening
LOOSENING-CHECK d89dc989bdcb: not a loosening
LOOSENING-CHECK 9b2135f536f3: not a loosening
LOOSENING-CHECK 973daded425c: not a loosening
LOOSENING-CHECK 05b4bdd71cd3: not a loosening
LOOSENING-CHECK ecdb1d582daa: not a loosening

VERDICT: CONVERGED
