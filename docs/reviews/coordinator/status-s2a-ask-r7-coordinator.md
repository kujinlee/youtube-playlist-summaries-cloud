# Round 7 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — loosening answers recorded; 1 MEDIUM filed; merge goes to the owner

Half: [`codex/status-s2a-ask-r7-codex.md`](../codex/status-s2a-ask-r7-codex.md) at `7f155d627`.

REVIEW GAP: claude — alternation (round 7 runs ONE half; this round exists to answer the merge gate's flagged lines)

FOLD: none — round 7 is past the round cap and found no BLOCKER, so its finding is FILED.

## Why this round ran

`check-merge-ready.py --pr 769` held the PR: 33 lines of `scripts/backlog_status.py` were removed or rewritten on a
failure path. Backlog #994 (R6-3) was fixed first (`593f16dd3`): `--apply` holds back, per row, a listed pending row
whose last status or Item line is unreadable, writes the rest, and exits 2. Two narrower designs were built and
dropped before commit, because each broke the page property test's P4 ("one appended line recovers a pending row"):
master's whole-ask refusal, and a whole-ask refusal on the last line only. Asks only grow, so a whole-ask refusal can
never be cleared.

## The loosening answers

Codex answered 9 lines `not a loosening` and 26 `finding:`. Every finding describes the branch's INTENDED design,
not a defect: status and Item on separate lines, answers in parts over visits, a later line superseding an earlier
one, and other ready rows written while one row is held. Master refused each of these for the whole ask. The house
rule does not let the coordinator merge a gate loosening, so the choice is put to the owner:
[`docs/asks/2026-12-18-backlog-status-apply-scope.md`](../../asks/2026-12-18-backlog-status-apply-scope.md).

```yaml
round: 7
subject: status-s2a-ask
fixes_nontrivial: false
halves:
  codex: ran
  claude: gap
findings:
  - {id: R7-1, severity: Medium, aim: deliverable, fix_induced: false, component: ask-answer-protocol, disposition: filed}
```

| Id | Finding | Disposition |
|---|---|---|
| R7-1 (MEDIUM) | A backlog number over 4,300 digits makes `int()` raise in `read_answers` and `answered_rows`, so one line blocks the ask for good | FILED as backlog #995 (past the cap, not a BLOCKER; the conversion predates `593f16dd3`) |
