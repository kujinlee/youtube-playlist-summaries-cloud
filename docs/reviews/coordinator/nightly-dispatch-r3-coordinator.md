# Round 3 — `nightly-dispatch` (backlog #981) — coordinator — CONVERGED (Claude half, 3 Low + 1 Info); L1, L2, L3 FIXED, I1 no action

```yaml
round: 3
fixes_nontrivial: true
subject: nightly-dispatch
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: sweep-gate-night, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: session-state-limit, disposition: fixed}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: session-state-limit, disposition: fixed}
  - {id: R3-CL-I1, severity: Info, aim: deliverable, fix_induced: false, component: sweep-gate-night, disposition: no-action}
```

REVIEW GAP: codex — alternation

The Claude half ran on 0d7f25770 and CONVERGED with three LOW and one INFO. Each finding was re-verified before the fold
(below). Nothing is above LOW.

## The decision-log bet: LOST

The round-3 bet (commit 0d7f25770) named its failure observation as "any finding caused by the r2 fold". R3-CL-L2 is
`fix_induced: true`: the r2 fold (d1d239211) wrote the ⚠ BOUND comment at `GREEN_STALE_HOURS`, and that comment's
alarm promise is false. So the bet is lost, as written.

## Q5 — is this thrashing? NOT thrashing, answered per finding

`docs/review-method.md` Q5 and the shapes table ask whether the round's findings come from the previous round's fix.

| Finding | Caused by the r2 fold? | Evidence |
|---|---|---|
| R3-CL-L1 | No | The `mine`-missing → `now` fallback is in the r1 head 3252ae026 |
| R3-CL-L2 | **Yes** | The text is r2-fold diff line +188; it replaced r1's "~76 h once" |
| R3-CL-L3 | No | Introduced in r1, when the `with_name` read replaced the literal |
| R3-CL-I1 | No | The SWEEP_PARITY transition note, a date that goes stale; not a defect |

One of four findings is fix-induced, and it is a LOW in a comment, not in code. Severity fell from High/Medium in r2 to
Low in r3, so the shapes table's tell "severity stays put" is absent. That is not a meaningful share of the round, and
it is one round, not the two consecutive the arming condition needs. **Phase 6 is not armed.**

## Findings

| Finding | Verified | Outcome |
|---|---|---|
| R3-CL-L1 — a hand re-run of a run older than the fetch window takes its night from the clock | Yes: `decide()` fell back to `now` when the run is not listed, and `fetch_since` does not reach back to an old run | FIXED. The run's own `created_at` is available from one GET of the run. `main()` now, for a re-run (`GITHUB_RUN_ATTEMPT` > 1) the window does not list, reads `repos/{repo}/actions/runs/{id}` (`fetch_run`) and adds that record, so `decide()` names the night the run was CREATED for. A failed or unreadable GET RUNS (fails toward more). A first attempt makes no extra GET: it was created moments ago, so `now` is its night. The remaining bound is written in the docstring: such a re-run sees only runs inside the window, so an earlier run of its OLD night is not read; on a sweep night it runs once more, which is the sweep the human asked for. It never makes a CURRENT night sweep twice, because no current night reads it. 4 new cases; 4 new mutations |
| R3-CL-L2 — the ⚠ BOUND comment promises a STALE line its own estimates do not produce | Yes: with the dispatch sweep's measured 6.5 h as d1, the takeover marker gap is 68.55 + 13 − 6.5 = 75.05 h (PDT) and 74.05 h (PST), both under 78 | FIXED, in the comment, which was the defect. It now says a dead dispatch is NOT announced by STALE, and why: 75.05 h < 78, and backstop-only gaps stay ≤ 73 h after that. It is not a gap in SWEEPING, because the backstop sweeps every sweep night; it only moves the sweep into the working day. Nothing in this repository alarms on it. It is seen where the dispatch is started (the coordinator's session) or by hand with session-state's `SWEEP_RUNS_HINT` listing. STALE fires that night only if the backstop sweep runs past ~16 h (PDT) or ~17 h (PST). No cheap code change makes STALE fire: lowering the limit below 73 h would flag the healthy backstop-only schedule. The r2 coordinator doc's "~81.6 h once, giving one STALE line" is superseded by this paragraph |
| R3-CL-L3 — `session-state.py` reads `sweep-gate.py`, which its package does not ship | Yes: the `comprehensibility` package listed `session-state.py` and not `sweep-gate.py` | FIXED: `scripts/sweep-gate.py` is added to the `session-state` component (`docs/marketplace/components.json`) and to the `comprehensibility` package and the `session-state` set (`docs/marketplace/shipping-sets.json`). Gate results below |
| R3-CL-I1 — tonight's run may still be on the old ci.yml | Yes, as a timing note | NO ACTION. The reviewer's worst case is one extra old-style sweep on night 12-16 and a marker gap ≈ 63 h, under 78. The comment's date is a record of the intended transition, and the first gated night after the merge corrects it |

## Gates run on the fold tree

- Self-tests: sweep-gate 76/76 (72 + 4 new), session-state 188/188, check-shipping-sets 241/241,
  check-publishability 190/190, check-plan-code 678/678, gen-backlog-page 284/284 (backlog row 981 edited).
- check-shipping-sets, the origin/master CONTROL: master (a `git archive` copy) is 241/241. This branch BEFORE the fold
  was 240/241: the Phase 6 pinned edge SET case, red with two edges this branch added in r1 —
  `check-selftest-counts.py -> sweep-gate.py` and `sweep-gate.py -> fixture_git.py`, lost 0. Diffed by hand and
  re-pinned 442 → 444 / `a090ec0dd5a9d1ed`. `--map`: 0 gaps; `--closure` on the declaration: 0 gaps.
- `--anchors .`: every anchor resolves.
- `--mutate <copy> --only scripts/sweep-gate.py` (no `--allow-long-local`): 67 mutations, 67 killed, each attributed
  to the case it names. The first run left one survivor, "a record without created_at is accepted": `decide()`'s own
  catch also RUNS, so `main()`'s outcome cannot tell them apart. The case now also asks `fetch_run` directly, and
  the re-run kills it. The pin in `expected_mutations.py` moved 63 → 67.
- check-fixture-variation OK; check-reference-namespace `--base origin/master` OK; check-docs OK; check-features OK;
  check-review-rounds OK.
- check-selftest-counts `--only sweep-gate.py check-shipping-sets.py session-state.py`: rc 0. The full local run was
  CANNOT RUN (a declared count unread while several slow suites ran at once under load); the full run is CI's.
