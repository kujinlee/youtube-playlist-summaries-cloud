Reviewed head: 56384e445c86dc3ab21e70d1077b9d7f67688e6f
# Review — explain-wave2-plan-amend1 r3 (claude)

Subject: `origin/master..56384e445` on branch `explain-w2-t6`. This is the plan amendment (Tasks 5b, 5c, 6, 7 of
`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`) plus the two checker fixes
(`scripts/check-plan-task-order.py`, `scripts/check-plan-progress.py`). Round 3 has one half, Claude. Codex
reviewed round 2.

## What was run (each line is what it printed)

- `check-plan-task-order.py --self-test` printed 25/25. `check-plan-progress.py --self-test` printed 63/63.
- **The new case red on b6a51b404's clause, checked in a copy OUTSIDE the repo** (scratchpad, with `fixture_git.py`
  copied beside it):
  - head's file printed `25/25`.
  - head's file with line 74 set back to `if _FILE_NAME.fullmatch(span):` printed `24/25`. The one FAIL was "a
    file-shaped span no tracked file is named after is still a symbol: its forward reference is reported".
  - b6a51b404's own file printed `24/24`.
- **The corpus, 111 plans under `docs/superpowers/plans/`.** Three versions of the parser were loaded side by side:
  origin/master, b6a51b404 and head, with head's `known_files` taken from `git ls-files` in this worktree.
  - Head skips 16 distinct span texts that origin/master reads as symbols: `backlog_status.py` ×31,
    `expected_mutations.py` ×13, `page_markup.py` ×7, `AGENTS.md`, `CONTEXT.md`, `ask_answerer.py`, `CLAUDE.md`,
    `backlog_status.json`, `Header.tsx`, `NewPlaylistModal.tsx`, `m4_catalog.py`, `suite_stop.py`, `fixture_git.py`,
    `mkt_seed_repo.py`, `page_chrome.py`, `transcript_browser.py`.
  - In 5 (plan, span) pairs the skipped stem is also a parsed interface symbol in the same plan.
  - **0 plans** report different forward references under origin/master and head. That matches the commit
    message's claim.
- **Basename collisions.** Tracked basenames that appear more than once AND that origin/master would read as a
  symbol (they contain `_` or a capital): only `SKILL.md`, `README.md` and `CLAUDE.md`. No code module's basename
  collides today.
- **CANNOT RUN propagates.** I loaded the script from a directory that is not a git repository, so `ROOT` pointed
  outside any repo. `git ls-files` exits non-zero with empty stdout. The script printed "CANNOT RUN: git ls-files
  listed no file. TREAT THIS AS NOT RUN." and exited 2, which is a failure, not a pass.
- **From another working directory** (`cd /`), the default run and a run over the amended plan plus the
  subject-backlinks plan both printed ✅ with rc 0. `cwd=ROOT` makes the git call independent of the caller's
  directory.
- **In CI**, `ci.yml:777-778` runs only the default plan. Two facts make `git ls-files` safe there:
  - It reads the index, so a shallow `actions/checkout` still lists every tracked file.
  - `repo_exports` already relies on `git grep` in the same job.
  - I found no CI-specific failure mode.
- **Writes through the old module that the plan's search could miss.** I grepped `scripts/` for `setattr(`,
  `patch.object`, `patch(`, `monkeypatch` and `__dict__[` aimed at `backlog_status`/`_BS` names. The result was
  none, so contract (c)'s claim "no file assigns through the old name today" holds beyond the `<alias>.<NAME> =`
  search it was measured with.
- **Prices.** The cuts E–I row is 3.0+1.0+1.0+1.5+2.0+1.5+1.0+2.0+2.0+1.0 = 16.0 h. Before the amendment it was
  12.0 h, and 16.0 − 3.0 − 1.0 = 12.0. Both sums are consistent.

## Findings

### M1 — MEDIUM: Task 5b's behaviour 8 mutations need new cases in the generator's and `check-docs.py`'s suites, but behaviour 11 and Task 5c's 284 → 285 say those counts do not move

**Where.**
- The plan, Task 5b (line numbers are those of the plan at head):
  - *Mutations* (`:647`) puts "*the reader imports the old module again* → behaviour 8" in `gen-backlog-page.json`
    AND `check-docs.json`.
  - Behaviour 11 (`:632`) reads "generator and `check-docs.py` unchanged".
- Task 5c, behaviour 4 (`:706`), reads "generator up by one, 284 to 285 (284 at `d7f7e3f05`)".
- The plan itself (`:566`) states that a manifest's mutations run against that script's own suite. Every entry of
  `scripts/mutations/*.json` carries only `file/edits/expect`, so there is no way to name another suite.

