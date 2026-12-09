# Round 1 — `explain-wave2-plan` — coordinator — both halves; NOT CONVERGED; folded

```yaml
round: 1
fixes_nontrivial: true
subject: explain-wave2-plan
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: wave2-targets, disposition: fixed}
  - {id: R1-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: fresh-suites, disposition: fixed}
  - {id: R1-CX-H3, severity: High, aim: deliverable, fix_induced: false, component: tray-acceptance, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: page-root, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: hook-suite, disposition: fixed}
  - {id: R1-CX-M3, severity: Medium, aim: instrument, fix_induced: false, component: per-task-footer, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: instrument, fix_induced: false, component: calibration-record, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: instrument, fix_induced: false, component: prerequisites, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: wave2-targets, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: data-file-readers, disposition: fixed}
  - {id: R1-CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: fresh-suites, disposition: fixed}
  - {id: R1-CL-M6, severity: Medium, aim: deliverable, fix_induced: false, component: world-building, disposition: fixed}
  - {id: R1-CL-L7, severity: Low, aim: deliverable, fix_induced: false, component: data-file-readers, disposition: fixed}
  - {id: R1-CL-L8, severity: Low, aim: instrument, fix_induced: false, component: prerequisites, disposition: fixed}
  - {id: R1-CL-L9, severity: Low, aim: instrument, fix_induced: false, component: prerequisites, disposition: fixed}
  - {id: R1-CL-L10, severity: Low, aim: instrument, fix_induced: false, component: prerequisites, disposition: fixed}
```

Subject: `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` at `ac25f527` (reviewed head), folded on
branch `explain-wave2-plan`. Spec: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`
(approved; §8's answers bind — where the plan departed from one, the spec wins).

- Codex: `docs/reviews/codex/explain-wave2-plan-r1-codex.md` — 3 HIGH, 3 MEDIUM. NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-wave2-plan-r1-claude.md` — 1 HIGH, 5 MEDIUM, 4 LOW. NOT CONVERGED.

**Counts.** 16 finding ids, **14 distinct defects**: two were reported by both halves and are folded once —
R1-CX-H1 = R1-CL-M3 (the subset is declared after the task that needs it) and R1-CX-H2 = R1-CL-M5 (a tuple
passed to `suite_rc`). Every finding was checked against the code at `ac25f527` and **every one held**: 16 fixed,
0 rejected, 0 filed.

## Findings

