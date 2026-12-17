# Round 4 (the round cap) — `prune-batch-landed` (backlog #982) — coordinator — fold of the Claude half — 1 BLOCKER, 1 High fixed, 1 Low noted

```yaml
round: 4
fixes_nontrivial: true
subject: prune-batch-landed
halves:
  codex: gap
  claude: ran
findings:
  - {id: R4-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: self-test, disposition: fixed}
  - {id: R4-CL-H1, severity: High, aim: deliverable, fix_induced: true, component: work-state, disposition: fixed}
  - {id: R4-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: work-state, disposition: noted}
```

REVIEW GAP: codex — alternation

The Claude half reviewed `b6786cf4e`: `docs/reviews/claude/prune-batch-landed-r4-claude.md` (1 BLOCKER, 1 High, 1
Low). At the cap only a BLOCKER reopens the branch. The High is fixed in the same fold because its fix is fully
specified (narrow the keep to what a reader opens), and it fails toward KEEPING, so the fix moves only checkouts
that hold nothing a reader opens.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| R4-CL-B1 | BLOCKER | fixed | **Problem.** `check-fixture-variation.py` exited 1 on 10 parameters (red since the r1 fold).<br>**Fix — all 10 VARIED, none exempted.** Each new call changes ONE input and asserts the reason that input alone decides.<br>`evaluate_detached` (`prune-merged-worktrees.py`, `_detached_world`): `row` (dunpushed: "records 1 commit(s)"), `now` (under 24 h: "moved under 24 h ago"), `refused` (this HEAD: "git refused to move it before"), `landed` (dpr: "not in origin/master nor in a merged PR" → none, `via` "detached, in br-pr …"), `unfetched` (a merged PR not fetched here 30 min ago), `published` (dgone: "records 1 commit(s) … in no merged PR" → none), `b` (the explicit `Budget(30.0)` calls beside the existing `_StatusFails` one, whose case already shows the outcome change).<br>`evaluate.published`: the same dgone checkout through `evaluate`, `published=[]` vs `[gone_head]`, the same two outcomes — so the pass-through is guarded at its call.<br>`archived_aware.main` and `.present` (`check-stalled-work.py`): another main with no archiver log, and a stub `present`; `moved` is then answered by `present` ("asked moved") where under the real main it is `False`.<br>**Result.** `check-fixture-variation.py`: rc 0 ("fixture variation OK — 3426 parameter(s) …"). prune 174 → 180 (3 B1 cases, 3 H1 cases), check-stalled-work 348 → 349. |
| R4-CL-H1 | High | fixed | **Problem.** `WORK_STATE_DIRS` held the whole of `.remember/`, so a hook-written `.remember/compaction/<id>/snapshot.md` KEPT a checkout. 86 of the 103 archived checkouts hold one.<br>**Fix.** ONE definition, renamed `gen-work-lines.WORK_STATE_PATHS = (PLANS_REL + "/", ".superpowers/sdd/", ".remember/remember.md")`, imported by the archiver (`work_state_paths`). Derived from the readers: `.claude/plans/` is `plan_dirs` (goal-tree, check-banner-armed); `.superpowers/sdd/` is where the subagent-driven-development skill's `sdd-workspace` keeps a plan's ledger (no script in this repo opens `.superpowers/`; `.superpowers/brainstorm/` is a disposable visual companion); `.remember/remember.md` is `check-handoff-path.CONSUMED_PATH`, the file the SessionStart reader opens. `.remember/compaction/` (`compaction-state.SESSIONS_REL`) is read only by the session that wrote it, and its capture also sits in the main checkout.<br>**RED→GREEN.** New `_world` twins of `ok`: `capture` (only `.remember/compaction/sess-1/snapshot.md`) is ARCHIVED, `handoff` (`.remember/remember.md`) is "KEPT handoff: work-state file .remember/remember.md". Under the old definition the prune suite is 171/180 ("ARCHIVED capture: got 'KEPT'"); under the new, 180/180. New gen-work-lines case "⭐ backlog #982 r4 CL-H1 …" asserts the handoff entry IS `CONSUMED_PATH` and no entry covers a `SESSIONS_REL` capture.<br>**Measured on the real archive** (paths listed, no content read): `work_state_held` over the 103 archived checkouts — old rule 86 held, new rule 0. |
| R4-CL-L1 | Low | noted | No change. The bound "checkouts archived before this fix are not re-examined" is now measured, not assumed: 0 of 103 archived checkouts hold a file under any `WORK_STATE_PATHS` entry. |

## Was either fixed finding caused by an earlier fold? — Yes

- **B1** came from the r1 and r2 folds (new parameters with one call site each); the r3 fold left the set as it was.
- **H1** came from r2's CL2-H1 (the `.remember` entry) and was widened to branch checkouts by r3's CX-H2.
- They are in different components, and r3 → r4 is one round, so this is not the two-consecutive-round thrashing
  pattern in one component.

## Mutations (each killed by hand on a scratch `git archive` copy by its named case — no sweep, no `--allow-long-local`)

| Manifest | Mutation | Killed by |
|---|---|---|
| gen-work-lines | NEW: `WORK_STATE_PATHS` handoff entry widened back to `.remember/` | "⭐ backlog #982 r4 CL-H1 …" (46/47); the same edit also reds prune's "ARCHIVED capture" (171/180) |
| prune-merged-worktrees | none new: `work_state_held` keeps its guards; the CL2-H1 `if held:` mutation is unchanged. The `_world` case renamed "seven" → "eight" is re-pointed in its manifest entry | — |

Pins: gen-work-lines 28 → 29. Docstring case counts corrected to what the suites print: check-stalled-work 349,
gen-work-lines 47, goal-tree 856 (the last two drifted before this fold).

## Checks (this fold's tree)

| Check | Result |
|---|---|
| `check-fixture-variation.py` | rc 0 |
| `prune-merged-worktrees.py --self-test` | 180/180 |
| `gen-work-lines.py --self-test` | 47/47 |
| `goal-tree.py --self-test` | 856/856 |
| `check-stalled-work.py --self-test` | 349/349 |
| `check-banner-armed.py --self-test` | 247/247 |
| `check-diff-coverage.py --self-test` | 61/61 |
| `check-plan-code.py --anchors .` | rc 0, every anchor resolves exactly once (118 manifests, 9,369 entries) |
| `check-selftest-counts.py --only` the three changed suites | verified |
| `check-selftest-counts.py --changed` | NOT CHECKED for check-plan-code and check-shipping-sets (no `node_modules` in this worktree); `check-plan-leak.py --self-test` red on its real-push cases — not touched by this branch |
| `check-reference-namespace.py --base origin/master` | OK |
| `check-docs.py` | OK |
| Real-repo `--dry-run` | KEPT 9, would archive 0. `comp-suite-s4-gate` no longer carries the compaction-capture keep; its only reason is "8 commit(s) not on origin" |
