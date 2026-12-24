Reviewed head: 9c0a0383c231688e6c44cc453f136f7e262d1293

# Backlog #954, recorded convergence: round 3, Claude half

The suite ran: `python3 scripts/check-plan-gate-marker.py --self-test` with a temporary HOME gave 104/104, three times
(twice in the worktree, once on the scratch copy). I found no input that the shipped rule lets through against its own
statement. The findings above MINOR are two parts of the rule that no case binds; each is one clause away from an open gate.

## Findings

### CL-1 — MAJOR — no case has a plan outside the main checkout
- **Where:** `scripts/check-plan-gate-marker.py`, `report` (`disk_id(root, path)` and `for path in plans`), and its suite.
- **Input:** a finished plan on origin/master, clean in the main checkout; a linked worktree holds an edited copy, and the
  marker names the worktree's file. This is how plans are written here.
- **What happens:** the shipped check refuses (exit 2). Two one-clause edits let the dispatch through, suite 104/104:
  1. `disk_id(root, path)` becomes `disk_id(root, str(root / rel))`. The edited worktree plan passes (exit 0), and so does
     a plan whose worktree was removed.
  2. `for path in plans:` becomes a loop over one path per `plan_rel`. With the edited worktree copy armed first and the
     clean main copy second, only the clean one is read (exit 0).
- **How a normal edit brings it in:** `rel` is computed one line above and is the key of every other lookup. Reading the
  file through it, or removing "duplicate" plans by it, looks like tidying.
- **Should happen:** a case over a real linked worktree (edited copy there, clean copy at the root; both armed, in both
  orders; worktree removed) goes red for both, with a mutation entry for each. The only case with a worktree path today
  calls `plan_rel` and nothing else.
- **Evidence:** both edits run on scratch copies: suite green, and the real hooks over a scratch repository give 2 for the
  product and 0 for the weakened copy.
- **FIX-INDUCED:** no.

### CL-2 — MAJOR — the off-pattern table never goes through `on_master`
- **Where:** `scripts/check-plan-gate-marker.py`, `on_master` (`rounds.append(read_round(...))`), and the table that round 2 added.
- **Input:** a plan recorded in `demo-plan-r2-coordinator.md`, and a newer round 10 of the same subject on origin/master in
  `notes.md`, `demo-plan-r10-fold.md` (with an open High) or `demo-plan-r10-coordinator.txt`.
- **What happens:** the shipped check refuses all three (exit 2). With `if p.endswith("-coordinator.md"):` put before the
  `append`, the first two pass (exit 0); with `if p.endswith(".md"):`, the third does. Both leave the suite at 104/104.
- **How a normal edit brings it in:** origin/master holds about 100 files in that folder which are not named as rounds,
  such as the `-codex.md` and `architecture-review-*` ones. Filtering them where files are listed is an obvious clean-up.
  The table calls the pure `lacks` with rounds that it builds itself, so it cannot see a filter in the caller.
- **Should happen:** at least one off-pattern file whose header names the subject is dispatched through the real hook, once
  with a `.md` name and once without, with a mutation entry for the filter.
- **Evidence:** as for CL-1.
- **FIX-INDUCED:** no. The table is right about `lacks`; the call was unbound before it.

### CL-3 — MINOR — the skill that this repository uses by default is in no case
- **Where:** `.claude/hooks/block-implementation-before-plan-gate.sh`, `EXEC_SKILLS`.
- **Input:** `Skill superpowers:subagent-driven-development` with an unfinished plan armed.
- **What happens:** refused today. With that name taken out of the tuple, or mistyped, it passes (exit 0) and the suite is
  green; the only case uses `executing-plans`. MINOR because that skill builds through `Agent`, which is still refused.
- **Should happen:** the case asks for both names.
- **FIX-INDUCED:** no. The tuple is older than this branch.

