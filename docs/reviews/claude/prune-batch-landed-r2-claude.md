Reviewed head: a64574b2f56d1d54eaf41a31f5f3a15ea1f16a6b
# prune-batch-landed (backlog #982) — round 2 — Claude half

Reviewed range: `origin/master...a64574b2f`, with the focus on the r1 fold `b6e39ea61`. Codex is skipped this round by
alternation. I ran every probe below on synthetic repositories under the session scratchpad
(`.../scratchpad/pbl-review/r2/`). Each one uses the script's own `_repo`/`_bins` fixtures, a local bare origin, a
fake `gh` and a fake `lsof`, with `now + 25 h`. The archiver's real mode ran only inside those synthetic worlds. I never
ran it on the real repository, and I never moved a real worktree.

## Suites at this head

| Suite | Result |
|---|---|
| `prune-merged-worktrees.py --self-test` | 167/167 |
| `gen-work-lines.py --self-test` | 45/45 |
| `check-banner-armed.py --self-test` | 247/247 |
| `check-stalled-work.py --self-test` | 348/348 when run alone. Run alongside four other suites, it gave 347/348, failing `R2-2`, a 3 s deadline case unrelated to this diff. |
| `goal-tree.py --self-test` | 855/855 when run alone. Under parallel load it gave 854/855, failing `⭐ backlog #862 R1-CX-5`, the same timing flake r1 recorded. |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once: 118 manifests, 9360 entries |

## Each r1 finding against the fold

| r1 ID | Closed? | Evidence |
|---|---|---|
| CL-H1 / CX-H1 | yes | `head_reflog` reads every oid with no subject list, and it requires a creation line with no gaps. I checked other ways a worktree can be created (probe `probe_reflog.py`). `worktree add <p> -b b1`, a commit, then `checkout --detach`: complete, and the unpublished commit is among the oids, so D2 KEEPS it. `worktree add <p> <existing-branch>` then `switch --detach`: complete. `--no-checkout`: complete. An orphan commit made mid-log has a null old oid, which shows up as a gap, so the checkout is KEPT (fails closed). A log emptied by `reflog expire --expire=now` reads as "no entry", so the checkout is KEPT. |
| CX-H2 | partly | Untracked files now keep the checkout, but IGNORED ones still do not, and in this repository the ignored set includes the work-state files. See CL2-H1. |
| CX-H3 | yes for its case | The skip now reads the log and not the directory. A corrupt log can still make it hide the wrong checkout; see CL2-M1. |
| CX-M1, CL-M1 | yes | The fixtures are isolated, and they flip the verdict. |
| CL-L1 | yes (bound) | The docstring states the bound. |
| CL-L2 | goal-tree and check-stalled-work: yes. gen-work-lines: the guard exists, but no case catches its removal. | See CL2-L1. |
| CL-L3 | yes | Superseded by CX-H3. |

## Findings

### CL2-H1 (HIGH): a detached checkout holding an open plan (ignored `.claude/plans/`) is archived, and the fold then makes the plan reader skip it, so the plan vanishes from `/goal-tree` and from check-banner-armed

`scripts/prune-merged-worktrees.py:589` (the untracked check uses `--untracked-files=normal`, which omits ignored
files) together with `scripts/gen-work-lines.py:255` (`plan_dirs` skips every checkout `archived_moves` records).

This repository's `.gitignore` ignores the files that hold work-in-progress state:
- `.claude/plans/`: the session plans, which are gen-work-lines' whole subject.
- `.claude/executing-plan`.
- `.superpowers/`: the SDD ledger `progress.md`.

`.remember/` is also ignored, through the global gitignore. The fold's CX-H2 fix says "an ignored file (`.env.local`)
does not keep it", so a detached checkout whose only unpublished content is an open plan passes every rule.

I reproduced it with `probe_plan.py`. The fixture repo ignores `.claude/plans/` and `.superpowers/`, as this one does.
Checkout `dplan` is detached at `origin/master` and holds `.claude/plans/2026-12-16-open.md` with one unticked step.
Checkout `dsdd` holds `.superpowers/sdd/progress.md`. Both have been idle 25 h.

