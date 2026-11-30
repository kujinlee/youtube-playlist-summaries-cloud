# Round 4 — `explain-wave1-spec` — coordinator — CONVERGED (Codex, no BLOCKER); past the round cap

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT) at `35a85934`. Codex reviewed that
head (`docs/reviews/codex/explain-wave1-spec-r4-codex.md`, 2 findings, CONVERGED; verdict
`docs/reviews/verdicts/explain-wave1-spec-r4-codex.verdict.json`).

REVIEW GAP: claude — alternation

Round cap (review-method §0 Q4c): from round 4, only a BLOCKER is folded and everything else is FILED. Codex found no
BLOCKER. One MAJOR misstated an owner-question cost in a single phrase, and is corrected in place (X1). The other is
filed as backlog #762 (X2).

```yaml
round: 4
fixes_nontrivial: false
subject: explain-wave1-spec
halves:
  codex: ran
  claude: gap
findings:
  - {id: X1, severity: High, aim: deliverable, fix_induced: true, component: trust-rule, disposition: fixed}
  - {id: X2, severity: High, aim: deliverable, fix_induced: true, component: prototype, disposition: filed}
```

**Counts.** 2 findings: **0 BLOCKER, 2 MAJOR.** 1 fixed in place, 1 filed, 0 rejected.

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| X1 | MAJOR | §5 headed the registration rule "trusted narrowly", but the rule **widens** the server's allow-list. Today the runner and the four keys are source literals; under registration, any marked script in `scripts/` can be selected and can bring its own keys | `explainer-serve.py:191` (`REGEN_RUNNER`) and the `REGENERABLE` literal it sits beside; the spec's own sentence "Whoever can edit `scripts/` can still add a runner" already admits it | **Fixed in place.** The heading now says the rule WIDENS the allow-list and names the two literals. Fixed under the cap because Q1's cost must not misstate the code to the owner. The rule itself is unchanged |
| X2 | MAJOR | §9 describes the prototype's edits in prose. No script and no `register_pages()` body, so two builders can differ (for example, refusing a bad registration before or after `--stop`) | spec §9; the round-3 fold's prototype lived in scratch and was not committed, by brief | **Filed: backlog #762.** The wave-1 plan's first task commits the measuring command and the prototype's behaviour as failing cases |

## What Codex did NOT do

Codex states that it did not rebuild the prototype or re-measure, and did not exercise the Refresh states. So its
CONVERGED means "no BLOCKER in the material it read", not "the measured claims were verified". The measured figures
rest on the round-3 fold's prototype run alone. That is why backlog #762 asks the plan to make that run reproducible
before any target is built against.

## Stop condition

Met: no BLOCKER in round 4. The spec goes to the owner's walkthrough (Phase 1's human gate). No round 5 unless the
owner's answers change the text.
