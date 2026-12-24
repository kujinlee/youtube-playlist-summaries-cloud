# Backlog #1029, a red suite shows its evidence: round 3 ruling (coordinator) — CONVERGED

Round 3 alternates, so only the Claude half ran, on head `0db432666`: CONVERGED (2 MINOR, 4 NIT; no BLOCKER or MAJOR).
Nothing is folded, so the reviewed code is the code that merges.

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: false
subject: fix-1029
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-1, severity: Minor, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: filed, summary: "a long one-line got/want loses its want, because only the first 2,000 characters are kept"}
  - {id: CL3-2, severity: Minor, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: filed, summary: "text a timed-out suite flushes on SIGTERM is discarded, and the stated bound does not say so"}
  - {id: CL3-3, severity: Low, aim: instrument, fix_induced: true, component: selftest-counts, disposition: filed, summary: "the return-counting case misses a conditional expression and an early return in check_one"}
  - {id: CL3-4, severity: Low, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: filed, summary: "a tab-indented detail under a space-indented marker is dropped"}
  - {id: CL3-5, severity: Low, aim: deliverable, fix_induced: true, component: selftest-counts, disposition: declined, summary: "a plain count drift also prints FAILED and CANNOT RUN lines that passing cases produced"}
  - {id: CL3-6, severity: Low, aim: instrument, fix_induced: false, component: selftest-counts, disposition: filed, summary: "the mutation manifest lost its final newline"}
```

The four NITs read `Low`, the lowest word the round header takes.

- **CL3-1, -2, -3, -4, -6: filed as backlog #1033**, added on the branch `file-ci-rows-1223` (PR #798). None hides that a
  suite failed or changes a verdict; CL3-1's cut is announced in the line itself.
- **CL3-5: declined.** The reviewer asked for no fix. The extra lines are the suite's own output shown as evidence; telling
  them from real ones is the word list that round 2 removed for hiding causes.

Thrashing: YES (corrected 2026-12-23; this line first said no, wrongly). Rounds 2 and 3 both carry fold-caused findings in
`selftest-counts`, which is the arming condition whatever their severity. The design review it owes is
`docs/reviews/architecture-review-2026-12-23-fix-1029-evidence.md`. Its recommendation is taken: `evidence` stops choosing
lines and prints each stream whole, up to a size budget. That changes the reviewed code, so round 4 reviews it, and the
sentence above that nothing is folded describes round 3 only.
