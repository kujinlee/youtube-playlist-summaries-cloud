REVIEW GAP: claude — alternation; round 2 is the Codex half (both halves ran round 1).

# Explain wave 2 design spec — review round 2, coordinator fold

**Subject:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (Phase 1 spec, explain-plugin wave 2,
the backlog page; backlog #762), reviewed at `9bafaab2`.
**Half folded:** `docs/reviews/codex/explain-w2-spec-r2-codex.md` (7 findings: 2 High, 4 Medium, 1 Low; NOT
CONVERGED). Numbered here in the review's order: H1, H2, M3, M4, M5, M6, L7.
**Written by:** the fold agent, 2026-12-02. Round 3 is the last before the cap, so this fold opens no new surface:
every change is inside a section a finding named.

**Verification.** Code claims were read at the cited lines in this worktree (`scripts/codex-review.py`,
`scripts/check-shipping-sets.py`, `.agents/skills/explain-topic/seed-page.html`, `package.json`,
`.github/workflows/ci.yml`). Harness records were read from this project's transcript directory: 1109 background
and 23 foreground `.meta.json` files by `requestShape`, and one foreground run's `.jsonl` timestamps. Nothing was
built; the jsdom route was read, not run.

| # | Finding | Disposition | Where |
|---|---|---|---|
| H1 | Typed timing lines pass when reconstructed and fail when honest | **FIXED, by restructuring.** The typed lines carry no measurement. Minutes come only from a record the harness wrote during the run; the spend log lists run ids; the coordinator's `date` lines are an unverified second copy, never compared, no tolerances. Backlog #788's "live" restated as "from a record written during the run by the harness", with what it proves (duration) and does not (that every run was listed — the `w2-` enumeration covers prefixed runs only, bound stated) | §7 "Why lines…", "#788 restated", items 1–4, the proves/does-not paragraph; §8 Q10-C |
| H2 | Codex runs have no joinable timed record | **FIXED.** Confirmed: `run_codex` (`codex-review.py:1311`) unlinks its message file (`:1375-1377`); `verdict_record` (`:853-867`) has no timestamp; the r2 verdict json has none. New named prerequisite **P-T**: the wrapper writes `started_at`/`ended_at` into the verdict json, with a FAILS IF (field absent, `ended_at` < `started_at`, or no self-test case red when dropped). The Claude side no longer uses the notification: a foreground run was inspected and has a timestamped subagent transcript, so the round-1 "foreground not inspected" gap is closed | §7 table and P-T; §7 FAILS IF (no Codex run before P-T); §9 |
| M3 | Missing transcript is both FAIL and CANNOT RUN | **FIXED.** One classification per run: `measured` or `reconstructed` with a reason; a missing record grades, never fails. rc 1 only for an enumerated `w2-` run with no line, or an unknown id not marked reconstructed; rc 2 only when neither directory can be read (enumeration did not happen). Done item 9 now says a missing record does not fail it | §7 item 4, item 5; §2 item 9 |
| M4 | Tray check passes with a dead submit handler | **FIXED.** Done item 3 drives the page's own `send` in jsdom (a dev dependency, `package.json:57`; CI runs `npm ci`, `ci.yml:379`) at an `http://` URL so `LIVE` (`seed-page.html:193`) is true; the instrument types into `#qbox`, clicks `#sendbtn`, and checks `#sentnote` and `questions.md`. A new mutation: `send` keeps its `fetch` text but returns early. If jsdom cannot run the handler, the plan downgrades the item by name to a stated bound, never to an instrument-built POST. Not run | §2 item 3; §5 `w2-tray-on-first-page`; §6 World; §9 |
| M5 | Named-refusal FAILS IF omits the template | **FIXED.** Both done item 5 and `w2-no-backlog-refusal` require one line naming both the path and the shipped template; a mutation that names only the path added | §2 item 5; §5 |
| M6 | Cumulative subset not forced by the cited code | **FIXED (accepted).** The code enforces: components declared (`:1465-1468`), at least one `skills/*/SKILL.md` (`:931`, `:1470-1474`; the spec had wrongly written `.agents/skills/`), zero closure gaps (`:1476-1486`). Two skills are declared (`shipping-sets.json:194`, `:196`), so the code forces *a* skill, not `skill-explain-topic`. DECIDED withdrawn; cumulative is now Q5-A's recommended form | §8 Q5; table row; §2 item 1 |
| L7 | Q6's citation supports analogy, not a decision | **FIXED (accepted).** Q6 is open, B recommended "by analogy to wave-1 Q1-A1" | §8 Q6; table row; §8 preamble and heading (ten OPEN, one partly DECIDED); §5 cut I |

**Q5's Q4-A and Q8-A** were confirmed by the review as real and accurately quoted; unchanged.

## Thrashing?

The timing finding recurred from round 1's fold (round 1: "written live" unobservable; the fold's tolerance join;
round 2: the join both passes reconstructed lines and fails honest ones). That is the shape the arming condition
names, in one component (§7). The cause was not the tolerances but the premise that lines the coordinator types can
carry the measurement under some rule — no rule over typed numbers can show when they were typed. This fold removes
the premise rather than patching the rule: typed lines carry nothing, no comparison exists to tune, and every
`measured` minute is read from a record the coordinator did not write. What remains are bounds, stated rather than
designed around (unprefixed runs are not enumerated; a committed verdict could be edited afterwards, visibly in git).
If round 3 still finds a timing defect, it should be one of those bounds or P-T's implementation, not a third
variant of the join; a third join-shaped finding would be thrashing and should go to Phase 6.

## Not verified

- That the tray's `send` runs in jsdom (read only; the spec names the fallback).
- The ~30-day transcript retention (inferred from the oldest file present).
- That every Claude agent run, foreground or background, writes a `.meta.json` with `description` (seen on all
  1132 present; the harness's guarantee was not read).
