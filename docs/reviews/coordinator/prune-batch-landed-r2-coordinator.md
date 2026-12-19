# Round 2 — `prune-batch-landed` (backlog #982) — coordinator — fold of the Claude half — NOT CONVERGED (1 High)

```yaml
round: 2
fixes_nontrivial: true
subject: prune-batch-landed
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL2-H1, severity: High, aim: deliverable, fix_induced: true, component: detached-rules, disposition: fixed}
  - {id: CL2-M1, severity: Medium, aim: deliverable, fix_induced: true, component: archive-skip, disposition: fixed}
  - {id: CL2-L1, severity: Low, aim: deliverable, fix_induced: true, component: detached-rules, disposition: fixed}
  - {id: CL2-L2, severity: Low, aim: deliverable, fix_induced: true, component: archive-skip, disposition: fixed}
  - {id: CL2-L3, severity: Low, aim: deliverable, fix_induced: true, component: archive-skip, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 2 is the Claude half only; round 3 is the Codex half).

The Claude half reviewed `a64574b2f`: `docs/reviews/claude/prune-batch-landed-r2-claude.md` (1 High, 1 Medium,
3 Low). Every finding came from the r1 fold. The danger direction is still archiving or hiding a checkout that
holds work found nowhere else, and every fix below moves toward KEEP or SHOW.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| CL2-H1 | High | fixed | `evaluate_detached` KEEPS a detached checkout that holds any file under the git-ignored work-state directories a reader looks for. The list has ONE definition, `gen-work-lines.py:WORK_STATE_DIRS` (`.claude/plans/`, the plan reader's own `PLANS_REL`, plus `.superpowers/` and `.remember/`). The archiver imports it (`work_state_dirs`), and `work_state_held` walks those directories. A link, a non-directory at that name, or an unreadable directory also KEEPS the checkout, and so does a list that cannot be loaded. Generic ignored output still does not keep a checkout. RED→GREEN with `probe_plan.py`: before the fix, `dplan` and `dsdd` were ARCHIVED and `plan_dirs` afterwards gave `['m']`. After it, both are KEPT "work-state file .claude/plans/2026-12-16-open.md (git-ignored, ...)" and `plan_dirs` gives `['m', 'dplan', 'dsdd']`. Suite fixtures: `dplan`, `dsdd` and `dremember` are KEPT. The adjacent negative, `dplanempty`, holds an empty `.claude/plans/` plus `node_modules/`, `.next/` and `__pycache__/` files, and it is archived. The real-run case asserts that `dplan` is still a directory and that `plan_dirs` still lists it. Mutation (`if held:` → `if False:`) killed by "982: KEPT dplan (...)". |
| CL2-M1 | Medium | fixed | `archived_moves` now counts an `archived` line only when it has exactly `LOG_FIELDS` (8) fields and both paths are absolute. Anything else is ignored, so a reader reads more. A `failed` line still un-records an entry from any line of 6 or more fields, again toward SHOWING. RED→GREEN with `probe_empty.py`, run from inside `live`. Before: `plan_dirs` gave `['main']` and `list_checkouts` gave `([], None)`. After: `['main', 'live']`, and `live` is listed. The pure case gains four lines (an empty archive path, a relative archive path, a relative old path, and a 7-field line), and none of them counts. Mutation (the guard → `len(f) >= 7`) killed by the CX-H3 `archived_moves` case. The two r1 parser mutations were re-bound to the edited lines with the same intent, and both were killed. Bound: a run with a relative `--archive-dir` now logs a relative archive path, so a reader reads that checkout again. This fails toward SHOWING. |
| CL2-L1 | Low | fixed | (1) New case: `evaluate_detached` on `dmaster`, which is past every rule, through `_StatusFails` (where `git status` exits 128) gives `["git status exited 128"]`. The same checkout through a plain `Budget` gives `[]`. Mutation (`if rc != 0:` → `if False:` on the detached path) killed by that case. (2) New gen-work-lines case WT1c: `ARCHIVER` (now a module constant, the seam) points at a file that raises. `plan_dirs` lists both checkouts, although the log names `_wt` as archived, and it returns the note. Mutation (`except Exception` → `except ZeroDivisionError`) killed by WT1c. |
| CL2-L2 | Low | fixed (bound) | The `archived_moves` docstring now states the bound. It is keyed by OLD path, so a reused old path (archived to D1, a new worktree made there, then archived to D2 or FAILED) drops D1 from the map. D1 is then listed and measured again, which reads more and never hides. The backlog #982 row says the same. |
| CL2-L3 | Low | fixed | The "~130 ms" figure is replaced, in the `archived_dests` docstring and in the backlog #982 row, by the r2 measurement (`time_import.py`, 2026-12-16, against the main checkout): 57-66 ms on the first call and about 10 ms after. |

## Correction to the r1 coordinator doc

The r1 doc's CL-L2 row says each reader "has a case and a mutation narrowing the `except`". That was true for
goal-tree and check-stalled-work, and false for gen-work-lines. Its manifest had only the skip mutation, and no case
planted a broken archiver (r2 CL2-L1, item 2). Both now exist (WT1c and its mutation), so the claim holds from this
fold on. The r1 doc is left unedited.

## Verification

- Self-tests on the fold: `prune-merged-worktrees.py` 171/171 (167 + 4: the CL2-L1 status case and three CL2-H1
  KEPT cases); `gen-work-lines.py` 46/46 (45 + WT1c); `check-banner-armed.py` 247/247; `check-stalled-work.py`
  348/348; `goal-tree.py` 855/855, run concurrently with the previous two, with no timing flake this time;
  `gen-backlog-page.py` 284/284 after the backlog edit.
- Mutations: 4 new (3 for the archiver, 1 for gen-work-lines) and 2 re-bound, none retired. Each was killed by hand by
  its named case on a copy of `scripts/`. The first CL2-M1 edit (`if True:`) crashed the suite with an IndexError
  instead of failing by name, so it was re-written as `len(f) >= 7` and then killed by name.
- `check-plan-code.py --anchors .`: every anchor resolves exactly once (118 manifests, 9364 entries). Pins:
  `prune-merged-worktrees.py` 86 and `gen-work-lines.py` 27, each equal to its manifest count.
- Not run: the archiver's real mode on the real repository, and a real-repo dry run. No real worktree was moved.
