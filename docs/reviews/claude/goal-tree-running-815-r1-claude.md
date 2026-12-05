Reviewed head: bbbdac381883e812946f5a6f35c24d1f1d9317ee

# backlog #815 / #816, round 1, Claude half (adversarial code review)

Subject: `git diff dd74c779 bbbdac38` (scripts/goal-tree.py, scripts/mutations/goal-tree.json,
scripts/mutations/expected_mutations.py, scripts/sweep-growth.jsonl, docs/backlog.md rows 815 and 816).
Worktree: .claude/worktrees/review-815-r1-cl at bbbdac38. Probe scripts were in the scratchpad. A temporary mutation of
scripts/goal-tree.py in the review worktree was reverted with `git checkout`, and `git status` was clean afterwards.

Counts: BLOCKER 1, MAJOR 1, MINOR 3, NIT 1.

## F1. BLOCKER: a live ledger entry that declares an active checkout HIDES it when the entry's thread has landed

- **Where:** scripts/goal-tree.py:1333-1338 (`_checkout_facts`: `mine` = every non-parked entry's worktree, and
  `if os.path.normpath(c["path"]) in mine: continue`). It interacts with scripts/goal-tree.py:2395-2396
  (`agenda_digest`, where a thread in `_FINISHED` with no open PR is not a NOW item) and scripts/goal-tree.py:1371
  (an entry whose refs match a thread is neither `placed` nor `loose`).
