# Round 1 — `explain-w2-t13` — coordinator — NOT CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: explain-plugin wave 2, Task 13 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, cut I).
gen-backlog-page's suite answers NOT RUN (rc 4, each name listed) for its real-content cases in a repository that is
not this one, and its main-RUN cases build their own world from `SAMPLE`. Both halves reviewed head `c1a3b15f2`.
Claude (`docs/reviews/claude/explain-w2-t13-r1-claude.md`) reported NOT CONVERGED with 1 MEDIUM and 1 LOW. Codex
(`docs/reviews/codex/explain-w2-t13-r1-codex.md`) reported NOT CONVERGED with 1 MEDIUM, the same defect as Claude's
L-1, and 11 LOOSENING-CHECK answers.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t13
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "the not-JSON data case ran on this repository's backlog; with no docs/backlog.md main refused on the missing backlog first, and the asserted (2, 1, None) matched that refusal vacuously"}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "the main-RUN case dropped len(page) > 100_000; a page cut short after its cards passed the card-list check"}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed, summary: "the same defect as CX-M1, Claude's half"}
```

## Rulings

Every red was measured on the head's code (c1a3b15f2) before the fix, in the staged wave-2 world that
`check-explain-waves.wave2_world` builds (no `docs/` directory), with the world's own HOME. The owner's `~/explainers`
was not written.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL-M1 (the not-JSON case passes vacuously with no backlog) | **FIXED.** `_main_with_data` gains `own_backlog=False`. When True it writes `SAMPLE` to its scratch dir and swaps `BACKLOG` (restored in `finally` with the others), so `main` reaches the data file in any repository. The not-JSON case passes `own_backlog=True` and now also asserts `"backlog-page.json" in o[2]`, as its sibling does. It stays a plain `case`: it now runs honestly everywhere. **Not** the brief's literal "plant SAMPLE always": the real-content cases (behaviour 3 and its control, the CL-M2 cases) read this repository's backlog on purpose (`_open_num`, the real data file's groups), so they keep the default. **Red first:** with only the assertion added, the staged world gave `[FAIL] explain wave 2 Task 10 behaviour 4, a second defect: a file that is not JSON …`, `250/251 passed`, rc 1. After the harness fix: `ok`, `251/251 passed`, rc 4, 95 NOT RUN. **Observed, not assumed:** in this repository the real backlog reaches the same refusal, so the case alone cannot see the harness reading the wrong backlog. A new case, `_main_with_data(own_backlog=True)` with no data file, asserts rc 0 and page cards exactly SAMPLE's rows; it runs everywhere (in the world: `ok`, `252/252`). |
| R2 | CX-M1 = CL-L1 (the page-size floor was dropped) | **FIXED.** The main-RUN case asserts `_e2e_cards() == [1, 2, 9] and len(page) > 36_000`. **Measured:** the page SAMPLE builds is 43,245 characters in the wave-2 world and 42,942 in a copy of this repository; its last card opens at 31,224 (cards at 29,266, 30,234, 31,224; the INCOMPLETE box at 27,638). So a floor below ~31,300 would let a page cut after its cards through. 36,000 is 17% below the page and above every card. **Red first:** the head's case, with `main`'s trayless write cut to `fragment[:33_000]`, stayed `ok` in the staged world (rc 4, no FAIL). With the floor, the same mutation is killed (below). **Bound:** a cut that keeps more than 36,000 characters passes. |

## Codex's LOOSENING-CHECK lines

`2083888ecbb5` Codex answered **not a loosening**, and this round agrees.

The other 10 are each **the plan's intended change** (plan Task 13, cut I, and its FAILS IF). Each one notes that a
real-content case is NOT RUN (rc 4, its name listed) where this repository's real data is absent, rather than failing.
That is the task's subject. Behaviour 5 keeps it from hiding a defect: the spec's mutation applied in the world gives
6 `[FAIL]` and rc 1 (Claude r1, item 5). W-5's `w2-suites-fresh` requires the `MUST_RUN` names to print `ok` and treats
rc 4 with no names as NOT MET.

| Id | Codex's note | Answer |
|---|---|---|
| `c14f3056a72e` | card assertion skipped without real data | the plan's intended change |
| `6b04a8389e53` | kind assertions skipped | the plan's intended change |
| `991a64064885` | parent link assertion skipped | the plan's intended change |
| `6785b9231b39` | epic rendering assertion skipped | the plan's intended change |
| `c4006cb89d61` | contrast assertion skipped | the plan's intended change |
| `4b2ead3055df` | altered contrast assertion skipped | the plan's intended change |
| `5c3ee8a4ff8a` | altered contrast assertion skipped | the plan's intended change |
| `e54e7e6a1ba3` | skipped cases leave the failed-case summary | the plan's intended change (a NOT RUN is listed by name, never counted as passed) |
| `571c3a47af31` | missing real content is rc 4, and the wave check accepts it | the plan's intended change (rc 4 only with names; W-5 still demands `MUST_RUN`) |
| `3057c5a93416` | template comparison skipped without the real backlog | the plan's intended change |

This fold loosens no gate. One case gains an assertion, one regains a size floor, and one case is added.

## Mutations

| Manifest | Count | Run (a git-archive copy, the manifest cut to the new entries, node_modules symlinked) |
|---|---|---|
| gen-backlog-page | 146 → 148 | 2 new. `_main_with_data` no longer swaps `BACKLOG` (the planted SAMPLE unused): killed by the r1 CL-M1 own-backlog case. `main`'s trayless page cut to 33,000 characters: killed by "…and the page was written at all". `check-plan-code.py --mutate . --only scripts/gen-backlog-page.py`: `OK — delivered scripts mutated: 1 file(s), 2 mutation(s), 2 killed, 2 attributed to the case each names, 0 survivor(s)` |

`expected_mutations.py` now matches. The full sweep was not run.

## Route and bet

**ACCRETE.** One keyword argument on a test harness, one assertion, one size floor and one case. None came from an
earlier fold. This subject's decision-log row, carrying the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.