**Why the counts cannot hold.**
- A `check-docs.json` mutation must be killed by a case in `check-docs.py`'s own suite (21 cases today).
- After 5b, re-importing `backlog_status` in `check-docs.py` is functionally invisible. `check-docs.py:43` only
  reads `_BS.*` (no rebinding found), and contract (b) forwards every read.
- So the only case that can kill that mutation is a NEW text case ("no `backlog_status` substring") in
  `check-docs.py`'s suite. That makes the count 21 → 22, not "unchanged".
- The generator is the same: either a new case (284 → 285 in 5b, so 5c then goes 285 → 286, not 284 → 285), or an
  existing case that the mutation happens to break. The second is possible only through the 4b `__setattr__`
  refusal raised by the generator's rebinding cases, and then behaviour 8 is not the case named in `expect`.

**Failure scenario.** A worker builds 5b literally: it writes case 8 and adds the two mutations.
- If case 8 lives in `backlog_status.py`'s suite, `check-plan-code.py --mutate` reports both mutations as
  surviving.
- If case 8 lives in the two readers' suites, behaviour 11 is violated and Task 5c's pinned "284 to 285" is wrong
  by one. `check-selftest-counts.py` reds on whichever docstring count was written from the plan.

**Fix.** Say where behaviour 8's case lives (one case in each reader's suite) and state the counts:
- Task 5b: generator 284 → 285, `check-docs.py` 21 → 22.
- Task 5c: 285 → 286.

This is the unfixed sibling of R1-CX-M3, which fixed the same miscount for 5c only. It is not a BLOCKER: it is
caught at build time, loudly.

### L1 — LOW: the tracked-file skip, measured to change nothing on 111 plans, has two constructible divergences from origin/master, and the comment states only one

**Where.** `scripts/check-plan-task-order.py:74`, and the bound comment at `:52-56`.

**Constructed and run in a scratch copy**, with `known_files = {page_markup.py, Header.tsx}`:
- **(a) Silenced — the stated bound.** Task 1 consumes `` `Header.tsx` ``, meaning the symbol, and Task 2
  produces `` `Header` ``. origin/master reports "Task 1 consumes `Header`, produced only by Task 2"; head reports
  nothing. This is the bound the comment names. It needs the plan to use a tracked basename as a symbol. Today only
  `SKILL.md`/`README.md`/`CLAUDE.md` are duplicated basenames that master would read as symbols, and the corpus
  has 0 instances.
- **(b) A NEW false positive — not stated.** The skip applies on the Produces side too. Task 1 produces
  `` `page_markup.py` `` (skipped), Task 2 consumes `` `page_markup.link_html(x)` ``, and Task 3 produces
  `` `page_markup` ``. origin/master reports nothing, because Task 1 is an earlier owner. Head reports
  "FORWARD REFERENCE: Task 2 consumes `page_markup`, produced only by Task 3", because the earlier producer
  vanished. The comment claims "A name that is not yet a file is read exactly as before". That is true, but the
  converse (a name that IS a file reads differently on the Produces side, in either direction) is not stated.
  The failure is a loud red, not silence, and occurs 0 times in the corpus.

**Fix.** Add (b) to the bound comment, or apply the skip on the Consumes side only. Filing it is acceptable.

### L2 — LOW: the amendment note's status line is stale

**Where.** The plan, `:12-14`, reads "Round 1 reviewed (both halves) and folded 2026-12-19 … round 2 owed." Round 2
ran (Codex, `docs/reviews/codex/explain-wave2-plan-amend1-r2-codex.md`) and was folded in 56384e445, which did not
touch the plan.

**Scenario.** A reader of the plan, or of the goal tree that quotes it, believes round 2 has not run. Update it at
the next fold.

## Not found

- **check-plan-progress.** No other scripts parse task headings as digits only in a way that feeds these gates
  (`begin-plan.py` writes its own `### Task {i}:`).
- **Task 5b's contract.** Contract (a)–(e) is internally consistent on the points I checked. The from-imports
  that (d) allows write module globals directly, so the `__setattr__` refusal does not block them provided the
  class swap comes after them. Behaviour 3's "none of the five in `vars(backlog_status)`" agrees with (a).
  ⚠ Not stated: the class swap must be the last module-level statement, after every from-import. This is
  implied, not a finding.
- **Task 6's `--expect` set** of eight components matches the simulated last row of the note's table.

VERDICT: NOT CONVERGED
