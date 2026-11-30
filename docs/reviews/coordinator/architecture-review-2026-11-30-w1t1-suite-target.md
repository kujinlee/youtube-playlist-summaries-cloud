# Architecture review (Phase 6) — PR #664, explain wave 1 Task 1: the server-suite target in `check-explain-wave1.py`

- **Subject:** `scripts/check-explain-wave1.py` at `c830c8d0`, the component `server-suite-target`:
  `wave1_suite_rule` (`:348-364`), `PASS_LINE_RE` and `SUITE_REFUSED` (`:343-345`), `fetch_suite` and
  `_declared_doc` (`:426-445`), `_count_drift` and `_borrowed` (`:87-108`).
- **Armed by:** THRASHING. Round 3's N2 and N3 came from round 2's fold. Round 4's N2 came from round 3's fold. All
  three are in this component (`explain-w1-task1-r{1,2,3,4}-coordinator.md`).
- **Read first:** `CONTEXT.md`, `docs/adr/`, `docs/review-method.md` (the stop condition, *can a redesign remove
  it?*, the arming condition), the four coordinator round documents, the round-4 Claude half, plan Tasks 1, 8 and 9,
  spec §5 and §8 Q8.
- **Changed by this review:** this file only. No code and no other document.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted with file:line). **[I]** = inferred.
- **Baseline [M]:** `git archive c830c8d0` in the session scratch directory, made a git repository there (the
  script's tree builder calls `git ls-files`). `check-explain-wave1.py --self-test`: 80/80, rc 0, 23 s. Python 3.14.4.
  The mutation sweep, the other self-tests and CI were NOT run by me. Nothing on GitHub was read.
- **Instruments:** all on copies, never the worktree. Scratch files in `<session scratchpad>/p6w1/`.
  - `probe_real.py`: the real server's `--self-test` in the full copy, stdout and stderr captured apart.
  - `probe_w1.py`: the real server's `--self-test` through `fetch_suite`, in a wave-1 tree.
  - `mk.py`: three prototypes of the rule (A, B, C below), each a copy of the tree. `protoC.diff` is C.
  - `corpus.py`: 28 hand-built outputs through the head's rule and each prototype's.
  - Three mutations of prototype C (`C_m1`, `C_m2`, `C_m3`), each a full `--self-test`.

## Conclusion

**The thrashing is structural, and one redesign removes it: stop searching the output for words. Require the output
to BE the tally: one non-blank line, matched whole, passed equal to total, total equal to the declared count, rc 0.
Nothing must change before PR #664 merges. The redesign goes to the backlog as one small row, owed before plan
Task 9 puts this target in CI's `--require` list.**

1. **The cause is one tuple.** `SUITE_REFUSED` is a list of words a suite might print when a case did not run. The
   set of such words has no end, and each word also occurs in harmless text. Round 2 added a word, round 3 tuned
   its case, and round 4 found the tuned word matches too much.
2. **The head is wrong in both directions on a hand-built corpus [M].** Of 20 lines that say a case did not run or
   failed, placed above a full and correct tally, the head reads 11 as MET. Of 8 harmless lines, it refuses 6, and
   its reason names a word (`output has skip`), not a fact.
3. **The server already emits the structured thing [M].** Its suite has three print sites: two `[FAIL]` lines and
   the tally (`explainer-serve.py:6164`, `:6166`, `:6168`). A passing run in the full tree prints one line,
   `self-test: 343/343 passed`, and nothing on stderr.
4. **The prototype is a net deletion [M].** It removes the tuple and the word search, and adds one clause. Its
   self-test is 80/80 with no case edited. On the corpus it reads 0 of 28 as MET, and each reason quotes the line.
5. **No target reads differently today [M].** In a wave-1 tree the real suite exits 1 with a traceback and no
   tally. The head and the prototype both report NOT MET. The first tree where the rule's fine print matters is
   the one plan Task 9 produces.

**The observations that would make this conclusion wrong:**

- **A second line on a passing run.** If the real server, passing in a wave-1 tree, prints anything beside its
  tally, the prototype reads NOT MET and quotes that line. I could not measure this: no wave-1 tree passes before
  Task 9 **[I]**. The full tree prints one line **[M]**.
- **A warning on another Python.** `run_child` merges stderr into stdout (`:206-207`). A `DeprecationWarning` from
  the Python that CI pins would be a second line. I measured Python 3.14.4 only.
- **A reader that needs a word.** Something outside this script that depends on the text `output has skip`. I
  found none by a search of `scripts/` and `docs/superpowers/` for `SUITE_REFUSED` and `output has` **[I]**: a
  reader that builds the text another way would not match.

## 1. The finding chain

| Round | Finding | What it is | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r1 C1 | rc 0 with no output read MET | no tally required | no | — (the tally is right, and stays) | mechanism |
| r2 C1 | `SKIPPED: a case` then `1/1 passed` read MET | the tally is not tied to how many cases exist | no | — (the declared-count pin is right, and stays) | mechanism |
| r3 N1 | the `[FAIL]` and traceback refusals had no failing case | coverage of two words | no (round 1's fold) | **yes** — no words, so no per-word case | mechanism (coverage of it) |
| r3 N2 | `skipped:` in lower case read MET | a word matched in one case only | **yes** — round 2 added the word | **yes** — no words to fold | mechanism |
| r3 N3 | the borrow had no missing-name check | a branch of the borrow | **yes** — round 2 added the borrow | no — every borrow owes that check | branch coverage |
| r4 N2 | `skipping …` in a passing run reads NOT MET, as `output has skip` | a word matched as a substring | **yes** — round 3 lower-cased it | **yes** — the reason becomes the line itself | mechanism |

**Round 2's fold made two repairs, and only one was structural.** The declared-count pin answers Codex's finding
by itself **[M]**: with the word list emptied (prototype B), `SKIPPED: a case` above `342/342` against a declared
343 is still NOT MET. The word `SKIP` was added beside it for the other half of the same case, a `SKIPPED:` line
above a tally that DOES equal the declared count. That input is a suite whose tally contradicts its own lines.
The word list is an attempt to hear such a suite confess, and every later finding in this component is about how
the confession is spelled.

**The head's start anchor is also loose [M].** `PASS_LINE_RE` is `(?:^|\s)(\d+)/(\d+) (?:self-test cases )?passed$`,
used with `search` on the last line (`:343`, `:357`). `anything 343/343 passed` reads MET at the head. No round
reported it. It is the same shape of defect: a pattern looked for inside text, where the text should be the pattern.

## 2. The measurements

### The real server's output

| Run | rc | stdout | stderr | Head's verdict |
|---|---|---|---|---|
| full tree copy, `explainer-serve.py --self-test`, 82 s **[M]** | 0 | 1 line: `self-test: 343/343 passed` | 0 lines | (not a target) |
| wave-1 tree, through `fetch_suite` **[M]** | 1 | 18 lines, a traceback ending `FileNotFoundError: … scripts/regen-pages.py`, no tally | merged | NOT MET: `rc 1, output has traceback, no tally saying every case passed` |

The wave-1 run is refused three times over at the head: by rc, by the missing tally and by the word `traceback`.
The declaration read from the tree's own docstring is 343 (`_count_drift(doc, 343)` is `None`) **[M]**.

### The corpus: one line above `self-test: 343/343 passed`, rc 0, 343 declared

Read as MET, out of the lines in each group **[M]** (`corpus.py`):

| Group | Head | A: words anchored to a line start | B: no words | C: the output is the tally |
|---|---|---|---|---|
| 20 lines that say a case did not run or failed | **11** | 15 | 20 | **0** |
| 8 harmless lines | 2 | 7 | 8 | **0** |
| the tally alone | MET | MET | MET | MET |

- **Lines the head reads as MET:** `OMITTED: a case`, `XFAIL a case`, `deselected: a case`, `DISABLED: a case`,
  `ignored: a case`, `pending: a case`, `FAIL: a case`, `ERROR: a case`, `a case was left out`,
  `[DRIFT] the docstring declares 344 cases; the suite ran 343`, `KeyError: 'goals'`.
- **Harmless lines the head refuses:** `skipping the cache warm-up (already warm)`, `0 cases skipped`,
  `0 cases NOT RUN`, `wrote /tmp/skipjack/page.html`, `note: nothing was not run`, `no traceback was printed`.
- **The reason each gives for the first harmless line:**
  - Head: `rc 0, output has skip — self-test: 343/343 passed`.
  - C: `rc 0, 1 line(s) beside the tally, the first: 'skipping the cache warm-up (already warm)' — self-test: 343/343 passed`.

The corpus is mine, so its counts are not a rate. It shows only that both kinds of error exist at the head, and
that C has neither kind by construction: C accepts exactly one output.

## 3. The candidates

| | Deletes | Costs | Plan row 13 | r3 N2 | r4 N2 | Self-test on a copy [M] |
|---|---|---|---|---|---|---|
| **(A)** keep the words, anchor each to a line start | nothing | one more matching rule | holds | stays | **moves** | 80/80 |
| **(B)** no words: rc, tally, declared count | the tuple and the search | a `[FAIL]`, `NOT RUN:` or traceback line above a full tally reads MET | **does not hold** | removed | removed | 75/80 |
| **(C)** the output is the tally, and nothing else | the tuple and the search | a passing suite may print only its tally | **holds, as a consequence** | **removed** | **removed** | **80/80** |
| **(D)** the server prints a new machine-readable line | — | a second report format in the server, plus (C)'s rule to read it | holds | removed | removed | not built |

### (A) Keep the words, anchor them

- **It moves r4 N2.** `skipping the cache warm-up` still starts a line with `skip`, so it is still refused, for
  the same wrong reason **[M]**.
- **It opens new misses.** `1 case skipped`, `1 cases NOT RUN` and `CANNOT RUN: …` read MET, because the word is
  no longer at the line start **[M]**. The second is the line plan Task 8 makes a suite print before its tally.
- **Its self-test is 80/80**, so no existing case sees either change. The next round would find them.

### (B) No words

- **Five cases go red [M]:** the `NOT RUN:` line case, the second half of the r2 SKIP case, both r3 N1 cases and
  the r3 N2 case.
- **It drops what the plan asks.** Row 13 of plan Task 1 expects "no `NOT RUN:` line, no `[FAIL]` line, no
  traceback". B stops checking each. Choosing B would move the plan.

### (C) The output is the tally — the recommendation

The prototype **[M]** (`protoC.diff`, 4 lines added and 5 removed in `check-explain-wave1.py`):

- `SUITE_REFUSED` and the word search are deleted.
- `PASS_LINE_RE` loses its loose start and is used with `fullmatch` on the last non-blank line.
- One clause is added: no non-blank line may stand before the tally. The reason quotes the first such line.
- rc 0, passed equal to total and greater than 0, and the declared-count pin are unchanged.

Measured:

| Check | Result |
|---|---|
| self-test, no case edited | 80/80, rc 0 |
| `--run --only server-suite-wave1-only` in the copy | NOT MET, `rc 1, no tally saying every case passed`; the head says NOT MET too |
| corpus | 0 of 28 read MET; the tally alone is MET |
| mutation: the new clause removed | 75/80: the same five cases B turns red |
| mutation: the pin comparison removed | 78/80: the two r2 pin cases |
| mutation: `fullmatch` put back to `search` | **80/80: no case sees it** |
| manifest entries whose anchor no longer binds | 7 of 18 |

**Why it implies the plan's row.** A `NOT RUN:` line, a `[FAIL]` line and a traceback are each a line beside the
tally, so each is refused, and so is every spelling nobody listed. It also needs no knowledge of plan Task 8: the
`<k> cases NOT RUN` line that task adds is one more line, and rc 4 is not rc 0.

**Which existing cases change meaning** (all 80 still pass):

| Case | Before | Under C |
|---|---|---|
| "rc 0 with a NOT RUN: line is NOT MET" | the word `not run` is refused | a line stands beside the tally |
| "r2 Codex — a SKIP line is NOT MET…", second half | the word `skip` is refused | the same |
| "r3 N1 — a [FAIL] line above a full, correct tally…" | the word `[fail]` is the only reason | the extra line is the only reason |
| "r3 N1 — a traceback above a full, correct tally…" | the word `traceback` is the only reason | the same |
| "r3 N2 — the refusals are case-insensitive…" | letter case does not matter | **letter case is no longer a concept.** The four inputs are four extra lines. The name is now false |
| "rc 0 with a [FAIL] line or a traceback is NOT MET" | refused by the word, and by the missing tally | refused by the missing tally only (it already could not fail for its word: r3 N1) |

**What it costs:**

- **A new contract on the server.** "A passing `--self-test` prints its tally and nothing else" is true today
  **[M]** and nothing states it. Under C a harmless added print turns this target NOT MET. The reason quotes the
  line, so the repair is one look. This is a structural choice, not a transitional one.
- **stderr counts.** A warning on stderr is a second line. Splitting the streams would let a traceback on stderr
  pass with rc 0, which the plan's row refuses, so the prototype keeps them merged.
- **It still cannot see a case that passes without doing its work.** No rule that reads output can. That belongs
  to the review of plan Task 9, where the cases themselves change.

### (D) A new line from the server

Not needed. Spec §8 Q8-A already fixes the structured signal: "rc 0 keeps meaning every case ran and passed", and
plan Task 8 gives a suite with unrun cases rc 4. The tally carries passed and total. D would add a format, and the
rule reading it would still be C's.

### Candidates I looked for and did not take

- **Borrow `check-plan-code.SUMMARY_LINE` instead of `PASS_LINE_RE` [I].** `SUMMARY_LINE` (`check-plan-code.py:1105`)
  is the pattern the mutation harness reads a tally with, so `PASS_LINE_RE` is a second reader of one format. But
  `SUMMARY_LINE` also accepts `N of M` and `N cases, P passed, F failed`, and each borrowed name owes its own
  missing-name check, which is r3 N3's class. Not built, and not part of the row.
- **Judge stdout only.** See *stderr counts* above.

## 4. Tried, and failed, to find a live defect

- **A false MET today [M]:** the target is NOT MET in a wave-1 tree at the head and under every prototype.
- **A false NOT MET today [M]:** the only passing output that exists, the full tree's, is one line with none of
  the four words in it.
- **A print site that could add a line [M]:** the suite body has three, and two of them lower the tally.

## 5. Decided this slice and not written down

- **The declared count is read from the TREE's copy of the script**, and `check-selftest-counts.py` proves that
  declaration only in this repository. The two agree because `_copy` copies the file byte for byte **[I]**. The
  rule's docstring says the pin is "the one this repository proves" and does not say why that carries to the tree.
- **The server's tally line has two readers** (`check-plan-code.SUMMARY_LINE` and `PASS_LINE_RE`), and its
  `[FAIL]` line has a comment calling its shape a contract (`explainer-serve.py:6155-6163`). The tally line has no
  such comment. The fold of the backlog row should add one at `:6168`.

## 6. For the coordinator

### Before PR #664 merges: nothing

- The target is NOT MET today for reasons no candidate changes **[M]**, and it is not in `--require` until plan
  Task 9.
- Round 4 is past the round cap, and r4 N2 is a NIT. A fold now would be an unreviewed change after the last
  review round.
- Neither kind of error at the head is reachable on the output the real server produces today **[M]**.

**The observation that would reverse this:** a wave-1 tree in which the real suite passes. From that commit on,
the rule's fine print decides a required CI target. `probe_w1.py` prints the rc and the lines.

### To the backlog: one row

The next free number is **765** **[M]** (the highest row in `docs/backlog.md` at the head is 764). Proposed text:

> **`check-explain-wave1.py` decides "every server case ran" by searching the suite's output for four words** —
> filed 2026-11-30 from the Phase 6 review of PR #664 (explain wave 1 Task 1), which THRASHING armed
> (`docs/reviews/coordinator/architecture-review-2026-11-30-w1t1-suite-target.md`). `SUITE_REFUSED` holds
> `not run`, `skip`, `[fail]` and `traceback`, matched as substrings in any letter case. Three review rounds each
> added or tuned a word. On the review's corpus the rule reads 11 of 20 "a case did not run" lines as MET
> (`OMITTED:`, `XFAIL`, `FAIL:` among them) and refuses 6 of 8 harmless lines with a reason that names a word.
> No target is wrong today: the suite exits 1 in a wave-1 tree. **Do, before plan Task 9 adds
> `server-suite-wave1-only` to CI's `--require`:** delete `SUITE_REFUSED` and the word search. Make `PASS_LINE_RE`
> `(?:self-test: )?(\d+)/(\d+) (?:self-test cases )?passed` and use `fullmatch` on the last non-blank line. Refuse
> any non-blank line before the tally, and quote the first one in the reason. Keep rc 0, passed equal to total
> and above 0, and the declared-count pin as they are. A prototype is in the review (§3 C): self-test 80/80 with
> no case edited. Say at `explainer-serve.py`'s tally print that a passing run prints that line and nothing else,
> and that this target reads it. **FAILS IF:** any output other than exactly one non-blank tally line reads MET;
> or the tally alone, equal to the declared count with rc 0, reads NOT MET; or a NOT MET reason for an extra line
> does not quote that line. ⟦kind: defect⟧ | `scripts/check-explain-wave1.py`,
> `scripts/mutations/check-explain-wave1.json`, `scripts/explainer-serve.py` | S

### The fold brief, for whoever takes the row

- **The fix:** as the row's *Do*. `protoC.diff` is a working start, not a reviewed change.
- **Cases**, each through `wave1_suite_rule` with rc 0 and a 343 declaration unless said:

| Case | Input | Expected |
|---|---|---|
| the tally alone, both spellings | `self-test: 343/343 passed`; `343/343 self-test cases passed` | MET, MET |
| a line nobody listed | `OMITTED: a case` above the tally | NOT MET, and the reason holds `OMITTED: a case` |
| a harmless line | `skipping the cache warm-up` above the tally | NOT MET, and the reason holds that line, not the word `skip` alone |
| text before the tally on its own line | `anything 343/343 passed` | NOT MET (the head reads MET) |
| blank lines | the tally followed by two newlines | MET |
| the real server | `fetch_suite` over the stand-in, unchanged | as today |

- **Rename, do not delete,** the five cases in §3's table whose meaning changed. Replace the r3 N2 case with the
  "line nobody listed" case: its name is false once letter case is gone.
- **Mutations.** Remove four entries: the SKIP refusal, the `[FAIL]` refusal, the traceback refusal and
  case-sensitive matching. Re-bind three to the new return line: the tally, the pin, and the `0/0` pair. Add two:
  the extra-line clause removed (five cases go red **[M]**), and `fullmatch` put back to `search` (the "text
  before the tally" case goes red; at 80 cases nothing does **[M]**). That is 18 → 16. Update the pinned mutation
  count, the script's declared case count and its `scripts/sweep-costs.json` row to match.

### Disposition of the fold-caused findings

| Finding | Disposition |
|---|---|
| r3 N2 | Fixed in round 3. **The redesign removes the mechanism it patched** (backlog #765). |
| r3 N3 | Fixed in round 3, and stays fixed. It is the borrow's branch, not the word list's. No redesign removes it. |
| r4 N2 | **Filed, backlog #765.** The redesign removes it. No patch to the word `skip`. |

### Thrashing or prose floor

Thrashing, of the mechanism kind, in the word list only. r3 N2 and r4 N2 both dissolve under (C), and so does the
per-word coverage finding r3 N1. The tally (r1 C1) and the declared-count pin (r2 C1) are right and stay. r3 N3 is
branch coverage of the borrow and stays a fix.
