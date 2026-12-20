# Round 1 — `explain-w2-5c` — coordinator — CONVERGED (both halves); ACCRETE (folded)

Subject: explain-plugin wave 2, Task 5c (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`) — case
3.7's link-rule half moves from `gen-backlog-page.py`'s suite to `check-page-links.py`'s, so the generator (which
ships) stops loading the checker (which does not). Both halves reviewed head `c88873b7b`: Codex
`docs/reviews/codex/explain-w2-5c-r1-codex.md` (no findings) and Claude
`docs/reviews/claude/explain-w2-5c-r1-claude.md` (CONVERGED, three Lows). Neither found a BLOCKER, HIGH or MEDIUM.
Both re-measured the closures, the edge-count pin and the two new mutations.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-5c
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-L1, severity: Low, aim: instrument, fix_induced: false, component: link-checker-case, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: shipping-set, disposition: declined}
  - {id: CL-L3, severity: Low, aim: instrument, fix_induced: false, component: generator-case-3.7, disposition: filed}
```

## Rulings

| Id | Half | Finding | Ruling |
|---|---|---|---|
| CL-L1 | Claude Low | The moved case's planted keys never test the link pass; only the page header's `backlog #471` does | **FIXED.** Verified first: the generator's own renderer links every key in a row's cells (item, title, touches, size, bundle, status; probed one at a time), so no row cell can carry a key only the final pass links. Unread lines are drawn with `html.escape` alone (`build` → `unread_note`), so the case now builds with `unread=["\| ⭐3 \| waits on PR #34 \|"]` and asserts `"PR #34" in unlinked_keys(_built)` before the pass and `unlinked_keys(_page) == []` after it. On a scratch copy, with the pass skipped (`_page = _built`) AND the header's `backlog #471` reworded away, the case is red through `['PR #34']` alone; the control (header reworded, pass kept) is green. New mutation *the moved case skips the final link pass* (`check-page-links.json`) names this case; killed by hand on the copy (the local budget refuses the sweep). |
| CL-L2 | Claude Low | `comprehensibility` still ships `check-page-links`, though nothing reaches it now | ⟳ **DECLINED 2026-12-19 (decided KEEP), see the note at the end.** Superseded: ~~**FILED as backlog #1008** (a decision: keep it as a standalone checker or drop it from the set). Nothing fails; the closure checks find only under-declaration. Name it in the PR.~~ |
| CL-L3 | Claude Low (pre-existing) | Case 3.7's byte-equal half can hardly fail with its fixture | ⟳ **The coordinator's disposition was FIX; measured NOT implementable without a production change, so FILED as backlog #1009.** The explained element holds only `Explained by` and one entry per page name. A name `key_link("page", …)` accepts is drawn as `<a>` text, which `link_html` exempts, and `PAGE_NAME` (`[A-Za-z0-9][A-Za-z0-9._-]*\.html`) cannot hold ` #`, so it cannot hold a key. A name it refuses is drawn as `<span>name</span>`, which the pass DOES link: `explained_html(["a.html", "see backlog #9.html"])` after `link_html` is `… <span>see <a href="/backlog-table#i9">backlog #9</a>.html</span>`, byte-unequal. So a fixture with a key in the element turns case 3.7 red on today's code: that is a small latent defect in `explained_html`, not a test gap, and fixing it changes `page_markup.py`, outside Task 5c's Files. Plan behaviour 2's "fails when the link pass rewrites inside it" is therefore not witnessed; #1009 names the fix (draw a refused name inside an element `NO_LINK` exempts, then give 3.7 such a name). |

## Counts

Self-test counts unchanged: `check-page-links.py` 109, `gen-backlog-page.py` 286. Mutations: `check-page-links`
54 → 55 (`expected_mutations.py` matched). Backlog rows #1008 and #1009 added; `gen-backlog-page.py --self-test`
286/286.

## Route and bet

**ACCRETE.** One case strengthened with its mutation, two rows filed. No finding came from an earlier fold. This
subject's decision-log row, with the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

## ⟳ 2026-12-19 19:10 — CL-L2 DECLINED (decided: keep), not filed

The finding asked a keep-or-drop question. The coordinator decided it: **keep**. `check-page-links` is its own
declared component of `comprehensibility`, and the same package ships `scripts/page_markup.py`, whose docstring names
`check-page-links.py` as the guard of its link contract. Backlog #1008 is closed as done with that decision, and the
comment in `scripts/check-shipping-sets.py` now gives this reason instead of the removed edge. Nothing in the
deliverable changes.
