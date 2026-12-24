# Architecture review (Phase 6) — the evidence a non-passing suite shows in `check-selftest-counts` (backlog #1029; branch `fix-1029-selftest-fail-lines`)

Convened 2026-12-23 by round 3 of `fix-1029` (`docs/reviews/coordinator/fix-1029-r3-coordinator.md`): rounds 2 and
3 each carry findings caused by the fold before them, in the component `selftest-counts`. Subject:
`scripts/check-selftest-counts.py` at `c19fccadb`, compared with `origin/master` through
`git diff origin/master...HEAD -- scripts` — `printed_lines`, `marked_cases`, `evidence`, `captured`, `verdict`,
`check_one`, `run_self_test`, `report`, and the manifest `scripts/mutations/check-selftest-counts.json`.
Nothing in `scripts/` was edited by this review; every prototype ran on a `git archive` copy in a scratch
directory. No ADR is reopened: no file in `docs/adr/` names this checker, and ADR-0014 (a guard's `main` is
drivable) is kept by every proposal below. `CONTEXT.md` has no term for it.

`python3 scripts/check-review-decision.py --subject fix-1029` at this head (exit 1):

```
ARCHITECTURE_REVIEW — thrashing: 'selftest-counts' carried fix-induced findings in r2 and r3
```

## Verdict

**REPLACE the line selection, and only that. Keep the rest of the branch.** `evidence` stops choosing lines:
it prints each stream as the suite printed it, whole when it fits a character budget and otherwise its end,
with the number of characters not shown. The capture of both streams, the output that survives a timeout, the
`verdict` / `check_one` split from round 2 and the report that prints every line all stay as they are.

| Question | Answer |
|---|---|
| 1. Thrashing or prose floor? | **Thrashing, of the mechanism kind, in one place: the rules that SELECT lines.** 10 of the 21 findings of rounds 1-3 are selection rules hiding a cause (Finding 1). No finding is a sentence, so this is not a prose floor. Severity fell each round (Major, then Minor and Low), so the branch is safe to run; the class is not closed. |
| 2. Can a redesign remove the class? | **Yes, measured.** A 13-line `evidence` with no selection shows every cause the reviewers planted in rounds 1-3, including the four the branch still loses at head, except text that exceeds its budget (E2). |
| 3. Route | **REPLACE** (the selection only). 53 fewer lines of code than the branch, about 20 fewer mutations, about 244 s less sweep growth, and 3 of the 6 findings filed as backlog #1033 dissolve (E4). |
| 4. What does the replacement lose? | Brevity on a talkative suite (313 lines against 22 for one red case in 307), and anything before the budget on an output larger than it (E3). |

## What was measured, and how

Three copies of `scripts/` side by side, made with `git archive`: `origin/master`, the branch at `c19fccadb`, and
the branch with the prototype. The prototype replaces `printed_lines`, `marked_cases`, the seven constants and
the body of `evidence`, and drops the `also=("NOT RUN:",)` argument in `check_one`. An AST comparison says
`verdict`, `run_self_test`, `captured`, `report` and `audit` are identical in the branch and the prototype.

```python
SHOWN_CHARS = 200_000     # of each stream, from its END

def evidence(out: str, err: str) -> str:
    body = []
    for name, text in (("stdout", out), ("stderr", err)):
        text = text.rstrip()
        if not text:
            body.append(f"nothing on its {name}")
            continue
        cut = max(0, len(text) - SHOWN_CHARS)
        body.append(f"its {name}, {len(text)} character(s)" + (f", the first {cut} NOT SHOWN" if cut else "") + ":")
        body.append(text[cut:])
    return "".join("\n" + ln for ln in "\n".join(body).split("\n")).replace("\n", "\n" + EVIDENCE_INDENT)
```

Each input below is a real script run as a real process through that tree's own `check_one` (the function
the CI step reaches), with the report text then searched for the cause the reviewer planted. The inputs are the
reviewers' own, rebuilt from the round documents, plus the incident's shape. Suites' real output sizes come from
running the pinned suites' `--self-test` in the worktree: **46 of 109 were captured** (the machine's load average
was 33, and 7 timed out at 100 s; the other 56 were not started). The branch's and master's own suites pass on
the copies: 125/125 and 103/103.

## Findings

### 1. The findings share one generator: a rule that picks lines can hide the line that matters

Per finding, the fold that caused it and whether a different shape dissolves it.

