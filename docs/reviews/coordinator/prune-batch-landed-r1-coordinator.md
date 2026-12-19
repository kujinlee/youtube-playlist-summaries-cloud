# Round 1 — `prune-batch-landed` (backlog #982) — coordinator — NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: prune-batch-landed
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-H1, severity: High, aim: deliverable, fix_induced: false, component: detached-reflog, disposition: fixed}
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: detached-reflog, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: detached-rules, disposition: fixed}
  - {id: CX-H3, severity: High, aim: deliverable, fix_induced: false, component: archive-skip, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: detached-rules, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: detached-rules, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: detached-reflog, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: archive-skip, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: archive-skip, disposition: fixed}
```

Both halves on `af9e65183`. Claude: `docs/reviews/claude/prune-batch-landed-r1-claude.md` (1 High, 1 Medium, 3 Low).
Codex: `docs/reviews/codex/prune-batch-landed-r1-codex.md` (3 High, 1 Medium). CL-H1 and CX-H1 are one defect (D2
read only commit-like reflog subjects, and an empty list admitted): one fix. CX-M1 and CL-M1 are both "a guard with
no isolating case": one set of cases.

The danger direction is archiving a checkout that holds work found nowhere else; every fix below moves toward KEEP.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| CL-H1 | High | fixed | D2 reads EVERY oid the HEAD reflog records, any subject — no allow-list. A `revert`, an `am` (under another committer, so not the published commit), a resolved-conflict `rebase` and a commit-then-`reset` fixture are each KEPT: "records 1 commit(s) on no origin branch and in no merged PR". Mutation: the old allow-list put back goes red. |
| CX-H1 | High | fixed | `head_reflog` now proves the log COMPLETE: its oldest entry is the creation (null old oid) and every entry's old oid is the previous entry's new one. Fixture `dexpired` (first two lines cut) is KEPT as "not provably complete". Pure cases for complete / not-creation / gap / no-parse; one mutation per check plus one for the admit. |
| CX-H2 | High | fixed | A detached checkout holding an untracked file is KEPT ("untracked files (a detached checkout has no PR that published them)"); an ignored file (`.env.local`) does not keep it. Fixtures `duntracked` (KEPT) and `dignored` (archived). Real dry run: the review checkout inside PR #709's head, archived before, is now KEPT for its untracked files. |
| CX-H3 | High | fixed | goal-tree skips only checkouts the archiver's log RECORDS moving (`archived_moves`: "archived" and "archived, NO placeholder" count; an "archiving" line alone does not; a later "failed" line removes the entry). A live checkout under the archive directory that the log does not name is listed. Measured on the real repo: 203 recorded moves, 99 registered under the archive, 99 of 99 recorded. The same skip now lives in `check-stalled-work.py` (builder pass: a recorded old path that is no longer a directory is gone, not a NotADirectoryError note) and `gen-work-lines.py:plan_dirs`, each with a case and a mutation. |
| CX-M1 | Medium | fixed | The recent-merge fixture is isolated: the checkout is idle 24 h+, the PR merged 1 h before the evaluation → KEPT; 3 h → WOULD-ARCHIVE; 3 h plus an unfetched merge 30 min ago → KEPT "not fetched here". Dropping the 2 h rule now flips the verdict, not only the reason. |
| CL-M1 | Medium | fixed | Cases for the two unguarded rules: the refused-memory file (`refused.json` keeps `dmaster`) and tracked changes; the rule-4 mutation is re-bound. A PR branch origin deleted (`dgone`, fetched with `--prune`) is archived via the published merged heads, and a mutation drops them. |
| CL-L1 | Low | fixed (bound) | `evaluate_detached`'s docstring states it: `git reflog expire --expire-unreachable` (by hand, or `gc` after 30 days) can collapse a commit-then-reset log to the creation line alone, which reads as complete. Not detectable without an object walk; the gap check catches every partial cut. |
| CL-L2 | Low | fixed | An archiver that cannot be imported makes `list_checkouts` return `(None, "the archiver's record of archived checkouts could not be read (...)")` — CANNOT RUN, never an exception. check-stalled-work gives a `builder-unread:` note and skips nothing; gen-work-lines gives a note. Each has a case and a mutation narrowing the `except`. |
| CL-L3 | Low | fixed | Superseded by CX-H3: the skip reads the log, so a custom `--archive-dir` is covered. The remaining bound — a move logged under another `--log-dir` is not seen — is written in the archiver's BOUNDS paragraph and in backlog #982. |

## Verification

- Self-tests: `prune-merged-worktrees.py` 167/167; `goal-tree.py` 855/855, `check-stalled-work.py` 348/348,
  `gen-work-lines.py` 45/45.
- Every new and re-bound mutation (24) was killed by hand on a copy of `scripts/` by its named case. The first pass
  found three that went red without naming their case: two CL-L2 cases let the planted exception crash the whole
  suite (each now catches it and fails BY NAME), and the rule-3 mutation still expected a case name the CX-M1
  rewrite had replaced (re-pointed to the 1 h case). All three were re-run and killed by name.
- `check-plan-code.py --anchors .`: every anchor resolves exactly once (118 manifests, 9360 entries). Pins in
  `expected_mutations.py` equal the manifest counts (prune 83, goal-tree 835, check-stalled-work 239,
  gen-work-lines 26). `check-sweep-growth.py`: 42.1 s growth, covered by the branch's 43 s allowance.
- Real-repo dry run (print mode only, nothing moved): WOULD-ARCHIVE 3 (the three detached at `origin/master`),
  KEPT 10.
