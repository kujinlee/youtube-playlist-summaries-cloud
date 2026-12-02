Reviewed head: 989c4a7f9408112ac924ee77c7c9aa7ac1568458

# PR #673 — explain wave 1 S5 (plan Task 6): `--closure --subset` gate — round 1, Claude half

Scope: `git diff origin/master...HEAD` (origin/master 4d2f76f8), against plan
`docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` Task 6. Every experiment ran in `git archive HEAD`
copies under the scratchpad (`r673/c`, `c2`, `c3`, `c4`); nothing in the worktree was edited except this file.

## Verdict in one line

The gate fires for every incompleteness I could construct that its reader can see, rc 2 is never read as a pass,
all four new mutations die by the case their `expect` names, and the pins and anchors are consistent. Two Low
findings, neither blocking.

## Findings

| # | Severity | Where | Finding |
|---|---|---|---|
| L1 | Low | `scripts/check-shipping-sets.py:1469-1470` (`subset_closure_main`'s print) | The subset run drops the `unresolved: … listed, not checked` lines and the hand-off tally that `closure_main` prints. A load the reader cannot resolve is therefore invisible in the subset step's output. |
| L2 | Low (not from this diff; the reader) | `scripts/check-shipping-sets.py` `closure_edges` → `python_loads` | A real load of a package file outside the subset, written as `exec(open(os.path.join(os.path.dirname(__file__), "goal-tree.py")).read())`, prints `0 gaps`, rc 0, in the subset run **and** in the whole-package run. |

### L1 — the subset run hides unresolved loads

Scenario (copy `c`): append `importlib.import_module(name)` to `scripts/explainer-serve.py`.
`--closure … --subset explain-wave-1` prints only `0 gaps` (rc 0). The whole-package run over the same tree
lists the reader's unresolved loads as `comprehensibility: unresolved: <file>:<line> — … listed, not checked`.
The gate's rc is no weaker than the whole-package run, because unresolved loads are never gaps in either.
What changes is what a reader sees: the subset step's green `0 gaps` does not say that some loads were never
judged. Fix: print the same `unresolved:` lines, prefixed with the subset name, before the tally. This does not
change the rc. If you do not fix it, state the omission in the handler's docstring.

### L2 — a real `open`+`exec` load is not an edge

Scenario (copy `c`): append `exec(open(os.path.join(os.path.dirname(__file__), "goal-tree.py")).read())` to
`scripts/explainer-serve.py`. The subset run prints `0 gaps` and rc 0, although the server now loads
`scripts/goal-tree.py`, which the subset does not carry. This is a limit of the existing reader
(`python_loads`), and the whole-package closure shares it, so this PR did not introduce it. I report it because
the brief asked for a tree that should be red and is green. The forms the plan names are caught, each with rc 1
naming the gap: `with_name("goal-tree.py")` (behaviour 2), `runpy.run_path(...)`, `spec_from_file_location`
with a concatenated name, `subprocess.run([sys.executable, "scripts/goal-tree.py"])`, and `import bounded_read`.
`import goal_tree` and `importlib.import_module("goal_tree")` also print `0 gaps`, correctly, because no module
of that name exists. File L2 against the reader. It does not need a fold here.

## Refutation attempts that held

- **Missing or omitted file:**
  - Removing `fixture-git` from the map's subset gives rc 1, `explain-wave-1: gap: scripts/fixture_git.py`.
  - Re-pointing the declaration's `explainer-serve` component at `page_markup.py` gives rc 1, a gap on
    `scripts/explainer-serve.py`.
  - A `SKILL.md` that gains ``Run `python3 scripts/goal-tree.py` `` gives rc 1, a gap on goal-tree.
- **Declaration lacks a subset component:** rc 2 `CANNOT RUN`. This is the self-test case, and the fetch case
  makes both targets NOT RUN naming `brief-compose`.
- **No subset, an empty subset, or an unknown subset:**
  - With no subset, or an empty one, `load_map` REFUSES: rc 1, no gap line. `subset_closed_rule` requires
    `lines == ["0 gaps"]`, so a refusal is NOT MET and the CI step goes red.
  - An unknown subset is rc 2.
- **NOT RUN:**
  - `subset_fetch` raises `NotRun` on rc 2.
  - A fetch that crashes is caught at `check-explain-wave1.py:579` and read as NOT RUN.
  - A required target that is NOT RUN makes `--run` rc 2 (behaviour 15). The CI `run:` steps are plain bash, so
    that rc fails the job.
- **Subset narrowing:** the subset's member list is pinned by a literal in the shipping-sets self-test (the
  `explain-wave-1` case), so the set cannot shrink quietly.
