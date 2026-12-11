# Round 5 — `fix-933-batch-ci-cleanup` — coordinator — Claude re-check NOT CONVERGED: the r4 fold never took effect; redone

```yaml
round: 5
fixes_nontrivial: false
subject: fix-933-batch-ci-cleanup
halves:
  claude: ran
  codex: gap
findings: [R5-H1, R5-M1, R5-L1]
```

REVIEW GAP: codex — alternation

**Subject:** `6a111c8f6` (the r4 fold) and `478fd9a96` (the 46 s sweep-growth row). A re-check round (backlog #924).
Review: `docs/reviews/claude/fix-933-batch-ci-cleanup-r5-claude.md`.

**R5-H1 (High), FIXED — verified by hand before folding.** The r4 fold rewrote the three reasons with a slice whose end
marker (`# backlog #440 (2026-11-01)`) occurs first at line 490, before the start marker, so the slice pasted a second copy of
about 1135 lines and a second `EXEMPT =` ahead of the real one. Python keeps the later assignment, so the reasons Codex
called false in r4 were still the ones in effect, and the gate printed the same `113 exempt` and passed. Redone: the file
restored from `6a111c8f6^` and ONLY the three reasons and their comment line replaced, each asserted to match once, the
line count unchanged, one `EXEMPT =`. The diff against `6a111c8f6^` is 4 lines; the loaded `EXEMPT['batch-ci.py:renew.n']`
now ends in "backlog #940". Fixture variation OK, its self-test 67/67.

**R5-M1 (Medium), FILED as backlog #941:** the guard cannot see a ratchet name assigned twice. It is a gap in the guard,
older than this branch, which this branch's defect exposed; a self-test case is its own change.

**R5-L1 (Low), FIXED:** the `pr2` bind is asserted at `:3062`, so the cites in the reasons and in backlog #940 now read `3052-3062`.

The 46 s ledger row was confirmed accurate (`check-sweep-growth` measures 45.9 s, OK).

**Thrashing or prose floor?** Rounds 4 and 5 each found a defect made by the previous fix, in one place: the `EXEMPT`
reasons. Round 4's was a claim in the text (prose). Round 5's was a mechanical edit that copied instead of replacing, not a
design defect, and nothing about the exemption's design changed. Neither touches `batch-ci.py`'s behaviour. So this is the
fold's own carelessness, not a structure that resists change, and an architecture review would have nothing to examine.
The guard gap that let it pass silently is backlog #941.

**Next:** a round-6 Codex re-check of this corrective commit, then the merge check.
