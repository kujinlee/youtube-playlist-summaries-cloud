Reviewed head: 7200013290bd1db5958dd591b0f11dfcce76199f

# fix-1001 — round 3, Claude half

Subject: backlog #1001, `scripts/check-inventory.py` reads a recorded H4 answer (`checkpoint_answer`). This round
checks the r2 fold (64dd1cef6, 720001329), which replaced r1's substring matcher with one whole-line grammar, and
then re-checks the whole branch (`origin/master...HEAD`). Round 3 is the last before the round cap
(`docs/review-method.md` §0 Q4c).

## What was run (at 720001329, clean tree)

| Check | Result |
|---|---|
| `python3 scripts/check-inventory.py --self-test` | 361/361, rc 0 |
| `python3 scripts/check-inventory.py` (live) | rc 0, "answered 2026-11-23: my next project" |
| `python3 scripts/check-plan-code.py --anchors .` | rc 0, 120 manifests, 9508 entries, every anchor resolves once |
| Scratch worlds (copies of the live inputs under `--root`) | rc 0 base; rc 3 with `checkpoint_answer: null`; rc 1 with the record line removed (message prints the exact line); rc 2 with `recorded_in` = `docs/marketplace/inventory.json` |
| `.github/workflows/ci.yml:1005-1011` | rc 3 is still a `::warning::` with exit 0, and rc 1 or 2 is still `exit "$rc"`; the self-test step is unchanged |
| Grammar probe (`_answer_line` called directly, 22 inputs) | see J1 |
| Hand mutations, applied to a scratch copy of `scripts/` | 4 killed, 2 survived; see J3 |

## J1 — the r2 fixes, and the grammar's edges

Codex r2's three inputs are each a self-test case, and each is rc 1: the line that names the bar to reject it, the
date `2026-11-230`, and `H4_foo`. The fold fixed them.

I probed the edges by calling `_answer_line` with answer `{H4, 2026-11-23, my next project}`:

| Input | Certifies? | Correct? |
|---|---|---|
| the plain line, with or without `- `, tab-indented, or with trailing NBSP or spaces | yes | yes |
| CRLF line ending | yes | yes (`strip` drops the `\r`) |
| BOM before the line (first line of a file) | no | acceptable (see I1) |
| a space inside the bar's quotes (`"my next project "`) | no | yes (the bar must match exactly) |
| a quote inside the bar (`"my next project" or "the public bar"`) | no | yes (the greedy `(.*)` captures both, which is not equal to either bar) |
| `* ` marker, `-- `, `> ` quote, `~~strike~~`, table cell, curly quotes, a double space, lowercase `h4`, full-width digit | no | yes (strict, and the rc 1 message prints the exact form) |
| the line inside a fenced code block, or inside an HTML comment | yes | debatable (L2) |
| `rejected:` + `\x0b` / `\x1c` / U+2028 + the line | yes | no (L1) |
| two conforming lines, one per bar, same date | yes, for EITHER bar | no (M1) |
| a later conforming line with another date and bar (a re-answer) | yes, for the OLD answer | no (M1) |
| the right line, but the file is a guard input or resolves outside the root | rc 2 (scratch world and the existing cases) | yes |

Searched for other files that could stand in as a record: `git grep` for lines that fullmatch the grammar finds
exactly one, the plan's line 1159. No review, script or other doc holds a conforming line.

## J2 — findings

### M1 (Medium) — a record holding two H4 answers certifies either one; an appended re-answer leaves the old one valid

`scripts/check-inventory.py:231` — `return any(m is not None and m.groups() == (step, date, bar) ...)`.

**Inputs that fail (scratch worlds, measured):**
- `superseded`: the plan gets `- H4 answered 2026-12-20: "the public bar"` appended below the existing line, and
  `inventory.json` is unchanged. Result: rc 0, "answered 2026-11-23: my next project". The record's own latest
  statement contradicts the answer the guard certifies.
- `flipbar`: the plan gets a same-date `the public bar` line, and `inventory.json`'s bar is flipped to
  `the public bar`. Result: rc 0, "answered 2026-11-23: the public bar". The old `my next project` line is
  still present, so flipping the bar back is rc 0 as well. A record that states both bars certifies both.

**Why it matters:** the docstring (`:42`) says "The record binding makes a WRONG bar or a removed answer fail". When
the record states two answers for H4, one of them is wrong, and the guard accepts it. The r2 fold makes this path
LIKELY rather than contrived: its rc 1 message says "add this exact line". So when an answer changes, the natural edit
is to change `inventory.json`, read the message, and append the new line. The old line stays, and from then on either
answer passes.

**Cause:** pre-existing, not caused by the r2 fold. The any-line semantics came from the r1 fold (956695c98,
`return any(word.search(line) and date in line ...)`), and r2 kept them. No case covers it: the mutation "only the
FIRST conforming line counts" survives 361/361 (J3), so the suite does not define what a record with two lines means.

**Siblings:** searched. This is the only matcher. `_answer_moved` reads `inventory.json`, not the record.

