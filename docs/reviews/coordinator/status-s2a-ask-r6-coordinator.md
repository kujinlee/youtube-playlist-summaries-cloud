# Round 6 — `status-s2a-ask` (backlog #471 slice S2a) — coordinator — NOT CONVERGED (Codex 2 BLOCKERs caused by the r5 fold, 1 HIGH older); 2 fixed loud, 1 filed; THRASHING, the loop stops here

Half: [`codex/status-s2a-ask-r6-codex.md`](../codex/status-s2a-ask-r6-codex.md) (NOT CONVERGED) at `16c426f05`.

REVIEW GAP: claude — alternation (round 6 runs ONE half; Claude ran round 5)

FOLD: subagent — a fresh Opus implementer wrote `7225568de` and `e8f3f5c60`. The coordinator chose the design (below)
because the findings did not: R6-1 could be fixed by a warning or by a detector, which fails the exception's condition 1.

## Thrashing — why the loop stops

Rounds 5 and 6 both carry findings caused by the previous round's fold, in one component (`ask-answer-protocol`):
- C5-1 came from the plain-B retreat's whole-file recovery;
- R6-1 and R6-2 came from round 5's narrowing of that recovery.

That is the arming condition (`dev-process.md`, Phase 6). The Phase 6 review of this component has already run
(`architecture-review-2026-12-17-backlog-status-answer-protocol.md`). Its pre-agreed retreat (item 3) is taken, and it
says "no further review loop runs" and "anything else found is FILED". A second Phase 6 review would re-litigate the
first. Nothing here touches item 4's owner-only list (the page, any subset per visit, the ask store's only-grows rule),
so no ask is owed.

The coordinator's choice, therefore: **loud, not clever.** Each fold that added a recovery mechanism produced the next
round's finding. This fold adds none. It makes the two silent outcomes say what happens, and the loop stops.

```yaml
round: 6
subject: status-s2a-ask
fixes_nontrivial: true
halves:
  codex: ran
  claude: gap
findings:
  - {id: R6-1, severity: Blocker, aim: deliverable, fix_induced: true, component: ask-answer-protocol, disposition: fixed}
  - {id: R6-2, severity: Blocker, aim: deliverable, fix_induced: true, component: ask-answer-protocol, disposition: fixed}
  - {id: R6-3, severity: High, aim: deliverable, fix_induced: false, component: ask-answer-protocol, disposition: filed}
```

| Id | Finding | Disposition |
|---|---|---|
| R6-1 (BLOCKER) | The narrow recovery restores the named row's WHOLE base line, so a hand edit on that row is lost and the gate reads green | Fixed loud (`7225568de`): `RECOVERY_TEXT` says the restore replaces the whole line, names `git diff <merge base> -- docs/backlog.md` to see the edit, and says to make it again after the `--apply`. It is one constant, quoted by the gate, `ask_text`, the `--apply --base` refusal and the page. The needs-you skill's paraphrase got the same clause, and the ask's stale copy was refreshed (`89482f74a`; the ask is new in this PR, so it still only grows against the merge base). BOUND: the human makes the edit again by hand; nothing re-applies it |
| R6-2 (BLOCKER) | When a later registered ask lists a decided row, the gate named the OLD deciding ask, which skips the row on re-apply | Fixed (`7225568de`): the sentence names the newest ask and says it decides the row now. The new case follows the sentence through `recover` and apply, and the gate ends green with the newer ask's answer on the row |
| R6-3 (HIGH, older) | `apply` reports an invalid word, a duplicate answer, or an unneeded Item answer, and writes the row, where master refused | FILED as backlog #994 (past the cap, not a BLOCKER, not caused by the fold) |

Verified by the coordinator line by line, since no round follows:
- each new case builds a world where its finding is the ONLY red (the unedited control is green), and it went red on the old code;
- each new mutation was applied by hand to a copy, and only its named case went red;
- `backlog_status` 79/79, `gen-status-ask-page` 28/28;
- anchors resolve (119 manifests);
- fixture variation, ratchet, docs, explainer delivery, ask store ("ok — "), features and every other CI document guard
  pass, except `check-inventory` (rc 3, its D1 checkpoint; the same on the with-db branch, so it comes from master).

Known gap: no mutation removes R6-2's "decides it now" wording. The case asserts it literally.