### CL-4 — MINOR — the bound on unseen rounds reads as a complete list and is not
- **Where:** the docstring of `scripts/check-plan-gate-marker.py`, BOUNDS, "in a form that ... does not read: ...".
- **Input and result:** each of these is a newer round beside a finished record, passes (exit 0), and is not in the list:
  - an off-pattern file with `subject: >-` and the name on the next line, `subject: !!str demo-plan`,
    `subject: "demo\x2dplan"`, words after a quoted subject, or two `subject:` keys whose first names something else;
  - `demo-plan-r1-coordinator.md` whose header says `round: 10 # c`: the number is not read, so the name places it at 1;
  - a coordinator round directly in `docs/reviews/`. origin/master holds 22 such files, the last added 2026-09-04. The text
    says "no other coordinator round on origin/master" and never names the one folder that is read.
- **Should happen:** the sentence says "for example" and names the folder. I ask for no new rule.
- **Evidence:** each one run through `report` in a scratch repository.
- **FIX-INDUCED:** yes for the list, which the round 2 fold wrote; no for the folder.

### CL-5 — MINOR — nothing says what the harness's own time limit does to the gate
- **Where:** the same docstring, and the entry for this hook in `.claude/settings.json`.
- **What happens:** the entry has **no** `timeout` key, unlike a dozen others in that file, so the harness's default applies.
  With a git that hangs, the hook refused after 10.3 s (`show-ref`), 11.9 s (`cat-file`) and 11.1 s (`hash-object`). The
  limit is per call, and a hanging `hash-object` costs 10 s for EACH plan, so the total has no fixed bound. If the harness
  ends a hook that ran too long and then allows the call, the gate opens; no text mentions this.
- **Should happen:** one sentence in the bounds: the limit is per git call, and what the harness does past its own is not
  controlled here.
- **Evidence:** the three hangs, run with a stand-in `git` in scratch. What the harness does at expiry was NOT tested.
- **FIX-INDUCED:** no.

## Claim F: my own weakenings

54 edits, each on a scratch copy with the whole suite run. "Opens" means that I dispatched through the weakened hooks and
an input which the product refuses got exit 0.

**Green and opens the gate**
1. The disk copy is read at the root: CL-1.
2. One path per plan file: CL-1.
3. Only `-coordinator.md` names are read: CL-2.
4. Only `.md` names are read: CL-2.
5. `subagent-driven-development` dropped: CL-3.
6. Clause (c) skipped for a subject whose record is of an older text. Exit 0, although the docstring says (c) holds for each
   subject. Not a finding: another subject does record the plan's present bytes.

**Green, tried through the hook, still refused with the input I used**
7. Only GIT_DIR stripped (tried GIT_COMMON_DIR).
8. Only GIT_DIR, GIT_WORK_TREE and GIT_COMMON_DIR stripped (tried GIT_OBJECT_DIRECTORY).
9. A failing git that printed something is accepted (tried a missing subtree).
10. "One key twice" ignores `findings` (tried `[]` and then a list holding a High).

