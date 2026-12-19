# Architecture review (Phase 6, narrow) — the plan task-order checker (`task-order-gate`, PR #778)

**Verdict: the thrashing was REAL in rounds 2 and 3 and the round-3 retreat ended it; round 4's finding is NOT a
third link of that chain. The PR is safe to merge as it stands. One backlog row is filed (backlog #1007); nothing
changes in `scripts/` in this PR.**

**Subject:** component `task-order-gate` on branch `explain-w2-t6` at `9d1b28ca6`: `scripts/check-plan-task-order.py`
(`_TASK_HEAD`, `task_key`, `task_label`, `parse_plan`, `forward_refs`, `check`), 360 lines, and its diff from
`origin/master`, which is only the lettered-task parse.

**Armed by:** `check-merge-ready.py --pr 778` HOLDs: *thrashing armed: explain-wave2-plan-amend1's component
'task-order-gate' carried fix-induced findings in both r3 and r4*. `check-review-decision.py --subject
explain-wave2-plan-amend1` ranks `task-order-gate > vocab-move > case-3-7-split > plan-note` (re-run here).

**Read first:** `docs/dev-process.md` → *Phases*; `docs/review-method.md` → *The arming condition — full account*;
`CONTEXT.md` and `docs/adr/` 0001–0016 (a search for the checker, forward references and the plan gate finds no
term and no decision that governs this script; none is re-litigated); the four coordinator documents
`explain-wave2-plan-amend1-r{1,2,3,4}-coordinator.md` and the halves they cite.

**Tagging:** **[M]** = measured in this review by running it. **[I]** = inferred from reading. The measurements
loaded two copies of the checker into one process (`git show origin/master:scripts/check-plan-task-order.py` and the
working tree's), both with `ROOT` set to this worktree, so both saw the same repository exports. The scratch scripts
are not kept; each measurement below states its corpus so it can be re-run. No file under `scripts/` was changed.

---

## 1. Thrashing, or a parser at its prose floor? — per finding

| | R2-CX-M1 (Medium) | R3-CL-L1 (Low) | R4-CX-M1 (Medium) |
|---|---|---|---|
| What | a file-shaped span that is also a dotted symbol hid a forward reference | a tracked file's name skipped on the Produces side made a false forward reference | two headings with one task key merge, which can hide a forward reference |
| Mechanism | the bare-file-name skip (`_FILE_NAME`) | the same skip, narrowed to tracked files (`known_files`) | `parse_plan`'s `setdefault(num, set())` on a repeated key |
| Written by | the round-1 fold | the round-2 fold | **`origin/master`**; the round-1 fold made a lettered key reach it |
| Caused by the PREVIOUS round's fix? | Yes (round 1's) | Yes (round 2's) | **No.** Round 3's fix was a deletion; nothing it wrote is involved |
| Did it re-open the fix before it? | Yes: the skip was rewritten | Yes: the rewritten skip was the defect | No: the lettered parse stands unchanged since round 1 |
| Exists at this head? | No, the skip is deleted | No, the skip is deleted | Yes, filed as backlog #1006 |

- **Rounds 2 and 3 are the textbook shape.** [M, from the round documents and the diff] One mechanism was written
  in round 1, rewritten in round 2 and was the defect again in round 3. Each fix made the next finding. The retreat
  was the right answer: at this head `git diff origin/master...HEAD -- scripts/check-plan-task-order.py` contains no
  `_FILE_NAME`, `repo_file_names` or `known_files`, and the self-test prints `23/23`.
- **Round 4 is a different chain, one step long.** [M] The merge on a repeated key is master's own line. Master
  merges two `### Task 5:` headings in the same way (a plan with the consume under the first and the produce under
  the second passes on master and on this head). The round-1 fold did not write the merge; it widened the set of
  headings that become keys, so a repeated `### Task 5b:` now reaches it. The round-4 document records
  `fix_induced: true` and says "a shape that fold opened", which is honest about round 1 and is not "caused by the
  previous round's fix". The counter cannot tell the two apart, because it reads a boolean per round.
- **So the gate's sentence "fix-induced findings in both r3 and r4" is true of the record and is not thrashing.**
  This is the same false positive the review of 2026-12-14 (`since-route`) found: one component label over two
  mechanisms. The difference here is that the first chain WAS thrashing, and it was answered a round earlier.
- **Is round 4's finding the prose floor?** Not quite. A prose floor is a finding that more rounds keep producing
  in new words with no end. This one is a missing input check with a clear end (section 2). It is a parser that
  trusts its headings, and that class is finite.

## 2. Can a redesign remove the class?

**Yes, and it is small: the checker never validates the headings it reads.** `parse_plan` splits on one regular
expression and takes whatever comes out. Three shapes follow from that, and backlog #1006 names only the first.

| Shape | What the checker does today | Measured at this head [M] |
|---|---|---|
| A repeated task key (backlog #1006) | merges both headings' interfaces under one key | 0 of 111 plans have one. In 20,000 generated plans with repeats, 241 had a real forward reference the checker passed, and master refused 47 of those |
| A heading that looks like a task and does not match | silently part of the task above it; read only if that task has no Interfaces block | seven spellings tried (`5B`, `5.1`, `5ab`, `5b —`, `## Task 5b:`, `Task 5 b:`, two spaces): the lettered task's consume is charged to Task 5 in all seven. In the corpus, `2026-09-04-banner-guard-inverse.md` has `#### Task 3a —` and `#### Task 3b —` and still parses |
| Keys out of document order | orders by key, never by position, and says nothing | 1 of the 45 plans that parse: `2026-12-18-goal-tree-true-status.md` puts `### Task 9:` between Task 5 and Task 6 |

- **The redesign:** `parse_plan` first builds a list of headings, one entry per line that names a task, each with
  its key and its line number. A repeated key, a task-like heading with no key, or (if the owner wants it) a key out
  of order is CANNOT RUN (rc 2) naming the lines. Only then are interfaces read, one task per entry. That replaces
  "match and hope" with "account for every heading", which is the structure the question asked about.
- **The fix is a hypothesis until it is run on the corpus, and the naive form is wrong.** [M] "Any heading that
  begins with `Task`" is not a task heading: five of the 45 plans that parse have one that does not match, and four
  are prose (`## Task ordering & review gates`, `## Task list (12), …` in the slice A plan that CI reads,
  `## Task ordering and why`, `# Task 11's premises …`). A rule that refuses those turns CI red on master's default
  plan. The rule has to be narrower (a heading whose text is `Task` and then a digit), and even that still catches
  `# Task 11's premises`. The out-of-order rule would refuse a plan that is in flight today.
- **In scope for this PR? No. File it.** Three reasons. (1) The review loop is at the round cap and round 4 is
  CONVERGED; a new mechanism in the checker is a non-trivial fix on a tree no round has seen, in the one component
  that has already thrashed. (2) The corpus numbers above say the design needs a decision (which headings count,
  whether order is refused) before it needs code. (3) Nothing reads the exposed shape: CI runs the checker with no
  arguments (`.github/workflows/ci.yml:778`), which reads the slice A plan only, and that plan has no lettered or
  repeated heading.

## 3. Is the PR safe to merge? — the checker on master and on this head

**Corpus: all 111 files in `docs/superpowers/plans/` at `9d1b28ca6`, each run through both copies.** [M]

| Copy | rc 0 | rc 1 | rc 2 | Forward references |
|---|---|---|---|---|
| `origin/master` | 43 | 2 | 66 | 3 |
| this head | 42 | 3 | 66 | 4 |

- **One plan differs, and it moved toward refusal:** `2026-12-12-explainer-subject-backlinks.md`, rc 0 → 1, with
  `Task 1 consumes 'page_markup', produced only by Task 2b`. No plan that master refuses is passed by this head, and
  every forward reference master reports is reported unchanged. The rc 2s are the same 66 plans (no Interfaces
  block). This agrees with the round-3 document's table.
- **That one new refusal is a false positive, and it is known.** Task 1 writes "(all in `page_markup.py`)", a file
  name, and `identifiers_in` reads `page_markup` from it. Master has the same reading; it was silent only because it
  folded Task 2b into Task 2. The plan is done and no gate reads it. This is the finding the deleted skip was for.
- **"This head never passes what master refuses" is FALSE in general, and I tried to refute the weaker claim that
  it never hides a real one.** [M] In 20,000 generated plans with lettered tasks and NO repeated key (2 to 5
  numbered tasks, up to two lettered ones each, four symbols, well-formed blocks), master refused 171 that this head
  passes. In all 171 an independent oracle, built from the generator's own task list and never from the parser,
  finds no forward reference: master's refusal was false, because it could not read a Produces inside a lettered
  task. On that same set this head agreed with the oracle 20,000 times of 20,000, and master missed a real forward
  reference 4,621 times. Bound: 0 misses in 20,000 is a measurement over generated shapes, not a proof.
- **With a repeated key the claim fails for real** (section 2, first row): that is backlog #1006, it needs an author
  to write the same heading twice, and no plan in the repository does.
- CI's own invocation at this head: `11 tasks produce, 12 consume — ✅ no forward references`, rc 0. [M]

**What would make this section FAIL:** a plan in `docs/superpowers/plans/` whose rc is 1 on master and 0 on this
head, or a forward reference master prints that this head does not. Neither exists in the 111.

## 4. What did this branch decide that is not written down?

1. **A known false positive was accepted in exchange for ending the thrash.** The round-3 document says so; the
   checker's docstring does not. The next author of a plan with a lettered task and a bare file name will meet it at
   the Post-Plan Gate with no pointer. Backlog #1007 carries it.
2. **The task order is the KEY order, not the document order.** Nothing states it, and one live plan relies on it.
3. **Round 1 chose to teach the checker lettered headings instead of renumbering the plan.** That is recorded, with
   its reason. What is not recorded is its price: every later finding in this component descends from that choice.

---

## Findings

| # | Severity | Finding | Where it goes |
|---|---|---|---|
| F1 | — | The thrashing signal: real for rounds 2 and 3 (one mechanism rewritten twice) and ended by the retreat; round 4's finding is master's merge reached by a new key shape, not caused by round 3's fix | **this PR** (this record only) |
| F2 | Medium | `parse_plan` does not validate headings: a repeated key merges (backlog #1006), a task-like heading that does not match is silently part of the task above, and key order is never compared with document order. Fix to try: a heading list that accounts for every task heading and refuses ambiguity, run on the 111 plans first, since the naive rule refuses four prose headings | **filed as backlog #1007**, which backlog #1006 rides with |
| F3 | Low | The bare-file-name false positive (`page_markup.py` read as the symbol `page_markup`) is back after the retreat, in one done plan, and is written only in a review document | **filed in backlog #1007** (its second part: say it in the docstring, or key the skip on a rule that was measured first) |
| F4 | Info | "This head is at least as strict as master" is false as stated: it passes 171 of 20,000 generated plans that master refuses, every one a false refusal by master. The round documents' corpus table is right; the general sentence should not be reused | **this PR** (this record only) |

**Nothing here blocks the merge.** The diff that merges is the lettered-task parse, which no fix-induced finding
touched after round 1, and on every plan in the repository it refuses everything master refuses.
