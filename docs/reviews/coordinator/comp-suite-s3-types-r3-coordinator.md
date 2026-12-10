# Round 3 — `comp-suite-s3-types` — coordinator — NOT CONVERGED (THRASHING in `approval-reader`: one HIGH caused by the r2 fold's quote rule)

REVIEW GAP: claude — alternation (rounds 2+ run one half; round 2 ran Claude).

```yaml
round: 3
fixes_nontrivial: true
subject: comp-suite-s3-types
halves:
  claude: "GAP: alternation"
  codex: ran
findings:
  - {id: X3-H1, severity: High, aim: deliverable, fix_induced: true, component: approval-reader, disposition: fixed}
  - {id: X3-L1, severity: Low, aim: deliverable, fix_induced: true, component: send-gate, disposition: fixed}
```

Codex (gpt-6.1-terra) on head `d71e63f1`: all six self-tests pass (check-goal-status 62, explainer-serve 515,
brief-compose 304, page_markup 232, goal-tree 765, ask_answerer 135). Filed at
`docs/reviews/codex/comp-suite-s3-types-r3-codex.md`.

- **X3-H1** `approval()` truncates at the paragraph's blank line BEFORE looking for a quote's closer, so
  `**Status:** Example: "APPROVED by the owner 2026-12-03` + blank line + `"` reads as approved — a quoted example closes
  a walkthrough's decision cards. Caused by r2's CL2-L3 fold (a quote now needs a closer after the sentence).
- **X3-L1** inside `git_deadline`, `subprocess.TimeoutExpired` falls into the broad `SubprocessError` handler and
  `_git_bytes` returns 127 ("git could not run") instead of the documented 124. Caused by r2's CL2-L5 fold.

## Thrashing or prose floor? — THRASHING (Phase 6 arms)

Two consecutive rounds carry findings caused by the previous round's own fix, in ONE component, `approval-reader`:
r2's CL2-M2 and CL2-L3 (both `fix_induced: true`, from r1's reader fold) and r3's X3-H1 (from r2's CL2-L3 quote rule).
Each round has patched the free-text heuristic (retraction words, quotes, code spans, negations) and each patch opened
the next hole. That is the shape the arming condition names, not a prose floor.

**Can a redesign remove it? Yes.** The class is "a reader that must decide whether free prose asserts approval".
The redesign narrows what counts as approval to ONE strictly shaped token, so no quoting, negation or retraction heuristic is
needed: anything that is not that exact shape reads as not-approved. The fold must show that the 8 documents approved
today still read approved, re-derived over `docs/**/*.md` against the old reader, and that every r1–r3 counterexample
reads not-approved because it is NOT THAT SHAPE, not because of a special case. X3-L1 is folded alongside it: a direct
fix with a case for the 124 code.

Disposition `fixed` means the redesign fold below. Round 4 (Claude, under alternation) reviews it. From r4, findings
are FILED unless a BLOCKER (§0 Q4c).
