Reviewed head: f9e81439b84585c0d4762e2a8480ad763570d559

# Explain-plugin wave 3, the checkers spec — round 1, Claude half

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md` ("the spec" below). Companion:
`2026-12-24-explain-plugin-wave-3-design.md`. Kinds: (a) an untrue sentence about present behaviour outside §3; (b) a
facts row that does not reproduce; (c) something else.

**Facts rows.** 27 of 27 ran; none was skipped. 26 gave the pasted output. The other, F7, gave the same exit codes and
one different number (CL-3).

## Findings

### CL-1 — MAJOR — (a) — §1, C2, "Before": the list of red rows is wrong

- **Text:** "Before: the table's "Today" column. Red: the rows with neither file and a fault in the tree."
- **Input:** the rows of Q2's table compared with column A, which is what C2 checks.
- **What happens:**
  - *Neither file; a sound tree* is also red: exit 2 today [F19], exit 0 in column A. The sentence leaves it out.
  - *Neither file; a `state:` value outside the grammar, or a node with no `for:` line* is counted as red, but the table
    says NOT RUN and no row shows it. §1 promises that "a part no row ran says NOT RUN". I ran both: exit 2, naming the
    threads file. So they are red, but the spec has no row that says so.
  - *Neither file; a well-formed `done:` line* is not red (2 today [F56], 2 in column A). The sentence does not say
    whether it counts as "a fault in the tree".
- **Should happen:** name the red rows: the sound tree, F20, F21, F22, and the two unrun situations once they have rows.
- **Weight:** MAJOR by the brief's definition. The practical harm is small: a planner taking the red set from this
  sentence would write one red case too few, and C1 (a) covers that situation anyway.

### CL-2 — MAJOR — (c) — §1, C3: a suite that skips every case meets all four observations

- **Input:** a suite changed so that it runs nothing in the world, with every one of its case names on the instrument's
  list; for example `check-features.py` with 132 names listed and 132 `NOT RUN` lines.
- **What happens:** (a) the names printed equal the list: true. (b) 0 ran plus 132 NOT RUN equals 132, and "every case
  that ran passed" is true of none: true. (c) exit 4, no traceback, names match the count: true. (d) is about the
  mutation lists here: still true. The item passes, and cut N's promise ("each suite builds its own fixtures") is absent.
- **Why the prose does not stop it:** "Only a case whose point is one of this repository's real files may be on that
  list" is not a lettered observation, and §1 says an item fails if a *lettered* observation is false. Risk 3 rests on
  this same sentence.
- **Should happen:** a lettered observation that fails on it, such as a bound on each list or named cases that must run.
- **Evidence:** read `suites_fresh_rule` in `scripts/check-explain-waves.py`. Its exit-4 rule [F50] compares only the
  names with the count. Wave 2 met the same gap with a separate table, `MUST_RUN`, holding exact names of cases that must
  have an `ok` line. C3 (c) carries over the exit-4 rule and does not mention that table.

### CL-3 — MINOR — (b) — §3, F7: the number of anchor headers differs by one

- **Input:** F7's command at the reviewed head.
- **What happens:** the line reads `anchors: 90 headers`; the row pastes 89. Both checkers still exit 0.
- **Likely cause (inferred; I did not run it at `8f77bff09`):** the commit that split the spec added one anchored
  document. No file in `scripts/`, `.claude/`, `.github/` or `docs/marketplace/` changed between that commit and the head.
- **Should happen:** the row is re-run, or the count is marked as one that moves. Every new spec or plan moves it, so
  §2's re-run after the page merges will hit it again.
- **Weight:** the letter of the brief makes any row that does not reproduce MAJOR. I grade it MINOR because what the row
  is cited for (exit 0, in C4 and Q1) does reproduce.

### CL-4 — MINOR — (c) — §5, Q2, option B: two empty files do not give the stated outcomes

- **Input 1:** neither file at first, a well-formed `done:` line, then an *empty* `docs/goal-threads.md` and a valid
  answers file. **Result:** exit 2, "holds no `## GOAL` heading, so a parse of it found nothing". A threads file of prose
  only gives the same. The cell says "then exit 1 until the threads file records the request".
- **Input 2:** a sound tree with a zero-byte `docs/goal-tree-answers.json`. **Result:** exit 2, not JSON. The first
  cell says "After the person copies both, exit 0".
- **Should happen:** the option says what the two shipped files hold (at least `{"answers": []}`), and the `done:` cell
  says exit 2 until the threads file has a goal heading. The owner would otherwise see B as slightly better than it is.
  The recommendation, A, is unaffected.

### CL-5 — MINOR — (c) — §1, C2: the rule for turning the table into runs does not fit three of its rows

- "One run … in a fresh copy of the world" for "each situation named in a row" cannot be done for the last row, which is
  about this repository. Its column A also holds two outcomes, one of them a CI step's.
