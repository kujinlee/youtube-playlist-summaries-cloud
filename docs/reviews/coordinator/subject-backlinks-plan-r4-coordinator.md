# Round 4 — `subject-backlinks-plan` — coordinator — ✅ CONVERGED (Codex design review)

REVIEW GAP: claude — alternation (round 4 is Codex's turn).

```yaml
round: 4
fixes_nontrivial: false
subject: subject-backlinks-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goals-page-cases, disposition: filed}
```

Codex on 259a86a57 (the redesign that round 3 ruled), asked five DESIGN questions rather than for another
defect hunt (review-method → *The stop condition*).

## Answers

| Question | Codex's answer |
|---|---|
| Does the redesign remove the thrashing mechanism? | Yes for the frozen artifact. One case (4.1, and 4.9 if built the same way) still reads the live spec and plan count: R4-CX-M1 |
| Can the mask hide a real change? | No: its patterns are bounded by markup or by value formats, and they do not mask a link added to or removed from a card, or a CSS rule. Defined once, cited by Task 4 Step 6 |
| Is the hybrid fork-point baseline sound? | Yes: it holds HEAD's documents and history constant and compares only the scripts, shared dependencies included |
| Is S1 enough without a two-build check? | Yes, given its narrowly conditional composer changes |
| Do the pins, counts and named cases agree? | Yes |

## Ruling

| Id | Severity | Ruling |
|---|---|---|
| R4-CX-M1 | MEDIUM | **FILED as backlog #949** under the round cap (not a BLOCKER: Codex says so, and a case that raises on a thin checkout fails loudly rather than passing). The Task 4 builder takes it in: point `DOCS` at a temporary fixture while 4.1 and 4.9 build |

The decision-log row for this subject is closed: outcome `stopped`, 4 rounds.
