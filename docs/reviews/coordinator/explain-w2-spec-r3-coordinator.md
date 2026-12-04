REVIEW GAP: codex — alternation; round 3 is the Claude half (Codex ran round 2).

# Explain wave 2 design spec — review round 3, coordinator fold

**Subject:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (Phase 1 spec, explain-plugin wave 2,
the backlog page; backlog #762), reviewed at `d5d9f0d0`.
**Half folded:** `docs/reviews/claude/explain-w2-spec-r3-claude.md` (5 findings: 1 High, 2 Medium, 2 Low; NOT
CONVERGED). Numbered in the review's order: H1, M2, M3, L4, L5.
**Also applied:** the Phase 6 architecture review this round armed,
`docs/reviews/coordinator/architecture-review-2026-12-02-w2-spec-timing.md` (§4 replacement text, §5 dispositions,
§6 owed items).
**Written by:** the fold agent, 2026-12-02.

## Thrashing?

**Yes — determined THRASHING, in §7's run-membership mechanism.** Round 2's Codex H1 came from round 1's fold (the
tolerance join), and round 3's H1, L5 and half of M2 came from round 2's fold (the `w2-` enumeration of transcripts
and verdicts): two consecutive fold-caused rounds in one component, which is `dev-process.md`'s arming condition.
The round-3 half read H1 as "fixed by a field filter"; the Phase 6 review applied the test that governs —
*can a redesign remove it?* — and found that one clause (the enumeration) produced all three, so a patch would
meet the same stores' real contents in round 4 (its §1 lists five such facts). **The Phase 6 review was armed and
its redesign applied:** the spend log is a declared list, each line cites one record by exact id, a checker reads
the minutes and refuses duplicate ids, and unlisted runs are printed for a reader rather than gated.

| # | Finding | Disposition | Where |
|---|---|---|---|
| H1 | The `w2-*` verdict enumeration catches Claude halves: exit 1, a double count, or P-T fields leaking into the Claude record at ~0 minutes | **Cases 1 and 2 removed by construction** (nothing enumerates the verdicts directory; a Claude half is an agent line only; a review-id line is timed only from a `tool: codex-review` verdict; duplicate ids exit 1). **Case 3 answered**: P-T passes the fields as an optional argument absent by default, and its FAILS IF names a `record-review-verdict` record carrying them. Architecture review §5 | §7 P-T; §7 items 1–3 |
| M2 | Any project agent id passes; a duplicate passes | **Duplicates removed by construction** (exit 1). **Membership answered with a bound**: that a listed run is the wave's, and that the list is complete, is the coordinator's declaration, not proven; the checker prints each agent run's `description` beside its line, and item 4 prints unlisted runs in the wave's window for a reader. Architecture review §5 | §7 "#788 restated", items 3–4, the proves/does-not paragraph; §8 Q10-C |
| M3 | A `reconstructed` run's minutes have no stated source | **Answered.** They are the line's own typed `date` Start and End, used only for a `reconstructed` run, labelled so, never compared with a harness record; a `reconstructed` line with no typed pair exits 1. Architecture review §5 | §7 item 3; the line closing "Why lines…" |
| L4 | "sends no request" is satisfied by the page's own poller | **FIXED.** Done item 3 and `w2-tray-on-first-page` now read "sends no `POST` to `/questions`", naming the `/_rev` and `/_stale` polls; the early-`return` mutation records that round 3 ran it and it went red. The spec records that round 3 RAN the jsdom tray check and it worked (Node 20, outside jest), so the fallback is unlikely to be needed | §2 item 3; §5 `w2-tray-on-first-page`; §9 |
| L5 | The `w2-` prefix is not the house naming | **Removed by construction.** There is no prefix; nothing is found by pattern. Architecture review §5 | §7 item 1 |

**FILED:** the run registry the Phase 6 review priced as option R and rejected for wave 2 (a dispatch-time ledger
keyed by a harness-assigned id, size M+, which still cannot tell a dispatch's wave) is **backlog #791**. It is also
named in §8 Q10 as "not offered for wave 2, filed instead".

**Q10's options now:** C (recommended, §7's declared-list design with the narrowed P-T), D (C without P-T: Codex
lines `reconstructed`, 21 of 68 lines and 4.6% of minutes in wave 1), A and B (unchanged in substance).

**Line-level wording the current file forced** (the architecture review's §4 text was applied verbatim otherwise):
- §7 "Why lines the coordinator types…", its last sentence: "the typed lines carry no measurement at all" became
  "a typed line never makes a run `measured`: its numbers are used only for a run with no harness record, and that
  run is labelled `reconstructed` (item 3 below)". The review kept that paragraph unchanged, but its own item 3 uses
  the typed pair for `reconstructed` runs (the M3 answer), so the old sentence would have contradicted it.
- §9 "Round-2 reads" and "Unverified": the jsdom route is now "run at round 3", and the unverified item is narrowed
  to CI's Node 22 and the jest config (L4's evidence).
- The Status line names round 3 and the Phase 6 review.

## Round cap

**This is the last round before the cap** (`review-method.md` §0 Q4c). Anything a round 4 finds is FILED unless it
is a BLOCKER.