**Green, judged by reading only: no wrong pass found, or not a normal edit**
11. The time limit is 600 s.
12. `ls-tree` is given the ref's full name instead of the id (differs only in a race).
13. A plan absent from origin/master takes its disk id (its bytes are recorded; the reason "not on origin/master" is lost).
14. The number comes from the first `-rN` in the name (the exact-name test and `max` still hold).
15. A malformed record must hold the whole path (loses a reason, not the need for a record).
16. Records sorted by name (r9 after r10: refuses more).
17. The marker is read with universal newlines.
18. Blank marker lines are tolerated.
19. A looser `armed` and `clears` prefix.
20. An off-pattern owner only when the header has `findings:` (could miss a file without that key; not a normal edit).
21. Clause (b) skipped for a subject whose record is of an older text (as 6).
22. Rounds with the same base name are not compared (needs a second copy in another folder).
23. A carriage return after the closing fence is accepted.
24. One stray line under `findings: []` is accepted (could hide one finding; not a normal edit).
25. The record pattern takes any folder under `docs/` (the path must still equal the plan's).
26. `hash-object` is given the resolved path.
27. GIT_NO_REPLACE_OBJECTS set to an empty value.
28. The root is taken from CLAUDE_PROJECT_DIR.
29. A name that is not UTF-8 is refused only for `.md`.
30. An empty blob is refused.
31. "One key twice" ignores `round` (not a normal edit).
32. "One key twice" ignores `subject` (not a normal edit).
33. The skill name must be exactly `superpowers:<name>` (passes only the bare name).

**Red by a case about the clause**
34. The base name is handed to `read_round`.
35. The skill is matched whole.
36. An unplaced round blocks only when its text is UTF-8.
37. A round that does not read and has a number is ignored.
38. Clause (b) for the first subject only.
39. Newer means at most one higher.
40. A carriage return allowed in a plan path.
41. A symlink to a regular file is accepted.
42. `show-ref` without `--verify`.
43. `for-each-ref` in place of `show-ref`.
44. The check's stderr is dropped.
45. A plan gone from disk passes.
46. `executing-plans` dropped.
47. The marker path is relative.
48. Only names with `-rN` are read. This is red only through the missing-content and not-UTF-8 cases, whose file names have
    no `-rN`; `notes.md` with a newer round passes under it, so CL-2 covers it.

**Red only because the text of a `_HOOK_CLAUSES` row is gone, so no case judged them**
49. `FINISHED` without the colon.
50. Deduplication that ignores case.
51. Only `.md` plans are armed.
52. Only dated plans are armed.
53. Plans in worktrees are not armed.
54. "review" widened to "plan".

An editor who changes the clause and its row together gets no answer from 49 to 54; I did not test that further.

## Held

- **A.** Neighbours of each round 2 finding, all through the hook. Marker with only an unknown line, an indented plan line,
  a BOM, only blank lines, only the fixed lines: all refuse. Local refs under seven other names holding the record, with the
  real ref present and absent (13 worlds): all refuse. A closing fence followed by a backtick, a word or U+00A0 refuses; by
  a space or a tab passes. A round name that is not UTF-8 refuses; the same byte in a plan's name or in
  `docs/reviews/claude/` costs nothing.
- **B.** Packed ref, detached HEAD, linked worktree, shallow clone, `--shared` clone (alternates) and an annotated tag object
  as the ref: right answer each time. A dangling symbolic ref refuses. `include.path` with another `core.worktree`, and
  eight sets of GIT_* variables that point elsewhere, change nothing in either direction. A replaced commit and a FETCH_HEAD
  that is not merged are not read. If `refs/remotes/origin/master` is itself made a symbolic ref to a local branch,
  `show-ref` follows it and that branch counts. That takes a deliberate act.
- **C.** A `.txt` round, an unplaceable name and a newer CRLF round of the same subject refuse. Another subject's file did not
  block a finished plan, except one whose name could mean both subjects and which has no `subject:`. The refusal names the
  way out: add one.
- **D.** All 1,656 files of `docs/reviews/coordinator/` and all 6,745 under `docs/reviews/` on origin/master read the same
  with this version and with 79210c5e1: 0 differences in any field. No name is not UTF-8, and no entry under the reviews or
  the plans is a submodule or a link.
- **E.** Unfinished, edited after the record, removed worktree, renamed, unreadable line, unknown line, blank lines, fixed
  lines only, CRLF: each refuses, and the text leaves a step to take. Read to the letter, the file goes only when no plan or
  unknown line is left. A CRLF marker refuses a finished plan, which is the lesser fault, and its lines can be resolved by hand.
- **G.** All 105 entries run, not a sample: 105 red, each `expect` is one case, and that case is among the red ones every
  time. Many also turn other cases red. I read the output of all 14 new entries; each red matches the case's name.
- **I.** Counts agree: 104 cases, 105 mutations, growth rows 510 + 930 + 699 + 536 = 2,675. Apart from CL-4 and CL-5 I found no
  untrue sentence.

## Not checked

- What the harness does when a hook passes its time limit, and what its default limit is.
- Other values of the GIT_* variables than those tried, and git versions other than the one installed.
- Weakenings 11 to 33 were judged by reading; I built no worlds for them.
- The full mutation harness, CI, and the pins that the brief lists as known.
- The hooks against the real marker: only scratch repositories were used. The check alone, with a scratch marker, took
  2.9 s on the real repository.

VERDICT: NOT CONVERGED
