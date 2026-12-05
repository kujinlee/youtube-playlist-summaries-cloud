Reviewed head: 5211a88f745fc02aff6befbe2227cc383df4a3e8

# Round 3 — `goal-tree-running-815` — Claude half (adversarial)

**Subject:** the round-2 fold, `git diff 3d1c951e 5211a88f` (`scripts/goal-tree.py`, its mutation manifest, the
sweep-growth row). Codex sits this round out (alternation).

**Summary:** no BLOCKER. Under every input tried, no active checkout disappeared without a NOT READ or CANNOT RUN
line, and the page did not hang. The three claims hold as far as I tested them: every realpath, existence check and
walk on a checkout path now runs in a deadline-bounded worker; the listing is NUL-delimited; the running count is
per checkout. All four hand reverts went red. Findings 1, 3 and 4 below are Low and are filed rather than folded
(round-cap rule; the next round is r4). Finding 2 is Medium and pre-existing, but it is #815's own failure class.

## Findings

### F1 — Medium, NOT fix-induced (the walk) / partly fix-induced (the listing): one stalled checkout blinds the page to every other checkout. It is labelled, so not a blocker
- **Where:** `scripts/goal-tree.py:800` (`walk`, serial over every path) and `scripts/goal-tree.py:877` (`identify`,
  one all-or-nothing resolve over every record).
- **Evidence:** this was a scratch harness, not a self-test case. Four real directories `a, hung, b, c`, and a
  `resolve` that blocks for 5 s on `hung`:
  - Input: `measure_worktrees(..., budget_s=0.3, resolve=stuck)`. Output (0.30 s):
    `{'a': 'changed', 'hung': 'not measured within 0.3 s', 'b': 'not measured…', 'c': 'not measured…'}`.
    `b` and `c` were never looked at.
  - Input: `list_checkouts(main=a, listing of all four, resolve=stuck, budget_s=0.3)`. Output:
    `(None, "the checkouts git listed were not resolved within 0.3 s …")`. The WHOLE listing is CANNOT RUN.
    Inside `collect` the shared deadline is then spent, so `measure_worktrees` gets about 0 s and every DECLARED
    worktree also reads NOT READ.
- **Why it is not a blocker:** every lost checkout is labelled NOT READ or CANNOT RUN, and the call returns on
  time. Before the fold, the same hang held the page forever, so the fold is a strict improvement. The problem is
  that one bad mount (NFS, FUSE or a hung disk) turns the whole Running now section into warnings.
- **Fix:** resolve and measure each path in its own bounded worker (a small pool, or a thread per path with the one
  shared deadline). In `list_checkouts`, compare each record against `main` by its string FIRST. A record whose
  realpath does not finish and whose string is not the main path should be KEPT as a checkout that reads NOT READ,
  not turned into CANNOT RUN for all of them.

### F2 — Medium, NOT fix-induced: a checkout path git prints as non-UTF-8 reads `gone` and is dropped with no warning
- **Where:** `scripts/session-state.py:203` (`_run` decodes with `errors="replace"`) and
  `scripts/goal-tree.py:1425` (`_checkout_facts` drops a `gone` reading without saying so).
- **Evidence:** this is a simulation. macOS APFS refuses such a path: `git worktree add …/bad\xff\xfe` returned
  `fatal: … Illegal byte sequence`. Linux ext4 accepts it.
  - Input: a listed checkout `{"path": ".../bad��"}`, which is what `_run` produces from the bytes.
  - Output: `measure_worktrees` gives `{'gone': True}`. `_checkout_facts` gives `{}`: no Running line, and no NOT
    READ or CANNOT RUN line.
- **Severity reasoning:** this is a silent drop of active work, which is #815's own failure class. It cannot happen
  on the owner's platform (APFS). On a Linux host it would be a BLOCKER-shaped silence.
- **Fix:** git never lists a non-prunable checkout whose directory is missing. Have `_checkout_facts` treat
  "listed, not `prunable`, reads `gone`" as NOT READ rather than dropping it. That needs `prunable` carried through
  `parse_worktree_list`. Alternatively, also decode the listing with `surrogateescape`.

### F3 — Low, FIX-INDUCED: a path the walk never reached has no `real`, so its two spellings no longer join and the checkout is shown twice
- **Where:** `scripts/goal-tree.py:829-830`. Since r2, `real` is set only for paths the worker reached. In r1 it was
  computed eagerly for every path.
- **Evidence (from the code):** take a ledger entry that declares `relative/wt` (read against MAIN, R1-CX-M1) and
  git listing the same checkout as `/abs/…/wt`, with the pass running out of time before either is resolved (F1
  makes this likely).
  - The declared reading carries no `real`, so its `_wt_key` is `normpath("relative/wt")`.
  - The listed reading's key is `/abs/…/wt`.
  - So `_checkout_facts` attaches no `declared` id, `_carried` does not hold the key, and the page shows the item as
    Owed NOT READ **and** a stray UNDECLARED NOT READ line for one checkout.
  - The same happens for a symlink spelling.