| Id | Sev | Verified at | Disposition |
|---|---|---|---|
| R1-CX-H1 = R1-CL-M3 | HIGH | Ran `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-2` at `ac25f527`: `CANNOT RUN: 'explain-wave-2' is no subset …`, rc 2. `check-shipping-sets.py` → `load_map` validates a subset's shape only, never its closure, so a subset with a gap passes `--map` | **Fixed.** The subset (all ten components) is declared in **Task 6** (Files, a new paragraph, Produces); behaviour 1 now expects `w2-closure` NOT MET for the gap `scripts/check-features.py`, the figure the plan already measured in a copy. Task 7 consumes the subset and only adds W-7; the file map row moves to 6, 12, 14 |
| R1-CX-H2 = R1-CL-M5 | HIGH | `scripts/fixture_git.py` → `not_run_names() -> tuple[str, ...]`; `suite_rc(passed: int, ran: int, not_run: int)` evaluates `not_run > 0` | **Fixed.** Task 13 Produces: `k = report_not_run()` before the summary, `return suite_rc(passed, ran, k)`. New behaviour 8: `--self-test` here exits 0 with no `Traceback` — red if a tuple reaches `suite_rc` |
| R1-CX-H3 | HIGH | Task 15's first step ran `scripts/explain-tray-drive.mjs`, which the same task creates later | **Fixed.** Task 15 is now four numbered steps: 1 create the probe driver alone and commit it; 2 run it once in CI's shape on the DRAFT PR through a temporary step, with the deciding observation named (a `POST` to `/questions` and `✓ Sent`, or not); 3 the spec's downgrade if it does not; 4 cases, `tray_drive`, `WAVES[2].accept` |
| R1-CX-M1 | MEDIUM | `scripts/brief-compose.py` → `served_root` docstring (S6 r1/r2): a MISSING `<cwd>/docs/explainers` is returned, every other missing directory refused; `brief-compose.py` → `main` creates it after composing (`out.parent.mkdir(parents=True, exist_ok=True)`) | **Fixed.** Task 11 behaviour 4 is scoped to a missing directory other than the project's own (`docs/explaners`); new behaviour 4b: the project's own root, absent, is created after the page builds, rc 0. Second mutation: drop the `mkdir` (4b red) |
| R1-CX-M2 | MEDIUM | `scripts/check-regen-features-hook.py` docstring FAILS IF: "the hook is absent: every case fails, each line naming the hook's path"; the generator's `_hook_awk` returns a `CANNOT RUN:` string, which the two negative cases pass over | **Fixed.** Task 14 behaviour 2: an absent hook is rc 1, five named `[FAIL]`s — the wave-1 sibling's contract. Behaviour 4 is narrowed to a hook PRESENT without its `echo "$OUT" \| awk` line → rc 2 CANNOT RUN; an absent hook is never behaviour 4. FAILS IF gains "exits anything but 1 there" |
| R1-CX-M3 | MEDIUM | Task 3 behaviours 3 and 4 hold today (`verdict_record` writes `loosening_answers` only when not `None`; `record-review-verdict.py` builds its record through `verdict_record`) | **Fixed.** Footer item 3 now requires red-first for new or changed behaviour; a `regression` case is proven by a named mutation of today's code. Task 3's step names its regression cases and their mutations |
| R1-CL-H1 | HIGH | Spec §8 Q11 option A: "cuts included once wave 2 has priced its own"; the plan priced wave 2's cuts at 12.0 h (Tasks 7–14) yet pooled (871 + component) ÷ (525 + 390) | **Fixed — the spec wins.** Task 16's pool is (871 + wave-2 `Cuts E–I` minutes + wave-2 component minutes) ÷ (525 + 720 + 390 = 1,635); each wave's component-only ratio beside it; wave 1's 579 cut minutes excluded and said to be; prerequisites in neither side. FAILS IF gains "the denominator is not 1,635 minutes" |
| R1-CL-M2 | MEDIUM | Task 2's step runs `check-plan-code.py --anchors` (Task 1 builds it); Task 4 Consumes Task 3's keys; the spend-log sections were created by Task 4 yet needed at the first dispatch | **Fixed.** A new paragraph under the slice map: P-a ∥ P-c first; P-b after P-a merges; P-d after P-c merges; the prerequisites' own Codex halves grade `reconstructed`, stated as expected. The two spend-log sections and their run table move to **this plan's own PR** (global constraint and file map), merged before any dispatch; Task 4 parses the format and no longer creates it |
| R1-CL-M4 | MEDIUM | `gen-goals-page.py` → `main` imports the generator as `_gbp_rows` for `publish_rows` and refuses when it is missing; `check-group-claims.py` → `_index_words` imports it as `_gbp_idx` for `INDEX_TITLE`/`INDEX_DEK`, `load_groups` as `_gbp` for `GROUPS`; `check-anchors.py` → `main` refuses when the generator is missing | **Fixed.** Task 9's Files sentence is scoped to content, and a table names each remaining use and its fate: `publish_rows` and the index words **stay** (not project content; not data-file keys), `GROUPS` **goes**, `check-anchors`' presence refusal becomes the data-file refusal. Behaviour 9 tests reads of `ROOTS`/`DEPENDS`/`GROUPS` only. A new step re-runs `--component-closure` for `gen-goals-page`, `closure-runner`, `closure-generator` and updates any `--expect` list that moves |
| R1-CL-M6 | MEDIUM | No `components.json` entry names `mkt_isolate`; `fixture-git` is a component (`scripts/fixture_git.py`, `isolated()`); `World` has no page-root field | **Fixed.** The global constraint splits: instrument cases build with `mkt_isolate.build_world` and set `EXPLAINER_SERVE_ROOT` in each child's env; shipped suites (Tasks 7–14) use `fixture_git.isolated()` with `HOME` and the page root in separate temp directories and set the variable in the env they pass |
| R1-CL-L7 | LOW | `check-anchors.py` → `_depends_roots(roots_text: str) -> list[tuple[str, str]]`, unpacked by `audit` | **Fixed.** Task 9 Produces `-> list[tuple[str, str]]` |
| R1-CL-L8 | LOW | `codex-review.py` → `main` has no runner argument (the self-test stubs `codex` through `PATH`); the "retry" is the loop over `resolve_candidates()`; refusals `emit` before that loop | **Fixed.** Task 3 behaviours 1–2 use a `PATH` stub, the second failing the first candidate model; Produces says every pre-loop `emit` passes neither key; new behaviour 6 pins it, and ties it to Task 4's behaviour 3 (`reconstructed`) |
| R1-CL-L9 | LOW | Backlog row 789: "have `preflight` return a reason for a port outside 1–65535, then drop or justify `accept_main`'s copy"; `accept_main` holds `not 0 < port < 65536` | **Fixed.** Task 2 Produces: the copy is removed; `accept_main` keeps only the not-a-number refusal. Behaviour 5 asserts the refusal line is `preflight`'s |
| R1-CL-L10 | LOW | `check-explain-wave1.py` → `acceptance`'s clause names `_CSS.CannotRun`; `wave1_tree` converts only `css.Refused`; the contract read already catches `css.CannotRun` itself | **Fixed.** Task 2 Produces now states the `wave1_tree` conversion it had left out, and says the `_CSS` member is dropped **deliberately**, why, and which case (behaviour 1) goes red without the conversion |

## Not changed

No finding was rejected. No spec decision was reopened: R1-CL-H1 moves the plan onto Q11-A as written.

## Round 2

Alternation: round 2 is **one half** (`docs/review-method.md` → *Round topology*), with a
`REVIEW GAP: <other half> — alternation` line in its coordinator. The bet for round 2 is in `docs/reviews/decision-scheme/decision-log.jsonl`.

**Verdict: NOT CONVERGED** — round 2 follows.
