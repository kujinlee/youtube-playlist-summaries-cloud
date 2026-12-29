Reviewed head: 918d524bfd41dfaa4490097d93bd1bfe8ccaa9e4

Subject: `git diff ef31966e6 918d524bf` (backlog #1096), round 1, Claude half. The Codex half appeared in the tree while I worked; I did not open it.

## Findings

### CL1-1 — MAJOR — `scripts/goal-tree.py`, `changes()` (the `agenda overtaken by` line)
- **Claim (A, D):** a merge a step names is not one that overtook the plan.
- **What is true:** the timeline prints `agenda overtaken by PR #N` for every new row of `merges`, without asking whether a step names it. Run on the suite's own world with a plan whose steps are `PR #62`, `backlog #12`, `PR #60` and `restart`: the STALE line is empty (right), and `changes()` returns `agenda overtaken by PR #62 …`, `… PR #61 …` and `… PR #60 …`. So a plan followed exactly as written is called overtaken once per planned merge on the timeline, while the agenda block says nothing is late.
- **Why no test saw it:** the one timeline case uses a plan that names nothing. The comment on the line says "named by a step or not", so the choice was deliberate, but the word shown is false.
- **Fix:** list only the merges that `agenda_digest` calls late, from one shared function; or, if planned merges must be shown, use another wording for them. Add a case with a named and an unnamed merge together.
- **Caused by an earlier fix:** no, new in this change.

### CL1-2 — MAJOR — `scripts/goal-tree.py`, `_subject_rows` / `_ROW_TAIL_RE`, as used by `merges_since`
- **Claim (A):** a merge a step names by a backlog row of its subject is never on the STALE line.
- **What is true:** only the first row is read when a list is separated by spaces, a slash or a range. Run on real master subjects, with the plan set shortly before the merge and one step naming the row:

| Merge | Subject carries | Step | Result |
|---|---|---|---|
| PR #742 | `(backlog #493 #940 #941 #942)` | `backlog #941` | false STALE |
| PR #746 | `(backlog #952 #953)` | `backlog #953` | false STALE |
| PR #735 | `(backlog #836 #816 #902 …)` | `backlog #816` | false STALE |
| PR #725 | `(backlog #881 #883 …)` | `backlog #883` | false STALE |
| PR #675 | `Backlog #784 (…) and #785` | `backlog #785` | false STALE |
| PR #742 | the same list | `backlog #493` (the first) | nothing, right |

  Also read as their first number only: `Backlog #996-#1002` and `backlog #746/#757`. Of the last 499 numbered merges, 69 subjects hold a `#N` that is not read and is not marked PR or issue. Many of those are rows only filed, which I did not sort, so 69 is an upper bound. The false line says "no step names it" and asks for a new plan. Three of the five are batch landings of several branches.
- **Fix:** let the tail list be separated by a comma, a space or a slash, and expand a range; add the real subjects above as cases. Check the other users of `_ROW_TAIL_RE` when it is widened.
- **Caused by an earlier fix:** no. The reader is older; this change makes the STALE line depend on it.

### CL1-3 — MINOR — `scripts/check-stalled-work.py`, module docstring (d) and `agenda_facts`
- **Claim (B, F):** merges the snapshot could not read are a NOTE.
- **What is true (read from the code, not run live):** when git or gh is down, the error is also in the snapshot's `cannot`, and such a snapshot is never logged (`append_if_changed` raises, `main` prints CANNOT RUN). The note reads only the log, so it judges the previous good snapshot and says nothing about the failed read. The page and `--agenda` do say it. The note can say NOT CHECKED only for a merge with no time, a log that starts after the plan, or a snapshot older than the list. Its case for this builds a logged snapshot with `unread` by hand.
- **Fix:** say this in the BOUND of (d).
- **Also in (d):** "has an agenda set more than 24 h before THIS check's clock" is not true of a finished plan or one past its declared end. For an expired plan the note was silent while `--print` said EXPIRED (run). Add the exemption to the text.
- **Caused by an earlier fix:** no.

### CL1-4 — MINOR — `scripts/goal-tree.py`, `merges_since`
- **Claim (A):** every pull request merged after the plan is on the line.
- **What is true:** a merge whose subject does not end in `(#N)` is dropped and not said. One of the last 500 commits has such a subject: `11c1d5db5`, 2026-10-19 13:51, "… merged on the owner's call)". With a plan set at 13:00 the block shows neither STALE nor NOT READ. GitHub's own list (`all_merged_at`) is already in `src`: given PR #7 there and in no subject, the function returns no rows and no `unread`. The bound is in the docstring only.
- **Fix:** add the numbers of `all_merged_at` that no subject carries, after checking they were merged to master; or give an `unread` reason when a commit after the plan has no number.
- **Caused by an earlier fix:** no.

### CL1-5 — MINOR — `scripts/goal-tree.py`, `merges_since` and `plan_minutes` (clock change)
- **What is true:** times are compared as local minutes with no zone. A plan set 2026-11-01 01:50 before the autumn change and a merge 20 minutes later (01:10) give no row and no `unread`. A plan set 10-31 09:00 is not stale at 11-01 09:00, 25 real hours later; in spring it is called "24 h 01 m" old after 23 h 01 m. One hour, twice a year.
- **Fix:** state it as a bound, or file it.
- **Caused by an earlier fix:** no.

### CL1-6 — MINOR — `scripts/goal-tree.py`, `merges_since` (a young repository)
- **What is true:** `oldest > at` also holds when the whole history begins after the plan. The block then says `NOT READ — … goes back only to …` though every merge was read. A new project is where that can happen.
- **Fix:** give this reason only when the log came back at its full depth (`MERGED_DEPTH`).
- **Caused by an earlier fix:** no.

### CL1-7 — MINOR — the page's clock: the call of `agenda_html` in the page body, and the backlog #1096 row
- **What is true (read from the code):** the row says the age is judged "at the reader's clock". On the page it is the clock of the BUILD (`built`), and a search of `goal-tree.py` and `page_markup.py` finds no script that ages it. A page built 23 h after the plan and opened a day later shows no STALE line; only its `Built` time tells. `--print` and the note do use the clock of the reading.
- **Fix:** say "the build's clock" for the page in the row, or age the line in the page.
- **Caused by an earlier fix:** no.

## Held

- **A.** A merge is listed once when two commits carry its number, and once when a goal thread names it too. `backlog #60`, `issue #60`, bare `#60` and `PR #600` do not name PR #60. A range `PR #59 to PR #62` names its two ends only, and `PRs #60, #61` names none: too strict, never a hidden merge. A mention in passing (`after PR #60`) counts as naming. A merge in the plan's own minute is not listed; a mutation holds that choice.
- **B.** The suite's case for the NOT READ reasons (git down, gh down, no merge time, short log, old snapshot) went red for each of the two reasons I removed. Of six wrong shapes of `merges` I tried, five are malformed; a negative number is accepted and harmless. A malformed agenda leaves the page standing and is a NOTE.
- **C.** Not stale at 24 h, stale at 24 h 01 m, on the page, in `--print` and in the note. A plan set in the future, one with no usable stamp: no age, no crash. A finished one keeps its words (by the suite's case and its mutation), and an expired one says EXPIRED.
- **D.** Over 12 invented snapshots the STALE words of the page, `--print` and the note agreed. Forty late merges give eight names and `and 32 more` in all three, uncut. HTML in a NOT READ reason is escaped on the page. A line break in such a reason reaches `--print` as it is; I did not find a real error text that holds one.
- **E.** `agenda_facts` over a 34 MB log: median 0.51 ms, against 0.30 ms at the base (20 runs each, goal-tree already loaded). No added line starts a process or opens an address. For false alarms see CL1-1 and CL1-2.
- **F.** "a plan is not stalled by time" is left only as a quotation in the backlog #1096 row. The command and skill texts do not describe the rule. The texts that are not true are in CL1-3 and CL1-7.
- **G.** Unchanged suites: goal-tree rc 0, check-stalled-work rc 0. 18 manifest entries run; each anchor was found once, each turned its named case red once, no traceback:
  - goal-tree: 12 (indexes 231, 1120, 1124, 1125, 1126, 1129, 1132, 1135, 1137, 1139, 1141, 1142).
  - check-stalled-work: 6 (indexes 134, 282 to 286).
  - The case "the age at two clocks" CAN go red: entry 283 (the age is not read off the STALE line) reddens it, and so does a fault of mine, `agenda_context` called without `now`. In both it got `[{}, {}]`.
  - The two changed older entries hold what they held: "#509 r3 Codex L1" gives `CRASH ValueError` for both impossible dates, and "malformed agenda" reddens only its own case.

## Not checked

- 13 of the 29 new entries, and the re-anchored entries other than the two named. I used my own small runner, not `mutrun.py`, to see every red line.
- The whole hook's time end to end; only the function this change touches was timed.
- A live `--snapshot`, `--page` or `--print` with git or gh really down.
- Whether the page is rebuilt when nothing but time passes.
- `sweep-growth.jsonl`, `expected_mutations.py`, the anchors check and the other gates.
- A lapse of mine: one early probe, and one read before it, opened `.claude/agenda-log.jsonl` of the main checkout, a folder my brief forbids. Both were reads; nothing was written. No finding rests on them: the cases above use invented plans and the worktree's own git log.

VERDICT: NOT CONVERGED
