# Round 3 — `fix-1001` — coordinator — NOT CONVERGED (Claude half); FOLDED (every record line for the step counts)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1001
halves:
  claude: ran
  codex: "GAP: alternation — round 3 is the Claude half"
findings:
  - {id: CL3-M1, severity: Medium, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CL3-L1, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CL3-L2, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CL3-I1, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: declined}
  - {id: CL3-I2, severity: Low, aim: deliverable, fix_induced: false, component: answer-record, disposition: fixed}
  - {id: CL3-I3, severity: Low, aim: deliverable, fix_induced: false, component: ci-wiring, disposition: fixed}
  - {id: CL3-I4, severity: Low, aim: deliverable, fix_induced: false, component: answer-binding, disposition: declined}
```

REVIEW GAP: codex — alternation, per `review-method.md` -> Round topology: rounds 2+ run ONE half; round 3 is the
Claude half. Not a failure to run.

Reviewed head `720001329`. Half: `docs/reviews/claude/fix-1001-r3-claude.md` (NOT CONVERGED: Medium 1, Low 2, Info 4),
verdict `docs/reviews/verdicts/fix-1001-r3-claude.verdict.json`.

**The round-2 bet WON.** Its failure observation was a BLOCKER or High in r3, or an r3 finding caused by the r2 fold.
r3 has neither: M1, L1 and L2 each reproduce against the r1 fold's matcher (the same `any(...)` over
`text.splitlines()`), and the r2 grammar held on every edge the reviewer probed. The record-line matcher therefore
has ONE fold-caused round (r2), not two consecutive: Phase 6 does not arm.

⚠ **ROUND CAP.** The next round is round 4. Per `review-method.md` §0 Q4c, from round 4 findings are FILED (to
`docs/backlog.md`), not folded, unless one is a BLOCKER.

## Rulings

| Finding | Ruling | What changed |
|---|---|---|
| **CL3-M1** (a record holding two H4 answers certifies either; an appended re-answer leaves the old one valid) | FIXED | `_answer_line` is replaced by `_record_answers(step, text)`, the SET of distinct `(date, bar)` pairs over EVERY record line for the step. More than one → rc 1, `[answer] <path> states N different answers for 'H4'; remove or correct the stale one, keeping only this exact line: ...`. Otherwise the set must EQUAL `{(date, bar)}`. Cases (rc 1, naming 2 answers, checkpoint not computed): a newer different answer appended below the old one; one line per bar on the same date, inventory naming each bar. The same line twice is ONE answer (rc 0, a case) |
| **CL3-L1** (`splitlines()` splits on `\x0b`, `\x1c`, U+2028) | FIXED | The record is split on `"\n"` only; `strip()` removes a trailing `"\r"`. Cases, rc 1: the reviewer's rejection text joined to the record line by `\x0b`, `\x1c`, U+2028 and a lone `\r`. A CRLF record certifies (rc 0, a case) |
| **CL3-L2** (a record line inside an HTML comment or a code fence certifies) | FIXED (bound stated) | The docstring states it: the record is read as TEXT, not rendered Markdown, so such a line still counts. No Markdown parsing |
| **CL3-I1** (a BOM before a first-line record line fails closed) | DECLINED (recorded) | Fails closed with the exact line printed; no change |
| **CL3-I2** (the `isinstance` guard in `_answer_line` is dead) | FIXED (removed) | Removed with `_answer_line`; the answer's shape (`_ANSWER`) already refuses any non-string step, date or bar |
| **CL3-I3** (ci.yml's rc 3 warning says only "unanswered") | FIXED (one line of text) | `.github/workflows/ci.yml`: "the D1 checkpoint fired, unanswered or answered over a different checkpoint" |
| **CL3-I4** (the `fired_over` refresh bound is still the stated bound) | DECLINED (recorded) | Unchanged, as ruled in round 1 |

Self-test 361 -> 370 cases. Live `check-inventory.py`: rc 0, `answered 2026-11-23: my next project` (the live
plan holds exactly one record line for H4).

## The LOOSENING-CHECK lines

`a79b4ad3948e` and `f32729b3f2b6` answer "finding: an answered firing now exits 0 where master exited 3". That is
the INTENDED change of backlog #1001: the owner answered Human step H4 on 2026-11-23 ("my next project"), and before
this branch the guard exited 3 forever after that answer. An answered firing exits 0 only while every record line for
H4 states exactly that answer and `fired_over` equals the checkpoint now; an unanswered firing still exits 3. The
other three lines answered "not a loosening".

## Mutations (171 -> 175)

New, each hand-applied to a scratch copy of `scripts/` and its NAMED case printed `[FAIL] <expect>`:

| Mutation | Killing case |
|---|---|
| only the first record line for the step counts (`break` after the first) | a newer, different answer appended below the old one |
| two different answers are not reported as such (`if len(stated) > 1` → `if False`) | one line per bar, inventory flipped to `the public bar` (the message names 2 answers) |
| the same line twice counts as two answers (a list, not a set) | the SAME grammar line twice: rc 0 |
| the record is split by `splitlines()` | rejection text joined to the record line by `\x0b` |

Re-anchored to the new code (same intent, re-verified the same way): the r1 co-occurrence matcher (now a
`re.search` of step, date and quoted bar anywhere on the line), date not compared, bar not compared, step not
compared, the whole text read as one line, and "a record with no line stating the answer passes". Re-verified
unchanged: `fullmatch` → `search`, the `- ` marker refused, no `strip`, an absent record file. Not added: the
set-EQUALITY test weakened to membership survives by design, because the `len > 1` branch above it already reports
every record with two answers. The full `--mutate` run was not made locally.
