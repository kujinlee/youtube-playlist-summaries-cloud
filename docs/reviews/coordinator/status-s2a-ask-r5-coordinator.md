# Round 5 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — NOT CONVERGED (Claude 1 BLOCKER); 4 fixed, 0 filed

Half: [`claude/status-s2a-ask-r5-claude.md`](../claude/status-s2a-ask-r5-claude.md) (NOT CONVERGED) at `4d74d373d`.

REVIEW GAP: codex — alternation (round 5 runs ONE half; Codex ran round 4)

Round 5 is past the round cap (`review-method.md` §0 Q4c). C5-1 is a BLOCKER and is folded. C5-2, C5-3 and C5-4 would be
FILED under the cap. They are folded instead because the BLOCKER's fix rewrites the same constant and function they
name: C5-2 is the instrument that checks that fix, C5-3 is an input the narrowed recovery must accept, and C5-4 is the
wording of that one constant. Filing them would have shipped a recovery whose checker tests a different recovery.

C5-1 was caused by the plain-B retreat itself: its written recovery restored the whole file and the whole record. So it
is fold-caused. The thrashing count is not the arming question here, because the Phase 6 review's stop condition already
spent its one review round on round 4, and the retreat was the pre-agreed end state. The round-6 Codex check of this fold
follows, as the round topology owes. Under the cap, only a BLOCKER from it is folded.

```yaml
round: 5
subject: status-s2a-ask
fixes_nontrivial: true
halves:
  codex: gap
  claude: ran
findings:
  - {id: C5-1, severity: Blocker, aim: deliverable, fix_induced: true, component: ask-answer-protocol, disposition: fixed}
  - {id: C5-2, severity: High, aim: instrument, fix_induced: true, component: gen-status-ask-page, disposition: fixed}
  - {id: C5-3, severity: Medium, aim: deliverable, fix_induced: true, component: ask-answer-protocol, disposition: fixed}
  - {id: C5-4, severity: Low, aim: deliverable, fix_induced: true, component: ask-answer-protocol, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| C5-1 (BLOCKER) | `RECOVERY_TEXT` restored all of `docs/backlog.md` and the record from the base, wiping every other ask's apply, every unrelated backlog edit in the PR and hand edits to other rows, and the gate then read green | Fixed (`494c4c649`): the recovery restores only the rows the gate names, using their base line and base pending pin from `git merge-base HEAD origin/master`. It deletes their `decided` entries and leaves `asks` and every other entry alone. One constant is quoted by the gate, `ask_text`, the `--apply --base` refusal, the ask and the needs-you skill |
| C5-2 (HIGH) | P9 checked a recovery other than the written one | Fixed (`494c4c649`): the pure function `recover` performs the recovery. The self-test and P9 both call it, and P9 re-applies only the asks that the red sentences name |
| C5-3 (MEDIUM) | The recovery could not run for an ask registered in the same PR | Fixed (`494c4c649`): `asks` is no longer restored, so the registration survives |
| C5-4 (LOW) | The text named neither the record's path nor which ref "the base" is | Fixed (`494c4c649`): it names `scripts/backlog-status-migration.json` and the merge-base command |

Also found by the fold: narrowing exposed a row decided in this PR and then deleted. It reddened the decided-set sentence
with no instruction; the whole-file restore had masked this, in 193 P9 failures over 1400 walks. The existing sentence now
carries `DELETED_DECIDED_TEXT`, under the same condition and with no new clause. The fixture-variation fix is `6854b08d3`.

Checks at the fold head, re-run by the coordinator:
- `backlog_status` self-test 77/77;
- `gen-status-ask-page` 28/28;
- ratchet, docs, review rounds, explainer delivery, ask store, fixture variation and decision scheme OK (one unrelated
  trigger-12 WARN).

Mutation slices:
- `gen-status-ask-page`: see the round-6 doc.
- `backlog_status` (100 mutations): REFUSED locally over the 10-min budget, so it is NOT RUN here; the PR's CI shards run it.
