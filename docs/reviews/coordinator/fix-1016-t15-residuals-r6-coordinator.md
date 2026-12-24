# Round 6 — `fix-1016-t15-residuals` — coordinator — ⛔ NOT CONVERGED: one BLOCKER (C6-1) folded; two MINOR filed

REVIEW GAP: codex — alternation

```yaml
round: 6
fixes_nontrivial: false
subject: fix-1016-t15-residuals
halves:
  codex: skipped
  claude: ran
findings:
  - {id: C6-1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: runner-attribution, disposition: fixed}
  - {id: C6-2, severity: Minor, aim: deliverable, fix_induced: false, component: temp-paths, disposition: filed}
  - {id: C6-3, severity: Minor, aim: deliverable, fix_induced: true, component: sweep-growth-row, disposition: filed}
```

Claude half on `9899fb93f` (`docs/reviews/claude/fix-1016-t15-residuals-r6-claude.md`), reviewing the PR #795 sweep-shard
fixes `66ee4543d` and `7e43bea39`, committed after round 5 (CI's `check-review-recorded` went red on them). Capped:
only a BLOCKER is fixed.

**C6-1 — BLOCKER, folded.** The new runner mutation was killed, but its probe case compared a LIST holding the
got-delimiter, so under the mutant the case's own `[FAIL]` line did not parse back to its name: the sweep would have
reported it "caught by something else" and the shard would go red again. Fix (one line): the case compares
`got_attributes() == ["a: b"]` to `True`, as the backlog #798 probe beside it already does. Verified by hand on a copy:
control 307/307 rc 0; mutant 306/307 rc 1, exactly one `[FAIL]` line, whose name by the harness's own cut equals the
entry's `expect`. Count pin unchanged (244).

**Filed (backlog #1027):** C6-2 (a SIGKILL during a mutant can still leave the temp directory in the tree; it can no
longer turn a control red), C6-3 (the growth row's `subject` differs from its siblings').

**Route:** the fold is a one-line test change after this round, so the PR body carries a `NO-REVIEW:` line naming it;
merge-ready's HOLD on it is verified line by line.
