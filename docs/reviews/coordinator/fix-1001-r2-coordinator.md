# Round 2 — `fix-1001` — coordinator — NOT CONVERGED (Codex half); REDESIGN (one exact record-line grammar)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1001
halves:
  codex: ran
  claude: "GAP: alternation — round 2 is the Codex half"
findings:
  - {id: CX2-H1, severity: High, aim: deliverable, fix_induced: true, component: answer-record, disposition: fixed}
  - {id: CX2-M1, severity: Medium, aim: deliverable, fix_induced: true, component: answer-record, disposition: fixed}
  - {id: CX2-L1, severity: Low, aim: deliverable, fix_induced: true, component: answer-record, disposition: fixed}
  - {id: CX2-I1, severity: Low, aim: deliverable, fix_induced: false, component: answer-binding, disposition: declined}
  - {id: CX2-I2, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: declined}
```

REVIEW GAP: claude — alternation, per `review-method.md` -> Round topology: rounds 2+ run ONE half; round 2 is the
Codex half. Not a failure to run.

Reviewed head `ef8302daf`. Half: `docs/reviews/codex/fix-1001-r2-codex.md` (NOT CONVERGED: High, Medium, Low, two
Info), verdict `docs/reviews/verdicts/fix-1001-r2-codex.verdict.json`.

**The round-1 bet LOST.** Its failure observation named "a record line that passes for the WRONG bar"; Codex measured
exactly that (CX2-H1), caused by the round-1 fold.

**One cause for all three findings.** The round-1 fold certified a line when `H4` (as a word), the date and the quoted
bar each APPEARED on it: co-occurrence, not a statement of the answer. Three more substring rules (no "rejected", a
date boundary, an underscore in the word boundary) would each close one input and leave the class. The class is
removed instead: ONE grammar, matched against the WHOLE line.

## The grammar

```
[- ]H4 answered <YYYY-MM-DD>: "<bar>"
```

`_RECORD_LINE = (?:- )?(H[0-9]+) answered ([0-9]{4}-[0-9]{2}-[0-9]{2}): "(.*)"`, applied with `fullmatch` to each
line after `strip()`; its three captures must EQUAL the answer's step, date and bar. Anything else on the line, before
or after, makes it not a record line. The docstring states it, and the rc-1 `[answer]` message prints the exact line
to add (`- H4 answered 2026-11-23: "my next project"`).

**The real record.** The live `recorded_in` is `docs/superpowers/plans/2026-11-11-marketplace-inventory.md` (a plan,
not an append-only store). Its H4 table row does NOT satisfy the grammar (measured: rc 1 with the new matcher), so ONE
line was added after the Human steps table: `- H4 answered 2026-11-23: "my next project"`, introduced by one sentence.
The bar is the recorded one, unchanged; the table row is untouched. Live `check-inventory.py`: rc 0, answered
2026-11-23: my next project.

## Rulings

| Finding | Ruling | What changed |
|---|---|---|
| **CX2-H1** (a line that names the bar to REJECT it certified it) | FIXED (class removed) | Codex's input `H4 2026-11-23: the owner rejected "my next project" and chose "the public bar".` is a case, rc 1. So is a grammar line with trailing words (`... "my next project" (rejected)`) |
| **CX2-M1** (`2026-11-230` certified `2026-11-23`) | FIXED (class removed) | Codex's input, and the same date inside the grammar, are cases, rc 1. A grammar line with a different date is rc 1 |
| **CX2-L1** (`H4_foo` certified `H4`) | FIXED (class removed) | Codex's input, and `- H4_foo answered ...`, are cases, rc 1; so are `H5` and `H44` in the grammar |
| **CX2-I1** (r1 fixes present; `fired_over` refresh bound remains) | DECLINED (no defect) | The bound stays stated, as ruled in round 1 |
| **CX2-I2** (self-test 350/350, live rc 0) | DECLINED (no defect) | Re-run on this fold: 361/361 |

Adjacent positives (rc 0): the grammar line with and without `- `, indented with trailing spaces, and the plan's shape
(its H4 table row, then the grammar line). The plan's table row ALONE is now rc 1 (a case), replacing r1's case that
held it rc 0.

## Codex's LOOSENING-CHECK lines

`a79b4ad3948e` and `f32729b3f2b6` answer "finding: an answered firing now exits 0 where master reported the checkpoint
and exited 3". That is the INTENDED change of backlog #1001, as ruled in round 1: the owner answered Human step H4 on
2026-11-23 ("my next project"), and before this branch the guard exited 3 forever after that answer. An answered
firing exits 0 only while its record holds the exact grammar line for that answer and `fired_over` equals the
checkpoint now; an unanswered firing still exits 3. The other three lines answered "not a loosening".

## Mutations

The six round-1 mutations on the substring matcher (quote, step word, date, unquoted bar, word boundary, one line)
anchored code that no longer exists; they are replaced by eight on the grammar (169 -> 171): the r1 substring matcher
restored (killed by CODEX r2 High's "rejected" line), `search` for `fullmatch` (trailing words), the date, the bar and
the step each not compared (wrong date, wrong bar, H5), the `- ` marker refused (the basic answered case), no `strip`
(the indented case), the whole text as one line (the plan's two-line shape). Each was hand-applied to a scratch copy
and its NAMED case printed `[FAIL] <expect>`; the r0 entry "a record with no line stating the answer passes" was
re-verified the same way. The full `--mutate` run was not made locally. Not mutated: widening the date pattern
(`[0-9-]+`) survives by design, because the captured date is compared for equality anyway.

## Thrashing check

All three r2 findings are fold-caused, in one component (`answer-record`, the record-line matcher). Round 1's findings
in that component were not fold-caused, so this is ONE fold-caused round, not two consecutive: the arming condition is
not met. ⚠ If round 3 finds a fold-caused defect in the same matcher, that is the second consecutive round and Phase 6
arms. This fold is a redesign (a grammar replaces the substring rules), so a round-3 finding there would mean the
grammar itself is wrong, not that a rule is missing.
