# Architecture review (Phase 6) — the goal tree's asks reader (backlog #862)

Convened 2026-12-07 by `docs/reviews/coordinator/fix-862-asks-on-branches-r3-coordinator.md`:
`check-review-decision.py --subject fix-862-asks-on-branches` answers ARCHITECTURE_REVIEW, because the component
`asks-reader` carried findings caused by the previous round's own fix in round 2 (R2-3) and in round 3 (R3-1, R3-2,
R3-3). Subject: branch `fix-862-asks-on-branches` at `2fa52336cf9242d310c5c667138f6747402db885`.

Everything below was RUN, on `git archive` copies of that commit under `$TMPDIR` (outside the repository) against
temporary git repositories built per scenario. Nothing in the repository was changed except this document. Three trees
were compared: **HEAD** (the branch as it is), **patch** (HEAD plus only `--ignore-missing` on the worktree-HEAD
`rev-list`, the fix the round-3 reviewer proposed for R3-1) and **prototype** (the change this review recommends,
37 changed lines of `scripts/goal-tree.py`, printed whole at the end). A larger prototype was built first and
rejected; it is described under *The candidates*.

## Verdict — REDESIGN one thing (who owns the pass's clock), PATCH the other three

1. **It is thrashing in the armed sense, and only ONE of its two lines is a chain.** The four fix-induced findings do
   not share one root. They descend along two separate lines:
   - **The clock line, two generations, a mechanism defect:** R1-CX-5 → round-1 fold `7dafeeea` → R2-3 → round-2 fold
     `46178461` → R3-3. Each fold moved the same boundary and each move produced the next finding.
   - **The worktree-HEAD line, one generation, branch coverage:** R2-2 → round-2 fold `46178461` (a NEW source: each
     worktree's HEAD commit) → R3-1 and R3-2. These are the first findings on code that did not exist before round 2;
     nothing was folded twice.
2. **The root of the clock line: the ask pass's deadline was made to govern a call the pass does not own.** The page's
   first call is one shared `git fetch`, which the *merged* section also depends on, and which has had a 60 s timeout
   on `origin/master` since before this work. R1-CX-5 asked for "one deadline over the entire discovery pass" so the
   page would answer inside the Refresh button's 60 s. The round-1 fold started that deadline at the top of `collect`
   but left the fetch its 60 s (R2-3: the fetch could outlive the deadline). The round-2 fold then cut the fetch to
   what was left of the 30 s (R3-3: the ask budget now fails a fetch that the merged section needed, and the page
   blames *merged*). Neither position is stable, because the premise is false: the run was never bounded by 60 s
   (fetch 60 s, then two `gh` calls of 30 s each, on `origin/master`), so the ask pass cannot deliver that bound by
   squeezing someone else's call.
3. **REDESIGN, as small as it gets: the pass owns its clock.** `asks_deadline` starts when the ask pass starts (after
   the fetch and the `gh` calls) and covers exactly what the pass itself runs: `ask_copies` and this checkout's own
   read. The fetch keeps the 60 s it has on `origin/master`. The contract becomes one sentence that can be tested:
   **the ask pass adds at most `ASKS_BUDGET_S` (30 s) to a run, and never shortens or lengthens another section's
   call.** This REMOVES R3-3 (no shared call is under the clock, so there is nothing to cap) and removes the R2-3
   class with it (nothing outside the pass runs "after the deadline started"). It also removes a defect no round
   reported: at HEAD two slow `gh` calls spend the ask budget before the pass begins, and every source is then
   reported NOT READ "within the ask discovery pass's time budget" although the pass never ran (measured below).
4. **PATCH R3-1, R3-2 and R3-4; the structure of the HEAD source is sound.** A redesign cannot remove them: each is one
   missing branch (git's null object id; "this worktree is the checkout I am reading in full"; the own-read exception
   path). The larger prototype that folded worktree HEADs into the refs' tip pipeline did remove R3-1 by construction,
   but it still needed the same exclusion for R3-2, changed 94 lines, and broke 9 existing cases. Its one real
   advantage over the patch did not survive measurement (see *The candidates*).
5. **Why the chain stops here.** The clock line stops because the boundary is no longer shared: a later fold has no
   second owner to trade against. The HEAD line stops because the source list is closed (master, ref tips, worktree
   HEADs, worktree files, this checkout) and the build owes one case per source for each of the three inputs that
   produced R3-1 and R3-2 (no commit, a missing commit, the source is this checkout), listed under *What the build
   owes*.
6. **NEEDS OWNER: none.** The backlog #862 row states no time bound; choosing which clock the 30 s is measured on is
   mechanical and reversible. One decision is REVERSED by this verdict and must be written down, not asked: R1-CX-5's
   "the ONE deadline covers the page's fetch too".

## The chain, finding by finding

| Finding | Round | Caused by | What the fold did | Line | Kind |
|---|---|---|---|---|---|
| R1-CX-5 (Codex, round 1) | 1 | the first build `2afa66c9` | — (the pass had no bound of its own) | clock | coverage |
| R2-3 | 2 | round-1 fold `7dafeeea` | added `asks_deadline` at the top of `collect`; the fetch kept 60 s; this checkout's read stayed outside | clock | **fix-induced** |
| R3-3 | 3 | round-2 fold `46178461` | capped the fetch at `min(60, what is left of the deadline)` and moved this checkout's read into a thread | clock | **fix-induced** |
| R2-2 | 2 | the first build | — (a detached worktree's commits were not a source) | HEAD | coverage |
| R3-1 | 3 | round-2 fold `46178461` | added worktree HEADs as a source; an unborn worktree's null id goes into one `rev-list` | HEAD | **fix-induced**, first generation |
| R3-2 | 3 | round-2 fold `46178461` | the same source includes the checkout the page runs from, which is already read in full | HEAD | **fix-induced**, first generation |
| R3-4 | 3 | pre-existing (the first build's `except` path) | — | — | coverage |

Which commit introduced each line was checked by counting the deciding expression before and after each fold:
`asks_deadline = time.monotonic` 0 → 1 at `7dafeeea`; `min(60, max(asks_deadline` 0 → 1, the `rev-list <heads> --not
master` call 0 → 1, `own_reader` 0 → 3 and `p == str(root)` 0 → 2 at `46178461`.

## Evidence

Each row is one scenario in a fresh temporary repository. "budget" is `ASKS_BUDGET_S` lowered for the probe.

### At HEAD

| Scenario | Observed |
|---|---|
| R3-1: a detached worktree holds an open ask; then `git worktree add --orphan` adds an unborn worktree | before: the ask is shown "in worktree det". After: NO ask, and `the worktrees' HEAD commits NOT READ (git rev-list exited 128: fatal: bad object 0000…0000)` |
| the same class: one worktree's HEAD commit object is missing, a second detached worktree holds an ask | NO ask from either; the same `rev-list exited 128`, plus `in worktree det: docs/asks/ NOT READ (git status exited 128: fatal: bad object HEAD)` |
| R3-2: the page runs from a detached worktree with one ask edited and uncommitted, and one malformed ask | label `in this checkout` (not "uncommitted"), the text is the COMMITTED file name, not the edit; the malformed file is reported twice |
| R3-2, the checkout reached through a symlink | the second report names this checkout `(in worktree here)` |
| R3-3: budget 0.2 s, a fetch that needs 0.4 s | the fetch is given 0.2 s and fails; `errors["merged"]` = `git fetch origin exited 124: timed out`; branches' asks NOT READ |
| not reported by any round: budget 0.3 s, an instant fetch, two `gh` calls of 0.2 s | every source NOT READ "not read within 0.3 s, the ask discovery pass's time budget" — the pass never started |
| R3-4: this checkout's own read raises | NO ask shown, although an open ask on branch `w` was read; `docs/asks/ NOT READ (RuntimeError: fixture)` |
| control: two detached worktrees at an unmerged branch tip; the branch deleted; a detached worktree at a MERGED commit | one item "on branch bb"; then "in worktree det"; the merged HEAD adds nothing |
| the suite | 729 of 729 cases pass |

### On the reviewer's patch (HEAD + `--ignore-missing` only)

| Scenario | Observed |
|---|---|
| R3-1 orphan | fixed: the ask is shown, no problem line |
| missing HEAD commit | the second worktree's ask is shown; the broken worktree is still named, by the `git status` line |

### On the prototype (this review's change)

| Scenario | Observed |
|---|---|
| R3-1 orphan | the ask is shown, no problem line |
| missing HEAD commit | the second worktree's ask is shown; the broken worktree named by the `git status` line |
| R3-2 | label `uncommitted, in this checkout`, the text is the uncommitted edit, the malformed file reported once |
| R3-2 through a symlink | identical to the row above |
| R3-3: budget 0.2 s, a fetch that needs 0.4 s | the fetch is given 60 s and succeeds; `errors["merged"]` empty; both asks shown; the run took 0.83 s |
| budget 0.3 s, two `gh` calls of 0.2 s | both asks shown, no problem line |
| R3-4 | both asks shown (`on branch w`, and this checkout's uncommitted one from the walk), with `docs/asks/ in this checkout NOT READ (RuntimeError: fixture)` |
| control (the three R2-2 shapes) | identical to HEAD |
| the suite | 727 of 729. The two red cases are exactly the two that assert the reversed contract: "R1-CX-5: the ONE deadline covers the page's fetch too" and "R2-3: … the fetch is given only what is left of it" |

Measured on the real repository, read-only: 49 worktrees (4 detached), 460 distinct ref tips; the presence check with a
null id added answers rc 0 in 0.04 s.

## The candidates

| Candidate | Removes | Leaves | Cost | Verdict |
|---|---|---|---|---|
| **A. The pass owns its clock** (deadline starts at the pass; fetch keeps 60 s) | R3-3, the R2-3 class, the `gh`-starvation defect | — | about 6 lines; 2 cases to rewrite | **TAKE** |
| B. Worktree HEADs join the refs' one tip pipeline (one presence check, one merged filter) | R3-1 by construction | R3-2 (the same exclusion is still needed) | 94 changed lines; 9 existing cases red (a fixture's fake commit id is now reported missing, and what depends on it) | REJECT |
| C. Local patches: null id is "no commit"; `--ignore-missing`; exclude this checkout by git's own spelling of its path | R3-1, R3-2 | — | about 5 lines | **TAKE** |
| D. One path after this checkout's own read, raised or not | R3-4 | — | the tail of `collect` re-indented | **TAKE** |

Why B was rejected although it looked like the root: its claim was that the patch goes SILENT about a worktree whose
HEAD commit is missing. Measured, it does not: `git status` in that worktree fails and the worktree is named NOT READ
either way. B then buys one extra problem line for 94 lines and 9 red cases. The worktree-HEAD path is a second path
beside the refs' path, and that is worth knowing, but it is not what produced R3-1 or R3-2.

## Finding by finding (round 3)

- **R3-1 — PATCH.** `_worktree_records` reads git's all-zero object id as "no commit" (`head` is None), so an unborn
  worktree is not a source and not a problem; and the HEAD `rev-list` takes `--ignore-missing`, so one worktree whose
  commit is gone does not blind the others. The broken worktree stays named through its `git status` line.
- **R3-2 — PATCH.** This checkout's HEAD is not a tree source: its files are already read in full, and they, not its
  HEAD, are its copy. It is recognised by `git rev-parse --path-format=absolute --show-toplevel` run in the root (git's
  own spelling, the one `git worktree list` prints), never by comparing the caller's path string. That fixes the
  double report, the lost uncommitted label and text, and the symlink mislabel in one condition.
- **R3-3 — REMOVED by the redesign (candidate A).** Also a decision to write down, below.
- **R3-4 — PATCH.** One path after the own read: an exception becomes a problem line and an empty item list, and the
  copies are merged and shown exactly as when the read succeeded.

## What we decided in this work that is not written down

1. **What the 30 s means.** After this review: the ask pass adds at most `ASKS_BUDGET_S` to a run; it starts its clock
   when it starts; it never caps a call another section owns. **This REVERSES R1-CX-5's reading** ("one deadline over
   the fetch too"). The Refresh button's 60 s is NOT guaranteed by the ask pass and was not guaranteed before it.
2. **This checkout is read twice on purpose:** by `needs_from_asks` for its items and problems (the cap, the missing
   directory, malformed files), and by the walk for answered copies and the uncommitted flag. Its HEAD is a third read
   only by accident, and is dropped.
3. **A merged commit is not a source.** A worktree HEAD or a branch already contained in `origin/master` is not read;
   master's tip is the authority for what it holds.
4. **An answer in ANY copy is permanent,** including on an abandoned branch nobody will merge. (Stated in the fold's
   commit subject; not in the backlog #862 row or a comment a later reader would find first.)
5. **An unborn worktree is not a problem; a worktree whose directory or HEAD commit is gone IS,** and is named.
6. **The newest copy decides the text, and "uncommitted" outranks a committed copy of the same ask in the same place.**
7. **Round 2 rejected the parser finding** (the reader keeps using `check-ask-store.py`'s `_judge_asks`, one rule in
   one place). Recorded only in the round-2 coordinator note.

Items 1, 3, 4 and 5 belong in the comment above `ask_copies`; item 2 above the pass in `collect`.

## What the build owes

- Apply candidates A, C and D (the diff below is a prototype, not the build: write the cases first).
- **Rewrite, do not delete,** the two cases that go red, to assert the new contract: (a) a fetch slower than the budget
  is given 60 s, succeeds, sets no `errors["merged"]`, and the asks are read; (b) with a slow own read and a slow
  fetch, the time `collect` spends AFTER the fetch returns is within the budget, and this checkout's asks are NOT READ,
  named. Their mutations move with them.
- New cases, each driven at two inputs in one case: an unborn worktree beside a detached worktree with an ask (R3-1); a
  missing HEAD commit beside a readable one; the page run from a detached worktree with an uncommitted edit, directly
  and through a symlink (R3-2); two slow `gh` calls before the pass; the own read raising while a branch holds an ask
  (R3-4).
- The R3-4 message reads "… NOT READ (…) — NOT READ" twice over in the prototype; word it once.
- The comments in `collect` that describe "the pass's ONE deadline starts here" and "R2-3: the fetch is given only
  what is left" are now false and go.
- Review: this is a redesign of a contract two rounds asserted, so it owes one review half on the result, briefed that
  the reversal of R1-CX-5 is by this document and is not a finding.

## The prototype, whole

```diff
@@ _worktree_records
-                    "bare": "bare" in rec, "head": rec.get("HEAD") or None})
+                    "bare": "bare" in rec, "head": rec.get("HEAD") if (rec.get("HEAD") or "").strip("0") else None})
@@ ask_copies, the worktree-HEAD source
+            rc, top = run(["git", "rev-parse", "--path-format=absolute", "--show-toplevel"], root, max(left(), 0.01))
+            here_path = top.strip() if rc == 0 and top.strip() else str(root)
             for r in _worktree_records(out):
-                if not r["bare"] and r["head"] and r["head"] not in listed:
+                if not r["bare"] and r["head"] and r["head"] not in listed and r["path"] != here_path:
                     heads.setdefault(r["head"], []).append(r["path"])
         if heads and master:
-            rc, out = run(["git", "rev-list", *sorted(heads), "--not", master], cwd, max(left(), 0.01))
+            rc, out = run(["git", "rev-list", "--ignore-missing", *sorted(heads), "--not", master], cwd, max(left(), 0.01))
@@ collect, the top
-    asks_deadline = time.monotonic() + ASKS_BUDGET_S
     own_asks: dict = {}
@@
     own_reader = threading.Thread(target=read_own_asks, name="ask-own", daemon=True)
-    own_reader.start()
-    rc, out = run(["git", "fetch", "--quiet", "origin", ASK_FETCH_REFSPEC], root,
-                  min(60, max(asks_deadline - time.monotonic(), 0.01)))
+    rc, out = run(["git", "fetch", "--quiet", "origin", ASK_FETCH_REFSPEC], root, 60)
@@ collect, where the ask pass starts
+    asks_deadline = time.monotonic() + ASKS_BUDGET_S      # the pass owns its clock: it starts when the pass does
+    own_reader.start()
     try:
         if main_why:
@@ collect, after the own read
     if "exc" in own:
-        errors["asks"] = f"{ASKS_REL}/ NOT READ ({type(own['exc']).__name__}: {_SS.clean(own['exc'], 120)})"
+        items, problems = [], [f"{ASKS_REL}/ in this checkout NOT READ ({type(own['exc']).__name__}: "
+                               f"{_SS.clean(own['exc'], 120)})"]
     else:
         items, problems = own.get("got") or ([], [...not read within the budget...])
-        try: ... (merge, problems, needs, errors — only on this branch)
+    try: ... (the same lines, one level out: they run whether or not the read raised)
```

## Bounds of this review

- The probes drive `ask_copies` and `collect` with a fake runner for `git fetch` and `gh`; no network call was made, so
  a real slow fetch was simulated, not observed.
- "The run was never bounded by 60 s" is read from the timeouts in `collect` on `origin/master` (fetch 60 s, the `gh`
  calls 30 s each), not measured against the served Refresh.
- The prototype was run against the existing suite and the eight scenarios above only; it has no cases of its own and
  no mutation was run on it.
- Verified against commit `2fa52336`; a later fold moves the subject.