- **The defect:** the claim "a checkout that a ledger entry declares joins that entry" assumes the entry is rendered
  somewhere. The skip is decided on ledger membership, not on whether a Running/Owed item actually carries that
  worktree. An entry whose refs name only a merged thread never reaches `now`, so its checkout is dropped by
  `_checkout_facts` AND by the digest. The code itself notes this case is real (goal-tree.py:2392-2393: "a ledger entry
  left naming a merged PR keeps its flag (measured 11-05: four merged threads…)"). A follow-up agent working in that
  same worktree is exactly that case.
- **Evidence** (scratchpad probe `p815.py merged`, the `_cases_815` world rebuilt):
  - Inputs: goals `- fix · PR #20 · the merged work`; git log says `one (#20)`, so the thread is merged. Ledger
    `{"id":"fu","what":"follow-up to PR #20","worktree":<W>}`. `git worktree list` names main + W. W was changed 5 min
    before the reader's clock.
  - Observed: `worktrees: {W: {'changed': '…18:48:00'}}` (measured as building), `checkouts_active: None`, Running now
    section `nothing running`, recap `Nothing is running or owed; no step of the plan is left.`
  - This is active work that is invisible, and no CANNOT RUN is shown: the defect #815 set out to remove.
- **Same hole, second route:** an entry whose `what` starts with the owner marker (`_SS.waits_on_owner`) is excluded
  from `unnamed` at goal-tree.py:1371, so it is neither placed nor loose, yet it still counts in `mine`. I did not drive
  this route; it follows from the code read.
- **Fix:**
  1. Decide the join where the items are known. In `agenda_digest`, after `now` is built, collect the worktree paths
     that some NOW item's `builds` actually carries (carry `path` in `_builds`).
  2. In `_checkout_facts`, keep every active checkout (do not filter by `mine`), and record the declaring entry id
     when there is one.
  3. In the digest, list an active checkout not covered by any NOW item as its own line. Label it UNDECLARED, or
     "declared by <id>, whose thread has landed".
  4. Add a case with a merged-thread entry that declares a building checkout, and assert the checkout is listed.

## F2. MAJOR: every registered checkout is walked serially, with no deadline, on every page build

- **Where:** scripts/goal-tree.py:1913-1914 (`measure_worktrees` over ledger + all checkouts), which calls
  `agent-watchdog.py:newest_change_ns`, which calls `observe`, a full `os.walk`.
- **Evidence:** the owner's repo today has 45 records: main, 1 prunable, and 43 measured. Many live under
  `~/.worktree-archive/…`; they stay registered, so they are walked too. Measured with the scratchpad `t815.py`,
  timing `measure_worktrees` one checkout at a time: **7.8 s total for 43 checkouts**, 0.27-0.30 s for the slowest.
  Before this change only declared worktrees, a handful, were walked.
- **Why it matters:**
  - The cost grows linearly with every worktree that is not pruned.
  - `git worktree list` is bounded (30 s via `_SS._run`), but the walk is not. One checkout on a stalled mount, or with
    a huge untracked tree (only `.git`, `node_modules` and `.next` are excluded), holds the whole page with no timeout
    and no CANNOT RUN.
  - It did not hang here, so this is not graded a BLOCKER.
- **Fix:**
  - Give the measurement pass a wall-clock budget, either a deadline checked inside the walk or a per-checkout thread
    pool with a timeout. A checkout not measured in budget becomes `{"unread": "not measured within N s"}`, which
    already renders as NOT READ and is never hidden.
  - Optionally stat the git dir's `HEAD`/`index`/`logs/HEAD` first and skip the walk when the checkout is plainly
    old. That would be an optimisation only: a file write without a git op would still need the walk.

## F3. MINOR: a symlinked or differently spelled declared path is reported as UNDECLARED although an entry declares it

- **Where:** scripts/goal-tree.py:1333 and :1337 compare with `os.path.normpath`, which does not resolve symlinks or
  case. Git stores the realpath; `session-state.py:492` stores `os.path.abspath`.
- **Evidence:**
  - Running `git worktree add /var/tmp/r815.*/…` lists `/private/var/tmp/r815.*/…` in `--porcelain` (git 2.49.0,
    observed).
  - Probe `p815.py symlink`: the entry declares `<root>-ln/follow`, a symlink to `<root>/follow`. Observed: two
    `worktrees` keys for one directory, and the Running now line says `UNDECLARED — no ledger entry declares this
    checkout`, which is false. Here the entry named a merged thread, so only the UNDECLARED line showed. With a live
    thread, the same directory would show twice.
- **Fix:** compare `os.path.realpath` on both sides (cheap; it can be precomputed once per checkout), and measure by
  realpath so one directory gets one reading.

## F4. MINOR: row 815's mutation count is wrong

- **Where:** docs/backlog.md:793 says "+15 mutations".
- **Evidence:** `scripts/mutations/goal-tree.json` has 597 entries at dd74c779 and 617 at bbbdac38. That is +20, which
  `expected_mutations.py` ("597 -> 617 (+20)") and `sweep-growth.jsonl` ("20 new") both say.
- **Fix:** change it to "+20 mutations".

## F5. MINOR: an undeclared checkout that is `ahead` or `unread` is listed as RUNNING; a declared one in the same state is Owed

- **Where:** scripts/goal-tree.py:2434 (`if b and b["state"] != "quiet"`). Compare `worktree_build`'s docstring, which
  says `ahead` means "Owed, never running" and `unread` means "Owed, NOT READ".
- **Evidence (code read):**
  - A checkout with a future mtime passes `!= "quiet"` and goes into `stray` with `"running": True`, so the recap
    counts it as running.
  - The `unread` case is shown too, but it is counted as running.
  - Neither is hidden, so this is a classification inconsistency only.
- **Fix:** list only `building` as running. Put `ahead` and `unread` lines under Running now as a warn line (not
  counted in the recap's "N running"), or under Owed, to match the declared rule.

## F6. NIT: the main checkout is excluded by POSITION (`recs[1:]`, scripts/goal-tree.py:819), not by path

- **What happens:** `parse_worktree_list` drops a `bare` record first. In a bare-repo layout, `recs[1:]` would
  therefore drop the first LINKED worktree.
- **Today this cannot happen:** for a bare repo, `main_checkout` names the bare dir's parent, and `git worktree list`
  then fails, which is CANNOT RUN, not silent.
- **Fix:** exclude the record whose realpath equals `realpath(main)`, and refuse (CANNOT RUN) when none matches.

## Questions from the brief, answered

1. **Can active work still be invisible?**
   - Yes, F1: BLOCKER, measured.
   - Outside `.claude/worktrees`: listed, because git names them all (archived ones included).
   - Prunable: dropped correctly, since its directory is gone.
   - Locked: kept, because the `locked` line is ignored.
   - Spaces in a path: parsed correctly (`split(" ", 1)`; git output observed for `wt with space`).
   - Bare repository: F6.
   - Ignored or untracked-only change: seen, because the walk ignores `.gitignore`. Only `.git`, `node_modules` and
     `.next` are excluded.
   - Relative declared path: `session-state` absolutises it, so it is fine.
   - Symlinks: F3. That is duplication or mislabelling, not invisibility.
   - Bound, disclosed in the lede: a READ-only agent that writes nothing in 30 min is invisible. That is the
     watchdog's rule, not new here.
2. **Can the page say "nothing running" while git failed or timed out?**
   - No, for the worktree list. rc != 0 (a `_run` timeout gives rc != 0) or an empty list both lead to
     `checkouts_unread`. The section then omits `nothing running`, and the recap says CANNOT RUN. Both are covered by
     cases, and both mutated red (M3, M4, M6 below).
   - The walk has no timeout: F2.
3. **Is "newest file change" cheap and correct?**
   - It is correct apart from F1 and F3. `lstat` is used, `os.walk` does not follow symlinks, and `.git`,
     `node_modules` and `.next` are excluded by name, so a symlinked `node_modules` is not followed.
   - It is not cheap: F2.
4. **Does each new case fail when its claim is broken?** Eight hand mutations were applied one at a time in the review
   worktree, then reverted. All went red (675/676, rc 1), each killed by the named case:

| # | Mutation | Result | Killed by |
|---|---|---|---|
| M1 | `return recs, None` (main not excluded) | RED | "a checkout a ledger entry DECLARES joins that entry…" |
| M2 | the `in mine: continue` join removed | RED | same case |
| M3 | `"" if run else "<li>nothing running</li>"` | RED | "with NOTHING declared running and the checkouts unread…" |
| M4 | recap's `checkouts_unread` clause disabled | RED | same case |
| M5 | snapshot-time quiet filter removed | RED | "joins that entry" case (checkouts_active) |
| M6 | empty list not CANNOT RUN | RED | "an EMPTY `git worktree list`… is CANNOT RUN" |
| M7 | reader-clock re-judge removed (`if b:`) | RED | "ONE undeclared checkout at two ages…" |
| M8 | CI phrase dropped from the Running line | RED | "#816 FALSIFIER…" |

   Not killed, because no case exists for it: F1. Nothing asserts that a declared-but-unrendered checkout is shown.

5. **Is row 816 honest, and is the 11-05 rule unchanged?**
   - Row 816's corrected diagnosis is borne out. `.claude/goal-tree-log.jsonl` snapshots at 12-04 09:34-09:35 show PR
     #696 on three `backlog #384` threads, and only `comprehensibility-suite` carries
     `waits: the owner's walkthrough of the design ideas`.
   - `_fold_item` (goal-tree.py:2543) sets `running = (… or …) and not it["waits"]`, so one wait holds the folded item
     Owed, as the row says.
   - The row is left OPEN and frames this as a question for the owner. That is honest.
   - The 11-05 rule lines (`"running": bool(ops or …) and not waits`, `_fold_item`, `_run_if_building`) are untouched
     by the diff.
   - Row 815's count is wrong: F4.

## rc table

| Command | rc |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | 0 (676/676) |
| `python3 scripts/check-selftest-counts.py --only scripts/goal-tree.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 (2884 parameters, 118 files) |
| 8 hand mutations (table above) | 1 each (all RED) |
| probe `p815.py merged` / `owner` / `symlink` | 0 (outputs quoted in F1/F3) |
| timing probe `t815.py` (43 real checkouts) | 0, 7.8 s |

## NOT RUN

- `check-plan-code.py --mutate` (the full sweep, about 65 min): excluded by the brief.
- A live `collect` against `gh` and the network: no network allowed. All PR/CI data in the probes was faked.
- The private-clone path (`regen-pages.py` with `MAIN_CHECKOUT_ENV` set), which `list_checkouts` claims to serve: not
  exercised.
- The owner-marker route of F1: inferred from the code at goal-tree.py:1371, not driven.
- A real hung filesystem for F2: not reproduced. The unbounded walk is a code read plus the 7.8 s measurement.

VERDICT: NOT CONVERGED
