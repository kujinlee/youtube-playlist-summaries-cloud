Reviewed head: 12cf07b3222982dccab57a5b35e7de5deb716e45

# explain wave 2 Task 11, review round 1 (Claude half)

Scope: `git diff explain-w2-t10...HEAD`. That covers dd63fcee6 (the build), c71c9005a (the sweep-growth row), and the
two merges of explain-w2-t10.

## What was run (all at 12cf07b32)

| Check | Result |
|---|---|
| `gen-backlog-page.py --self-test` | 325/325 passed, rc 0 |
| `regen-pages.py --self-test` | 159/159 passed, rc 0. In a `git archive` copy with no repository it reports 158/158 plus one NOT RUN line: "the real-main-checkout refusal case", an existing case that needs a repository |
| `brief-compose.py --self-test` | 343/343 passed, rc 0 |
| `check-explain-waves.py --self-test` | 244/244 passed, rc 0 |
| `check-explain-waves.py --wave 2 --run` (bare) | 10 met, 3 not met (no-backlog-refusal, tray-on-first-page, suites-fresh: Tasks 12 and 13), rc 1. The rc 1 is the ratchet: met targets were not passed in `--require` |
| the same with W-5's exact `--require` list | 10 met, 3 not met, rc 0 |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once, 121 manifests, rc 0 |
| `check-sweep-growth.py --base origin/master` (fork point 35f8b7c48) | growth 372.0 s, allowance 373 s from 5 rows, OK |
| `~/explainers/backlog-table.html` mtime | 1797810312 before and after every run above: never written |

## Hunt (1): the one rule

- **No second rule.** `default_out` is `_brief_compose().served_root(env) / PAGE_NAME` (scripts/gen-backlog-page.py:113-124). `main` catches the
  `SystemExit` and prints its message, rc 2 (:5263-5267). That message is the composer's, unchanged.
- **Resolved in main, never at import.** I applied mutant m4: compute `default_out()` at module top. Six cases went red,
  including behaviour 7, 3, 4 and 6.
- **A refused root creates nothing.** Behaviours 3 and 4 read `made` off the disk. The m1 mutant (writing to the home
  directory) turns them red.
- **`<cwd>/docs/explainers` is made only after the page builds.** I applied mutant m5: move the `mkdir` up to just
  after the root is resolved. Behaviour 4b went red, on its "a build the generator refuses makes nothing" half.
- **`--out` wins.** I applied mutant m6: ignore `args.out`. Behaviour 5 and seven other cases went red.
- **How the variable is read, each run with `--print-out`:**

| `EXPLAINER_SERVE_ROOT` | `--print-out` printed | rc |
|---|---|---|
| empty, or only whitespace | `$HOME/explainers/backlog-table.html` (same as unset) | 0 |
| `~/explainers` | expanded to the absolute home path | 0 |
| `~/nonexistent-xyz` | the composer's "names no directory" refusal | 2 |
| `relative-missing` | the same refusal | 2 |
| `docs/explainers` or `./docs/explainers` | the RELATIVE path `docs/explainers/backlog-table.html` | 0 |

  Every row matches `served_root`. The relative case is finding L1.

## Hunt (2): the hook

- **When `--print-out` fails, the hook is loud.** It prints to stderr and exits 2, on every Edit/Write.
  - Mutant h2 (print-out failure goes silent, exit 0) turns the "names a FILE" hook case red.
  - Mutant h1 (`PAGE="$HOME/explainers/…"` restored) turns all three new hook cases red.
  - A missing python3 still exits 0 silently, earlier, at the `FILE_PATH` parse (`|| exit 0`). That was already so
    before this task.
- **The stale check, the `.failed-for` marker and the validation run.** The stale check and the `.failed-for` marker
  follow `$PAGE`. The validation run still passes an explicit `--out "$VDIR/backlog-table.html"`.
