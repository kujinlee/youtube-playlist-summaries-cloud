Reviewed head: a77d33e500598479faba3fa3c2eee987af3a9329

# Claude review, round 1: backlog #869 (check-selftest-counts, the node half)

Subject: `git diff origin/master...HEAD` on branch `fix-869-selftest-counts`, in `scripts/check-selftest-counts.py`,
`scripts/mutations/check-selftest-counts.json` and the pin in `scripts/mutations/expected_mutations.py`.
Mandate: try to show that the gate reports a pass for a suite it did not run, or calls a healthy suite red.

All fixtures were built outside the repo under `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev869/`:
- `clone/` is a fresh `git clone` checked out at a77d33e5, with no `node_modules`;
- `ctl/` is a copy of the worktree's `scripts/`, where the self-test passes 68/68;
- `mutN/`, `mutR/`, `mutJ/` are mutated copies of `ctl/`;
- `master/` holds origin/master's script with HEAD's self-test spliced in.

## Requested runs

| Run | Result |
|---|---|
| `python3 scripts/check-selftest-counts.py --self-test` (worktree) | **68/68 passed**, rc 0, 6.3 s |
| `python3 scripts/check-selftest-counts.py --only scripts/check-selftest-counts.py` (worktree) | `1 of 102 pinned suite(s) verified … check-selftest-counts.py`, rc 0 |
| Full run in `clone/` (no `node_modules`) | rc **2**. The five NODE_SUITES are listed by name as NOT RUN / NOT CHECKED. One red: `check-usage-pace.py` (see the note below) |
| `--only build-shipped-corpus.py transcript_browser.py` in `clone/` | rc **2**. Both are NOT RUN by name, and nothing is reported as passing |

**Control, literal.** origin/master's script with HEAD's self-test body: `TypeError: audit() got an unexpected keyword argument 'node_suites'`. That is red, but it tells us nothing.

**Control, semantic.** This is mutation 1, where `node_half` never skips, which is master's behaviour: **65/68**.
- `⭐ node_modules ABSENT …` fails with got `(['n.py: --self-test exited 1 — its own cases are red …'], [] …`.
- `…whole run still exits 2` fails with got 1, want 2.
- `…Python half keeps its verdict` fails with got `(['n.py','p.py'], [])`.

The new cases do go red against the old behaviour.

**Hand-applied mutations.** I applied 4 of the 5, plus the retargeted `--jobs` anchor.

| Mutation | Self-test | The `expect` cases went red? |
|---|---|---|
| 1. `if True:` (never skip) | 65/68 | yes |
| 3. `cannot.extend(not_run)` → `pass` | 65/68: got `([], [], False, ['p.py'])`, rc got 0 | yes |
| 4. Python half dropped (`return ([],`) | 62/68 | yes |
| 5. `node_suites=frozenset()` in `main` | 67/68 | yes |
| `--jobs` anchor (retargeted to `…only, jobs,\n`) | 67/68: `main passes --jobs` got `(0,[1])` | yes |

All 40 manifest anchors resolve exactly once against HEAD's script, which matches the pin of 40.

## Findings

### R1-CL-M1 (MEDIUM): an empty or partial `node_modules` brings back the false red that #869 fixed

`scripts/check-selftest-counts.py:635`: `if (root / "node_modules").is_dir(): return names, []`

The test is whether a directory exists, not whether the packages the suites need are in it. So a `node_modules` that is empty, partial (an interrupted `npm ci`), or holds only a tool cache passes the test. All five node suites then run and read RED, which is the exact accusation of healthy suites that backlog #869 set out to remove. The STATED BOUND at `:622-623` names only an unlisted new suite and a missing node binary. It does not name this case.

**Fixture 1.** In `clone/`, run `mkdir node_modules`, then `python3 scripts/check-selftest-counts.py --only build-shipped-corpus.py > ../empty.out 2>&1; echo rc=$?`. Output:
```
declared self-test counts disagree with what the suites printed:
  ✗ build-shipped-corpus.py: --self-test exited 1 — its own cases are red, so its declared count proves nothing. Fix the suite first.
rc=1
```
The same run with `transcript_browser.py` added reports both suites as `✗ … exited 1`. With `node_modules` absent, the same command gives rc 2 / NOT RUN, which is correct.

**Fixture 2.** I called `node_half` directly, imported from `ctl/`:

