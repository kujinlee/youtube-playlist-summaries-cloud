Reviewed head: c25fbaa19f0e7b59f11356c724d7130ef48293fb

# backlog #811 S1 Task 7: round 3, Claude half (scoped)

Subject: `git diff 18e8c0c4..c25fbaa1`, which is the round-1 fold (09de1a9a) and the round-2 fold (c25fbaa1) of
`scripts/batch-ci.py`. That is the script asking the CI capacity gate (`scripts/ci-capacity.py`) for a start. All
probes ran outside the repository, under the session scratchpad:
- `r3t7-probe/` holds the probe scripts, a stub `gh` and a temp git repo for the REAL gate.
- `r3t7-clone/` is a `git clone` at c25fbaa1, used for the mutations.

No `gh` or remote was called, and nothing was committed.

**No BLOCKER.** The ten-word answer to each brief item:
1. Holds. Each distinct id is released once, on every path.
2. `rid` unbound at :1048 is unreachable.
3. The REAL gate leaks nothing on any of six paths.
4. Holds in behaviour, but "success never releases" is untested (M1).
5. All 13 mutations go red through their named case, and every anchor is unique.

## Findings

### M1 (MEDIUM, test gap, fix): no case asserts that a successful `plan --push` releases nothing
- **Where:** `scripts/batch-ci.py:1051`, the success path. The cases that should guard it are T7 row 1, row 11 and
  row 12 (`_e2e_body`, about :2372 to :2414). They count asks and pushes, never `--release` or `--bind`.
- **Evidence (input and output):** in the scratch clone, insert `_settle(run, root, out, "--release", rid)` just
  before `out(f"pushed {branch}: CI runs the FULL sweep. …")`. Run `python3 scripts/batch-ci.py --self-test`: **rc 0,
  210/210 passed**, so the mutant survives (`mut.py - extra1.json`).
- **Why it matters:** this is the regression the gate exists to prevent. A release straight after the push lets a
  concurrent ask be admitted before the batch's run shows up in `gh run list`, so CI goes over capacity. The code
  does not do this today (the `tail.py` probe, `admit, push ok`, shows calls `[ask, git push]` and no settle). Round
  2's coordinator line "never on success" was a behaviour observation; no case guards it.
- **Fix:**
  - Add `gated(cs, "--release")` and `gated(cs, "--bind")` to the `admitted` tuple of T7 row 12, expecting `[]` for
    each. Row 1 would also work.
  - Add a manifest entry, "plan releases after a successful push", that names that case.
  - Pin `scripts/batch-ci.py` to 130.

### L1 (LOW, fix or file): `plan` releases only on `CannotRun`
- **Where:** `scripts/batch-ci.py:1045-1050`. The handler is `except CannotRun:`, so a push interrupted by
  KeyboardInterrupt or OSError keeps its reservation until `RESERVATION_TTL_S` (600 s). `land` (:1225-1229) uses
  `finally`, whose comment reads "a STOP or a crash included". The two paths are asymmetric.
- **Evidence:** `tail.py` drives the verbatim source of `plan` from `undecided = None` to the end, with fakes:

  | Push raises | Result | Calls |
  |---|---|---|
  | KeyboardInterrupt | `KeyboardInterrupt` | `[ask, git push]`, no settle |
  | OSError | `OSError: git vanished` | `[ask, git push]`, no settle |
  | `CannotRun` (control) | `CannotRun` | `[ask, git push, settle --release rrrr…]` |

- **Why only LOW:** the leak is bounded at 600 s and errs conservative: other starts are refused, never wrongly
  admitted. Ctrl-C during a slow push is a realistic trigger.
- **Note on the other direction (informational, no fix asked):** a push that exits non-zero after the remote did
  accept the ref is released anyway. That leaves the gate under-counting until the run appears. It is inherent to
  releasing on failure and has a small window.
- **Fix:** mirror `land`. Use `try: push; pushed = True` with `finally: if rid and not pushed: release`, or widen the
  handler to `except BaseException:`.

