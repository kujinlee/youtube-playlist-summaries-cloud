# Architecture review (Phase 6) — reading "which tasks of a plan have merged" from pull-request subjects (backlog #999, slice C; branch `build-999-plan-progress`)

Convened 2026-12-24 because `python3 scripts/check-review-decision.py --subject build-999` answers
`ARCHITECTURE_REVIEW — thrashing: 'plan-landed' carried fix-induced findings in r3 and r4`.
Subject: the worktree at `c3928c463`, slice `git diff 7bdadbe85..HEAD` (34 files, 3,000 lines added, 50 removed).
Nothing in the repository was edited except this file. Every measurement ran from a scratch folder with a
temporary `HOME`, read-only against the worktree and against `origin/master` at `122b38170`.

No ADR is reopened. ADR-0010 and ADR-0016 are the two that touch plans, and neither speaks of landing.
`CONTEXT.md` has no term for a landing phrase, for "named", or for `lands-as`
(`grep -n -i "lands-as\|landed\|tasks-from\|named by" CONTEXT.md` prints nothing).

## Summary — one recommendation

**KEEP, with one named small change.** Finish slice C with its bounds as written. Make the fix of backlog #1036
(the two round 4 findings, already filed) a **one-pass reader inside `tasks_named`**, not two more pattern
patches. Then stop hunting the grammar.

| Part | Verdict | One line |
|---|---|---|
| The source: merged subjects | **KEEP** | It is the only record that exists for past merges. The hand record is wrong for 13 of 14 tasks. A declared trailer would read 0 of the past merges. |
| The grammar inside `tasks_named` | **KEEP with a small change** | Four text rewrites run in a row, and each later one reads what an earlier one left. A one-pass reader of about 40 lines gives the same answer on all 1,992 master subjects and all 25 suite cases, and removes three finding shapes. |
| Phrase identity, declaration reading, corpus reach | **KEEP** | Nine round 1 and round 2 findings. None came back in rounds 3 or 4. |
| The real limit | **not a grammar problem** | 2 of the 4 tasks the reader calls "not named" have in fact merged. Their subjects name no task. No grammar can read what was not written. |

The one test from `docs/review-method.md` (*can a redesign remove it?*) answers **no** for the source, **yes,
cheaply, for part** of the grammar, and **no** for the rest.

## Is this thrashing?

By the script's proxy, yes. By the method's own words, only in part.

- Round 3's fold changed wording only (`build-999-r3-coordinator.md`). Round 4's two findings come from round
  **2**'s date rule, not from round 3's fold. The round 4 ruling says so and calls the result a prose floor.
- Round 3 finding CL3-1 is a sentence about the date bound. Round 3 finding CL3-2 is a pin's reason text.
- So in four rounds there is **one** code finding caused by an earlier fix: CX4-1 (`Tasks 12026-12-23` names
  task 1). CX4-2 (a range end of thousands of digits raises) was in the code since round 1.

Counts by class, from the four coordinator rulings (16 findings in all):

| Class | Findings | Came back after its fix? |
|---|---|---|
| Grammar of the id list | CL-2, CX2-2, CL3-1, CX4-1, CX4-2 | **Yes**: CL-2's fix led to CX2-2, whose fix led to CL3-1 and CX4-1 |
| Phrase identity | CX-2, CX2-1, CL-1 (second half), CL-4 | Once (CX2-1 completed CX-2), then quiet |
| Declaration reading | CX-3, CX-4, CL-3 | No |
| Corpus reach (shallow clone) | CX-1, CL-1 (first half) | No |
| Meaning (a revert) | CL-6 | No |
| Instrument (unmutated refusals) | CL-5 | No |
| Wording | CL3-2 | No |

One class repeats. That class is small, and it has a mechanism (E3). The rest is settled.

## Evidence

Scripts are in `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/p6-999.SAErd7/` (session
scratch: it can be cleared, so the numbers below are the record). The corpus is
`git log origin/master --format=%s`, 1,992 subjects. "Newest 500" is the same command with `-n500`, which is
the window `MERGED_DEPTH` reads.

