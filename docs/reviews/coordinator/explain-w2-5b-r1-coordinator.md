# Round 1 — `explain-w2-5b` — coordinator — ⟳ NOT CONVERGED (Codex); ACCRETE (folded)

Subject: explain-plugin wave 2, Task 5b (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`) — the
backlog status vocabulary moves out of `scripts/backlog_status.py` into `scripts/backlog_vocab.py` (component
`backlog-vocab`). Both halves reviewed head `25c53f05d`: Claude `docs/reviews/claude/explain-w2-5b-r1-claude.md`
(CONVERGED, four Lows), Codex `docs/reviews/codex/explain-w2-5b-r1-codex.md` (NOT CONVERGED, two High, two Medium).
Neither found a BLOCKER. Both held the move itself: every importer reads through forwarding or the owner, `setattr`
on all twelve names is refused, and every anchor resolves.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-5b
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-H1, severity: Low, aim: deliverable, fix_induced: false, component: vocab-move, disposition: declined}
  - {id: CX-H2, severity: Low, aim: deliverable, fix_induced: false, component: vocab-move, disposition: declined}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: inventory, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: commit-prose, disposition: declined}
  - {id: CL-L3, severity: Low, aim: instrument, fix_induced: false, component: mutation-manifest, disposition: declined}
```

CL-L1 is CX-M1 and CL-L4 is CX-M2 (the same defect, found by both halves); each is listed once, under its Codex id.

## Downgrades, with evidence

| Id | Codex | Final | Evidence (re-measured at the fold) |
|---|---|---|---|
| CX-H1 | High | **Low** | No script loads `backlog_vocab.py` by path. `grep spec_from_file_location scripts/*.py` with `vocab` or `backlog_status`: the one hit, `backlog_status.py:100`, is `_sibling`, which loads hyphenated sibling scripts. The only path-load of `backlog_vocab.py` is in `scripts/mutations/goal-tree.json`, the mutant that makes a second copy on purpose so the goal-tree case can prove it sees the difference. `origin/master`'s `backlog_status.py:35` has the same `sys.modules.setdefault` property, so this is not new. |
| CX-H2 | High | **Low** | The plan's contract covers the five REBOUND names. Nothing in `scripts/` rebinds any of the other seven. A grep for `<alias>.<any of the 12> =` finds only `_V.ROOT`/`_V.RECORD_PATH` in `_apply_cli` and gen-backlog-page's eight `_BS.STATUSES/CLOSED/PENDING` writes. All of those are REBOUND names. |

## Rulings

| Id | Half | Finding | Ruling |
|---|---|---|---|
| CX-H1 | Codex High | A copy of `backlog_vocab` loaded by path has its own pending set | **DECLINED, bound stated.** `backlog_vocab.py`'s ONE-module comment now says that a second module object made by path has its own pending set, and that only goal-tree's mutation does this, on purpose. |
| CX-H2 | Codex High | Names taken by import go stale if `backlog_vocab` rebinds them | **DECLINED, bound stated.** The comment in `backlog_status.py` above the import now says that rebinding one of those names on `backlog_vocab` would not reach `backlog_status`, and that such a name moves into `REBOUND` first. |
| CX-M1 = CL-L1 | Codex Medium, Claude L1 | The write guard was bypassed by `del backlog_status.X`, and by `vars(backlog_status)[X] = v` | **FIXED (the `del` half).** `_Forwarding.__delattr__` refuses the twelve names and names `backlog_vocab.<NAME>`. New case (behaviour 4b): "a del through the old name is refused, naming the owner, and every name still answers". It takes an independent literal of the twelve, not `VOCAB_NAMES`, and undoes any `del` that succeeds. It was red before the fix: 12 of 12 messages wrong and six names gone. It is green after. New mutation "the `__delattr__` refusal is dropped" was killed by hand on a scratch copy: it turns red only the named case (99/100). The `__dict__` half cannot be refused in Python, so `_Forwarding`'s docstring states it as the BOUND. |
| CX-M2 = CL-L4 | Codex Medium, Claude L4 | `check-inventory.py` rc 3: the D1 checkpoint fired because a phase-1 row (`backlog-vocab`) joined | ~~**FILED, the owner's.**~~ ⟳ **FIXED 2026-12-19, see the note at the end** (superseded text follows). The ask `docs/asks/2026-12-19-d1-answer-over-backlog-vocab.md` is open. `inventory.json`'s `fired_over` was not touched. Behaviour 14 is NOT ticked, and the merge HOLDs on the answer. |
| CL-L2 | Claude L2 | The commit message's "35 read sites" is a miscount | **DECLINED (record only).** The reviewer reconciled it: 41 sites converted, 2 `global` bindings deleted, 3 tokens on a rewritten test line, which is 46. The plan states 46 as a tokenizer count at `657cc7475` (plan :583, :653), and the reviewer re-measured exactly 46 there, so the plan is right and stays as it is. Only the commit prose is wrong; the PR body should carry 46. |
| CL-L3 | Claude L3 | The case-1.2 mutant turns red 6 cases, not only its named one | **DECLINED (record only).** The named case dies for the named reason, so attribution holds. |

## Counts

`backlog_status.py` self-test 99 → 100 (docstring and drift check: 100). Mutations: `backlog_status` 107 → 108
(`expected_mutations.py` matched). `check-sweep-growth.py` is OK and covered by the branch's existing allowance
(growth 114.6 s against 116 s), so no new row is needed.

## Route and bet

**ACCRETE.** One missing refusal with its case and mutation, and two bounds stated. None of these findings came from
an earlier fold. This subject's decision-log row, with the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

## ⟳ 2026-12-19 15:35 — CX-M2 = CL-L4 FIXED
The owner answered the ask (selection card, 15:30: still my next project first). The answer is appended to
`docs/asks/2026-12-19-d1-answer-over-backlog-vocab.md` and `fired_over` in `docs/marketplace/inventory.json` names
the 34 phase-1 rows (commit 6b44d3897); `check-inventory.py` rc 0. The disposition above moved `filed` → `fixed`.
