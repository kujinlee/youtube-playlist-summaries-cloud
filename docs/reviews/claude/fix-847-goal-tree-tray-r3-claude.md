Reviewed head: 9c468c863a1b0648c61e48f1279516f7ba5c0997

# fix-847-goal-tree-tray — round 3, Claude half

Subject: `git diff d6f440d8..9c468c86` (the round-2 fold, 4eb34957 + 9c468c86), read against the whole feature
`git diff fdcffab1..9c468c86 -- scripts/`. Worktree `.claude/worktrees/review-847-r3cl`, detached at the head above.

## Gates run (each rc read as its own command)

| Command | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | rc=0, 696/696 |
| `python3 scripts/brief-compose.py --self-test` | rc=0, 281/281 |

Mutations were applied by hand on a COPY (`git archive HEAD` into a scratch dir), never in the worktree, and the
goal-tree suite run against each:

| Mutation (on the copy) | Result |
|---|---|
| A. `subprocess.run(..., timeout=left)` -> `timeout=COMPOSE_TIMEOUT` | **SURVIVES** — 696/696 |
| B. `if not why and left <= 0:` -> `if False:` | **SURVIVES** — 696/696 |
| C. `deadline = clock() + COMPOSE_TIMEOUT` -> `+ 10 * COMPOSE_TIMEOUT` | killed, 695/696 |
| D. brief-compose `if deadline is not None and clock() > deadline:` -> `if False:` | killed by goal-tree (695/696) and by brief-compose (280/281) |

## Verification of the round-2 items

**R2-M1 — one deadline over the search and the compose.** The search half holds: `find_source` checks the
deadline before each candidate read, goal-tree passes it, and the slow-clock case (four tray-less pages newer than
the one tray page, clock +10 s per reading) goes red when the deadline is not passed (the manifest's new mutation,
and C/D above). brief-compose's own callers (`main` at `brief-compose.py:2021`, and the self-test callers) pass no
deadline and are unchanged; its new case pins that with a clock reading 1e18. **The compose half does not hold as a
guarded property**: see F2 and F3 — "the compose gets only the remaining time" and "none left -> no compose" can
each be reverted with the whole suite green.

**R2-L1 — `_replace_into` resolves the symlink.** Holds for the ordinary case and its case can fail (the manifest
mutation). Adversarial inputs (scratch dir outside the repo, `_replace_into` called directly):

| Input | Result |
|---|---|
| relative symlink `rel.html -> sub/r.html` | link kept, target written — correct |
| dangling link, target's directory exists | target created, link kept — correct |
| symlink loop `a.html <-> b.html` | realpath returns the path itself; the loop link is replaced by a file — acceptable, written |
| dangling link into a directory that does not exist | **raises FileNotFoundError** from `mkstemp` (see F4) |
| link into a read-only directory | **raises PermissionError**, target unchanged (see F4) |
| cross-device | cannot happen by construction: `mkstemp(dir=path.parent)` puts the temp file beside the RESOLVED target, so the rename is always within one directory |

**Is the deadline end-to-end?** No, and the fold does not claim it is: its comment and docstring say "ONE deadline
over the tray search AND the compose". Outside it: `load_answers`, `page_fragment`, `split_timeline`,
`assert_wired(shell)` before; `composed.read_text`, the splice, and the two `_replace_into` writes (one ~26 MB) after.
Round 1 measured the whole real `--page` build at 12.6 s, so the unbounded remainder fits the Refresh's 60 s beside a
30 s deadline today. A single huge candidate read inside the search is unbounded too (the check is between reads),
but the one huge page in the served root is the excluded goal-tree page itself. No finding filed for either; noted.

## Findings

### F1 — MEDIUM — one unreadable or dangling `*.html` in the served root kills the whole page build (no page, no tray-less fallback)
- **Evidence:** `goal-tree.py:write_page` calls `_sibling("brief-compose").find_source(...)` IN-PROCESS and catches
  only `SystemExit`. `find_source` raises `OSError` for a candidate it cannot stat or read: the sort key's
  `f.stat()` on a dangling symlink (FileNotFoundError) and `p.read_text(...)` on an unreadable page
  (PermissionError). Either escapes `write_page`; neither the page nor the side fragment is written.
- **Command:** a scratch served root holding a real tray page (mtime 2020) plus, in turn, `unreadable.html`
  (chmod 000) and `dead.html -> gone.html`; `EXPLAINER_SERVE_ROOT` set to it; `write_page(root/"goal-tree.html", [snap], ...)`
  with a minimal valid snapshot. Baseline: `why=''`, page written. Unreadable: `write_page RAISED PermissionError`,
  page: False. Dangling: `write_page RAISED FileNotFoundError`, page: False.
