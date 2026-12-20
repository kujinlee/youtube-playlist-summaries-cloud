# Round 2 — `explain-w2-t9` — coordinator — NOT CONVERGED (Claude half); folded

Subject: explain-plugin wave 2, Task 9, cut F′ (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).
The Claude half (`docs/reviews/claude/explain-w2-t9-r2-claude.md`) reviewed head `62c9708d1`, the round-1 fold. It
reported NOT CONVERGED with 1 MEDIUM, caused by that fold, and 2 LOW. Codex sat this round out.

REVIEW GAP: codex — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w2-t9
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL2-M1, severity: Medium, aim: instrument, fix_induced: true, component: wave2-data-readers, disposition: fixed}
  - {id: CL2-L1, severity: Low, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CL2-L2, severity: Low, aim: instrument, fix_induced: true, component: review-record, disposition: fixed}
```

## Rulings

Every code fix was written test-first. Each case was seen red on the head's code, and its failure is quoted below.

### R1 — CL2-M1: the reader "old location" mutations must outlive Task 10

**FIXED.** Round 1's R5 made each reader's "old location" mutation read `ROOTS`, `DEPENDS` or `GROUPS` from the
generator. Task 10 deletes those names. After that, the check-anchors and gen-goals-page mutants raise
`AttributeError`, and the cases that call them did not catch it, so the suite ended early.

The fix: every case that the mutant reaches now records a raise as its result, the way check-group-claims' `_audit`
already does.

- **check-anchors.** The catch is in `run_main`, not only in `reflects`. The first caller to crash in the simulation
  was `g3_named` (behaviour 1), not `reflects`. `run_main` now returns `RAISED <class>: <message>` as its rc when
  `main` raises, and `reflects` returns that string. The `read_data` malformed-file loop and `_shipped` were the two
  other places the mutant reached. Each now records any raise too.
- **gen-goals-page.** `_loads` keeps returning a refusal's class name, and now returns `RAISED <class>: <message>` for
  any other raise. `_shipped` was the other place the mutant reached, and it now records any raise.

**Red first.**
- check-anchors' new case (`read_data` replaced by a function that raises `AttributeError`) gave
  `got 'ESCAPED AttributeError'`.
- gen-goals-page's new case (`load_roots_data` replaced the same way) gave `got 'ESCAPED AttributeError'`.
- **After:** both cases pass. Suite totals: check-anchors 38/38, gen-goals-page 117/117.

**The post-Task-10 simulation.** I made a `git archive` copy of the tree and appended
`del ROOTS, DEPENDS, GROUPS` to its `scripts/gen-backlog-page.py`. Then I ran
`check-plan-code.py --mutate . --only <reader>` on each reader.

| Reader | Before (head `623b39aee`) | After |
|---|---|---|
| check-anchors | `FAILED — … 16 mutation(s), 16 killed, 15 attributed`. The "old location" entry was `caught by something else: ['the suite ended early: a raise outside any case']` | `OK — … 16 mutation(s), 16 killed, 16 attributed` (17/17/17 with this fold's new entry) |
| gen-goals-page | `FAILED — … 49 mutation(s), 49 killed, 48 attributed`, the same cause | `OK — … 49 killed, 49 attributed` (51/51/51 with this fold's two new entries) |
| check-group-claims | `OK — … 14 killed, 14 attributed` | unchanged, 14/14/14 |

**The plan.** I added a dated coordinator amendment to Task 10: "⟳ Amended 2026-12-20 by the coordinator (Task 9
round 2, CL2-M1)". It names the three "old location" entries in `scripts/mutations/check-anchors.json`,
`gen-goals-page.json` and `check-group-claims.json`. Task 10 must delete each of them, or re-point it, when the
literals go. The amendment also says that Task 10's `--anchors` step will not list them. No spec text changed.

The reason for both halves of the fix: a mutant that only crashes models no reader regression. Recording the raise
keeps the sweep green and attributed in the window before Task 10 removes the entries. The amendment makes Task 10
remove them.

### R2 — CL2-L1: attribute reads, and a text read with arguments

**FIXED in gen-goals-page.** `_reads_generator` gains a fifth test, `\.\s*(?:ROOTS|DEPENDS)\b`, which catches an
attribute read through any module object. Its text-read test is now `\bgen\s*\.\s*read_text\s*\(`, which catches
the read with any arguments. Before, it matched only the exact substring `gen.read_text()`.

- **Red first:** the plants `x = gbp.ROOTS`, `x = gbp . DEPENDS` and `x = gen.read_text(encoding='utf-8')` gave
  `got [False, False, False] want [True, True, True]`.
- **After:** `[True, True, True]`.
- **Kept uses stay free of false positives.** The behaviour-9 case over the real body passes with all five tests
  False. `publish_rows` is no attribute named ROOTS or DEPENDS.

**check-group-claims had no gap.** Its scan already held `\.\s*GROUPS\b`. A new case plants `x = gbp.GROUPS` and
`x = mod . GROUPS`, and the scan names both (`[True, True]`). That case passed on first run. It is evidence that the
pattern catches the plants, not a fix. The kept uses (`_index_words` reading INDEX_TITLE/INDEX_DEK, and
`_gen_rows().parse`) stay all-False in behaviour 9's case.

**Not in scope:** check-group-claims' scan has no test for a read of the generator's TEXT, only for the `_gbp`
import name and for attribute or indirect reads. The ruling asked only about `.GROUPS`, so I did not change this.

### R3 — CL2-L2: the record of round 1's R4

**CORRECTED HERE.** The round-1 coordinator doc (R4) and the round-1 fold's commit message both say behaviour 9's
scan was widened "in all three readers". It was widened in two: gen-goals-page and check-group-claims.
check-anchors' scan was not changed. It did not need to be, because it refuses any mention of `gen-backlog-page`
outside the suite, and that is stricter than any getattr or vars pattern. The round-1 doc is left as it was; this
paragraph is the correction.

## Mutations

There are three new entries.

| Manifest | Count | New entry, and the case that kills it |
|---|---|---|
| check-anchors | 16 → 17 | `run_main` lets a raise escape (the `except Exception` becomes `except ZeroDivisionError`). Killed by "r2 CL2-M1: a raise inside main is recorded as the case's result …" |
| gen-goals-page | 49 → 51 | `_loads` lets a non-refusal raise escape. Killed by "r2 CL2-M1: a raise inside the loader is recorded as _loads' result …". Behaviour 9's attribute pattern dropped (becomes `False`). Killed by "r2 CL2-L1: a planted gbp.ROOTS, …" |
| check-group-claims | 14 | no new entry: the case R2 added is evidence, and there is no new code path |

The R1 mutations express the post-Task-10 crash today. Each new case swaps in a loader that raises, so removing the
catch turns the case red. No simulation is needed. Diagnostic slices in a `git archive` copy: check-anchors
17 killed / 17 attributed, gen-goals-page 51/51, check-group-claims 14/14. They give the same results again in the
post-Task-10 copy. The full sweep was not run. `expected_mutations.py` matches the counts.

## Route and bet

**ACCRETE.** The changes are catch and case fixes inside the three readers' suites, one regex, three mutations and a
plan amendment. CL2-M1 came from round 1's fold (R5). This is the first round whose finding came from the previous
fold, so it is not thrashing: that needs two consecutive rounds. This subject's decision-log row, which carries the
bet for round 3 (Codex), was appended to `docs/reviews/decision-scheme/decision-log.jsonl` before round 3.
