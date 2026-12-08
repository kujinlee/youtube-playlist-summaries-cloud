Reviewed head: 9c6f2a02 9c6f2a02c7c6546de2929f29d6151ae6816771c9

# backlog #849 — round 1, Claude half

Subject: `git diff origin/master...HEAD` (scripts/check-stalled-work.py, its mutation manifest, expected_mutations.py).
Every finding below comes from a fixture I ran. The fixture scripts are in
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/rev849/` (`fx.py`, `fx2.py`, `fx3.py`, `real.py`,
`sym.py`, `cap.py`, `m498.py`, `edges.py`, `mut.py`). Nothing in the worktree was edited apart from this file.

Baseline: `python3 scripts/check-stalled-work.py --self-test` → `288/288 self-test cases passed` (42.9 s).

## Findings

### R1-CL-H1 (HIGH): the branch reddens `check-shipping-sets.py --self-test`, because the pinned edge set gains two edges
`scripts/check-stalled-work.py:1148` (`_sibling("session-state")`, `_sibling("agent-watchdog")`) against the pin in
`scripts/check-shipping-sets.py:3043`.

- Fixture: `python3 -B scripts/check-shipping-sets.py --self-test` on this worktree (12 min 34 s).
- Observed: `[FAIL] Phase 6: over every tracked .py the reader's edge SET is PINNED — the rewrite lost none and gained
  none — ...: got (397, 'c8d15be86cd06996', []) want (395, '846938e2da86df3b', [])`, then `213/214 self-test cases passed`.
- Attribution (control): `edges.py` runs `exec_edges(root, "scripts/check-stalled-work.py")` on this worktree and on
  `git archive origin/master`. The branch gains exactly `scripts/agent-watchdog.py` and `scripts/session-state.py`, and
  loses none. 395 + 2 = 397.
- Fix: re-pin as the earlier ⟳ notes at :3015-3035 do (count, hash, the gained pair named, and "Lost: 0").

### R1-CL-H2 (HIGH): the backlog #498 mutation is no longer attributed. Its real-tree witness now passes under the mutant
`scripts/check-plan-code.py:9192` (case "backlog #498 on the real tree ...") and `scripts/mutations/check-plan-code.json:2304`.
The witness's comment (:9189-9191) rests on this premise: "check-stalled-work names neither agent-watchdog nor its
stem, and loads goal-tree only by FILENAME". This branch adds `_sibling("agent-watchdog")`, so the premise is false and
agent-watchdog.py now reaches check-stalled-work directly, through the quoted stem.

- Fixture `m498.py`: `select_manifests("pull_request", ["scripts/agent-watchdog.py"], …)` on the real tree, with and
  without the #498 mutation, which drops the `"{stem}.py"` spellings from `_import_spellings`.
- Observed on this branch: unmutated `True True`; **mutated `True True`**, so the case stays green.
- Control on `git archive origin/master`: unmutated `True True`; mutated `True False`, so the case goes red as designed.
- Consequence: the harness compares each `expect` name for equality and needs EACH named case to fail exactly once
  (`check-plan-code.py:3546-3547`, the `unnamed` list). This entry names two cases. One of them no longer fails, so the
  entry becomes "caught, not attributed". I expect the sweep that selects check-plan-code's manifest, at the latest the
  nightly full sweep, to report it red. I did NOT run the mutation harness itself; the attribution semantics come from
  reading :3533-3554.
- Fix: rebuild the witness on a pair that still takes only the FILENAME hop, or rewrite its premise and the manifest's
  `expect`.

### R1-CL-M1 (MEDIUM): the builder pass spends the WHOLE check's deadline, so a slow pass turns every signal into CANNOT RUN
`scripts/check-stalled-work.py:1153` (`own_newest_ns(wd, wt, b.end)`, `deadline=b.end`) and :1169 (`builder_facts` is
given `b` itself, not `b.share(...)` as capacity is at :1166).

The design intends a slow worktree to cost its own `builder worktree NOT READ` note. What happens instead: the main
thread blocks on `builder_future.result()` (:1193) until the pass reaches `b.end`. The git calls after that point then
fail, starting with `ls-tree` at :1209, and the check reports CANNOT RUN.

- Fixture `fx2.py`: a `--shared` clone of this repo plus 10 ledger worktrees (6,914 files each). Each is dirty (one
  untracked file) and every mtime is set back 2 h with `os.utime`, which leaves the index stat data stale.
  Observed at the default deadline: `rc=2 times=[15.04, 15.02, 15.04]`, with the only line
  `CANNOT RUN — the check passed its 15s deadline before git ls-tree -r`. So the hook takes 15 s on every prompt and
  shows no STRANDED, DIRTY-NO-CI or any other line.
- Fixture `fx3.py`: the same setup with `git update-index --refresh` in each worktree (fresh index). Every builder is
  STRANDED (`rc=1`, 10 lines) at 2.6-2.9 s. With `--deadline 1.0` the result is again `rc=2 ... CANNOT RUN — the check
  passed its 1s deadline before git ls-tree -r`, where the design calls for per-builder NOT READ notes.
- The stale-index case is plausible for exactly the worktrees this check exists for. A dead builder's worktree is never
  refreshed, because `git_dirty` passes `--no-optional-locks`, which correctly never writes the index. Each such
  worktree therefore pays git's full re-stat/re-hash on every prompt. I infer from the 15 s/10 totals that each call
  ran into `GIT_STATUS_TIMEOUT_S` (2 s); I did not time a single call.
- Fix direction: give the pass its own `b.share(...)`, as `capacity_facts` has, so its deadline leaves the main
  thread's remaining git calls their time.

### R1-CL-M2 (MEDIUM): a gh failure discards a STRANDED fact that was measured locally
`scripts/check-stalled-work.py:1191-1194` and `hook_output` (CannotRun → `cannot_run`).

- Fixture `fx.py c`: a dirty worktree quiet for 2 h, reported STRANDED when gh is stubbed to `[]`. When gh raises
  `CannotRun("gh api graphql exited 1: error connecting to api.github.com")`, the CLI returns `rc=2`. The hook block is
  only `STALLED WORK CHECK — CANNOT RUN ... gh api graphql exited 1 ...` with no STRANDED line.
- This does not fail silently, because CANNOT RUN is printed. But it refutes claim (a), "always reported": the one
  signal that needs no network disappears whenever the network does, for example on an offline laptop or during a
  GitHub outage. Capacity got a fail-soft path for exactly this reason (#811 T8 R1-CL-M2). The builder pass has none.
  This is pre-existing architecture for the PR signals, so I rank it MEDIUM and not HIGH.

### R1-CL-M3 (MEDIUM): a file stamped in the future silences STRANDED for as long as the stamp lasts, with no note
`scripts/check-stalled-work.py:827` (`quiet = now - newest(wt) / 1e9` can be negative) and :831.

- Fixture `fx.py a` (`wt-future`): dirty, everything 2 h old, one untracked file with `mtime = now + 30 days`.
  Observed: no STRANDED line and no NOTE for `fut`. The other dirty fixtures in the same run were reported.
- The module docstring for (f) states no such bound. The watchdog's `newest_change_ns` docstring names it for its own
  caller. Here it is a silent false negative of up to the skew, unbounded. Fix: treat `newest > now + slack` as a
  `builder-unread:` note ("a file is stamped in the future"), or at least state the bound in (f).

### R1-CL-L1 (LOW): a ledger worktree declared through a SYMLINK is measured by the link's own mtime at the root
`scripts/check-stalled-work.py:1136` together with the watchdog's `observe`, which lstat's the walk root.

- Fixture `sym.py`: the real dir and its files are 2 h old.
  - Through a symlink created now: quiet `0`, so the builder is never STRANDED while the link is younger than 30 min.
  - The same symlink aged: quiet `7200`.
  - A file deleted at the worktree root now, read through the aged link: quiet `7200`, so the deletion is missed.
    Through the real path it reads quiet `0`.
- `fx.py a` (`link`, a fresh symlink to a dirty worktree quiet for 2 h) produced no line and no note.
- This is rare, since ledger paths are normally real. Fix: `os.path.realpath(wt)` before the walk, or state the bound.

### R1-CL-L2 (LOW): STRANDED sorts after every DIRTY-NO-CI in tier 0, so eight of them hide it
`scripts/check-stalled-work.py:941`, `:948`.

- Fixture `cap.py`: 8 DIRTY-NO-CI items aged 1 day and 1 STRANDED item aged 31 min go through `render` and then
  `hook_block`. Observed: `STRANDED shown: False`, with the summary
  `showing 8 of 9 (DIRTY-NO-CI 8, STRANDED 1)`. The line is counted, not dropped, but it is hidden. The tier is ordered
  by age, and a STRANDED line's age is its quiet time, which is usually far younger than a DIRTY-NO-CI's.
- Also from `cap.py`: NOTEs are uncapped. 10 builder-unread notes on a clear check give a 12-line block.

### R1-CL-L3 (LOW): a builder that COMMITS without editing is reported STRANDED
- Fixture `fx.py b` (`wt-commits`): working files 2 h old, then `git add` + `git commit` happen now. The worktree stays
  dirty through another untracked file. Observed: `STRANDED ... com ... no file changed for 2h00m`.
- This is a direct cost of dropping HEAD/index/logs from the measure. It is advisory only, so LOW, but the trade
  deserves a line in the (f) bounds.

### R1-CL-L4 (LOW): a worktree path outside `shape`'s alphabet is withheld, so the action says "there" without a where
- Fixture `fx.py a` (`wt with spaces`): it IS reported, which refutes nothing in (a). The line reads `left uncommitted
  changes in <worktree path withheld: ...>`. The id (`--done sp`) is still printed, so the operator can find the path
  in the ledger. Noted only.

## Claims the fixtures did NOT refute
- (a) untracked-only (`new.txt`) and tracked-modified (`wt-tracked`) dirty worktrees are reported; spaces are reported.
- (c) a malformed ledger line, a ledger that is a directory, a ledger at mode 000, an unreadable subdirectory inside a
  dirty worktree, a `.git` pointing nowhere (the branch's own e2e case), and the deadline per entry each produce a
  `builder worktree NOT READ` note, and the hook prints it on a clear check. A missing ledger gives no output. That is
  the stated bound ("a missing ledger is empty"); the mandate's wording in (c) overstates it.
- (d) `fx.py d`: `core.untrackedCache=true`, a tracked file modified with stale stat data, and a full lstat snapshot
  of the worktree, its gitdir and the main `.git` before and after a run: `changed: []`.
- (f) hand-applied in scratch copies made by `git archive HEAD`:
  - `>=` → `>`: red via "#849 the window edge ..." (287/288).
  - the own_newest_ns path filter dropped: red via the named git-metadata case, plus the e2e case (286/288).
  - `facts += capacity`: red via the named e2e case (287/288).
  The origin/master control is trivially red: master has no `stranded_facts` or `BUILDER_UNREAD`, so every #849 case
  raises NameError. The meaningful control is the mutant runs above.

## Timing of the per-prompt path (as asked)
- 10 ledger builders of 6,914 files each, fresh index, gh stubbed (`fx3.py`): empty ledger 0.28-0.34 s (warm); 10 dirty
  quiet builders 2.57-2.86 s. That adds about 2.3 s per prompt, about 0.23 s per builder. With the real gh, the pass
  runs beside the graphql call, so the added wall time is the part beyond gh's own time. I did not measure that.
- Stale index (`fx2.py`): 15.0 s and CANNOT RUN, see R1-CL-M1.
- The real main checkout's ledger (18 entries, 10 with a worktree, 4 existing), gh stubbed (`real.py`): with the pass
  1.41-2.77 s (the first run cold), with the pass stubbed out 1.40-1.58 s; `builder_facts` alone 0.22 s.

## What I did NOT check
- I did not run the mutation harness (`check-plan-code.py --mutate`); R1-CL-H2's red sweep is inferred from the
  attribution code. I hand-applied 3 of the 11 new mutations, not all 11.
- I did not run the real `gh` or the real hook wrapper (`.claude/hooks/stalled-work.sh`), and I did not measure hook
  latency with a live network.
- I did not time a single stale-index `git status` call on its own.
- Activity inside pruned dirs below the top level (`src/.next/…`) and a tree deep enough to pass a walk limit: the
  walk has no depth limit, and a deep tree only reaches the deadline, which is R1-CL-M1's mechanism. My `act` fixture
  was confounded by fresh directory mtimes and proves nothing either way.
- Concurrency with a ledger writer (`session-state.py --add`) racing the read. CI's other jobs.

VERDICT: NOT CONVERGED
