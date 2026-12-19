# Round 1 — `explain-wave2-plan-amend1` — coordinator — both halves; NOT CONVERGED; folded

```yaml
round: 1
fixes_nontrivial: true
subject: explain-wave2-plan-amend1
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: instrument, fix_induced: false, component: task-order-gate, disposition: fixed}
  - {id: R1-CX-M3, severity: Medium, aim: deliverable, fix_induced: false, component: case-3-7-split, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R1-CL-L6, severity: Low, aim: instrument, fix_induced: false, component: task-order-gate, disposition: fixed}
  - {id: R1-CL-L7, severity: Low, aim: deliverable, fix_induced: false, component: vocab-move, disposition: refuted}
```

Subject: the amendment in commit `1a2f5d31e` to `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`
(top note, Tasks 5b and 5c, Tasks 6–7 re-measured), reviewed at `657cc7475`, folded on branch `explain-w2-t6`.

- Codex: `docs/reviews/codex/explain-wave2-plan-amend1-r1-codex.md` — 1 HIGH, 2 MEDIUM. NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-wave2-plan-amend1-r1-claude.md` — 4 MEDIUM, 3 LOW (F1–F7). NOT CONVERGED.

**Counts.** 10 finding ids, **9 distinct defects**: R1-CX-M2 = R1-CL-L6 (the task-order checkers do not parse
`### Task 5b:`), folded once. 9 fixed, 1 refuted (R1-CL-L7), 0 filed. Ids: Codex findings are numbered in the
order of its review (H1, M2, M3); Claude's F1–F7 become CL-M1..M4, CL-L5..L7.

## Findings

| Id | Sev | Verified at | Disposition |
|---|---|---|---|
| R1-CX-H1 | HIGH | A module `__getattr__` serves reads only (Python data model: it is consulted after normal lookup fails), so `backlog_status.PENDING = x` creates an attribute of the old module that shadows the owner. Searched `scripts/` at `657cc7475` for every `<alias>.<NAME> =` and `global <NAME>` naming a moved name: assignments exist only in `gen-backlog-page.py` (`_BS.STATUSES` :3067/:4808, `_BS.CLOSED` :4702, `_BS.PENDING` :4854), plus `global PENDING` in `bound_pending` and `global ROOT, RECORD_PATH` in `_apply_cli` (`backlog_status.py:1560`). No `mock.patch` of `backlog_status` anywhere. | **Fixed.** Task 5b's paragraph is now *The five names that are rebound* with an explicit contract (a)–(e): one binding (the owner's), reads forwarded by `__getattr__`, **writes through the old name REFUSED** by a `types.ModuleType` subclass whose `__setattr__` raises `AttributeError` naming `backlog_vocab.<NAME>` (installed on the object the `sys.modules` alias serves, so it holds under `__main__`). New behaviour **4b** tests it for the five plus one function name; mutation *the `__setattr__` refusal is dropped* → 4b. FAILS IF gains "an assignment through `backlog_status.<name>` succeeds, or leaves an attribute of the old module behind", and "for any name of *Produces*" replaces the two-name wording. Refusal over forwarding: a forwarding `__setattr__` would keep a second writable entry point to the owner alive forever; no importer writes through the old name today, so refusing breaks nothing |
| R1-CX-M2 = R1-CL-L6 | MEDIUM | `check-plan-task-order.py` parsed `^### Task (\d+):` and `check-plan-progress.py` `^### (Task \d+:.*)$`: on the plan the checker reported **16 tasks produce, 16 consume** — 5b and 5c folded into Task 5 | **Fixed in the checkers (a class fix, not a renumbering).** See *The checker fix* below |
| R1-CX-M3 | MEDIUM | Task 5c behaviour 1 is a new generator case; behaviour 4 said the generator count stays 284 | **Fixed.** Behaviour 4: generator 284 → 285 (case 3.7, renamed, keeps its place; behaviour 1 is the one new case); `check-page-links.py` 108 → 109 unchanged |
| R1-CL-M1 | MEDIUM | Read the three cases at `657cc7475`: 3.22 `probe_identity` (`backlog_status.py:1374`) asserts `GB._BS is me`; 3.24 (`:2198`) copies only `backlog_status.py` into a temp `scripts/`; 3.30 (`:2293`) copies five scripts, not `backlog_vocab.py` | **Fixed.** A new list *Cases of `backlog_status.py`'s suite this task EDITS* names each and how it stays green without loosening: 3.22 asserts `GB._BS is sys.modules["backlog_vocab"]` and that this is the object read as `_V`; 3.24 and 3.30 copy `backlog_vocab.py`. Behaviour 6 and 11 and FAILS IF now name the three as the allowed edits |
| R1-CL-M2 | MEDIUM | `backlog_status.py:35` carries Decision 9's `sys.modules.setdefault` alias; the plan gave `backlog_vocab.py` a `--self-test` (W-8) without it | **Fixed.** Contract (e) requires the alias; new behaviour **9b** (run as `__main__`, enter `bound_pending`, import `backlog_status`, read `PENDING`) and mutation *the alias is dropped* → 9b in `backlog_vocab.json` |
| R1-CL-M3 | MEDIUM | Same search as CX-H1: `STATUSES` and `CLOSED` are rebound by the generator; `classify` (`:116`) and `reasons` (`:125`) read them bare | **Fixed.** Folded into the five-name contract. New behaviour **3b** rebinds the owner's `STATUSES`/`CLOSED` and checks `classify` and `reasons` see it; mutation *`classify` reads a from-imported `STATUSES`* → 3b. Behaviour 3 also checks identity inside a rebinding and that none of the five is in `vars(backlog_status)` |
| R1-CL-M4 | MEDIUM | `_apply_cli` rebinds `ROOT` with `RECORD_PATH`; the plan said both "one binding" and "the root `backlog_status.py` keeps for its own work" | **Fixed, the reviewer's option (b).** Contract (a): `ROOT` has one binding too, the owner's; every read is `_V.ROOT`. A tokenizer count of the five's reads in `backlog_status.py` outside the moved text: **46** (`ROOT` 17, `RECORD_PATH` 11, `STATUSES` 16, `CLOSED` 2, `PENDING` 0); the first step pastes them by line and reports a different count rather than absorbing it. Price 2.5 → 3.0 h for the 46 rewrites, the refusing class and three edited cases (cuts E–I 15.5 → 16.0 h) |
| R1-CL-L5 | LOW | `check-docs.py:506` (`backlog_marker_errors`) docstring: "PURE (over `backlog_status.PENDING`)" | **Fixed.** The step names this docstring beside `gen-backlog-page.py:2672`'s page text |
| R1-CL-L7 | LOW | `grep -c "_apply_cli. rebinds only its own root"` on the plan at `657cc7475`: **1** (line 600) | **Refuted.** The mutation line appears once; no edit |

