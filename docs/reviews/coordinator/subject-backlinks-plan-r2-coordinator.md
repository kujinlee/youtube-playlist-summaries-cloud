# Round 2 — `subject-backlinks-plan` — coordinator — ❌ NOT CONVERGED (Codex)

REVIEW GAP: claude — alternation (round 2 is Codex's turn; round 3 goes to Claude).

```yaml
round: 2
fixes_nontrivial: true
subject: subject-backlinks-plan
halves:
  codex: ran
  claude: gap
findings: [R2-CX-H1, R2-CX-M1, R2-CX-M2]
```

Codex on be5073bc5 (round 1's fold): one High, two Medium.

**Fold-induced:** R2-CX-H1 and R2-CX-M1 hit what round 1's fold ADDED: the HEAD-built checks and the whole-page
identity cases. R2-CX-M2 is pre-existing (the reader as first written). One fold-induced round is not THRASHING;
the arming condition is two in a row in one component, so round 3 is watched for it.

## Rulings (all ACCEPTED)

| Finding | Ruling |
|---|---|
| R2-CX-H1 | **Accept.** Each task commits its implementation BEFORE its HEAD-built check, and the check runs against that commit. A correction is a further commit, followed by a re-run. Task 4's combined check runs after both S2 tasks are committed. |
| R2-CX-M1 | **Accept.** The identity cases compare against an output captured from the PRE-change generator: a golden file, or a build of the fork-point script at fixed inputs and stamp. A self-comparison is not a baseline. |
| R2-CX-M2 | **Accept: refuse.** `brief-compose` refuses a topic fragment whose subject meta sits after the first `</style>` (outside what becomes the head). Add a case with the subject after `</style>` that goes red without the refusal. |