- "A row that names two situations is two runs" does not cover the row *both files, and one of the five faults above, or
  a `done:` line the threads file does not record*, which names six.
- The output is checked "where the cell says "naming"". Column A says "As today" for every row that has a goal-tree
  file, so read literally, no name is checked on the rows where "loosened nothing else" matters most.
- **Should happen:** exclude the last row (C4 (c) covers it), say one run per situation, and read "As today" as including
  the name in the "Today" cell.

### CL-6 — MINOR — (c) — §2, Staging: the order contradicts itself about cut L

- The order is "the red cases; L; N; …". The red cases wait for the page's build. The spec's plan is also written only
  after that build merges, with a FAILS IF. Yet "Cut L's code may be built beside the page", that is, before its red
  cases and before any plan exists.
- **Should happen:** either L waits too, or the spec says L is built early under its own red cases in
  `check-features.py`'s suite, and what plan covers it.

### CL-7 — MINOR — (c) — §1, C3 (d): it is declared a case of the wave instrument, which has no mutation run

- §1 says each item is "a named case of the wave instrument (`--wave 3`)". Searching `scripts/check-explain-waves.py`
  for `--mutate`, `sweep` and `plan-code` finds comments, one borrowed function and a file list, and no sweep.
- Putting one there means running 199 mutations [F44]. From `scripts/sweep-costs.json` I estimate about 620 s (not
  measured), over the 600 s local budget in `check-plan-code.py`. No part of §2 prices it.
- A person can observe (d) through the existing CI sweep.
- **Should happen:** (d) names that sweep as where it is observed, and is exempt from "a named case of the instrument".

### CL-8 — MINOR — (c) — "In plain words", Files column: the mutation pin file is not named

- `scripts/mutations/expected_mutations.py` pins `"scripts/check-features.py": 81`, and `pin_drift` in
  `check-plan-code.py` fails on any difference in either direction. If cut L or N adds or removes a mutation, this file
  must change in the same commit. The cuts name only the scripts, "its mutation list" and one CI step.
- The gate is loud and needs no owner decision, so this is not MAJOR.
- **Should happen:** the Files column names the pin file.

### CL-9 — MINOR — (c) — §5, Q5b, option A: a promise no done item checks

- "Nothing is written outside the suite's own scratch folder" appears in the outcome the owner approves. No observation
  of C3 or C4 looks for a written file, so a suite that leaves a file in the new project would pass.
- **Should happen:** a lettered observation (the world's file list and its `HOME` are the same before and after each
  suite), or the promise is dropped. The suites as they are today left nothing new in my worlds.

## Held

- **Facts.** 26 of 27 rows as pasted, including F6 (all five suites exit 0: 80, 132, 38, 343 and 323 cases), F31 to F33
  (exit 1 with the pasted failures) and F44 (101, 81 and 17, which equal the parsed list lengths).
- **Q2 option A loosens only the neither-file case.** In `check-features.py`, `main` is the only runtime reader of
  either file, through `done_problems`, `thread_name_problems` and `answer_key_problems`. One file alone, or an
  unreadable one, still reaches a refusal.
- **Callers that depend on its exit code.** Found by searching workflows, hooks, scripts, skills, the marketplace folder
  and `package.json`: two steps in `.github/workflows/ci.yml` (`:659` plain, `:661` self-test) and `fetch_epic` in
  `check-explain-waves.py`. Each runs over this repository's tree, where both files are tracked. Other scripts load only
  its functions.
- **C4 (c)** is needed: no CI step or hook checks today that the two files exist.
- **F64.** In the world only `check-features.py` names the goal-tree files.
- **Done items.** C1 (a), (b) and C4 (a) to (d) each have an observation a person can make and that can fail.
- **Q1 and Q5b.** Each "Today" cell matches its rows. I found no missing situation that would change either
  recommendation.
- **The two documents.** The page spec's hours for this spec (6.5) agree, and I found no conflict between C4 and the
  page's items P6 and P7.
- **Hours.** 1.5 + 3.5 = 5.0; 0.5 + 5.0 + 1.0 = 6.5; + 12.0 = 18.5; 17.5 + 1.0 = 18.5. The option totals 9.5, 6.0, 5.0
  and 3.0 also add up.

## Not checked

- The facts rows at `8f77bff09` itself; I ran them at the reviewed head.
- C3 (d): no mutation was run, as the brief requires. The 620 s in CL-7 is an estimate.
- `check-explain-waves.py --wave N --run` and `--acceptance`: not run, as the brief requires. Statements about the
  instrument come from reading it.
- Whether 1.5 h and 3.5 h are realistic; only the sums were checked.
- The companion's own facts output and its §4 to §6, which I did not read in full.

VERDICT: NOT CONVERGED