| Finding | Severity | Caused by | What it is | A no-selection shape dissolves it? |
|---|---|---|---|---|
| r1 CX-1 marker after a colour code or NUL | Major | the build | a marker rule | yes |
| r1 CX-2 streams joined mid-line | Major | the build | a marker rule (line start) | yes |
| r1 CL-1 got / want / traceback under `[FAIL]` dropped | Major | the build | a marker rule | yes |
| r1 CL-3 NOT RUN lines not shown at exit 4 | Medium | the build | a marker rule | yes |
| r1 CL-4 a `[FAIL]` line hides a later cause of death | Low | the build | marked lines replace the tail | yes |
| r1 CL-5 15 stderr lines hide stdout | Low | the build | a tail rule | yes |
| r1 CX-5 / CL-6 no length limit | Minor / Low | the build | a missing bound | no: every design needs a bound |
| r1 CX-3, CL-2 no case reads the printed report; 3 mutants live | Major / Medium | the build | coverage | no |
| r1 CX-4 | Minor | — | refuted in round 1 | not a defect |
| **r2 CX2-1** a detail line starting `ok:` dropped | Major | r1 fold `4f322b72f` (the passing-word list) | a detail rule | yes |
| **r2 CX2-3, CX2-4** two streams read apart changed the VERDICT | Major, Minor | r1 fold `e7aa736f4` | selection's needs reached the verdict | already removed: round 2 made `verdict` master's function over the joined text |
| r2 CX2-2 a wrong or unread count shows no evidence | Major | not a fold | scope | no |
| **r3 CL3-1** the 2,000-character cut loses `want` | Minor | r1 fold (the per-line cut) | a per-line bound | yes (the bound is per stream) |
| **r3 CL3-4** a tab-indented detail dropped | Low | r1 fold (detail by indentation) | a detail rule | yes |
| **r3 CL3-5** a count drift prints green fixtures' FAILED lines as failures | Low, declined | r2 fold | a marker rule read on a green suite | partly: the text is still printed, no longer labelled as failures |
| **r3 CL3-3** the return-count case misses two shapes | Low | r2 fold | an instrument | no |
| r3 CL3-2 text flushed on SIGTERM is discarded | Minor | not a fold | `kill_group`, a bound not stated | no |
| r3 CL3-6 the manifest lost its final newline | Low | not a fold | an instrument | no |

Bold rows are the seven fix-induced findings the gate counted. Four of them (CX2-1, CL3-1, CL3-4, CL3-5) are
selection rules; two (CX2-3, CX2-4) are one cause that round 2 removed by a structural change, not a patch; one
(CL3-3) is an instrument. Together with round 1's six, **selection produced 10 of 21 findings**, in every
round, and each fold answered one by adding a rule (a word list, indentation, a per-line cut) that the next
round found a hole in. That is the stop condition's mechanism case, not its branch-coverage case: a different
shape dissolves these, and an exhaustiveness pass over "every way a suite may print a failure" has no end.

### 2. At head the branch still loses four of the reviewers' causes, and one the reviewers did not plant

Measured (E2): the middle of 90 NOT RUN lines (the 40-line cap), the first of 30 stderr lines (the 15-line
tail), `want` on a long one-line got / want (the 2,000-character cut), a tab-indented detail, and a red case
printed with no marker among 307 lines. Three of these are announced by a "more not shown" note; the reader
still has to re-run the suite, which is the cost the row was filed to remove.

### 3. The one-line got / want shape is the common one, and it is the incident suite's own

`grep -lE "FAIL.*got.*want"` matches 98 of the 109 pinned suites: they print `[FAIL] name: got … want …` on one
line. `check-explain-waves.py`, the suite of the incident, does (`print(f"[FAIL] {name}: got {got!r} want
{want!r}")`), and it prints ONE line when green (31 characters, captured). So on the original incident the
whole output was a `[FAIL]` line or two and a tally: there was nothing to select from, and the branch's
per-line cut is the only rule that could have hidden part of it. This grep reads format strings, not runs; it
is a lead on how common the shape is, not a count of affected failures.

### 4. The row asked for less than either design does, and that part is right

Backlog #1029 says: when a suite exits non-zero, print its `[FAIL]` lines or the output's last lines. The
branch also covers a timeout, a signal, a wrong count and an unread count. That widening came from review
(CX2-2, CL-3) and costs little once the output is carried at all: 9 of the 34 new mutations pin it. It stays.

## E1. Why the gate fired

