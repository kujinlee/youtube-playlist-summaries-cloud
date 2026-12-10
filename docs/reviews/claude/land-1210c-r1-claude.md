Reviewed head: b25867e08ea6aa310d61a60c875786233f78cf04

# land-1210c, round 1, Claude half

Subject: the joined tree, `git diff origin/land-1210b...HEAD` first, then `f80fc68e...HEAD`. No High and no Medium
finding, no BLOCKER. Three Low findings; joining caused one of them.

## Findings

### CL1-L1 (Low, not a BLOCKER): one defect is filed in two open backlog rows

- **Where:** `docs/backlog.md:888` (backlog #910), `:890` (#912), `:899` (#921), `:900` (#922).
- **Input:** the joined `docs/backlog.md`, read row by row.
- **What happens:** backlog #910 and #921 both file CL6-M1 and CL6-L1 (the relative `--work-tree`, and letter case).
  Backlog #922 files CL6-M2 and CL6-L2, which #912 already holds. Both rows of each pair are open, so the count of open
  rows is too high and closing one leaves the other. Backlog #910, #911 and #912 also say the code is "on the unmerged
  branch `fix-790-anchors-only`", and #910 says its landing "waits on the owner's answer". This branch holds that code
  and the answer, so both statements are false once it lands.
- **Should happen:** one open row per defect, with text that is true on master.
- **Base:** master has no such pair. **Caused by joining:** yes; the two sets of rows came from different branches.
- **Fix:** close one row of each pair as a duplicate that names the other, keeping #912's CL4-L2 and X5-L1, and correct
  the stale sentences in #910 to #912.

### CL1-L2 (Low, not a BLOCKER): deleting a remote branch is refused while the working tree has an unbound anchor

- **Where:** `.githooks/pre-push:63`.
- **Input (run):** a scratch clone with the hook installed and a local bare remote; break one anchor in the working
  tree, then delete a branch on the remote.
- **What happens:** rc 1, REFUSED for the anchors. No commit is sent, so there is nothing for the check to protect.
  With clean anchors the same deletion passes.
- **Should happen:** a deletion does not depend on the anchors, or the hook states this as a bound.
- **Base:** master's hook has no anchors step. **Caused by joining:** no, it comes from `fix-790-anchors-only`. It fails
  closed.
- **Fix:** skip the step when every line on stdin has an all-zero local sha, or state the bound in the hook's header.

### CL1-L3 (Low, not a BLOCKER): a world with an installed distribution in its root now passes the boundary check

- **Where:** `scripts/mkt_isolate.py:420`, `_python_leaks`.
- **Input (run):** `build_world(t/"w", ["python3"])`, then `foo-1.dist-info/METADATA` (`Name: foo`) in the world's root,
  then `run_isolated` of a `python3 -c` that lists the distributions it can import.
- **What happens:**

  | Tree | cwd = root | cwd = home | `preflight(w, 23999)` |
  |---|---|---|---|
  | master f80fc68e | refused: "installed distributions are importable in the world: foo" | refused, same text | the same reason |
  | HEAD | ran, rc 0, printed `['foo']` | ran, rc 0, printed `[]` | `[]` |

  HEAD runs its probe in `hook` and master ran it in the root. Python puts the cwd on `sys.path` for `-c`, so HEAD's
  probe cannot see what a program run from the root can import. The docstring still says "every installed distribution".
- **Should happen:** the refusal stays, or the docstring says the cwd's own distributions are not measured.
- **Base:** master refuses it. **Caused by joining:** no, it comes from `explain-w2-seam`, whose round 4 moved the probe
  so that a subject's own `email.py` in the root does not run inside it (the docstring says so). That reason is sound;
  this is its side effect.
- **Reach (from reading):** the two callers outside the module do not run from the root: `check-explain-wave1.py:1132`
  uses its `repo` directory and `mkt_stage.py:1789` uses `home`. I found no false green in either.
- **Fix:** also refuse a `*.dist-info` or `*.egg-info` name directly in the root, by listing it and not by importing, or
  state the bound.

## What I tried that held

**(a) Hunks.** For every touched file, HEAD's lines as a multiset equal master's plus each branch's own change, except
the landing branch's own edits (`2c1c76715`, `1a0aa4e98`). No conflict marker. A multiset does not see order, so I read
the order in the joined hunks of `ci.yml`, `check-merge-ready.py`, `check-shipping-sets.py`,
`check-fixture-variation.py` and the expected mutation counts.

**(b) Ledgers.** `docs/backlog.md`: 881 numbered rows, no duplicate number, none lost, highest 931. The decision log has
486 rows and `sweep-growth.jsonl` 191; every row parses, no line is doubled, and master's rows are an exact prefix.

**(c) One branch against another.** The gates, pins, counts and prices under "What I ran" hold on the joined tree. The
sweep fits with little room: schedule 7719 s of 7980 s (3%), other 3889 s of 4080 s (5%).

**(d) The hook,** in a scratch clone with a local bare remote.
- Allowed: an ordinary push, a second one, one from a subdirectory, tags, deletions, nothing to send, a worktree at
  f80fc68e whose own `check-plan-code.py` has no `--anchors`, `git -C`, and absolute `--git-dir`/`--work-tree` from `/`.
- Refused: main's `--git-dir` inside another worktree; a broken anchor, committed or not, in main or in the old
  worktree, also with `ALLOW_PLAN_LEAK=1`; an orphan branch with no manifests; manifests whose targets are missing.
- A broken commit pushed by name from a clean worktree passes. That is the hook's stated bound.
- A passing push took 2.4 to 5.8 s on a busy machine, against 0.8 to 0.9 s without the anchors step.
- `--anchors` over the other worktrees of this clone (read only) gave rc 0 except in `fix-836-batch-ci-lows`,
  `fix-877-components-json`, `fix-849-stalled-dirty` and `fix-869-selftest-counts`. I did not look into those four;
  pushes from them would be refused while that holds.

**The two explainer-serve answers marked `finding` below are not new review findings.** Driven with a fake clock, a
first try that pauses 6 s followed by our server's token gives None after one try on master and the token after two on
HEAD. A listener that never answers gives None after 4 tries and 5.0 s on both. The change is what backlog #914 asked
for, and `docs/reviews/coordinator/fix-878-serve-flake-r3-coordinator.md` settles it.

## What I ran

- Self-tests, all rc 0: check-page-types 64, check-plan-code 658, check-publishability 190, check-stalled-work 346,
  mkt_isolate 102, check-merge-ready 464, goal-tree 777, brief-compose 313, regen-pages 133, check-explain-wave1 176,
  check-selftest-counts 87, check-shipping-sets 241 (it holds the 418 pin), check-fixture-variation, and
  explainer-serve (I did not see its own pass count; the wave-1 run below reports 534/534 for its wave-1-only copy).
- Gates, rc 0: check-page-types against f80fc68e and origin/land-1210b, check-sweep-growth (allowance 8449 s from 31
  rows), check-docs, check-fixture-variation, check-ratchet-contract (75 guards), `sweep-costs.py --fit` (8668 mutations,
  80 shards), check-shipping-sets `--map`, `--closure` and the explain-wave-1 subset (0 gaps each), check-publishability
  (43 components scanned), check-reference-namespace, check-doc-citations, check-python-pin, check-anchors,
  check-backlog-closure (it warns about 13 rows), check-ask-store (no `--base`).
- The wave-1 ratchet step of `ci.yml:1005`: rc 0, 18 met, 0 not met, 0 not run, 158 s.
- check-inventory: rc 3, the D1 checkpoint, which `ci.yml` treats as a warning.
- check-review-rounds: rc 1, only because this half was not filed yet.
- `check-explain-wave1.py --acceptance` with ports 0, 65536, -1, abc and 7391: rc 2 each, with the reason.
- Master against HEAD for `run_isolated`, `preflight` and `patient_identity`, as given above.

## Not run

- **check-guard-coverage: NOT RUN.** It sat for 10 minutes in its child, the live-schema check, with almost no CPU, and
  I stopped it. I did not find the cause. The branch changes nothing under `supabase/`.
- The mutation sweep, `check-selftest-counts.py --jobs 4` over all scripts, the Node unit suite, `tsc`, the schema
  gates, and the integration and e2e suites.
- check-page-types with `--built`, so the generated pages were not checked.
- `scripts/batch-ci.py` sending batch refs through the hook. From reading only (lines 1047 and 1350), it pushes from
  `root`, so the hook reads `root`'s working tree and not the batch's commits.
- The loosening answers come from reading master's and HEAD's code, except `b84f461b0ce6`, `a178456bcaec`,
  `2084ccd15b0d` and the port refusals, which I also ran.

## Loosening answers

LOOSENING-CHECK 69cbec3b63d0: not a loosening
LOOSENING-CHECK be9f7eea1822: not a loosening
LOOSENING-CHECK c121c404dc1d: not a loosening
LOOSENING-CHECK ca2995261953: not a loosening
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK fcb4a6237095: not a loosening
LOOSENING-CHECK 6622a7e963b7: not a loosening
LOOSENING-CHECK 67d8eefa80c1: not a loosening
LOOSENING-CHECK c5042e378922: not a loosening
LOOSENING-CHECK 935d7b887b81: not a loosening
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
LOOSENING-CHECK 168e2ea0850e: not a loosening
LOOSENING-CHECK 8b9a69e52a30: not a loosening
LOOSENING-CHECK a178456bcaec: finding: our own server, proven by its token, is accepted when it answers after a pause longer than the old 5 s deadline; master gave up (intended, backlog #914)
LOOSENING-CHECK 7b95b8aa2d37: not a loosening
LOOSENING-CHECK 2aa15d04fbc1: not a loosening
LOOSENING-CHECK 2084ccd15b0d: finding: our own server, proven by its token, is accepted when it answers after a pause longer than the old 5 s deadline; master gave up (intended, backlog #914)
LOOSENING-CHECK e91306cc57c5: not a loosening
LOOSENING-CHECK cc5153891081: not a loosening
LOOSENING-CHECK 899175edf2d9: not a loosening
LOOSENING-CHECK 720aff601057: not a loosening
LOOSENING-CHECK f5ec88cd3b25: not a loosening
LOOSENING-CHECK ca35bba72531: not a loosening
LOOSENING-CHECK 681cce7bebdd: not a loosening
LOOSENING-CHECK 05901d760727: not a loosening
LOOSENING-CHECK aeaf002f9311: not a loosening
LOOSENING-CHECK b656c159019c: not a loosening
LOOSENING-CHECK b6e291fe7751: not a loosening
LOOSENING-CHECK 34ac488aa891: not a loosening
LOOSENING-CHECK b7a5e5f3e167: not a loosening
LOOSENING-CHECK cd5fc684658e: not a loosening
LOOSENING-CHECK bff4bb2e719a: not a loosening
LOOSENING-CHECK 2e105314c1ac: not a loosening
LOOSENING-CHECK b84f461b0ce6: finding: a world whose root holds an installed distribution passes the boundary check; master refused it (CL1-L3)
LOOSENING-CHECK 9eed7ee6ee3d: not a loosening
LOOSENING-CHECK 674a7ce78708: not a loosening
LOOSENING-CHECK edc3c79675c3: not a loosening
LOOSENING-CHECK f8e6bf87b21a: not a loosening
LOOSENING-CHECK c30c45a5cd2a: not a loosening
LOOSENING-CHECK 75cb24487c5b: not a loosening
LOOSENING-CHECK b828a7d37a57: not a loosening
LOOSENING-CHECK 886f4e5efc85: not a loosening
LOOSENING-CHECK ac58c1c933d1: not a loosening
LOOSENING-CHECK d79a9d257dbd: not a loosening
LOOSENING-CHECK ed4b27352e99: not a loosening
LOOSENING-CHECK 1799fddf7180: not a loosening
LOOSENING-CHECK 40fbd120dfd2: not a loosening
LOOSENING-CHECK 3b063e4fa910: not a loosening

VERDICT: CONVERGED
