# explain-w2-t12 — round 3, Claude half (adversarial)

Subject: `git diff cf662cdb1 HEAD` at head `6d58ae602` (verified). Only `scripts/gen-backlog-page.py` changes: the two
in-process harnesses `_main_end_to_end` and `_main_with_data` now stub `_seed_names` so it returns None, and restore it.
Codex skipped this round because the halves alternate.

## Checked

- **(1) Coverage of the seed retry through the real `main`.** Behaviours 8, 9 and 10 plus both r1 CL-M1 cases run
  `_root_run`. That is a **child process running the real `main`** in a fresh world (`scripts/gen-backlog-page.py:5275-5370`),
  so it is not a lower function. The retry call site in `main` (`scripts/gen-backlog-page.py:5613`) is anchored by the manifest
  entry "the seed remedy is dropped" (`scripts/mutations/gen-backlog-page.json:1679`), which expects behaviour 8. The
  `_seed_names` catch is anchored by the r1 CL-M1 entry (`:1731`). The stub is installed only in the two in-process
  harnesses and never reaches `_root_run` children, so this coverage is untouched. No manifest entry whose `expect`
  names an affected case (`main RUN end to end…`, Task 10 behaviour 3 and its control, and the other `_main_with_data`
  cases) edits the compose or retry path: all 7 such entries edit data loading or `build`, and none of them depends on
  which arm runs. A hand mutation was not needed because a manifest anchor exists. `check-plan-code --anchors .`
  passes: 121 manifests, 9677 entries, rc 0.
- **(2) Restoring the stub.** `_main_end_to_end` saves `_seed_names` before `try` and restores it in `finally`
  (`:3367`, `:3398`). `_main_with_data` adds it to the `saved` dict, which `globals().update(saved)` restores in `finally`
  (`:4956`, `:4974`). An exception raised by `main` still runs the `finally`. Both harnesses are cached, so each runs at most
  once per key. I found no path where the stub leaks.
- **(3) The stub makes the no-tray assumption true, and for the right reason (MEASURED).** I added two probe cases
  asserting `"WITHOUT the Ask tray" in stdout`, one for each harness, to git-archive copies:
  - HEAD `6d58ae602`: both probes **ok**, suite rc 0, 75 s.
  - Parent `cf662cdb1`, without the stub: both probes **[FAIL]**, and they were the only failures, rc 1, 133 s.

  Before this fix, then, both harnesses were silently exercising the **tray** arm. This tree ships
  `.agents/skills/explain-topic/seed-page.html`, so the retry succeeded. That contradicts the HOME comment's own claim
  ("Redirected, it is always the no-Ask-tray arm"). The stub restores the arm the comment documents. It does not just
  speed the test by skipping work the test claims. The composer still runs once, for real, and refuses.
- **(4) Gates.**
  - `python3 scripts/gen-backlog-page.py --self-test`: **342/342 passed**, rc 0, 77 s wall time (run alongside two other
    suites).
  - `check-plan-code --anchors .`: rc 0.
  - `check-selftest-counts --jobs 4`: rc 0. 108 scripts declare a count, and every one was verified by running it.

## Findings

- **LOW-1: the "no-Ask-tray arm" claim is still not asserted by any case.** File:
  `scripts/gen-backlog-page.py:3375-3392` and `:4963`. Two comments carry the arm claim: the new stub comment and the HOME
  comment. Neither is enforced. The parent-commit probe proves the cost: since the Task 12 retry landed, both harnesses
  have taken the tray arm against their comments, and no case went red. The next change to `main`'s first-page logic
  could flip the arm again silently, for example a retry that no longer reads `_seed_names`, or a composer that stops
  refusing on an empty HOME. Fix: add one case, `"WITHOUT the Ask tray" in _main_end_to_end()[0]`. It costs nothing
  because the harness is cached, it would have been red before this fix, and it makes the comment a checked statement.
  Verified (by the probe). This does not block, because no case loses coverage it had.
- **LOW-2 (pre-existing, not introduced by this diff): the arm can still depend on the environment.** File:
  `scripts/gen-backlog-page.py:3392` and `:4965`. Both harnesses redirect HOME but leave `EXPLAINER_SERVE_ROOT` as it is.
  `brief-compose.find_source` defaults its root to `served_root()` (`scripts/brief-compose.py:839`), which reads that variable
  first. A developer with `EXPLAINER_SERVE_ROOT` pointing at a populated page root would get a first compose that
  succeeds, which is the tray arm. That is the exact machine-dependence the r4 L-7 HOME note says it removed. Other cases
  in this file already strip the variable (`:5106`). UNVERIFIED by running; this comes from reading the code. LOW-1's case
  would catch it.

No BLOCKER, HIGH or MEDIUM.

VERDICT: CONVERGED
