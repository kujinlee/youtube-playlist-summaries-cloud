# Round 6 — `fix-863-redesign` — coordinator — Codex half, past the cap; CONVERGED

REVIEW GAP: claude — alternation

```yaml
round: 6
fixes_nontrivial: false
subject: fix-863-redesign
halves:
  claude: gap
  codex: ran
findings: []
```

Subject `b43a263c`. Half: `docs/reviews/codex/fix-863-redesign-r6-codex.md`.

**Why a sixth round.** PR #720's second CI run (47963956988) failed four sweep shards and `verify`. No mutant
survived; the sweep could not ATTRIBUTE five kills, because `parse_fail_names` cuts a case name at the LAST `": got "`
on a `[FAIL]` line:

- the suite's leak line printed `[FAIL] {LEAK_CASE}: {leak}` with no delimiter, and a leak reason reads `got pid …`;
- the two runner `except` arms printed the raw message (backlog #798's class; this suite was not among its 22);
- the I8 case's own fixture held `"got pid 9"`;
- two `#863 r2` rows' `expect` named only the first source line of a two-line case name.

`b43a263c` routes all three print sites through `fixture_git.raised` (the one rule) and fixes the two `expect`s.
Measured before review, on a copy, with `check-plan-code.parse_fail_names` itself and exact equality: control 499/499
green; rows 236, 240, 245, 246, 254 and 255 each red via exactly the case they name.

**A note, not a finding.** Codex observed that the print-shape case ("the failure line is `[FAIL] ` at BOTH report
sites") covers the `_self_test_body` runner only, not the partition runner or the leak print. Its probe drove the real
`raised` and `parse_fail_names` with eight hostile messages and every one parsed to the right name. Left as is: the
mutation rows above are what now bind those two sites.

**The scratch runner's lesson.** The runner that cleared rows 253 and 256 in round 4 matched `expect` by prefix,
which is weaker than the harness's equality. It passed exactly the defect CI then failed on. It now loads
`parse_fail_names` — memory `a-second-implementation-of-one-rule-drifts`.
