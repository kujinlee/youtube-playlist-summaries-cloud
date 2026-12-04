# Round 1 — `review-decision-661` — coordinator — the severity mapping holds; the new exact round-file match drops phase-suffixed rounds

```yaml
round: 1
fixes_nontrivial: true
subject: review-decision-661
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: false, component: rounds_for, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: rounds_for, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: false, component: resolve_subject, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: main, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: main, disposition: fixed}
  - {id: CL4, severity: Low, aim: deliverable, fix_induced: false, component: rounds_for, disposition: fixed}
```

Reviewed head `c21631c1`. Both halves: `docs/reviews/codex/review-decision-661-r1-codex.md`, `docs/reviews/claude/review-decision-661-r1-claude.md`.

**Held (both halves):** the severity mapping. Major → High keeps an open Major blocking. Severity refusals 39 → 6 reproduced
exactly. `plan-586`, `hse-slice-c` and `sweep-cost` lose rounds that really belong to `-redesign` and `-refresh-662` subjects.
Every resolve_subject fixture answers as specified; the ambiguous case gives CANNOT RUN rc 2; `x-a` does not swallow `x-ab`.
All 7 mutations are killed by the case each names (Claude, 40/40 on a scratch worktree).

- **XH1 = Claude C1** (High; Claude rated it Medium, Codex's rating is taken). The exact `ROUND_FILE` match skips
  `<s>-rN-<suffix>-coordinator.md`. `dashboard-retire-spec-r4-phase6-coordinator.md` is that subject's round 5, so it
  drops 7 → 6 rounds and its answer changes ROUND_OWED → CANNOT RUN; a malformed suffixed round is skipped instead of
  refused. **Fix:** parse each name into (subject, N, optional suffix) and compare the subject exactly; add a suffixed-name case.
- **XM1 = Claude C3's glob part** (Medium): the subject goes into a glob unescaped, so `x[1]` finds 0 rounds. **Fix:** `glob.escape`, or list the files and match.
- **XM2** (Medium): a branch named `feat/x` can never match a flat coordinator file name. **Fix:** decide how a slash maps onto a file name and test it.
- **CL2** (Low): `main()`'s #656 wiring has no case; reverting it to `rounds_for(branch)` stays green. **Fix:** drive `main` in a case.
- **CL3** (Low): `--subject ""` falls back silently; a `--subject` with no rounds says nothing. **Fix:** refuse the empty value and note zero rounds.
- **CL4** (Low): `ROUND_FILE` duplicates `check-merge-ready.py`'s `COORD_DOC` pattern. **Fix:** one owner of the pattern, or a cross-check case.
