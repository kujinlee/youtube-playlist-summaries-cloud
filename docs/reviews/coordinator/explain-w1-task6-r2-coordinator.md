# Round 2 — `explain-w1-task6` — coordinator — the subset closure gate converges

Subject: plan Task 6 of the explain-plugin wave-1 plan (the gate `check-shipping-sets.py --closure --subset`,
backlog #762), PR #673, branch `explain-w1-s5-gate`. Reviewed head 867f89b2, which is the round-1 fold.

- Codex: `docs/reviews/codex/explain-w1-task6-r2-codex.md`. 1 Low (C1). CONVERGED.
- REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w1-task6
halves:
  codex: ran
  claude: gap
findings:
  - {id: C1, severity: Low, aim: instrument, fix_induced: true, component: check-shipping-sets, disposition: fixed}
```

**C1 (Low, induced by the round-1 fold): a wrong backlog reference.** The docstring of `closure_notes` cited
backlog #763, which is about plan layout, for the unresolved-load question that is #780. The fix is one token in a
docstring: `#763` → `#780`. No code path changed, and every one of the 229 shipping-set mutation anchors still
matches exactly once (checked after the edit).

**Bounds that Codex confirmed, recorded here so nobody reads them as closed:**
- Both modes share `closure_notes` and the rc rule (`1 if gaps else 0`). Their LISTS differ by scope: an unresolved
  load in a file outside the subset (for example `goal-tree.py`) is listed by the whole-package run and not by the
  subset run. Both return rc 0. So the subset gate cannot prove that unresolved loads are closed. Backlog #780
  records that limitation.
- The refusal of a skill-less subset accepts the same `skills/…/SKILL.md` shapes that the closure walker treats as
  skill roots. A subset that drops one skill of several still passes; the required `closure-skill` target covers
  that case.
- H2 (merge order): PR #671 carries the four S4 targets on the same `--require` line. The ratchet returns rc 1 for a
  MET target that is missing from `--require`, so a merge that drops them goes red.

Codex killed all five new or re-bound mutations by their named cases. Each new case went red when its fix was
reverted.

**Review complete:** round 1 had both halves; round 2 was Codex. CONVERGED. The final tree differs from the
reviewed head only by the C1 docstring token.
