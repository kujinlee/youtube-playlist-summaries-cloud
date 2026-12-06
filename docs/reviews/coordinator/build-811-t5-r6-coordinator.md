# Round 6 — `build-811-t5` — coordinator

```yaml
round: 6
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R6-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; Claude ran round 5).

NOT CONVERGED. Past the round cap (`review-method.md` §0 Q4c): the BLOCKER is fixed. Scoped to the round-5 fold
(c1995de5) and the master merge (b4fac44a). A first Codex attempt (about 2 minutes, every fixture probe NOT RUN, its
only finding the unreadable cwd already answered by row 42) was discarded as not having run the gate; the re-run was
told the probes are the review and built real fixtures (`git init`, `git worktree add`, hand-edited records) for every
world in the brief. It held against: stale paths re-used by an unrelated clone, a foreign linked worktree or a copy;
relative, CRLF, `..` and symlinked pointers; a back-pointer through a symlink or in a different case; a record
pointing at another record; a symlinked parent; a relative `worktree add`. Mutations: the 4 new and the renamed row-9
mutation each killed by its named case; pins 302, 57 shards, 58 heavy jobs, price 99 s; self-test 666/666.

- **R6-CX-B1 (BLOCKER, fix)**: `_home_roots` (`scripts/ci-capacity.py`, the linked-worktree branch) checks the `.git`
  pointer and the record's `gitdir` back-pointer but not the record's `commondir`. A live linked worktree of home whose
  `worktrees/<id>/commondir` names a foreign repository's `.git` stays a root, `holds()` answers true, and the hook runs
  git with that worktree as cwd; real git resolves `--git-common-dir` there to the foreign `.git` and reads its config.
  **Not fix-induced:** before round 5 every listed path was a root, so the same worktree was home then too; the round-5
  check narrowed the set and did not create the hole. Does not arm thrashing. **Fix:** a linked-worktree record is
  accepted only when its `commondir` file exists and resolves (relative to the record, files only, no git) to home's
  common directory; a missing or foreign `commondir` drops the root. A row-43 world redirecting `commondir` to a
  foreign repository (refused at the limit, no argv with that cwd, nothing written to the foreign `.git`), a missing-
  `commondir` world, and the live-worktree control; one mutation for the check.

Not blockers, left as reported NOT RUN by the reviewer: hook decisions for a real prunable record (the synthetic marker
dropped the root); the main checkout's `.git` replaced by a `gitdir:` file (`Home.of` raises CannotRun → deny, the safe
direction).

Next: one fresh Opus fold; then Claude (alternation) reviews that fold's diff.