```
status dplan: ''
plan_dirs before: ['m', 'dplan', 'dsdd']
WOULD-ARCHIVE dplan ((detached)) ...   WOULD-ARCHIVE dsdd ((detached)) ...
ARCHIVED      dplan ...                ARCHIVED      dsdd ...
plan_dirs after: ['m'] []          <- no note
plan file still exists, only in archive: [.../archive/dplan/.claude/plans/2026-12-16-open.md]
```

The open plan no longer appears in the goal tree's plan list (`goal-tree.py:2750` reads `wl.plan_dirs`). It also
drops out of `check-banner-armed.py:1075`, and nothing says so.

The 24 h idle rule does not protect it: a plan is exactly the thing that sits untouched over a night or a usage stop.
The docstring at `gen-work-lines.py:265` says "0 of 99 held one". That figure was measured over BRANCH checkouts
archived after their PR merged. Detached checkouts are a new population that this branch begins archiving, and they
were never measured.

The same skip hides an open plan in an archived BRANCH checkout too. That archival happened before this branch, but
the archived checkouts' plans were still read until the fold added the skip.

- **Cause:** the r1 fold. CX-H2's rule deliberately excludes ignored files, and the fold added the skip in
  `plan_dirs`.
- **Fix, both parts:**
  1. In `evaluate_detached`, KEEP a checkout with any file under `.claude/plans/`, `.superpowers/`, `.remember/` or
     `.claude/executing-plan`. A stricter option is `git status --ignored` minus a short allow-list of regenerable
     directories (`node_modules`, `.next`, `__pycache__`, `.cache`). Add a fixture `dplan` that must be KEPT.
  2. Make `plan_dirs` keep reading `.claude/plans/` inside archived checkouts. It is one directory listing per
     checkout, and the cost the skip was added to save was goal-tree's per-checkout `git status`, not a listdir.
     If the skip stays, have it emit a note naming any archived checkout that holds a plan, so nothing is silent.

### CL2-M1 (MEDIUM): a truncated "archived" log line (empty archive-path field) silently hides the checkout the reader is running in, in goal-tree and gen-work-lines

`scripts/prune-merged-worktrees.py:734-737` (`archived_moves` accepts any line with 7 or more fields), consumed at
`scripts/goal-tree.py:914` (`resolve(a)`) and `scripts/gen-work-lines.py:279` (`os.path.realpath(d)`).

`os.path.realpath("")` is the process's cwd. The same goes for any relative field, such as `.`. So a log line like
`t\tother\t-\th\tarchived\t/wt/other\t` makes every reader skip the checkout it was started from. Such a line can come
from a write cut at a tab (`log_line` is a single unflushed `f.write`, so ENOSPC or a kill mid-write can leave it) or
from a hand edit.

I reproduced it with `probe_empty.py`, starting the reader inside a live worktree `live` that holds an open plan:

```
gen-work-lines plan_dirs from cwd=live: ['main'] []          <- live and its plan gone, no note
goal-tree list_checkouts from cwd=live: ([], None)           <- live not measured, not CANNOT RUN
control, cwd elsewhere: ['main', 'live'] []
```

The archiver always writes 8 fields, with absolute paths. The brief's question was whether each reader fails CLOSED on
a corrupt log. These two fail OPEN, and they do so silently. check-stalled-work is safe, because it also requires the
old path not to be a directory.

- **Cause:** the r1 fold (`archived_moves` is new in it).
- **Fix:** in `archived_moves`, accept a line only when it has at least 8 fields and both `f[5]` and `f[6]` are
  absolute (`os.path.isabs`). Skip anything else, and ideally count the skipped lines so a reader can say "N log
  lines unreadable". Add the empty-dest and relative-dest lines to the existing `archived_moves` pure case.

### CL2-L1 (LOW): two new fail-closed guards have no case and no mutation; removing either leaves every suite green

