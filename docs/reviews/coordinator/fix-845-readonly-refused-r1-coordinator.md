# Round 1 — `fix-845-readonly-refused` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-845-readonly-refused
component: ci-capacity
fix_induced: false
halves:
  codex: ran
  claude: ran
findings:
  - id: R1-CX-B1
    severity: BLOCKER
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: accept
```

The subject is `ff59fd7f`. The reviews are `docs/reviews/codex/fix-845-readonly-refused-r1-codex.md` and `docs/reviews/claude/fix-845-readonly-refused-r1-claude.md`.

- **R1-CX-B1 and R1-CL-M1 are one defect: the isolated-segment rule (`scripts/ci-capacity.py` ~:2074-2088, ~:2215) assumes that a segment which cannot change its parent shell cannot change what a later segment does.**
  - A program can write durable state that a later segment runs.
  - Codex's repro: `python3 -c '…writes /tmp/ci-run…'; sh /tmp/ci-run; echo 'gh pr view'`. The file it writes contains `gh workflow run x`.
  - Claude's repro: `ln -sf /bin/bash ~/bin/grep; grep -c 'gh pr create --fill'`.
  - Both were counted as starts at the base and are admitted at the head.
  - The halves graded it BLOCKER and MEDIUM. **The coordinator takes BLOCKER.** The hook is a safety gate, and Codex's command is a working false admit of a CI start. Claude's alternative, documenting the limit, is refused: it would leave a hole the base did not have.
- **R1-CX-M1:** the re-anchored mutation "heredoc body dropped for every command word" kills row 22 only through an ordering difference. Its expect must name a substantive failure.
- **R1-CL-L1:** an assignment-only segment, e.g. `PATH=/tmp/evil; grep -c 'gh pr create --fill' f`, was counted at the base and is admitted at the head. This fix widened the hole, so it is fixed in this round, not filed.
- **R1-CL-L2:** two false refusals remain. Both fail safe, so they are accepted. The fold corrects the row's wording to match.

Bet for round 2 is in `docs/reviews/decision-scheme/decision-log.jsonl`.