- **Before the round-1 fold** the search ran inside the brief-compose subprocess: the same dangling root gives
  `brief-compose.py ... rc=1` with the FileNotFoundError on stderr, which `write_page` turned into a tray-less page
  saying why. The docstring's contract — "a missing tray is NOT fatal" — is broken by the in-process move.
- **Fix:** catch `Exception` (not only `SystemExit`) around the in-process `find_source` call and make it `why`
  (named with its type), plus a case with one dangling candidate asserting the tray-less page is written.
- **fix_induced:** yes — by the ROUND-1 fold (e20f3417, R1-L3 moved the search in-process), not by round 2's.

### F2 — MEDIUM — "the compose gets only the remaining time" is unguarded: `timeout=left` -> `timeout=COMPOSE_TIMEOUT` survives
- **Evidence:** `goal-tree.py:write_page`, `r = subprocess.run(cmd, ..., timeout=left)`. No case drives a search that
  consumes part of the deadline and then a compose that runs past what is left; the R2-M1 case stops in the search,
  and no case reaches `subprocess.TimeoutExpired` at all (`grep -n "did not finish in"` finds only the message line,
  no case asserts it). Mutation A above: 696/696.
- **Why it matters:** reverted, search + compose can again take up to 2 x 30 s — exactly R2-M1's defect (the
  Refresh's 60 s eaten before the tray-less page is written), with the whole suite green.
- **Fix:** a case with a clock that consumes, say, 25 s in the search and a `composer` seam that sleeps past the 5 s
  left (or a fake clock + a composer that sleeps a little longer than `left`), asserting the tray-less page and the
  "did not finish in the ... left" reason; and a manifest mutation for `timeout=left`.
- **fix_induced:** yes — round 2's fold (4eb34957) introduced `left` without a case for it.

### F3 — LOW — "none left -> no compose" is unguarded: deleting the `left <= 0` branch survives
- **Evidence:** `goal-tree.py:write_page`, `if not why and left <= 0: why = "... brief-compose was not started"`.
  Mutation B above: 696/696. Deleted, `subprocess.run(timeout=<= 0)` still STARTS the brief-compose interpreter and
  then kills it on TimeoutExpired, and the page says "did not finish in the -Ns left" — the outcome is still a
  tray-less page, but the claim "was not started" and the branch the fold describes are guarded by nothing.
- **Fix:** a case with `tray_source` given (search skipped) and a clock that jumps past the deadline between the
  two readings, asserting "was not started" and that a `composer` seam which would leave a marker file left none;
  a manifest mutation for the branch.
- **fix_induced:** yes — round 2's fold.

### F4 — LOW — a symlinked served page whose target directory is missing or read-only now raises instead of being written
- **Evidence:** `goal-tree.py:_replace_into`, `path = pathlib.Path(os.path.realpath(path))` then
  `tempfile.mkstemp(dir=path.parent, ...)`. Dangling link into a missing directory: `FileNotFoundError`; link into a
  read-only directory: `PermissionError` (table above). Before the fold both would have replaced the link with a
  regular file and the page would be served. The failure is loud (a traceback from `--page`), not silent, and both
  inputs are exotic (`find ~/explainers -maxdepth 1 -name '*.html' -type l` lists none today), hence LOW.
- **Fix (if wanted):** on an OSError from the resolved target, fall back to replacing the link itself and say so on
  stderr; or document the refusal as intended. A case for the dangling-into-missing-dir input either way.
- **fix_induced:** yes — round 2's fold (R2-L1).

### F5 — LOW — brief-compose's new deadline clause has no manifest mutation
- **Evidence:** `scripts/brief-compose.py:find_source`'s `if deadline is not None and clock() > deadline:` is a new
  guard in a manifested script; `scripts/mutations/brief-compose.json` and its expected count are unchanged in the
  fold. Mutation D shows both suites WOULD kill it, so this is a missing manifest row, not a missing case.
- **Fix:** one mutation row naming the brief-compose R2-M1 case; bump brief-compose's expected count.
- **fix_induced:** yes — round 2's fold.

## Thrashing (Phase 6 arming)

Round 2's two findings (R2-M1 the search moved in-process lost the subprocess bound; R2-L1 the rename replaced a
symlink) were both caused by round 1's fold (R1-L3). This round's F2, F3, F4 and F5 are caused by round 2's fold, in
the same component (`goal-tree.py:write_page` / `_replace_into` and the tray search it now drives). That is two
consecutive rounds whose findings came from the previous round's own fix, in one component — **the THRASHING
condition is met** (`docs/dev-process.md`, Phase 6). F1 is a further round-1-fold defect found late. A redesign that
removes the class: keep the tray search inside a bounded, exception-isolated step (e.g. run `find_source` in the
same subprocess under the same deadline, so its every failure is a `why`), rather than patching each in-process
failure mode in turn.

No BLOCKER.

VERDICT: NOT CONVERGED
