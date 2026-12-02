# Explain wave 2 design spec — review round 1, coordinator fold

**Subject:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (Phase 1 spec, explain-plugin wave 2,
the backlog page; backlog #762), at `2ebb13ac`.
**Halves folded:** `docs/reviews/codex/explain-w2-spec-r1-codex.md` (8 findings, NOT CONVERGED) and
`docs/reviews/claude/explain-w2-spec-r1-claude.md` (14 findings, NOT CONVERGED).
**Written by:** the fold agent, 2026-12-02. The owner is AFK; the spec's open questions stay open for the walkthrough
page, except where code or a recorded wave-1 decision already answers them (marked DECIDED with the citation).

**Ids.** The Claude half numbers its findings (H1, H2, M1–M6, L1–L6). The Codex half labels by severity only; its
findings are numbered here in the order the review gives them: H1 (§9 command), H2 (tray and foreign content), H3
(live timing), M1 (Q1), M2 (FAILS IF clauses), M3 (root check), M4 (Q11), L1 (SAMPLE).

**Verification.** Every new code claim was read or run in a `git archive 2ebb13ac | tar -x` copy re-initialised as a
repository, and in a staged world built from it; file:line citations in the spec are to that tree.

## Decision summary

- **Timing (Codex H3, Claude H2, Claude L6):** the draft's FAILS IF ("written after the run ended") cannot be
  observed: a line typed live and the same line typed later are byte-identical. The spec now designs a check anyone
  on the owner's machine can run: each run line names its harness run, its minutes are read from the run's
  transcript (first record to last), a checker joins lines to transcripts with stated tolerances (1 min on minutes,
  2 min Start against dispatch; End may not precede the return notification), and every `w2-` dispatch must have a
  line. The tolerances are chosen, not measured; retention is inferred (~30 days). Offered as §8 Q10-C, recommended;
  the draft's live-lines-only option is kept as Q10-A with its honest cost.
- **Already decided (Claude M2, M3):** Q4-A and Q8-A carry by their recorded, not wave-scoped, text; the cumulative
  subset is forced by `check-shipping-sets.py:1470-1474`; Q6 is wave-1 Q1-A1 applied again. Codex judged Q6–Q10 not
  decided "from the material inspected"; Claude M3 cites the Q1-A1 text, which this fold verified (wave-1 spec
  `:368`), so Q6 is marked DECIDED and its alternatives kept for the owner to reopen.

## Findings

| # | Finding | Disposition | Where in the spec |
|---|---|---|---|
| Codex H1 | §9's closure command omits `--subset`/`--expect`, rc 2 | FIXED: full command with `--expect`, the tally line named as the figure, rc 2 cited (`check-shipping-sets.py:1013-1014`); figures re-run: 8 / 5.25 / 24.75 h, check-docs 2 / 0.75 / 2.25 h, hook 20 / 14.75 / 75.75 h | §9 Closures; §4 finding 2 |
| Codex H2 | "working tray" checked only by `id="qbox"`; foreign-content case does not require rows or differing pages | FIXED: done item 3 POSTs a question to `/questions` and observes it in `questions.md` (`explainer-serve.py:171`); `w2-no-foreign-content` requires each page's own rows and differing row sets | §2 items 3, 4; §5 `w2-tray-on-first-page`, `w2-no-foreign-content`; §6 |
| Codex H3 | live timing is not an observable acceptance condition | FIXED by design: transcript-joined checker, tolerances stated, CANNOT RUN ⇒ `reconstructed` | §7 items 1–8 and FAILS IF; §2 item 9; §8 Q10 (C added, recommended) |
| Codex M1 | Q1-A's reason false (C has the same property); missing opt-in option; ADR-0016 boundary | FIXED: reason rewritten; option D added with cost (closure unchanged under "no load is optional"); A's cost names `docs/adr/0016-names-live-in-one-node-tree.md:85-87` and CI `ci.yml:658`. Recommendation holds (A), reason stated | §8 Q1 |
| Codex M2 | FAILS IF clauses admit silent non-zero exits, unexpected rcs, unchecked groups/edges, one marker | FIXED: item 5 positive named rc + message naming path and template; item 6 any rc other than 0/4 fails; item 8 compares summaries, groups+members and edges old vs new over `git show 1b995b75:docs/backlog.md`; markers in every literal | §2 items 5, 6, 8; §5 |
| Codex M3 | "any file under HOME" can reject a correct world | FIXED: resolved page path against the configured root, the old default file checked by name, HOME and the page root disjoint | §5 `w2-page-under-project-root`; §6 |
| Codex M4 | Q11 pools unlike scopes; pooled ratio must keep `reconstructed` | FIXED: cost added to A, component-only ratios shown beside it, D (wave 2 alone) added; recommendation holds | §8 Q11 |
| Codex L1 | SAMPLE is not proven a valid template | FIXED: template is new text in the current grammar; its case fails on any warning | §8 Q3 |
| Claude H1 | Q2-A omits two readers (`gen-goals-page`, `check-group-claims`); one goes silently empty | FIXED: `gen-goals-page.py:190-194`, `check-group-claims.py:190-197` cited; cut F′; two new regression guards; readers must refuse a file lacking their key | §4 finding 8; §5 table and guards; §8 Q2 |
| Claude H2 | done item 9 / §7 FAILS IF is self-attestation; Q10-A may measure worse than B | FIXED: as Codex H3; Q10-A's notification-latency bias stated | §7; §8 Q10 |
| Claude M1 | done item 1 / `w2-closure` use the wrong command's vocabulary; can pass vacuously | FIXED: `--closure … --subset`, `gap:`/`REFUSED:` vocabulary (`:1135`, `:1137`, `:1470-1486`) | §2 item 1; §5 `w2-closure` |
| Claude M2 | cumulative subset forced by code; Q4-A carry is a recorded decision | DECIDED-by-citation: subset (`check-shipping-sets.py:1470-1474`); Q4-A (wave-1 spec `:357`, `:429`); Q8-A extended by the same reasoning (wave-1 spec `:470-471`) | §8 table, relies-on paragraph, Q5; §2 item 6; §5 cut G |
| Claude M3 | 19 failures mis-broken-down; two hook cases pass vacuously; Q6 is Q1-A1 again | FIXED (breakdown: 11 + 4 + 3 + 1, re-run 234/253) and DECIDED-by-citation (Q6-B, wave-1 spec `:368`); Q6-A's cost names the red control `:3536-3537` and the vacuous passes | In plain words; §4 finding 6; §8 Q6 |
| Claude M4 | Q11-B mislabels 3.06; steering page priced wave 1 at 5.25 h | FIXED: B relabelled spec-priced (871/285, `spend-log.md:128`); B′ steering-page 2.77 (871/315, fragment `:188`) | §8 Q11 |
| Claude M5 | done item 4 "any text" not observable | FIXED: points at `w2-no-foreign-content`'s observation | §2 item 4 |
| Claude M6 | Q9-A's condition contradicts Q8-B's cost | FIXED: recommendation changed to C (both prerequisites under either Q8), reason stated; A kept, marked withdrawn | §8 table, Q9 |
| Claude L1 | §9 command does not run | FIXED: as Codex H1 | §9 |
| Claude L2 | Q1-C omits the library it creates; Q1-A reason false | FIXED: C stated as 6 components, one unpriced; reason as Codex M1 | §8 Q1; §9 |
| Claude L3 | SAMPLE not a clean template | FIXED: as Codex L1 | §8 Q3 |
| Claude L4 | `inventory.json` row's reasoning refuted by §4.3 | FIXED: §3 names `inventory.json:820` as refuted | §3 |
| Claude L5 | §9's other unverified items answerable by reading | FIXED: server root `explainer-serve.py:149-150`; composer verified by running it; readers grepped | §8 Q4; §9 |
| Claude L6 | `w2-suites-fresh` names no mutation; coordinator row has no attribution rule | FIXED: mutation named; coordinator row derived from `cwd`/`gitBranch` gaps (capped), labelled `estimated`, kept out of the ratio | §5 `w2-suites-fresh`; §7 item 6 |

**Count:** 22 findings — 20 FIXED, 1 FIXED and DECIDED (Claude M3), 1 DECIDED-by-citation (Claude M2), 0 REJECTED.
One follow-up is FILED for the plan (below); it is part of Codex H3 / Claude H2, not a separate finding.

## Filed for the plan, not edited here

- **Backlog #788's FAILS IF** (`docs/backlog.md`, row 788) carries the same unobservable "written after the run ended"
  wording (Claude H2). This fold's commit is scoped to the spec and this file, so the row is not edited; §8 Q10 says
  the plan amends it to match the owner's answer. Counted with Codex H3 above as FIXED in the spec; the row edit is the
  FILED part.

## Not verified

- The 4 `main RUN end to end` and 1 `layout` self-test failures in the staged world: counted, cause not diagnosed
  (the `main` cases stage their own backlog and `HOME`, `gen-backlog-page.py:3440-3470`).
- Harness records were inspected for one background run only; foreground runs, and the ~30-day retention, are not
  verified. The checker's tolerances are chosen, not measured.
- The hook's behaviour in a fresh repository (not run).