`rounds=3 bug_hunts=3 undecidable=0 tree_reviewed=True`; r1 11 findings, r2 4, r3 6; `selftest-counts` leads the
ranker by 3. `thrashing_component(thrash_window(rounds))` returns the component because r2 and r3 both carry
`fix_induced: true` findings in it.

## E2. The three designs on the reviewers' inputs and the incident

`Y` = the planted cause is in the report, `-` = it is not; one mark per cause. `L` = lines of the report.
The prototype's budget is 200,000 characters a stream.

| Input | master | branch | prototype |
|---|---|---|---|
| r1 CX-1 marker after colour code / NUL (2 causes) | `--` | `YY` 7 L | `YY` 6 L |
| r1 CX-2 streams joined mid-line | `-` | `Y` | `Y` |
| r1 CX-5 / CL-6 one 5,000,000-character line (its start, its tally) | `--` | `YY` 2,283 chars | **`-Y`** 200,225 chars |
| r1 CL-1 crash guard with an indented traceback | `--` | `YY` 20 L | `YY` 59 L |
| r1 CL-1 got / want on the next lines | `---` | `YYY` 22 L | `YYY` 67 L |
| r1 CL-3 exit 4, 90 NOT RUN lines (first, middle, last) | `---` | **`Y--`** 60 L | `YYY` 155 L |
| r1 CL-4 a demo `[FAIL]`, then the cause of death | `-` | `Y` | `Y` |
| r1 CL-5 cause on stdout, 30 stderr lines (cause, first, last) | `---` | **`Y-Y`** 19 L | `YYY` 34 L |
| r2 CX2-1 `ok: database actually corrupt` | `-` | `Y` 21 L | `Y` 25 L |
| r2 CX2-2 count drift with a `[FAIL]` and its cause | `--` | `YY` | `YY` |
| r2 CX2-3, CX2-4 (verdict inputs) | same verdict | same verdict | same verdict |
| r3 CL3-1 long one-line got / want (start, `want`) | `--` | **`Y-`** | `YY` 4,739 chars |
| r3 CL3-2 text flushed on SIGTERM (start, cause) | `--` | `Y-` | `Y-` |
| r3 CL3-4 tab-indented detail | `-` | **`-`** | `Y` 35 L |
| r3 CL3-5 drift, green fixtures print FAILED | 1 L | 17 L, labelled as failures | 16 L, not labelled |
| incident: 1 red of 307, printed in the middle (name, got, want) | `---` | `YYY` 22 L | `YYY` 313 L |
| incident: 1 red of 1,000 | `---` | `YYY` 22 L | `YYY` 1,006 L |
| incident: 1 red of 3,000 | `---` | `YYY` 22 L | `YYY` 3,006 L (**`---`** at a 60,000 budget) |
| incident: the red case printed with no marker among 307 lines | `-` | **`-`** 18 L | `Y` 311 L |
| a hang: what was printed before the timeout | `-` | `Y` 19 L | `Y` 54 L |
| a REAL red suite (below) | not run | 3 of 3 cases with got / want, 19 L | 3 of 3, 473 L |

The real red suite was not planned: `check-main-drivable.py --self-test` went red in the capture (459/462,
`the live reconcile finished within 45 s`, got `(True, 45)`), a timing case failing under load, which is the
incident's own kind. Its captured output was fed to both `evidence` functions. The branch is at its best here:
19 lines against 473.

No input changed the VERDICT line between master, the branch and the prototype. Peak memory of the harness:
78, 80 and 80 MB (60,000 budget run).

## E3. What each design loses

**The branch (selection).** The five causes of Finding 2. A standing rule set to keep true: five marker
spellings, detail by indentation, three line caps, a 15-line tail, a per-line cut, a control-character filter —
36 lines of `evidence`, 15 of helpers, 23 mutations. A suite that words a failure another way is shown by its
last 15 lines only. A literal survey of the 109 suites found line-start strings outside the five markers
(`❌` in 7 files, `RED` in 5, `[x]` in 3); whether any is a self-test's failure line was NOT checked.

**The prototype (no selection).** (a) Brevity: on a suite that prints a line per case the reader searches the
log for `FAIL` instead of reading 20 lines. Of the 46 captured suites, 22 print a line per case or more, 22 are
nearly silent on a pass; the median green output is 16 lines and 980 characters, the largest 50,999
characters (`check-main-drivable`). (b) Anything before the budget: at 200,000 characters the 3,000-case input
fits (172,024) and the 5,000,000-character line loses its start, announced by `the first N NOT SHOWN`. (c) A
count drift on a talkative green suite prints that suite's whole output. (d) Control characters reach the log
as printed; the branch strips them.