### L2 (LOW, pre-existing, next to the fold): a failed batch push leaves the local `batch/…` branch
- **Where:** `scripts/batch-ci.py:1045-1050`. The refused and undecided paths run `git branch -D` (:1040-1041) "so a
  re-run in the same minute is not refused". The failed-push path re-raises without it.
- **Evidence:** in `tail.py`, `admit, push CannotRun` makes calls `[ask, git push, settle --release]` with no
  `branch -D`. `refused` and `ask CannotRun` both make `[ask, git branch -D]`.
- **Fix:** run `git branch -D` on the failed-push path too, or say in a comment why it is kept. The case
  "T7 fold R1-CL-M1" could assert `_fx(root, "branch", "--list", …) == ""`.

### Not a finding: pyright's "`rid` possibly unbound" at :1048
The value can come out of the `try` at :1036-1039 in three ways, and none reaches :1048 with `rid` unbound:
- **The assignment succeeds:** `rid` is bound.
- **`CannotRun`:** `admitted` is False and `undecided` is set, so the function re-raises at :1043.
- **Any other exception:** it propagates out of `plan` at :1037.

`admitted` is True only through the assignment. Two probes confirm this:
- `extra2.json` replaces the ask with `raise RuntimeError("probe-ask")`. The self-test reports `RAISED RuntimeError:
  probe-ask` and never NameError.
- `tail.py`, `ask RuntimeError`, gives `RuntimeError: boom` with calls `[ask]`.

Optional cleanup: `rid = None` before the `try` quiets the tool.

## Probe table

| # | Probe (input) | Observed output | Holds? |
|---|---|---|---|
| 1 | `_ask` fake, rc 0, the same id `c…` on two lines | CannotRun "printed 2 reservation ids"; releases `[[--release, c…]]` | yes, once |
| 1 | rc 0, ids `a…` and `b…` | CannotRun; releases a, then b, each once | yes |
| 1 | rc 0, ids a, b, a | CannotRun "printed 3"; releases a, b (each once, first-seen order) | yes |
| 1 | rc 0, one id | `(True, a…)`, no release | yes |
| 1 | rc 0, no id, no override line | CannotRun "printed 0"; no release | yes |
| 1 | rc 0, override line only | `(True, None)` | yes |
| 1 | rc 0, override line plus one id | `(True, a…)` | yes (the id is kept) |
| 1 | rc 0, override line plus 2 ids | CannotRun; both released once | yes |
| 1 | rc 0, id printed on stderr only | `(True, a…)` | yes |
| 1 | rc 0, upper-case id | CannotRun "printed 0" (the gate prints lower-case hex) | yes |
| 1 | rc 1, refusal that also prints an id | `(False, None)`, STOP, no release (the real gate writes nothing on a refusal, see 3) | yes |
| 1 | rc 1 `usage:`; rc 2 | CannotRun (caller bug); CannotRun (rc 2) | yes |
| 1 | `land`: a multi-id CannotRun | `_ask` at :1215 is outside `land`'s try/finally (:1225), so the only release is the one inside `_ask` | yes (code read) |
| 2 | ask raises RuntimeError (self-test mutant, and `tail.py`) | RuntimeError propagates; :1048 is never reached | unreachable |
| 3 | REAL gate subprocess, temp repo, stub `gh` `[]`: `--ask batch …` | rc 0; id `6c9f3b9f78e2f30e` returned; the state file holds exactly `[6c9f…]`; after `--release` it holds `[]` | yes |
| 3 | REAL gate, `gh` down, `ALLOW_CI_OVER_CAPACITY=1` | rc 0; `(True, None)`; the "no reservation was written" line is echoed; no state file | yes |
| 3 | REAL gate, `gh` down, no override | rc 2; CannotRun; no state file | yes |
| 3 | REAL gate, one in-progress `pull_request` CI run | rc 1; `(False, None)`; STOP with one prefix and one full stop; no state file | yes |
| 3 | REAL gate, `--run-id abc`; an unknown option | rc 1 `usage:`; CannotRun naming a batch-ci.py bug; no state file | yes |
| 4 | `tail.py`: admit, then push raises CannotRun | re-raised; exactly one `--release r…` | yes |
| 4 | `tail.py`: override admit (no id), push fails | re-raised; no release | yes |
| 4 | `tail.py`: admit, push succeeds | rc 0; no settle | yes in behaviour; **not guarded by a case (M1)** |
| 4 | `tail.py`: push KeyboardInterrupt or OSError | no release (L1) | LOW |

