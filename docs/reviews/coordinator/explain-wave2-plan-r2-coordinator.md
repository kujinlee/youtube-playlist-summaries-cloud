# Round 2 — `explain-wave2-plan` — coordinator — Codex; NOT CONVERGED; folded

```yaml
round: 2
fixes_nontrivial: true
subject: explain-wave2-plan
halves:
  codex: ran
  claude: "GAP: alternation — Codex took round 2"
findings:
  - {id: R2-CX-H1, severity: High, aim: instrument, fix_induced: true, component: prerequisites, disposition: fixed}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: data-file-readers, disposition: fixed}
  - {id: R2-CX-M2, severity: Medium, aim: instrument, fix_induced: true, component: prerequisites, disposition: fixed}
  - {id: R2-CX-M3, severity: Medium, aim: deliverable, fix_induced: true, component: page-root, disposition: refuted}
```

REVIEW GAP: claude — alternation

Subject: `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` at `243f5735` (reviewed head, round 1's
fold), folded on branch `explain-wave2-plan`. Spec: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`
(approved; §8's answers bind).

- Codex: `docs/reviews/codex/explain-wave2-plan-r2-codex.md` — 1 HIGH, 3 MEDIUM, NOT CONVERGED. Verdict
  `docs/reviews/verdicts/explain-wave2-plan-r2-codex.verdict.json` (`gate_ran: true`, head `243f5735`).

**Counts.** 4 findings, **all four caused by round 1's fold** (Codex labelled each, and each label was checked:
every cited text was written at `243f5735`). 3 fixed, 1 refuted with a clarifying edit, 0 filed. Codex also
re-derived the 1,635-minute denominator (525 + 720 + 390) and found the other round-1 fixes it checked sound.

## Findings

| Id | Sev | Verified at | Disposition |
|---|---|---|---|
| R2-CX-H1 | HIGH | `grep -c '^## Wave 2' docs/marketplace/spend-log.md` at `243f5735` printed 0: round 1's fold (R1-CL-M2) wrote into the plan that *this plan's PR* adds both sections, and did not add them | **Fixed — the r1 fix was the wrong shape:** it moved the work into a promise. The sections now EXIST on this branch: `## Wave 2 prerequisites` and `## Wave 2 (backlog page)` in `docs/marketplace/spend-log.md`, each with the run table `Run \| Task \| Kind \| Cites (agent id or review id) \| Start \| End \| Row` and a `Coordinating sessions:` line. The global constraint now says they are present on the branch, and adds a dispatch refusal whose red observation is mechanical: Task 1 is not dispatched unless that `grep -c` on `origin/master` prints 2 |
| R2-CX-M1 | MEDIUM | Ran `check-shipping-sets.py --component-closure docs/marketplace/components.json closure-runner --expect x`: `CANNOT RUN: 'closure-runner' is no component …`, rc 2; the same with `regen-pages` runs. `check-explain-wave1.py` → `TARGETS`: `closure-generator` measures `gen-features-page`, `closure-runner` measures `regen-pages` | **Fixed.** Task 9's step names the components `gen-goals-page`, `regen-pages`, `gen-features-page`, says which target each of the last two backs, and says what to update when a set moves: that target's `_expect(...)` list and its `closure_rule` count in `TARGETS` |
| R2-CX-M2 | MEDIUM | `codex-review.py` → `verdict_record` today has neither argument, so no record carries either key; a pre-loop refusal (`main` → `emit`, before `resolve_candidates()`) therefore already satisfies case 6 | **Fixed.** Case 6 joins 3 and 4 as `regression` (footer item 3); its mutation is named: in `main`, take `started_at` from the clock when the `emit` closure is defined, before the refusal checks, instead of `None` — the plausible wrong implementation, and case 6 goes red under it. The red-first list is now cases 1, 2 and 5 |
| R2-CX-M3 | MEDIUM | The plan at `243f5735` line 660 reads `` `<cwd>/docs/explaners` `` — a deliberate one-letter near-miss, not `docs/explainers`. Under `served_root` it is refused, so behaviour 4 could occur as written | **Refuted, with a clarifying edit.** The finding misread the example — and that a reviewer misread it is evidence the near-miss invites the same misreading from an implementer, or a "typo fix" that turns behaviour 4 into 4b. The example is now `<cwd>/other-pages`, with the note that `<cwd>/docs/explainers` is behaviour 4b's exception |

## Fix-caused: was round 1's shape wrong?

- **H1, yes.** "Moved to this plan's PR" was a sentence, not a change. The class — a plan claiming its own branch
  holds something it does not — is removed by doing it here and by a dispatch refusal that reads the file.
- **M1, partly.** The r1 fix was right in intent (re-measure the closures Task 9 can move) but named target ids as
  arguments of a command that takes component ids. Now both are named, with where the expectation lives.
- **M2, yes, narrowly.** R1-CL-L8 added a case for a property that holds today and listed it as red-first; the
  footer's own regression rule (R1-CX-M3) already covered it. Applied.
- **M3, no.** The r1 text was correct; only its legibility is changed.

## Round 3

Round 3 is the **Claude half** (alternation), with `REVIEW GAP: codex — alternation` in its coordinator. The bet's
row in `docs/reviews/decision-scheme/decision-log.jsonl` is updated to `rounds_so_far: 2`; its prediction (no HIGH,
no fix-induced finding in prerequisites) **was lost** in round 2 (H1 is HIGH and fix-induced in `prerequisites`).

**Verdict: NOT CONVERGED** — round 3 (Claude) follows.