- **Impact:** both lines are NOT READ, so it is never a false "running" and never a silent drop. It is duplicate
  noise, and the stray line wrongly says UNDECLARED.
- **Fix:** when `real` is missing, key by `normpath(join(base, p))`, a pure string operation with no filesystem
  access. That joins the relative spelling at least. Or fold this into F1's per-path resolution.

### F4 — Low, partly FIX-INDUCED: the shared deadline can be spent by the git listing, and the CANNOT RUN then names the wrong cause
- **Where:** `scripts/goal-tree.py:1993` (the deadline starts before the listing), `:867` (the listing has its own
  30 s subprocess timeout, which is longer than the 20 s deadline), and `:873`/`:884` (`join(0)`).
- **Evidence (from the code):**
  - If `git worktree list` takes more than 20 s, `list_checkouts` gets `budget_s = 0`. `worker.join(0)` returns
    before even an instant realpath can finish, so the result is CANNOT RUN *"not resolved within 0 s"*. That
    blames path resolution when the cause was a slow listing. `measure_worktrees` then also gets 0 s.
  - The upper bound on the checkout phase is about 30 s plus the drain, not 20 s. It is still under the goal tree's
    60 s regen bound (`regen-pages.py:175`), so it is not a hang.
  - Also pre-existing: `_run`'s `p.wait()` after a kill is unbounded for a git in uninterruptible sleep.
- **Fix:** set the listing's timeout to `min(30, remaining)`. When the remaining budget is at or below 0, say *"the
  listing used the whole budget"*.

### Not findings (checked and held)
- **Tab, double quote, space, and `locked` with a multi-line reason:** I made real `git worktree add` checkouts in
  a scratch repository with git 2.49 and ran `--porcelain -z`. Every record parsed whole with the right branch, and
  each one was measured `changed`. The `locked busy\nreason` field stayed inside its record.
- **Prunable record (its `.git` file deleted):** it is listed and kept, and measures NOT READ (`CannotRun: …/.git
  cannot be opened`). It is never dropped.
- **Bare main repository:** covered by the r1 case and unchanged by the fold.
- **A symlink or `/var` spelling:** measured once through `done[r]`, carries `real`, and joins.
- **Hung worker threads:** they leak, because they are daemon threads and nothing joins them. I saw
  `['measure-worktrees', 'list-checkouts']` still alive after both calls returned. The page process exits anyway,
  and `regen-pages.launch` kills the group on its 60 s timeout. This is acceptable in a short-lived process. It
  would matter only if `collect` ran in a long-lived server, which it does not today.
- **`_running_count` (R2-CX-M1):** a stray item's builds carry no `key`, so each stray counts once. Strays are
  already excluded when `_wt_key in listed`, so the fold adds no new double count. The recap's owed count is now
  `not running`, which is consistent.
- **A ledger entry whose worktree git does not list** (a separate clone, for example) **and whose thread the page
  lists nowhere:** it is invisible, because strays come only from the git listing. This is pre-existing (r1
  design) and not fix-induced. I note it here because the brief asked about it. Fix if wanted: also emit strays
  for active DECLARED paths that no listed item carries.

## Hand reverts (claim 4)

Each was applied to an untracked copy (`scripts/_r3mut_*.py`, removed afterwards) and run with `--self-test`:

| Revert | Case that went red | rc |
|---|---|---|
| `list_checkouts` resolves inline (no worker thread) | ⭐ R2-CX-B1 | 1 (685/686) |
| `measure_worktrees` resolves every path before the worker starts | ⭐ R2-CX-B1 | 1 (685/686) |
| listing read without `-z` (newlines mapped to NUL) | ⭐ R2-CX-B2 | 1 (685/686) |
| recap count back to `sum(running)` | ⭐ R2-CX-M1 | 1 (685/686) |

## Commands

| Command | rc |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | 0 (686/686, 7.5 s) |
| `python3 scripts/check-selftest-counts.py --only scripts/goal-tree.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 |

## NOT RUN
- The full `--mutate` sweep (excluded by the brief).
- A non-UTF-8 path on a real filesystem: APFS refuses one, so F2 is a simulation. NOT RUN on Linux.
- A truly hung mount such as NFS or FUSE. F1 used an injected `resolve`, and nothing reproduced a hung
  `os.path.isdir` or `measure` call against a real mount.
- A git older than 2.36, which lacks `worktree list -z`. By reading the code, it would exit non-zero and give
  CANNOT RUN, which is labelled.

VERDICT: CONVERGED