- **Cost.** `--print-out` runs BEFORE the `case` trigger, on every Edit/Write (the matcher is `Edit|Write`). It cannot
  move after the trigger, because the mtime arm needs `$PAGE`. This is finding L3.

## Hunt (3): did Task 11 create a user-visible break?

**No new break; the page moved into the served root.** I ran it in-process with `HOME=<D>/home` and
`EXPLAINER_SERVE_ROOT=<D>/root`:

```
server ROOT (serves /backlog-table from): <D>/root
marker writer target (generated_page):     <D>/home/explainers/backlog-table.html.regen-failed
generator writes (default_out):            <D>/root/backlog-table.html
origin/master generator wrote (pre-T11):    <D>/home/explainers/backlog-table.html
```

- **Before Task 11,** under a set root, the page was written where the server does not serve. `/backlog-table` was
  absent or frozen.
- **After Task 11 merges,** the page is written where it is served, and Refresh (`regen-pages --page`, master's
  generator, the server's env) rebuilds it there.
- **What stays split is the FAILED banner.** The `.regen-failed` marker still goes beside `GENERATED_DIR`, so `/_stale`
  on the served page never says "failed". That was already true before; regen-pages' new BOUND comment says it. The
  stale doc comments are finding L4.

## Hunt (4): do the new cases fail when the behaviour is removed?

Every mutant ran in a `git archive` copy of HEAD with `HOME=<copy>/_home` and `EXPLAINER_SERVE_ROOT` removed. Every one
was killed. Neither the real `~/explainers` nor the repository was touched: the mtime is unchanged, and `git status`
shows only the concurrent Codex half's files.

| Mutant | Red cases |
|---|---|
| m1 DEFAULT_OUT restored (manifest) | behaviours 1, 3, 4, 4b, 6-refusal |
| m2 mkdir dropped (manifest) | 4b, 2, 5, Task 7 b2 |
| m3 print-out prints home (manifest) | 6 generator half |
| m4 root read at import | 7, 3, 4, 6 (+2) |
| m5 mkdir before build | 4b |
| m6 `--out` ignored | 5 (+7) |
| m7 refusal rc 1 | 3, 4, 6 |
| h1 hook holds `$HOME/explainers` | all 3 new hook cases |
| h2 hook silent on print-out failure | the FILE-root hook case |

## Hunt (5): counts and pins

- **Case counts.** gen-backlog-page 325 and regen-pages 159 match the docstrings.
- **Manifest counts.** The gen-backlog-page manifest has 135 entries and check-explain-waves 168; `expected_mutations.py`
  matches both.
- **The sweep-growth row.** It records 96 s for 3 × 22.2 s + 1 × 30.0 s = 96.6 s. That is rounded DOWN, where the two
  rows before it rounded up. It does not matter: the branch total is covered (372.0 s against 373 s).
- **W-5.** It requires `w2-page-under-project-root` in `ci.yml` and in `W5`.
- **The target catches a regression.** I ran `--only w2-page-under-project-root` in the m1 copy (after a `git init`
  there). It read **NOT MET**: "page …/world/home/explainers/backlog-table.html NOT inside the page root,
  <HOME>/explainers/backlog-table.html EXISTS". Under `--require` that is rc 1.

## Findings

### L1 (LOW): the hook and the publisher resolve the page path in different places, so they can disagree; when they do, every Edit/Write runs a full rebuild

Lines: .claude/hooks/regen-backlog-page.sh:63, scripts/regen-pages.py `launch` (`cwd=tree`), scripts/brief-compose.py:124-141.

Two different calls decide where the page is:
- The hook asks THIS checkout's generator, from the hook's cwd.
- The page is published by origin/master's generator, run with `cwd=<fresh clone>`, which is deleted after the run.

**Disagreement (a): a relative root.** `served_root` accepts a relative `EXPLAINER_SERVE_ROOT` and returns it relative.
- Run from a directory holding `docs/explainers`, the generator printed `wrote docs/explainers/backlog-table.html` and
  wrote it under that cwd.
- `--print-out` from the worktree printed the relative `docs/explainers/backlog-table.html`, and the worktree's
  `docs/explainers/backlog-table.html` did not exist.
- Under regen-pages the cwd is the clone. So the published page lands in a directory that is deleted after the run, and
  it exits 0. On success the hook removes `.failed-for`, so nothing stops it repeating.
- At the next Edit/Write the hook finds "no page yet" and runs the validation and a fresh-clone rebuild again. The page
  never appears.

**Disagreement (b): before the merge.** With any root set, master's generator (before Task 11) writes `~/explainers`,
while the hook looks in the root. The same loop follows.

- **Verified:** the relative write into the cwd, and the hook-side relative path (both run above).
- **UNVERIFIED by run:** the loop itself through a real regen-pages call. Running it would build into a real page root.
  It follows from `launch(..., cwd=tree)` and the hook's `rm -f "$MARK"` on success.
- **Bound:** the documented contract sets an ABSOLUTE `"$PWD/docs/explainers"`, and this session sets none.
- **Possible fix:** have the hook pass `$PAGE` to the publisher, or make `--print-out` print an absolute path and
  refuse a relative root. Either is a `served_root` decision, not a second rule.

### L2 (LOW): the hook captures `--print-out` with `2>&1`, so any stderr on success corrupts `$PAGE`

Line: .claude/hooks/regen-backlog-page.sh:63.

- **Ran:** `PYTHONPROFILEIMPORTTIME=1 python3 scripts/gen-backlog-page.py --print-out 2>&1`.
- **Result:** rc 0 and 174 lines, so `[ -f "$PAGE" ]` is false and the hook reads "no page yet". From then on every
  Edit/Write runs a full regeneration, and `.failed-for` gets a multi-line path.
- The same happens with any Python warning on stderr. The main script is recompiled on every run, so a
  `SyntaxWarning` would print every time.
- **Fix:** capture stdout for the path and stderr separately for the message. Or keep only the last line when rc is 0.

### L3 (LOW): every Edit/Write now pays a full module import, and the measured cost is above the figure in the comment

Line: .claude/hooks/regen-backlog-page.sh:57-63.

- **Measured the same afternoon, on a loaded machine.** The old hook took 0.08-0.14 s on a non-trigger Edit/Write
  payload (run from a scratch copy). The new hook took 0.40-0.45 s. `--print-out` alone took 0.32-0.34 s.
- **The comment says** "MEASURED 0.19-0.20 s".
- **Why it costs this much.** `--print-out` imports the 5,000-line generator and the composer just to compute
  `served_root`.
- **Accepted by design**, but the figure should carry its conditions, or `--print-out` should be made cheap (return
  before the heavy imports run).

### L4 (LOW): two comments now state a premise Task 11 made false

Lines: scripts/explainer-serve.py:527-534, scripts/regen-pages.py:588 (`mark_pages` docstring).

- **explainer-serve.py** still says every REGENERABLE generator writes "a hard-coded `DEFAULT_OUT =
  pathlib.Path.home() / "explainers" / …` … whatever `EXPLAINER_SERVE_ROOT` says".
- **regen-pages.py** still says "every generator's hard-coded DEFAULT_OUT directory".
- **Neither is true any more.** gen-backlog-page has no `DEFAULT_OUT` and follows the variable. The behaviour is
  as hunt (3) shows: under a set root the marker and the page now sit in different directories. That is stated only in
  the new regen-pages self-test comment, not where a reader of the marker code looks.
- **Verified:** the in-process run in hunt (3).
- **Worth filing:** the FAILED banner under a custom root, for the backlog page at least, now that its page IS served
  there.

## Verdict

No BLOCKER, HIGH or MEDIUM. All four findings are LOW. Each plan behaviour (1, 2, 3, 4, 4b, 5, 6, 7) holds, and each
new case was seen to die when the behaviour its name claims was removed.

VERDICT: CONVERGED
