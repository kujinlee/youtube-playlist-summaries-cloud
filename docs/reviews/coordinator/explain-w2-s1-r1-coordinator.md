# Round 1 — `explain-w2-s1` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE (folded)

Subject: explain-plugin wave 2, slice S1 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Task 5) —
`scripts/check-explain-wave1.py` renamed `scripts/check-explain-waves.py`, run by `--wave N`. Both halves reviewed head
`cc5ad5517`: Claude `docs/reviews/claude/explain-w2-s1-r1-claude.md` (NOT CONVERGED, M1), Codex
`docs/reviews/codex/explain-w2-s1-r1-codex.md` (NOT CONVERGED, one Medium). Neither half found a BLOCKER or High; both
held that the rename itself is correct (no live reader of the old path, the same 18 required ids, every refusal rc 2).

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-s1
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: Medium, aim: instrument, fix_induced: false, component: mutation-manifest, disposition: fixed}
  - {id: XM1, severity: Medium, aim: instrument, fix_induced: false, component: wave-dispatch, disposition: fixed}
  - {id: CL1, severity: Low, aim: instrument, fix_induced: false, component: ci-pin, disposition: fixed}
  - {id: XL2, severity: Low, aim: instrument, fix_induced: false, component: ci-pin, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: backlog-rows, disposition: fixed}
  - {id: CL2, severity: Low, aim: instrument, fix_induced: false, component: self-test-names, disposition: fixed}
  - {id: CI1, severity: Low, aim: deliverable, fix_induced: false, component: wave-arg, disposition: fixed}
  - {id: CI2, severity: Low, aim: deliverable, fix_induced: false, component: wave-record, disposition: declined}
```

## Rulings

| Id | Half | Finding | Ruling |
|---|---|---|---|
| CM1 | Claude M1 | The new refusal lines (`wave_tree`'s unknown wave, the bare mode, the non-number, `main`'s unknown wave) and the W-3/W-4 pin have no mutation | **FIXED.** Eight mutations appended to `scripts/mutations/check-explain-waves.json` (108 → 116, `expected_mutations.py` matched): wave_tree's guard, the bare-mode guard, the non-number guard, the ASCII-digit rule, main's unknown-wave guard, the acceptance dispatch (XM1), a commented-out `run:` read as a step (CL1/XL2), and W-4's pin losing an id. Each was applied by hand in a scratch copy and turned red the case it names, with an unmutated control green (183/183). |
| XM1 | Codex Medium | `--wave 1 --acceptance` dispatch has no success-path test; `return 0` there stays green | **FIXED.** New case: wave 1's acceptance replaced (in `WAVES`, restored after) by a fake that records its arguments; `main` must call it once with the `--world` and `--port` given, print its lines and return its rc — at rc 0 and at rc 1, in one case. The `return 0` mutation is killed by it. |
| CL1 / XL2 | Claude L1, Codex Low | The W-3/W-4 pins pass on a command kept only in a YAML comment (and the case's "control" `pin in wf.replace(pin, "")` was False by construction) | **FIXED** as one defect. No YAML parser is installed (`import yaml` fails), so `step_runs(text)` reads every single-line `run:` value of a step, a commented line never one. The case now asserts each command is a step's `run:`, and builds the negative from the real `ci.yml`: the step's `run:` made `"true"` with the command kept as a comment — the text still holds the command (asserted) and the pin is red. **The class: `scripts/check-spend-log.py` case 13 (W-2) had the same substring match; fixed here the same way** (a local copy of the four-line rule, since importing `check-explain-waves` would add a load edge the shipping sets pin), with its own mutation (41 → 42). |
| XL1 | Codex Low | Open backlog rows still name the deleted path | **FIXED.** The current-work references in the six OPEN rows that name the instrument as their subject — #764, #765, #777, #913, #937, #993 — now name `check-explain-waves.py` (and `--wave 1 --run` where a command is given). Closed rows (#762, #789, #929) and dated measurements inside open rows (#754's list of rebuilt notes, #798's line numbers, #947's closure-pin history) keep the old name: they record what was true then. `gen-backlog-page.py --self-test` 284/284. |
| CL2 | Claude L2 | Behaviour 5's case name ("no live file names the old instrument") reads broader than the 12 files it checks | **FIXED** — renamed "none of the twelve files the plan lists names the old instrument, and this file no longer names the old tree builder". |
| CI1 | Claude I1 | `int()` takes `'١'`, `' 1'`, `'0_1'` as wave 1 | **FIXED** — `--wave` must `re.fullmatch(r"[0-9]+")`; new case: `'01'` runs wave 1 (rc 0), the other three are rc 2 "is not a number". |
| CI2 | Claude I2 | `Wave.tree` has no reader | **DECLINED** — the plan's *Interfaces* names it and Task 6 is its reader; the reviewer asked for no action. |

## Counts

Self-test 181 → 183 (the docstring declares 183). Mutations: `check-explain-waves` 108 → 116, `check-spend-log` 41 → 42;
the sweep-growth row adds 8 × 30 s + 1 × 1 s = 241 s.

## Route and bet

**ACCRETE.** Every finding is a missing case, a missing mutation, or a substring pin; none is a design defect, and none
came from a previous fold. The decision-log row for this unit, with the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.