**Proposed fix:** collect every conforming line whose step equals `answer.step`. Require exactly one, or require all of
them to equal `(step, date, bar)`. Otherwise report `[answer] <path> states N different answers for H4; keep only the
current one` (rc 1). Add two cases: same date with both bars, and an appended later re-answer. Both should be rc 1.
About 5 lines of code.

### L1 (Low) — `str.splitlines()` splits on control and Unicode separators, so rejection text can sit on the same visible line

`scripts/check-inventory.py:232` (`for line in text.splitlines()`). Input:
`The owner REJECTED this, see below:` + `\x0b` + `- H4 answered 2026-11-23: "my next project"`. Measured in a scratch
world: rc 0. The same holds with `\x1c` or U+2028. An editor or renderer shows this as ONE line that names the bar to
reject it, which is the CX2-H1 class. The input needs an invisible control character, so it is adversarial only, and
this guard's stated threat model is honest drift.

**Cause:** pre-existing. The r1 fold already used `splitlines()`, and the same input certified under r1. The r2 fold
did not introduce it, but its "WHOLE line" claim is slightly overstated. **Fix:** split on `\n` only:
`text.split("\n")`, after `strip` has removed any `\r`. Alternatively, refuse a record that contains any other
`splitlines` boundary. **Siblings:** none. This is the one record reader.

### L2 (Low) — a conforming line inside an HTML comment or a code fence certifies

Input: `<!-- draft, not given:` / the conforming line / `-->`. Measured: rc 0. A rendered reader of the plan does not
see the line, but the guard certifies it. A fence is arguably fine, because it is visible. A comment can hide a draft
answer that was never given. **Cause:** pre-existing (r1 had the same). **Fix:** either state the bound in the
docstring ("the record is read as text, not rendered Markdown"), or skip lines between `<!--` and `-->`. I recommend
stating the bound rather than parsing Markdown (see `record-review-verdict.py`'s r2 lesson: a Markdown parser keeps
losing).

### I1 (Info) — a UTF-8 BOM before a record whose first line is the record line makes it not certify

It fails closed (rc 1, with the exact line printed), so it is safe. No fix needed.

### I2 (Info) — the `isinstance` guard at `:229-230` is dead code

`_ANSWER`'s shape (`_one_of`, `_DATE`) has already refused anything else before `_answer_line` runs. Removing the
guard survives 361/361. It is harmless defence in depth, and needs no case.

### I3 (Info) — the ci.yml rc 3 warning text says "unanswered", but rc 3 also means "answered over a different checkpoint"

`.github/workflows/ci.yml:1010`. The guard's own output names the moved rows, so only the annotation text is
imprecise. Fix (optional): "fired, unanswered or answered over a different checkpoint".

### I4 (Info) — the `fired_over` refresh bound (r1 M1) is still the stated, accepted bound (`:41`)

Unchanged, as ruled.

## J3 — mutations (hand-applied to a scratch copy of `scripts/`, each run with `--self-test`)

| Mutation | Result |
|---|---|
| the `[answer]` message drops the `- ` marker | KILLED: "...and the [answer] error prints the exact line to add" |
| `fullmatch` becomes `match` (trailing words allowed) | KILLED: "whose grammar line carries trailing words" |
| the bar is not compared (`groups()[:2]`) | KILLED: "whose line names the other bar (wrong bar)" |
| the guard-input refusal is dropped (`if f in inputs` becomes `if False`) | KILLED: 3 cases (inventory itself, practices doc, symlink to inventory) |
| the `isinstance` guard is removed | SURVIVED: equivalent, because the shape is already validated (I2) |
| only the FIRST conforming line counts, instead of any | SURVIVED: no case defines what a record with two lines means (M1) |

## J4 — thrashing

**This round is NOT thrashing.** None of the findings were caused by the r2 diff. M1, L1 and L2 all reproduce
against the r1 fold's matcher (956695c98: the same `any(...)` over `text.splitlines()`), and r2 carried them forward
unchanged. The r2 grammar itself held on every edge I probed: quotes, whitespace, CRLF, markers, dates, step ids,
and Codex's three inputs. So the r2 fold does not produce a second consecutive round of fold-caused findings in
`answer-record`, and the Phase 6 arming condition is not met. M1 is a gap in the record's SEMANTICS (which of several
answers counts), not in the line grammar.

## Counts

BLOCKER 0 · High 0 · Medium 1 · Low 2 · Info 4

M1 is a small, concrete fix that closes the "wrong bar" guarantee the docstring states, and the r2 fold's own message
makes its path more likely. It is not a BLOCKER: the live record holds exactly one line, and the live check is
correct today.

## Loosening answers
LOOSENING-CHECK aa963dc80c1d: not a loosening
LOOSENING-CHECK 79f3d07ccb34: not a loosening
LOOSENING-CHECK 5ba8700dd942: not a loosening
LOOSENING-CHECK a79b4ad3948e: finding: an answered firing now exits 0 where master exited 3; this is backlog #1001's intended change, bound to fired_over and the record line, and CI passed rc 3 as a warning on master too
LOOSENING-CHECK f32729b3f2b6: finding: an answered firing now exits 0 where master exited 3; this is backlog #1001's intended change, bound to fired_over and the record line, and CI passed rc 3 as a warning on master too

VERDICT: NOT CONVERGED