### E1 — subjects are the only record, and the hand record is wrong

- `python3 scripts/goal-tree.py --landed docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` prints
  `tasks named in the newest 500 merged subjects 14 of 18 (not named: 1, 2, 15, 16)` and
  `steps ticked 9/62 (hand-written, NOT VERIFIED)`.
- In that plan on `origin/master`, only task 5b has every step ticked. 14 tasks are named by merges. The hand
  record agrees with the merges for 1 task of 14 (`m4.py`: per-task tick counts under each `### Task` heading).
- An explicit record does not exist today. Of the newest 500 commit bodies, 2 lines start with `Plan:`, and
  both are prose (`m4.py`). A trailer rule would start at zero and need its own gate on every merge.
- Subjects are well formed: 499 of the newest 500 end in `(#N)`; 112 of 1,992 name a task id (`m1.py`).

Refuting "parsing is the wrong source" needs a better source. There is none for merges already made.

### E2 — every round 2 to round 4 grammar finding is about text nobody has written

Incidence over all 1,992 master subjects (`m1.py`, one regular expression per shape):

| Shape | Finding | Subjects |
|---|---|---|
| A year-first date after `Task N` | CX2-2 | 0 |
| A count after a task list | CX2-2 | 0 |
| Five or more digits after `Task` or `Tasks` | CX4-1, CX4-2 | 0 |
| `Tasks N to M` | bound | 0 |
| A descending range, or one wider than 20 | bound | 0 |
| `Task 3rd` and other ordinals (`grep -ciE "\bTasks? [0-9]+(st|nd|rd|th)\b"`) | found here | 0 |

Only one grammar change ever moved a real subject: the plan's first grammar and the shipped one differ on 1 of
1,992 (`Tasks 6+7`).

### E3 — the mechanism: four rewrites in a row, and no single definition of an id

`tasks_named` (`scripts/goal-tree.py:2907`) does this to a subject:

```python
for m in TASK_LIST.finditer(TASK_DATE.sub("#", subject)):
    ids += TASK_ID.findall(TASK_RANGE.sub(_expand_range, m.group(1) or m.group(2)))
```

Each stage reads the text the stage before it left. `\d+[a-z]?` is written in three patterns, and none of them
says where an id ends. Measured on the worktree (`m8.py`, `m9.py`):

| Subject tail | Shipped answer | Why |
|---|---|---|
| `Tasks 12026-12-23` | `['1']` | The date rule eats `2026-12-23` out of the middle of a number (CX4-1) |
| `Task 3rd pass` | `['3r']` | An id is cut out of a longer word. New in this review |
| `Tasks 5bx` | `['5b']` | The same |
| `Tasks 1-1-1` | `['1']` | A refused range leaves text that the next stage reads as an id. New in this review |
| `Tasks 1-99…9` (42 digits or more) | `ValueError` | `int()` on an unbounded match (CX4-2) |

Over 20,798 generated subjects (`m8.py`: every mix of seven numbers and fourteen separators up to four long,
plus very long numbers), the shipped reader raised on 2 and returned an id that is only **part** of a longer
run of letters and digits on 1,520.

### E4 — a one-pass reader removes that mechanism and changes no real answer

`proto.py` (54 lines with comments, about 40 of code) reads the text after `Task` or `Tasks` once, token by
token: a date, an id that must end at a word edge, a separator, a dash. It stops at the first token that does
not fit. A number wider than a stated digit limit is not an id.

| Check | Result |
|---|---|
| All 1,992 master subjects, shipped against prototype (`m8.py` a) | **0 differ** |
| `_plan_landed_cases` with the prototype swapped in for `tasks_named` (`m8.py` b) | 25 cases, 0 red (shipped: 25, 0 red) |
| 20,798 generated subjects: raised | prototype 0, shipped 2 |
| 20,798 generated subjects: id that is part of a longer run | prototype 0, shipped 1,520 |
| 133,966 generated subjects with no glued letters (`m9.py`) | 1,240 differ, in 14 shapes: chained dashes (`1-1-1`) and date-like slash lists (`2026/1/5b`) |

