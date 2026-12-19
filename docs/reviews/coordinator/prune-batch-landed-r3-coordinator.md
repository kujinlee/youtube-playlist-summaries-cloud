# Round 3 — `prune-batch-landed` (backlog #982) — coordinator — fold of the Codex half — 2 High, both fixed

```yaml
round: 3
fixes_nontrivial: true
subject: prune-batch-landed
halves:
  codex: ran
  claude: gap
findings:
  - {id: R3-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: archive-skip, disposition: fixed}
  - {id: R3-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: work-state, disposition: fixed}
```

REVIEW GAP: claude — alternation

The Codex half reviewed `a454bfd0a`: `docs/reviews/codex/prune-batch-landed-r3-codex.md` (2 High). The danger
direction is still archiving or hiding a checkout that holds work found nowhere else. Both fixes move toward
KEEP or SHOW.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| R3-CX-H1 | High | fixed | **Problem.** A record for archive path P still hid a DIFFERENT worktree registered at P later.<br>**Fix.** New `archived_at(main)` returns `{archive path: HEAD the line recorded}`. It parses the same well-formed lines as `archived_moves`, through a shared `_archived_records`. `goal-tree.list_checkouts` and `gen-work-lines.plan_dirs` now skip a checkout only when git registers it at P AND its `HEAD` equals the recorded one. A mismatch, or a HEAD field that is not a commit id, SHOWS the checkout.<br>**Why HEAD.** It is the smallest durable identity. Every 8-field line already carries it (field 4), so records written before this fold still parse and still match, and none is re-shown. It does not change while a checkout sits archived. The admin directory name under `.git/worktrees` was rejected: `git worktree remove` frees that name, and a new worktree with the same basename takes it back.<br>**Bound.** A different worktree at the very same archive path AND at the very same commit is still skipped.<br>**RED→GREEN.** goal-tree case "⭐ backlog #982 r3 CX-H1: …" registers `HEAD 2` at a path recorded with `HEAD 1`. It failed (855/856) before the fix and passes after (856/856). gen-work-lines WT1b gains a row: a recorded path at another HEAD (`f`×40) is read. It failed (45/46) before and passes after (46/46). New archiver pure case "982 r3 CX-H1: archived_at names …".<br>**Not affected.** `check-stalled-work` skips by OLD path, and only when that path is no longer a directory. A new worktree at the old path is a directory, so it is still asked. |
| R3-CX-H2 | High | fixed | **Problem.** The work-state keep applied only to detached checkouts.<br>**Fix.** The check is now `keep_work_state(row)`, which uses the same single definition, `gen-work-lines.WORK_STATE_DIRS`. Both `evaluate_detached` and the branch `evaluate` call it, so a BRANCH checkout holding a file under those directories is KEPT.<br>**RED→GREEN.** New fixture `plan` is a twin of `ok` (merged, clean, archivable) plus an ignored `.claude/plans/x.md`. Before the fix it was ARCHIVED (165/173: it appeared in WOULD-ARCHIVE). After the fix it is "KEPT plan: work-state file .claude/plans/x.md", and `ok` is still archived (174/174). |

## Mutations (each killed by hand on a scratch copy by its named case — no sweep, no `--allow-long-local`)

| Manifest | Mutation | Killed by |
|---|---|---|
| prune-merged-worktrees | NEW: `keep_work_state(row)` removed from `evaluate` | "KEPT plan: work-state file .claude/plans/x.md" |
| prune-merged-worktrees | NEW: `archived_at` records `""` instead of the HEAD | "982 r3 CX-H1: archived_at names …" |
| prune-merged-worktrees | RE-BOUND CL2-H1 (`if held:` → `if False:`, now in `keep_work_state`) | "982: KEPT dplan …" |
| goal-tree | NEW: the skip ignores HEAD (`real not in moved`) | "⭐ backlog #982 r3 CX-H1 …" |
| goal-tree | RE-BOUND #815, #982 and r1 CX-H3 to the identity-matching skip, same intent | their r1 cases |
| gen-work-lines | NEW: the skip ignores HEAD (`realpath(t) in moved`) | "⭐ WT1b backlog #982 r1 …" |
| gen-work-lines | RE-BOUND "reverses git's order" and "#982 r1 reads a recorded move" to the new `zip(trees, heads)` loop | WT1, WT1b |

Pins: prune-merged-worktrees 86 → 88, goal-tree 835 → 836, gen-work-lines 27 → 28.

## Was either finding caused by the r2 fold? — No, confirmed

- **H1.** Path-only keying predates r2. At the r1 fold (`b6e39ea61`), goal-tree already read
  `if not r["bare"] and real != me and real not in moved`, and gen-work-lines already read
  `{os.path.realpath(d) for d in mod.archived_moves(main).values()}`. r2 (CL2-M1) only tightened which lines count.
- **H2.** r2's CL2-H1 added the work-state keep to DETACHED checkouts only. The branch case was an acknowledged
  bound in the backlog #982 row, which said "a plan inside an archived BRANCH checkout is no longer read". r2 left
  that gap open; it did not create it.

Neither finding is fix-induced, so this round adds no thrashing evidence.

## Bound: checkouts archived BEFORE this fix are not re-examined

A branch checkout the archiver moved before this fold, while holding an ignored plan, stays archived. The
readers keep skipping it, because its record is well formed and its HEAD still matches. The real archive held 0
such plans in 99 (the r1 measurement). The backlog #982 row states this bound, together with the
same-path-same-HEAD bound above.
