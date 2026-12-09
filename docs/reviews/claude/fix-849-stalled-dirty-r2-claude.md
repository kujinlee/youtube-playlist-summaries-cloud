Reviewed head: f5921da30f77908a2007f0dc59611b959ceb40f1

# Round 2 — `fix-849-stalled-dirty` — Claude half (adversarial; Codex half is the alternation gap)

Subject: the r1 fold `f5921da3`, against `docs/reviews/coordinator/fix-849-stalled-dirty-r1-coordinator.md`.
Every result below comes from a command run against this head. Probes live in the session scratchpad
(`probe/p.py`, `probe/p2.py`, `probe/mut.py`, `w498/run.py`).

## Gates run

| Check | Result |
|---|---|
| `python3 scripts/check-stalled-work.py --self-test` | **297/297 passed** (38 s) |
| `python3 scripts/check-shipping-sets.py --self-test` (holds the live edge pin) | **214/214 passed**: the live set equals 397 / `c8d15be86cd06996` |
| Mutation pin | `check-stalled-work.json` has 190 entries; `expected_mutations.py` says 190 |
| Hand-applied mutant: `R1-CL-M1: the builder pass runs on the WHOLE deadline` (scratch copy) | **KILLED** by its named case `⭐ #849 r1 R1-CL-M1 …` |
| Hand-applied mutant: `R1-CL-M2: a CANNOT RUN drops the finished builder pass` (scratch copy) | **KILLED** by its named case `⭐ #849 r1 R1-CL-M2 …` |
| Control for the two mutants: an unmutated scratch copy | 294 passed, 3 failed: F4 ×2 and R2-2, which run the hook script by repo path and fail only because the copy sits outside the repo. Each mutant failed exactly those 3 plus its own named case, so each kill came from that case. |
| #498 witness, on the real tree (`select_manifests` for `scripts/agent-watchdog.py`) | clean: prune-merged-worktrees **True**; under the #498 mutant (`out \|= {…stem.py…}` → `pass`): **False**. check-stalled-work stays True under the mutant, which confirms the old witness had died (R1-CL-H2). The new witness still tests #498's property. |

## Attacks that did NOT break the fold (verified)

- **Symlink loop in the worktree.** A dir symlink pointing back to its parent and a dangling link: the walk ends at once with the right quiet time (7200 s). `os.walk` follows no links, and `linked` only lstats them.
- **A self-loop symlink as the ledger path.** `worktree_present` raises NotADirectoryError, which becomes a NOT READ note. It is never skipped as gone.
- **node_modules nested under a subdir** (`pkg/node_modules/x` written now). It is pruned at any depth, and the quiet time stays 7200 s.
- **Does the walk respect the deadline?** Yes, per entry. A 20,000-file tree with a 0.05 s deadline raised `CannotRun("…passed its time budget")` at 0.05 s.
- **Deadline arithmetic.** `Budget.share` is `min(seconds*0.5, max(0, left()))`, so the builder share can never end after the parent. gh runs on the parent `b` in its own thread, so the builder share takes nothing from it. Both 0.5 shares are bounded by the parent, so the total never passes the deadline.
- **A CannotRun raised inside the builder pass.** Nothing escapes it. `stranded_facts` turns every per-entry exception into a note (CannotRun subclasses Exception, `:294`), and `builder_facts` does the same for the ledger read. A CannotRun from gh or git elsewhere is kept: `pool.shutdown(wait=True)` runs before `held` is read, so a builder pass still in flight finishes inside its share and is attached (`:1281-1285`).
- **Ordering consumers.** Nothing outside `check-stalled-work.py` reads `HOOK_FIRST` or the line order. goal-tree, ci-capacity and prune-merged-worktrees use other symbols, and `.claude/hooks/stalled-work.sh` passes the block through untouched.
- **`cannot_run_report` slicing `[:-1]`.** `render` always appends the summary line last, so the slice drops only that line. An empty `([], [])` pass adds nothing.