My first refusal probe used a `push`-event run on branch `x`, and the gate did not count it. That is by design:
`is_heavy` (ci-capacity.py:236) counts `push` only on `batch/` branches. The `pull_request` probe above is the valid
one.

## Mutations (item 5), applied by hand in the scratch clone at c25fbaa1

I diffed the manifest against e2dd5a2d (120 entries then, 129 now). The 13 new or changed entries are #106, #113,
#115, #118 and #120 to #128. Each anchor occurred exactly once in the file. Every mutant went red through its named
case, and each named case appeared exactly once in the `[FAIL]` list. The harness requires exactly one match per
named case and allows other reds (`check-plan-code.py` around :3533-3555).

| # | Mutation | Named case red (exactly once) | Other reds |
|---|---|---|---|
| 106 | the batch push no longer asks | yes | 13 (every batch-gate case) |
| 113 | a land with no refresh releases nothing | yes | 1 (row 7 STOPS) |
| 115 | the printed id is dropped | yes | 5 |
| 118 | `--status` replaces `--ask batch` | yes | 14 |
| 120 | a usage error reads as a STOP | yes | 0 |
| 121 | the STOP keeps the `CI capacity:` prefix | yes | 1 (REAL-gate L2 case) |
| 122 | the STOP keeps the full stop | yes | 1 (REAL-gate L2 case) |
| 123 | no id and no override line is admitted | yes | 0 |
| 124 | the override line in another wording | yes | 0 |
| 125 | two ids admit, taking the last | yes | 1 (R2-CX-B1) |
| 126 | two ids refused, none released | yes | 1 (R2-CX-B1) |
| 127 (r2) | a duplicated id released once per line | yes | 0 |
| 128 | a failed push keeps its reservation | yes | 0 |
| probe | **release after a successful push** | none: **survives, 210/210** | M1 |

- **Pin:** `expected_mutations.py` gives `"scripts/batch-ci.py": 129`, and the manifest has 129 entries. They agree.
- **Anchors:** every anchor across all 113 list manifests in `scripts/mutations/*.json` (7,834 anchors) occurs
  exactly once in its file at c25fbaa1.
- **Clone:** the scratch clone's `git status` was clean after every run.

## Commands and rc (run in the review worktree at c25fbaa1)

| Command | rc | Output |
|---|---|---|
| `python3 scripts/batch-ci.py --self-test` | 0 | 210/210 self-test cases passed (80 s) |
| `python3 scripts/ci-capacity.py --self-test` | 0 | 681/681 self-test cases passed |
| `python3 scripts/check-selftest-counts.py --only scripts/batch-ci.py` | 0 | 1 of 102 pinned suites verified (batch-ci.py) |
| `python3 scripts/check-fixture-variation.py` | 0 | fixture variation OK (2,939 parameters across 119 files) |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS. Schedule: 7,670 s of 7,680 s (0% to spare). Other: 3,865 s of 4,080 s. 62 shards, worst shard 1,809 s |

## NOT RUN
- **The full mutation sweep (`check-plan-code.py --mutate`):** only the 13 entries in scope and three probe mutants
  were run, by hand.
- **The `land` multi-id path end to end:** single-release is established by reading the code at :1215 against
  :1225, not by a probe.
- **pyright:** not re-run. The "possibly unbound" report was taken from the brief and checked by probe.
- **Integration and e2e suites:** not relevant to this script.

VERDICT: NOT CONVERGED