## The checker fix (R1-CX-M2 = R1-CL-L6)

**Why fix the checkers rather than renumber 5b/5c to 6/7.** Lettered tasks are not this plan's invention:
`docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` already has `### Task 2b:`, and the checker was
silently folding it into Task 2 too. Renumbering this plan would hide one instance and leave the class; it would
also renumber every later task (6–16) that the wave-2 ledger, cost record and slice map cite by number.

- `scripts/check-plan-task-order.py`: headings parse as `(\d+)([a-z]?)`, keyed `(number, letter)` so the order is
  5 < 5b < 5c < 6; messages print `Task 5b`. Two new cases (a lettered task consuming a later task's name is
  refused; the ordering). Under the old regex both FAIL (21/23 in a scratch copy).
- **A second defect the fix surfaced:** once Task 2b was parsed, the backlinks plan reported `FORWARD REFERENCE:
  Task 1 consumes 'page_markup', produced only by Task 2b`. Task 1 wrote "(all in `page_markup.py`)", a FILE, and
  the identifier rule kept `page_markup` because of its underscore. A span that is a bare file name now names no
  symbol (`_FILE_NAME`), while `` `page_markup.subject(content)` `` still yields `page_markup`. One case, one mutation.
  ⚠ The case's fixture first quoted the REAL stem `page_markup.py`; `check-plan-code.py`'s import closure read that
  string as a load, pulled this script into `docs/backlog.md`'s reader pin, and its two real-tree backlog #978 cases went red
  (698/700; 700/700 at `657cc7475`). The fixture now names a file that does not exist (`some_helper.py`).
- `scripts/check-plan-progress.py`: `_TASK_RE` accepts `Task \d+[a-z]?:`. One new case (`next_pending_task` names
  `Task 5b`, not `Task 5`); under the old regex 62/63, only it failing.
- Manifests: `check-plan-task-order.json` +2 (9 → 11), `check-plan-progress.json` +1 (32 → 33), each count
  bumped in `expected_mutations.py` with a ⟳ note. `--anchors`: every anchor resolves exactly once.
- **No regression across the corpus:** the old and new `check-plan-task-order.py` were run over every file in
  `docs/superpowers/plans/`; the exit code is the same for every plan (the many rc 2s are plans with no
  Interfaces, unchanged).

Output on this plan, after the fix:

```
$ python3 scripts/check-plan-task-order.py docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md
2026-12-09-explain-plugin-wave-2.md: 18 tasks produce, 18 consume — ✅ no forward references
$ python3 scripts/check-plan-task-order.py docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md
2026-12-12-explainer-subject-backlinks.md: 6 tasks produce, 6 consume — ✅ no forward references
$ python3 scripts/check-plan-task-order.py --self-test
24/24 self-test cases passed
$ python3 scripts/check-plan-progress.py --self-test
63/63 self-test cases passed
```

Before the fix the first line read `16 tasks produce, 16 consume`. `check-plan-progress.py`'s CLI reads the
armed plan (`.claude/executing-plan`); none is armed on this branch, so its plan-level output is "no plan is being
executed" — its lettered-task behaviour is shown by the new case only.

## Not measured

The fold did not build Task 5b. Behaviours 3b, 4b and 9b and their mutations are a design; the r1 Claude half's
simulated copy is the only run of anything like it (its table). The `__class__` swap on a module is standard
Python (3.5+), not measured here against this repository's import paths.

## Round 2

Alternation: round 2 is **one half** — Codex is suggested, since its HIGH drove the largest change (contract
(a)–(e)) — with a `REVIEW GAP: claude — alternation` line in its coordinator. The bet is in
`docs/reviews/decision-scheme/decision-log.jsonl`.

**Verdict: NOT CONVERGED** — round 2 follows.