## Findings

### R2-CL-M1 — MEDIUM — the "NOTE lines stay uncapped" bound is false for ledger problems: one check prints one note PER BAD LINE

`scripts/check-stalled-work.py:1222` (`[f"builder-unread:the in-flight ledger: {p}" for p in problems]`) and
`:969` (every NOTE line goes into the hook block uncapped). The stated bound at `:89` reads: "NOTE lines are never
capped (a note is a CANNOT RUN, and hiding one is worse than a long block)". That treats a note as one per failed
CHECK. Here a single check (the ledger read) emits one note per unreadable line. `read_ledger` returns one problem per bad line,
and accepts files up to `MAX_LEDGER` = 64 KiB (`session-state.py:123`).

**Fixture** (`probe/p2.py`): a `.claude/inflight.jsonl` holding `"x\n" * 32000` (64,000 bytes, under the cap), passed through
`builder_facts` → `render` → `hook_block`: **32,000 notes, a 32,002-line hook block, 5,557,166 characters**, injected
on every prompt. With 300 bad lines the block is 302 lines. session-state.py caps the same problems at
`PROBLEMS_SHOWN = 3` plus a count (`:130`, `:855`), so the two readers of one ledger disagree about how much to show.
The code predates the fold, but the fold wrote the bound that this producer breaks.

**Fix:** collapse ledger problems into ONE note per check: the first `ss.PROBLEMS_SHOWN` problems and "… N more, see
<ledger>". Then "a note is a CANNOT RUN" holds, and nothing is hidden: the count names the rest. Add a case with
more than 3 bad lines that asserts the hook prints one ledger note with the count.

### R2-CL-L1 — LOW — the CANNOT RUN frame now carries STRANDED lines it does not describe, and does not cap them

`scripts/check-stalled-work.py:950`. The frame says "the error text below comes from git or gh". After
`cannot_run_report` it also carries STRANDED lines and builder notes, which describe the ledger's worktrees and are
neither errors nor gh text. In this path they skip `HOOK_MAX_LINES` too, because the CANNOT_RUN branch joins every line.
**Fixture** (`probe/p.py` #7): `exc = CannotRun("gh exited 1"); exc.builders = ([{kind builder, id z, quiet 4000}], [])`
→ the block reads "…the error text below comes from git or gh…", then the CANNOT RUN line, then a STRANDED line.
Advisory text only, and the number of STRANDED lines is bounded by the ledger. **Fix:** reword the frame to cover
"and the builder lines measured locally". Optionally cap the STRANDED lines here, as the normal path does.

### R2-CL-L2 — LOW — the absent-ledger note fires on every prompt in any checkout that has never run `--add`

`scripts/check-stalled-work.py:1214`. The behaviour is the binding CX-M2 decision, and this finding does not
re-litigate it. Its consequence: session-state.py documents the ledger as "written by hand (`--add`)", and no code
creates it (no writer outside `--add`; it is never unlinked). A fresh clone, such as the portable deliverable or the
stranger experiment, therefore gets a "Nothing is stalled, but one check did NOT run" block on EVERY prompt, until
someone adds an entry. The note does not say how to clear it. **Fixture:** the fold's own case at `:3133-3138`
(ledger unlinked → hook prints the note with nothing stalled). **Fix:** have the note name its remedy, e.g.
"create it empty (`touch .claude/inflight.jsonl`) once builders are tracked here". Alternatively, file the question of
whether a never-created ledger should differ from a deleted one.

## Summary

Every r1 decision checked is implemented as written, and the shipped evidence reproduces: 297/297, the 397 /
c8d15be86cd06996 pin live, the #498 witness red under its mutant and green without it, and two hand-applied mutants
killed by their named cases. One MEDIUM is left. The uncapped-notes bound that the fold states does not hold for the
ledger-problem producer: a 64 KB corrupt ledger puts 5.5 MB into every prompt. It needs a one-line collapse and a
case.

VERDICT: NOT CONVERGED
