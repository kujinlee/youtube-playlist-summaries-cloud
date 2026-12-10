# Round 3 — `fix-924-recheck-rounds` — coordinator — Claude NOT CONVERGED: one Medium, one Low, both to be fixed

```yaml
round: 3
fixes_nontrivial: true
subject: fix-924-recheck-rounds
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL3-M1, severity: Medium, aim: deliverable, fix_induced: false, component: check-review-decision, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: review-method, disposition: fixed}
```

REVIEW GAP: codex — alternation

**Subject:** `8c3bc7048`. Review: `docs/reviews/claude/fix-924-recheck-rounds-r3-claude.md`.

- **CL3-M1 (Medium, not a BLOCKER):** `_moved_and_lines` counts lines only over files that changed since the last hunt's commit. A
  merge of master that KEEPS the branch's own copy of a file master changed reads as a 0-line re-check, while the diff against
  master is an unreviewed revert. The reviewer ran it in a real repository: 200 reverted lines, round read as `recheck`. Present
  since the first build (`8c875b453`), so not fix-induced. Fix: count lines over `names(a) ∪ names(fork)`, keep `moved` from
  `names(a)`, plus a case for the input.
- **CL3-L1 (Low):** a re-check on a tree that moved up to 60 lines can record and fix new Highs and still count 0 rounds. Bounded
  (each needs a round before it that folded nothing; a non-trivial fix at the cap still HOLDs). Fix: state the bound in §0 Q4c.

All 54 flagged ids answered "not a loosening" against master. Self-tests 271/271, 474/474, 282/282.

**Next:** fold both, then round 4 (Codex). From round 4, findings are FILED unless a BLOCKER.
