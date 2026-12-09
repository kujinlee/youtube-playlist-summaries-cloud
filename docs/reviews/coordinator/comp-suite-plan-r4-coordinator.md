# Round 4 — `comp-suite-plan` — coordinator — ✅ CONVERGED (Codex half, past the round cap); 2 filed, no BLOCKER

```yaml
round: 4
fixes_nontrivial: false
subject: comp-suite-plan
halves:
  claude: alternation
  codex: ran
findings:
  - {id: R4-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: composer, disposition: filed}
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: composer, disposition: filed}
```

REVIEW GAP: claude — alternation

Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `c78a3c48` (reviewed, the round-3
fold and Phase 6 redesign). It implements the APPROVED spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`; this round changes neither the spec nor
the plan's design.

- Codex half: `docs/reviews/codex/comp-suite-plan-r4-codex.md` — 1 HIGH, 1 MEDIUM. VERDICT: CONVERGED.
- Claude half: not run this round (alternation, `docs/review-method.md` → *Round topology*).

## The round cap

Round 4 is past the cap (`docs/review-method.md` §0 Q4c): its findings are FILED unless a BLOCKER. Neither is.

## Per finding

| Id | Finding | Verified against | BLOCKER? | Disposition |
|---|---|---|---|---|
| R4-CX-H1 (fix-caused) | Task 8 rule 3 admits an existing untyped `--replaces` that is UNRELATED to a fresh `--out`, so a new hand-written page composes untyped by a third route (case 8.15(b) shows it: PAGE untouched, a page written at `--out`) | the plan's rule 3 and case 8.15; `scripts/ask_answerer.py` — `compose_with_brief_compose` passes no `--replaces` today, and `write_into_page` composes into `state_dir(root) / "tmp" / qid` under the page's own name; the plan makes it pass the page `page_files` returned. No other script passes `--replaces` (grep, `scripts/`) | **No.** Nothing is lost (the replaced page is never written); the one caller passes the real page; the route needs a hand-typed unrelated path in the command, the same visibility as bound (a). It is a residual bypass of spec §5's gate, not a spec change | **FILED — backlog #888.** The fix it proposes is narrower than "`--replaces` must equal `--out`": that equality would refuse the answerer, whose `--out` is its private copy. Proposed: equal, OR `--out` under `<served root>/.ask/tmp/` with the same file name; else a recorded bound against spec §5 |
| R4-CX-M1 (fix-caused) | case 8.8 compares the four generated outputs only to each other, so a change common to all four passes | the plan's 8.8 row: "byte-equal to each other once the build time is cut, and the page holds no `page-type` meta" | **No.** A weak case, not a wrong design: the rule 2 path reads no new input, and the no-meta assertion catches the one change Task 8 could plausibly add | **FILED — backlog #889.** Proposed: also compose with the merge base's `brief-compose.py` and assert each normalized output equals that baseline |

Task 8 now carries a one-line pointer to backlog #888 and #889, so the build may take them when cheap; that line
is a pointer, not a fix.

## The redesign bet

The `redesign` row's failure observation named *"a new hand-written page that composes untyped by a route other
than the two stated bounds"*. R4-CX-H1 is exactly that, a HIGH in `composer`, caused by the round-3 fold: **the
bet is LOST**, and the decision log says so. The other failure observation (*a compose correct today refused
under Task 8*) was not seen: Codex traced the four generators' `--slug`/`--out`, the answerer's call, and both
`check-explain-wave1` calls. The stream stops here by the cap, not by the bet; the row records `outcome:
stopped`, `rounds_at_termination: 4`.

`fixes_nontrivial: false` — this round changes no design: two backlog rows, one pointer line, this record.

## Next

None under this review: the plan is CONVERGED at the cap. The build (Task 8) owns backlog #888 and #889.

**Verdict: ✅ CONVERGED (cap)** — 2 findings filed, no BLOCKER.
