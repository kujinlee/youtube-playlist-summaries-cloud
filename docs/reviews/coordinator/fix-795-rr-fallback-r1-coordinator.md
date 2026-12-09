# Round 1 — `fix-795-rr-fallback` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-795-rr-fallback
component: check-plan-code
fix_induced: false
halves:
  codex: ran
  claude: ran
findings:
  - id: R1-CX-B1
    severity: BLOCKER
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: fix
  - id: R1-CL-L3
    severity: LOW
    disposition: fix
```

Subject `8af46a53`. Reviews: `docs/reviews/codex/fix-795-rr-fallback-r1-codex.md` (NOT CONVERGED), `docs/reviews/claude/fix-795-rr-fallback-r1-claude.md` (CONVERGED, 3 LOW).

- **R1-CX-B1 (BLOCKER).** The mutation `backlog #588 r1: the run reads the table without the coverage rule, so the run and main disagree` (`scripts/mutations/check-plan-code.json` ~:4392) names a case the fix removed. The case was at `2734ac8d:scripts/check-plan-code.py:6783`, and `grep` finds it nowhere at the head. The coordinator verified this at 19:21. The fix also makes the mutant equivalent: run and main now both use the loaded table. Left as it is, the CI mutation sweep goes red. The Claude half missed this. Its hand-applied mutations did not include this entry.
- **R1-CL-L1.** The under-floor PARTITION line claims round-robin "no longer fits the budget at this size", but nothing computes that, and on a small PR selection it is false.
- **R1-CL-L2.** Two docstrings still describe the floor as a bound on the run: `scripts/sweep-costs.py:10-12` and `cost_coverage` at ~:1883-1885.
- **R1-CL-L3.** The committed-manifest case assumes the largest target holds more than 5% of all entries, which stops being true once the manifest passes about 14,000 entries.

The bet for round 2 is in `docs/reviews/decision-scheme/decision-log.jsonl`.
