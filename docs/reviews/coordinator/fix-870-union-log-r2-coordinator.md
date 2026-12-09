# Round 2 — `fix-870-union-log` — coordinator — NOT CONVERGED (Codex): one BLOCKER in the fold's multiset clause

REVIEW GAP: claude — round 2 alternates to the Codex half alone (rounds 2+ alternate, `review-method.md` → *Round topology*).

```yaml
round: 2
fixes_nontrivial: true
subject: fix-870-union-log
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: log-multiset, disposition: fix}
  - {id: R2-CX-L1, severity: LOW, aim: deliverable, fix_induced: true, component: log-multiset, disposition: fix}
```

Codex reviewed `1cb408a2`, the round-1 fold. Self-test 316/316. Three hand-applied mutations were each red on their named
case. The fold's other clauses held under probes: an in-place edit, a move ahead of the master row, a deleted HEAD log and
a missing merge-base log all charged.

The decisions below are binding on the fold.

- **R2-CX-B1 (BLOCKER).** Today the branch's added copies are compared against ALL copies the round saw. Copies the merge base
  already explains are counted toward that total, and that is wrong. Fixture: the merge base and the round each hold `A`;
  the branch appends a second `A`; the round clears. Fix: for every line `x` whose count at HEAD exceeds the merge base's
  (`now[x] > onto[x]`), the round must have seen at least HEAD's count (`seen[x] >= now[x]`). The other clauses stay as they
  are: no merge-base row deleted, no seen row dropped, modes equal, fail-closed reads. Add the fixture as a case that is
  red on `1cb408a2` and green after the fold. Add a mutation that reverts to the old comparison and is killed by that case.
- **R2-CX-L1 (LOW).** `splitlines()` treats `A\n`, `A\r\n` and `A` (no final newline) as the same row, so a guarded byte
  change clears unseen. Fix: split keeping line endings (`splitlines(keepends=True)`, or split on `\n` only), so each variant
  is a distinct row. Add a case where an `\n` → `\r\n` edit charges.

Codex did not run these: an end-to-end CLI run on a shallow or unrelated-history repo, a stale `--base`, an added log with no
merge-base copy, and a byte-identical comparison against origin/master for paths outside `APPEND_ONLY_LOGS`. Round 3 (the
Claude half) is asked to cover them.
