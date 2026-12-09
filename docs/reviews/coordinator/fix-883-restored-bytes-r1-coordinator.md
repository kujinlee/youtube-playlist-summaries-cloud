# Round 1 — `fix-883-restored-bytes` — coordinator — both halves; NOT CONVERGED (a false refusal on stacked branches, a fail-open lookup, a missing sweep-growth row)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-883-restored-bytes
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CL-H1
    severity: HIGH
    disposition: fix
  - id: R1-CX-H1
    severity: HIGH
    disposition: fix
  - id: R1-CX-H2
    severity: HIGH
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: fix
```

The subject is `a51d7a69`. The reviews are `docs/reviews/claude/fix-883-restored-bytes-r1-claude.md` and
`docs/reviews/codex/fix-883-restored-bytes-r1-codex.md`. Both halves agree the hole is closed: the Claude half's probe
caught every revert shape at the head, and the base missed all of them.

- **R1-CL-H1:** a FALSE REFUSAL on a real branch (`build-811-s1-t8`, 1 of 33 local branches the reviewer compared). The
  branch is stacked, and its parent was squash-merged. HEAD equals the round's bytes, master's version occurs in the round's own
  history, and `merge-tree` conflicts, so `master_explains` cannot clear it. Stacked task branches are routine here. The
  reviewer's suggested rule is a HYPOTHESIS: run it on the same 33-branch corpus (`r883/cmp.sh` in the scratchpad) before adopting it.
- **R1-CX-H1 / R1-CL-L1** (the same defect, found by both halves): `_master_moved(onto=None)` returns `[]` after a failed SECOND merge-base
  lookup, a silent clear. Make it CANNOT RUN.
- **R1-CX-H2 / R1-CL-H2** (the same defect, found by both halves): `check-sweep-growth.py --base 21cc64a0` REFUSES (+10.2 s, no row).
- **R1-CL-M1:** a #883 charge is reported as "guarded code was committed after" the round, which is false: master moved.
  Give it its own message.
- **R1-CL-L2:** the add-then-delete, rename-back and restore-after-a-later-round shapes are caught but have no case.