- **Argv routing:**
  - `--closure S M --subset` (no name) is a usage error, rc 2.
  - So is a second `--subset`.
  - `--closure S --subset --subset` gives rc 2, an unknown subset.
  - Whole-package `--closure` keeps its own route.
- **`--require` (12 of 17):**
  - Four left-out targets are named in the PR body as S4's (PR #671): `closure-generator`, `closure-runner`,
    `generator-suite-without-hook`, `hook-suite-without-hook`. PR #671's own diff adds exactly those four to the
    same line.
  - `server-suite-wave1-only` is Task 9's, as the plan says.
  - At HEAD the four are NOT MET, NOT MET, NOT MET and NOT RUN. The ratchet therefore protects the merge order:
    if a conflict resolution keeps S5's line after S4 lands, those four are MET-but-unrequired, and the step
    exits rc 1 with `— add it to --require`.
  - The deferral is written only in the PR body, not in a `ci.yml` comment. That is acceptable, because the
    ratchet enforces it.
- **CI wiring:**
  - Both steps are in job `verify`.
  - That job runs on every `pull_request` to master, with no path filter and no `if:`.
  - The diff adds no `pull_request` or `github.event_name` line, so `ACCOUNTED_MENTIONS` is not affected.
- **Fixture variation:**
  - The CANNOT RUN case calls `fetch_subset_closed` and `fetch_subset_fires` over `s_lacks`, a second source
    whose declaration lacks `brief-compose`.
  - The other cases call both fetches over `s_src`.
  - So each fetch's `ctx.src` really varies, and the declaration it reads varies with it.
  - `check-fixture-variation.py` rc 0. Its ⭐ "now varies" lines name other scripts, not these.

## Mutations — killed by hand (`check-plan-code.parse_fail_names` on the suite output)

| Manifest entry | Anchor count | Suite | `expect` among the failing names |
|---|---|---|---|
| wave1: subset-gate-fires accepts any rc 1 | 1 | 86/88 | yes |
| sets: subset judged against the whole package's declaration | 1 | 170/211 | yes |
| sets: subset name dropped from the gap line | 1 | 170/211 | yes |
| sets: rc 1 at zero gaps | 1 | 170/211 | yes |
| sets: `--closure is not routed` (re-bound) | 1 | 150/211 | yes |

- ⚠ **Bound on the four shipping-sets rows:** they ran in copies without `node_modules`. The baseline in such a
  copy fails about 41 whole-package cases, because decision 5's quote check is CANNOT RUN there. That is why
  the suite reads 170/211.
- The `expect` cases are subset cases, and they do not use decision 5. In copy `c2` without `node_modules`,
  the subset CLI gave the correct output for behaviours 1, 2 and 5. So their failure under the mutation comes
  from the mutation. The clean baseline, in copy `c` with `node_modules`, is 211/211.
- Every anchor in both manifests matches exactly once: 227 entries and 19 entries, 0 not matched exactly once.
- `EXPECTED_MUTATIONS` pins 227 and 19, which equals the entry counts.
- The re-bound `a CANNOT RUN closure is rc 0` anchor was counted and matches once. It was not killed by hand.

## Commands and rc

| Command | Where | rc |
|---|---|---|
| `check-shipping-sets.py --self-test` | copy `c` (first run, while I edited the server in the same copy: 210/211, the edge pin; my interference, discarded) | 1 |
| `check-shipping-sets.py --self-test` | copy `c`, clean | 0 (211/211) |
| `check-explain-wave1.py --self-test` | copy `c2` | 0 (88/88) |
| `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-1` (the CI step) | copy `c` | 0 (`0 gaps`) |
| `check-explain-wave1.py --run --require <the CI list of 12>` | copy `c2` | 0 (12 met, 4 not met, 1 not run; all required MET) |
| `check-explain-wave1.py --run --only subset-gate-closed,subset-gate-fires` | copy `c2` | 1 (the ratchet's "add it to --require" under `--only`, as designed; both MET) |
| `check-sweep-growth.py --base origin/master` | worktree (read-only) | 0 (growth 85.4 s, allowance 86 s) |
| `check-fixture-variation.py` | copy `c2` | 0 |
| ad-hoc subset runs (L1, L2 and the refutations above) | copies `c`, `c2` | as stated |
| mutation kills (`mutkill.py`) | copies `c`, `c3`, `c4` | 0 (each mutation killed by its `expect`) |

VERDICT: CONVERGED