| `root/node_modules` is | Node suite runs? |
|---|---|
| absent | no (NOT RUN) |
| an empty dir | **yes, and goes red** |
| `typescript/` only, no `markdown-it` | **yes, and goes red** |
| a symlink to a real dir | yes (correct) |
| a dangling symlink | no (NOT RUN) |
| a regular FILE | no (NOT RUN) |
| present only in a parent dir | no (NOT RUN, conservative) |

The result is loud (rc 1), never a pass, but it is the same false red. **Fix:** probe for the packages the suites actually load, not for the directory. The same packages are already listed in `check-plan-code.py`'s staging allow-list, `:488-511`: `node_modules/typescript`, `node_modules/markdown-it`, `node_modules/jsdom`. A cheaper alternative is to add this case to the stated bound.

### R1-CL-L1 (LOW): no case pins the new `report()` line, and it can state something false

`scripts/check-selftest-counts.py:791-792`: `if not problems: print("every suite that ran agrees with its declared count — but not every suite ran:")`

**Mutation.** I changed `if not problems:` to `if True:` in `mutR/`. Result: **68/68 still pass.** The line now prints even when a suite is red, and no case notices. The behaviour the prompt asked about (*could it print when a suite was red?*) is therefore guarded only by the code, not by any case. The rc is unaffected.

The wording is also false in two reachable states:
- **When nothing ran at all.** In `clone/`, `--only build-shipped-corpus.py transcript_browser.py` prints `every suite that ran agrees with its declared count — but not every suite ran:` while **zero** suites ran. That is a vacuous agreement claim.
- **When a suite ran but its count could not be read.** A timeout, a signal, or no parseable line all land in `cannot` without being in `problems`. The suite *ran*, yet the line says every suite that ran agrees.

The line also goes to stdout while the CANNOT RUN list goes to stderr, so a reader who captures only stdout sees the agreement claim and nothing else.

**Fix:** count what actually ran, and pin it with a case. For example, print `N suite(s) ran and agree; M NOT RUN`, or print nothing when N = 0. Add a case asserting the line is absent when `problems` is non-empty.

### R1-CL-L2 (LOW): NODE_SUITES is hand-kept, and the only check on it is membership in POPULATION

`scripts/check-selftest-counts.py:624-630` defines the set, and `:1179` is the only case that checks it: `NODE_SUITES - POPULATION == []`. Nothing derives the set, and nothing checks whether a listed suite still needs node.

**Measured today:** the full run in `clone/` (no `node_modules`) produced no red from any node-related suite outside the set. That includes `page_chrome.py`, `explainer-serve.py`, `gen-features-page.py`, `brief-compose.py` and `check-page-links.py`, which shell out to the `node` binary but do not need `node_modules`. So the set matches reality today.

Drift in either direction stays loud:
- an unlisted new node suite goes red (rc 1), which is the stated bound;
- a listed suite that stops needing node stays NOT RUN (rc 2) in every fresh clone, indefinitely.

Neither direction is a silent pass. This is filed as a note for the fold; it is not a blocker.

## Not a finding: `check-usage-pace.py` red in the full run

The node-less full run in `clone/` reported `✗ check-usage-pace.py: --self-test exited 1`. Run alone in the same clone it passes:
- `python3 scripts/check-usage-pace.py --self-test` gives 446/446;
- `--only check-usage-pace.py` gives rc 0.

It does not touch node, so this is either a flake under concurrent load or a time-dependent case. It is unrelated to this diff. Worth a backlog row if it recurs.

## Checked and held

- **cwd versus repo root.** `ROOT = Path(__file__).resolve().parent.parent` (`:114`), so the probe ignores the cwd. In a worktree, the `node_modules` symlink is followed by `is_dir()`, as the symlink row above shows.
- **rc precedence, red plus NOT RUN.** `report` returns 2 and still prints the red list. In the full run, `check-usage-pace.py` was printed as ✗ and the run exited rc 2. This is unchanged from PR #487's rule.
- **`--only <node suite>` without `node_modules`.** rc 2, the suites are NOT RUN by name, and the success summary is never reached.
- **CI.** `ci.yml:387` runs `npm ci` in the same `verify` job before `:826` runs the full check, so the node half runs there.

## NOT checked

- Running the mutation harness itself (`check-plan-code.py --mutate`). I hand-applied 4 of 5 mutations plus the `--jobs` anchor instead.
- A missing `node` binary with `node_modules` present. That is a stated bound.
- Whether `check-usage-pace.py`'s red is reproducible under load.
- Codex's half.

VERDICT: NOT CONVERGED