The prototype has a property the shipped reader cannot state: **every id it returns is a whole token of the
subject, or lies inside an ascending range of two whole tokens, and it never raises.** That is one generated
case, not a list of edge cases.

I also tried the smaller fix: keep the four stages and add a word edge and a six-digit limit to each pattern
(`m10.py`). It also gives 0 changes on 1,992 subjects, 25 green cases, 0 raises and 0 partial ids. But
`Tasks 12026-12-23` then answers `['23']`: the range stage refuses `12026-12` and the id stage reads what is
left. The patch moves the odd answer. It does not remove the cause, which is that a later stage reads an
earlier stage's leftovers. This is one patch, written by me. A better one may exist.

### E5 — what no reader removes

- `Tasks 12-23`: a range of twelve tasks, or the 23rd of December? Both readers answer the range.
- `Tasks 1, 2 and 3 fixes`: three tasks, or two tasks and three fixes? Both answer three.
- CL3-1: a sentence that states those bounds. Wording has no mechanism.

These are the plan's written bounds. They stay bounds under any grammar.

### E6 — the real limit is coverage

The reader says wave 2 tasks 1, 2, 15 and 16 are not named. Two of those four have merged:

- Task 1 (backlog #790). The backlog row on `origin/master` reads `CLOSED 2026-12-09 — FIXED … (explain wave 2
  plan Task 1; landed by the branch land-1210c)`, and `check-plan-code.py --anchors` is on master. Its merge
  subject is `Land 12-10 batch: … anchor check before each push …` (PR #734). No phrase, no task.
- Task 2 (backlog #789). PR #735's subject names neither. One line of its **body** does:
  `* explain wave 2 Task 2 (backlog #789): the acceptance seam …` (`m11.py`).

So the answer `14 of 18` is true as worded ("named"), and 2 short of what merged. Also:

- 14 of the newest 500 subjects are batch landings (`grep -ciE "^Land |batch"`).
- 21 of the newest 500 name a slice (`S3`, `slice B`) and no task (`m1.py`).
- 1 of 112 committed plans declares `lands-as`. 0 private plans do, in any of 47 worktrees. The goal tree's
  plans block lists private plans only, so today it shows the derived clause for no plan.

Reading body lines too would recover Task 2 and not Task 1 (`m11.py`: 13 body lines name a task under the
phrase; one names a task no subject names). I do not recommend it here. It is a wider source with its own
false positives, and it is a goal decision.

### E7 — who owns each rule

| Rule | Owners | Measured drift |
|---|---|---|
| What a plan's task heading is | `TASK_HEAD` in `gen-work-lines.py`; a second pattern `_TASK_RE` in `check-plan-progress.py:115`. `goal-tree.py` applies `TASK_HEAD` to unfenced text, `check-plan-task-order.py` to raw text | 0 of 112 committed plans read differently under the three (`m4.py`). Latent, not live |
| Which plan files are read | `plan_dirs` in `gen-work-lines.py` (every checkout's `.claude/plans`); `wider_phrase` keeps its own list at `goal-tree.py:2942` (one checkout's private and committed plans) | A longer phrase declared in another worktree's private plan is not seen by the overlap check. Read from the code. NOT CHECKED by a run |
| What NOT READ means | `landed_text` writes it; `check-plan-progress.py` reads the second output line by prefix | One writer. The contract is pinned by a mutation (`the real goal-tree.py's second line is the one --status reads`) |
| What a valid phrase is | `phrase_error` in `gen-work-lines.py` | One owner since round 1 finding CL-4 |
| What an id is | three patterns in `goal-tree.py` | E3 |

Only the last row produced findings. The first two are worth one line each in the backlog, not a redesign.

## Recommended shape

1. **Merge slice C as it stands.** The round cap already filed CX4-1 and CX4-2 as backlog #1036. Nothing
   measured here is a blocker: no real subject is read wrongly.
2. **Fix backlog #1036 as the one-pass reader.** One function replaces `TASK_DATE.sub`, `TASK_RANGE.sub` and
   `TASK_ID.findall` inside `tasks_named`. Keep `TASK_LIST`'s meaning (singular names one id, plural a list).
   Size: about 40 lines in, about 10 out, in `scripts/goal-tree.py`; 8 of the 1,060 entries in
   `scripts/mutations/goal-tree.json` bind to the grammar lines and need rebinding.
3. **Pin it with two cases, test-first:** (a) the property of E4 over a generated set, red on the shipped
   reader today; (b) identity with the shipped answers on a fixed list of real subject shapes. The digit limit
   is a named constant with a one-line reason.
4. **Then stop.** A new grammar finding is filed unless a subject on `origin/master` shows it.

It removes: CX4-1, CX4-2, the two shapes found here (`Task 3rd`, `Tasks 1-1-1`), and the route by which the
next rewrite rule would add another.
It cannot remove: CL3-1, the bounds in E5, or anything in E6.

## What is not decided

- Whether a batch landing's subject must name the tasks it lands, or whether body lines count (E6). This
  decides how true `N of M` can ever be. It is the owner's, because it changes how merges are written.
- Whether the plans block should read committed plans, since the one declaring plan is committed (E6).
- The digit limit in the one-pass reader (four or six). Either is a choice; 0 master subjects depend on it.

### What this slice decided and wrote nowhere a later reader will look

- **A subject must carry the phrase and the word `Task N`, or the merge is invisible.** The plan states it.
  No process document, command or `CONTEXT.md` entry tells the person writing a merge subject
  (`grep -n -i "lands-as\|--landed" docs/process-checklists.md docs/dev-process.md .claude/commands/*.md`
  prints nothing).
- **Nothing prompts a new plan to declare `lands-as`.** 1 of 112 has.
- **Task 11's table of open plans and their phrases goes in a pull-request body**, not in the repository.
- **"Named" is not "landed".** The output line says "named", which is honest. The backlog row and the plan's
  title say "merged". E6 is the gap between the two words.
- **The arming proxy fired on a round whose findings did not come from the round before.** The round 4
  ruling records it. `check-review-decision.py` does not tell the two apart.
- **Backlog #1036 is not in this branch.** The row exists only on `file-ci-rows-1223`
  (`git log --all -S"| 1036 |" -- docs/backlog.md`).
- **The backlog row was sized small and the slice added 3,000 lines.**

## Stop condition for the reader's own review

One round, both halves. Converged when the two cases of step 3 are green and mutation-bound. A finding about
a shape with 0 subjects on `origin/master` is filed. A second round needs a subject from `origin/master`.

## What would show this review wrong

- A subject on `origin/master` that the two readers read differently. Today there are 0 of 1,992.
- A merged pull request whose subject names a task of a declaring plan and which either reader gets wrong.
  That would make the grammar a live defect and step 2 urgent, not optional.
- A plan with tasks merged one per pull request, phrase in every subject, where `N of M` is still wrong. That
  would put the fault in the source, not in subject habits, and argue for a declared record.
- A patch of the four patterns that meets the E4 property. Then the one-pass reader is not needed.

## What this review did not verify

- NOT CHECKED: the full `goal-tree.py --self-test`, any `--mutate` run, and CI at `c3928c463`. I ran
  `_plan_landed_cases` only.
- NOT CHECKED: the prototype against `_plan_clause_cases`, `check-plan-progress.py` cases or `begin-plan.py`
  cases. They do not call the id grammar directly, by reading; I did not run them.
- NOT CHECKED: that the 8 grammar-bound mutations still go red under the prototype.
- NOT CHECKED: the `wider_phrase` gap across worktrees in E7, by a run.
- NOT CHECKED: tasks 15 and 16 of wave 2. I take the open pull request for task 15 as "not merged".
- NOT CHECKED: `check-compaction-boundary.py` and `begin-plan.py` beyond their diff and their imports.
- The generated sets are mine. They bound what I thought to generate, not what can be written.
- Counts of findings come from the four coordinator rulings, not from re-reading the eight review files.
