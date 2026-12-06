# Round 3 — `build-811-t9` — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-t9
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R3-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R3-CL-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R3-CL-B3, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R3-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
```

REVIEW GAP: codex — alternation

Subject: the whole task, `45243546..d473ee75`. Held: price 115 everywhere, growth row 317, the Task 9 entry reads
consistently, the CI step exits 1 on a broken self-test (681/681 otherwise). All four findings are sentences of the
ORIGINAL Task 9 row (none fix-induced, so no thrashing; Phase 6 not armed). In each the code is STRICTER than the doc.

- **R3-CL-B1**: "a push to a branch with no pull request … never refused" — false: a live `gh pr create` reservation
  on the branch makes the push count (`scripts/ci-capacity.py` `_claimed`, ~2289; self-test "T4 fold L5"); a branch with
  two open PRs counts with no merge check (~1289). **Fix:** state both exceptions.
- **R3-CL-B2**: "`batch-ci.py` reads the rc only (P8)" — it also reads the text (`scripts/batch-ci.py` `_ask`, ~1363):
  a `usage:` line turns rc 1 into CANNOT RUN; rc 0 is accepted only with exactly one reservation-id line or the
  override's no-reservation line. **Fix:** say so.
- **R3-CL-B3**: a reservation ends "when its call fails (`--fail-hook`)" — only when the failed command had exactly one
  counted start (~2808); a failed compound command keeps its reservations the full 600 s. **Fix:** say so.
- **R3-CL-L1**: the command list omits `gh pr update-branch`, a non-GET `gh api`, and `gh run rerun` of a run the gate
  cannot see. **Fix:** add them, or say the list is examples and point at the code's classifier by symbol.

Round 4 (Codex, alternation) is past the cap: only a BLOCKER is fixed there; anything else is filed.
