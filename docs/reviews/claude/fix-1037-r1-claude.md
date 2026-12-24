Reviewed head: 168573c15ca5a085b442eb7fbc72c3e17af0f4c6

# fix-1037 — round 1, Claude half

Subject: backlog #1037. `scripts/sweep-red-alert.py`, run outside CI, read its empty `SWEEP` as a red and commented on
a real issue. Range: `origin/master..168573c15` (one commit).

Every probe of `main` ran with a fake `gh` first on PATH, checked with `shutil.which` before the first call. Every
mutation and every `ci.yml` edit was made on a `git archive` copy outside the repository, with a control of 54/54
before and after.

## Findings

### CL-1 — MINOR — a whitespace-only EVENT, SHA or RUN_URL still files a real issue
`scripts/sweep-red-alert.py:216` (`if not value`)

- Input: `EVENT=' ' SHA=' ' RUN_URL=' ' SWEEP=failure`, with valid records in `RECORD_DIR`.
- What happens: exit 0 and six `gh` calls, two of them `issue create`. Each of the three alone does the same. A
  whitespace `SWEEP` is refused, by the allow-list.
- What should happen: refused like an empty value. The issue would carry no commit or run, which is the reported defect.
- Bound: it needs a caller who sets `SWEEP` to a valid word, so this is not the accident that was reported.
- Fix: `if not value.strip()`, and one case with a blank value. The suite stays 54/54 with that edit, so nothing pins
  today's behaviour.

### CL-2 — MINOR — the exit code 2 and the allow-list's upper bound are claimed and not pinned
`scripts/sweep-red-alert.py:222`, `:61`; the cases at `:605-622`

- Mutations tried, all SURVIVE at 54/54: `return 2` -> `return 1`; the line printed to stdout instead of stderr;
  `"neutral"` added to `SWEEP_RESULTS`.
- Why: `refused()` returns `rc != 0`, and the unknown-word case tries only `timed_out`.
- What should happen: the docstring says `CANNOT RUN (exit 2)`. Exit 1 is also what an uncaught exception gives, so
  the suite cannot tell a refusal from a crash after the line is printed.
- Fix: have `refused()` return `rc` and expect 2, and do the same in the unknown-SWEEP case. The other two survivors
  need no case.

### CL-3 — MINOR — the `ci.yml` case reads the `env:` text, not whether the value can be set
`scripts/sweep-red-alert.py:475-480`

- Input: `needs: mutation-sweep` deleted from `mutation-sweep-complete`, or pointed at `verify`. By GitHub's rules
  `needs.mutation-sweep.result` is then empty (from its documentation, not run on GitHub).
- What happens: the case passes, 54/54. `main` would then refuse with SWEEP empty. Before this change the same break
  filed an issue saying the sweep reported `''`.
- Bound, and why this is not MAJOR: the aggregate step compares the same value with `success` and exits 1, so the pull
  request that broke `needs:` would be red in its own CI.
- Also passes while changed: `env:` renamed `with:`, and RUN_URL cut to the server URL alone.
- Fails on a harmless edit: `${{github.sha}}` without inner spaces, and a quoted `"${{ github.sha }}"`. Both fail
  loudly, which is the safe direction.
- Fix: also assert that the job holding the step has `needs: mutation-sweep`. At minimum, narrow the comment at `:475`
  to "a variable this `env:` block drops or renames".

### CL-4 — NIT — "OUTSIDE CI IT REFUSES" says more than the code does
`scripts/sweep-red-alert.py:39`

- Input: any shell with the four values set, for example `EVENT=nonsense`, or `RECORD_DIR` unset.
- What happens: it reaches `gh`. With `RECORD_DIR` unset it opens the issue first and then exits 1.
- `main` never tests for CI; it tests for missing values. The rest of the sentence is accurate, only the heading is not.
- Fix: head it "WITH A VALUE MISSING IT REFUSES". If a refusal outside CI is really wanted, it needs a CI signal such as
  `GITHUB_ACTIONS`, which is a wider change than this row asks for.

### CL-5 — NIT — the row this commit cites is not in `docs/backlog.md`
No line of `docs/backlog.md` holds `1037`, at this head or on `origin/master`; the last row is 1020. The code, the
manifest and the growth row all cite it. Fix: add the row in this pull request, or confirm that another branch lands it.

## Held

- **CI behaviour is unchanged for every value the step can pass.** Old and new scripts were run over 36 combinations:
  EVENT schedule, push, pull_request; the four job results; `RECORD_DIR` valid, missing, unset. Exit code, stdout, last
  stderr line and the `gh` calls (first two words of each) were identical in all 36.
- **No event passes an empty value.** `ci.yml` is triggered only by `pull_request`, `push` and `schedule`. A master push
  skips the job, and a `batch/**` push skips the step. `needs:` names `mutation-sweep`, whose result is one of four
  words, and the other three are GitHub context values that are always set.
- **The reported defect is fixed.** With none of the four set: exit 2, one CANNOT RUN line, no `gh` call. The old script
  made three `gh` calls on the same input.
- **Other refusals, each with no `gh` call:** SWEEP empty, blank or `Failure`; SHA empty. `EVENT=pull_request` alone
  raises on `RECORD_DIR`, as before.
- **All 9 new mutations die,** each `expect` matching exactly one red case. Five of them redden other cases as well,
  which the harness allows.
- **Dropping `success` or `failure` from `SWEEP_RESULTS` is red** through the older cases, so leaving those two out of
  the manifest loses nothing.
- **The numbers are right:** 54 cases (42 + 12), 46 mutations (37 + 9), 1.807 s per mutation in `sweep-costs.json`.
  `check-sweep-growth.py` predicts 16.3 s against the 17 s allowed.
- **Gates run and green:** `--self-test` 54/54, `check-plan-code.py --anchors .`, `check-sweep-growth.py`,
  `check-fixture-variation.py`, `check-ratchet-contract.py`, `check-docs.py`.

## Not checked

- `check-selftest-counts.py`: it passed 120 s and was stopped, so it is NOT RUN.
- The full `--mutate` run (excluded by the brief), and any real GitHub Actions run.

No finding is a BLOCKER or a MAJOR: the three claims hold for every input CI can produce and for the reported one.

VERDICT: CONVERGED