1. `scripts/prune-merged-worktrees.py:590`, `if rc != 0: r.append("git status exited ...")` in `evaluate_detached`.
   I changed it to `if False:` on a copy of `scripts/`, and the suite stayed 167/167. Without the guard, a failing
   `git status` returns empty output, which reads as clean, so the checkout is ARCHIVED. The branch path's twin at
   `:481` has cases (`:1184`); the detached path has none.
2. `scripts/gen-work-lines.py:280`, the `except Exception` in `archived_dests` (r1 CL-L2). I narrowed it to
   `except ZeroDivisionError` and the suite stayed 45/45. The r1 coordinator doc says each CL-L2 reader "has a case
   and a mutation". That is true for goal-tree and check-stalled-work, and not for gen-work-lines: its manifest has one
   982 mutation, the skip, and no case plants a broken archiver.

- **Cause:** item 1 is the r1 fold (the detached status check is new in it). Item 2 is the r1 fold's CL-L2 fix.
- **Fix:** add a `_MadeHere`-style budget, or a fake `git` on PATH, whose `status` exits non-zero, assert KEPT
  `git status exited`, and add a mutation. Add a gen-work-lines case that plants a broken
  `prune-merged-worktrees.py` (a temporary scripts dir, or a patched `spec_from_file_location`) and asserts the note
  plus an unskipped list, with a mutation that narrows the `except`.

### CL2-L2 (LOW): a reused old path drops the earlier archive record from every reader's skip set

`scripts/prune-merged-worktrees.py:736-739`. `archived_moves` is keyed by OLD path. Suppose checkout `X` is archived
to `D1`, a new worktree is later made at the same `.claude/worktrees/X`, and that one is archived to `D2`, or its
attempt FAILS. Then `D1` drops out of the map: the second `archived` line overwrites it, or the `failed` line pops it.
`D1` is then listed and measured again.

This fails toward reading more, not toward hiding, so it re-opens the budget problem without hiding work. The real
log has 203 moves and 0 reused old paths today.

- **Cause:** the r1 fold.
- **Fix:** key the record by archive path, or keep a set of every archive path whose move was DONE, and apply
  `failed` lines only to their own `(old, dest)` pair.

### CL2-L3 (LOW, documentation): the stated import cost is about 2× the measured cost

`scripts/gen-work-lines.py:265` says loading the archiver costs about 130 ms. With `time_import.py` against the main
checkout I measured `archived_dests` at 57, 57 and 66 ms on first call, then 10 ms on repeat calls, and `plan_dirs` at
64 ms total. `check-banner-armed.py --help` takes 0.12 to 0.13 s wall time.

- **Cause:** the r1 fold.
- **Fix:** state the measured figure and its date, or drop the number.

## Checked and clean

- **Path normalisation in the readers.** Both sides are `realpath`ed, so symlinks and trailing slashes resolve. A case
  mismatch on macOS is not canonicalised by `realpath`, but it leads to MORE reading, never to hiding. A sibling
  prefix (`arcx/new`) is listed, as the goal-tree case shows.
- **A recorded old path that later holds a new live worktree.** goal-tree and gen-work-lines compare archive paths,
  not old paths. check-stalled-work also requires `not isdir`. So none of them hides it.
- **The CL-L2 path.** goal-tree returns CANNOT RUN, and check-stalled-work gives a `builder-unread:` note and skips
  nothing. gen-work-lines gives a note, but no case covers it (CL2-L1).
- **Submodules and nested repositories** show as ` M` or `??`, so they are KEPT. Staged-only changes are KEPT.
  Unmerged (conflict) states are KEPT as tracked changes.
- **A missing object or an unfetched published head.** `rev-list` exits non-zero, so the checkout is KEPT.

Probes: `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/pbl-review/r2/probe_plan.py`,
`.../r2/probe_empty.py`, `.../r2/probe_reflog.py`, `.../r2/time_import.py`; mutants under `.../r2/mut/`.

Verdict: NOT CONVERGED (1 HIGH: CL2-H1).