**Not built: the whole output to a file that CI uploads.** `ci.yml` already uses `actions/upload-artifact@v4`,
so it is possible. It was not prototyped because it moves the cause out of the log, where
`gh run view --log-failed` and an agent read it, into a zip a person downloads; that is a second place to
look, for the same text. It can be added later without touching `evidence`.

## E4. The cost, both ways

| | SHIP AS IS | REPLACE |
|---|---|---|
| Code before the self-test, lines over master | 113 | 60 |
| `evidence` and its helpers, lines | 51 | 13 |
| New mutations over master's 78 | 34 | about 14: the 9 that pin capture, timeouts, attachment and the printed report stay; 25 go (23 anchored only in the selection code, 2 for NOT RUN marking); about 5 new (the END is kept, the cut is announced, an empty stream is said, both streams are labelled, the budget is per stream) |
| Sweep growth at 12.2 s a mutation | 416 s | about 171 s |
| New self-test cases over master's 103 | 22 | about 12 (NOT measured: the prototype's cases were not rewritten) |
| Backlog #1033 (r3's six filed findings) | all six open; CL3-1 and CL3-4 each need a new selection rule, on the component that thrashed | CL3-1, CL3-4 and CL3-5 dissolve; CL3-2, CL3-3, CL3-6 remain |
| Work before merge | none | one build that is mostly deletion, one review half (round 4), one CI run |

The mutation and case numbers for REPLACE are estimates from classifying the branch's manifest by anchor, not
a built manifest. The build was not timed.

**What the old reviews still cover after REPLACE.** Everything outside `evidence`: the verdict equals master's
on every input (r2's and r3's differentials; the function is untouched), both streams are captured, output
survives a timeout and a group not seen to end, the evidence is attached to every non-pass verdict, the report
prints every line (r1 CX-3). **What they do not cover:** the 13 new lines. Round 4 reads those.

## Recommended shape

1. In `scripts/check-selftest-counts.py`: delete `MAX_FAIL_LINES`, `MAX_DETAIL`, `MAX_DETAIL_ALL`, `TAIL_LINES`,
   `LINE_CHARS`, `OTHER_FAIL_MARKERS`, `CONTROLS`, `printed_lines`, `marked_cases`; replace `evidence` with the
   function above (`SHOWN_CHARS = 200_000`, a defined constant); in `check_one` drop `also`.
2. Keep unchanged: `run_self_test`'s three values, `captured`, `LeftRunning` carrying both streams, `verdict`,
   `check_one`'s wrapper, `report`.
3. Self-test: remove the cases that name markers, details, caps, tails, the per-line cut and control
   characters; add one case per clause of the new function, each driven at two inputs (under and over the
   budget), and keep the cases that read the printed report.
4. Manifest: remove the 25 mutations named in E4, add the new ones, restore the final newline (CL3-6); replace
   the branch's `scripts/sweep-growth.jsonl` row with the new figure; run `check-plan-code.py --anchors .`.
5. Backlog #1033: strike CL3-1, CL3-4 and CL3-5 with a pointer to this review; the other three stay.
6. State the bound in the docstring: text before the last 200,000 characters of a stream is not shown, and
   text a suite flushes after SIGTERM is not captured (CL3-2).

**What would show this recommendation wrong.** (1) Any pinned suite whose red output on one stream passes
200,000 characters, with the cause before the window: the largest of 46 measured is 50,999, and 63 were not
measured. (2) A red CI step after the change where someone still re-runs the suite to find the case, because
the cause was in the log and not found among the lines. (3) Round 4 returns a finding caused by the
replacement that is not about the size of the budget: then selection was not the generator and this review
misread the class.

## What I could not verify

- **63 of 109 suites' output sizes.** NOT RUN for 56, timed out for 7. The budget rests on 46.
- **The prototype's own self-test.** NOT RUN: its evidence cases assert the branch's format and would be red by
  design. No mutation was run against either copy; `--mutate` was out of bounds for this review.
- **How GitHub's log treats an indented line that begins `::`** (a workflow command) or a NUL. NOT VERIFIED,
  and the same in both designs.
- **The round-4 cost and the case and mutation counts for REPLACE** are estimates.
- **The document guards** (`python3 scripts/check-*` in `ci.yml`) were NOT RUN on this file: it is uncommitted,
  and several read the committed tree. The coordinator runs them after committing it.
- The backlog #1029 row was read from `origin/file-ci-rows-1223`; it is on neither this branch nor
  `origin/master`.
