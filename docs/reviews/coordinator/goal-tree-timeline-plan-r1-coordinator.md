# Round 1 — `goal-tree-timeline-plan` (backlog #969) — coordinator — NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-timeline-plan
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: read-landed, disposition: fixed}
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: undated-groups, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: row-closes, disposition: fixed}
  - {id: CX-H3, severity: High, aim: deliverable, fix_induced: false, component: clock-zone, disposition: fixed}
  - {id: CX-H4, severity: High, aim: deliverable, fix_induced: false, component: clock-zone, disposition: fixed}
  - {id: CX-H5, severity: High, aim: deliverable, fix_induced: false, component: slices, disposition: fixed}
  - {id: CX-H6, severity: High, aim: deliverable, fix_induced: false, component: timeline-groups, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: undated-groups, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: cases, disposition: fixed}
  - {id: CX-M3, severity: Medium, aim: deliverable, fix_induced: false, component: wrapping, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: open-decisions, disposition: agreed-no-change}
  - {id: CL-H1, severity: High, aim: deliverable, fix_induced: false, component: undated-groups, disposition: fixed}
  - {id: CL-H2, severity: High, aim: deliverable, fix_induced: false, component: subject-keys, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: timeline-groups, disposition: fixed}
  - {id: CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: wrapping, disposition: fixed}
  - {id: CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: cases, disposition: fixed}
  - {id: CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: read-landed, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: parts, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: clock-zone, disposition: rejected}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: row-closes, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: clock-zone, disposition: fixed}
  - {id: CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: window-controls, disposition: fixed}
```

Both halves on `f9221ad60`. Codex: `docs/reviews/codex/goal-tree-timeline-plan-r1-codex.md` (1 BLOCKER, 6 High,
3 Medium, 1 Low). Claude: `docs/reviews/claude/goal-tree-timeline-plan-r1-claude.md` (2 High, 5 Medium, 5 Low).
Overlaps folded as one fix each: CX-H1 = CL-H1 (an undated group placed under a day reproduces the misreading);
CX-B1 = CL-M5 (`read_landed` never fetches); CX-H6 = CL-M2 (overdue single-day plans); CX-H2 = CL-L3 (rows
closed with no merge); CX-M3 = CL-M3 (done items wrap). The plan's two open decisions were both settled in this
fold from measurement, not left to the owner: undated groups are REFUSED on record and a stored one is its own
`Undated — written …` group; row closes are dated from `docs/backlog.md`'s own log (59 of 135 closes in 30 days
had no merge naming them). The direction every fix moves in: the page states what it could not read or date,
never fills it in.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| CX-B1 | BLOCKER | fixed | `read_landed` fetches with `ASK_FETCH_REFSPEC` (60 s), names `origin/master`'s tip, and the page says fetched/not fetched and the tip (Decision 6, rule 8, cases 6.4, 6.5, 8.11, 8.12). |
| CX-H1 | High | fixed | Decision 4: `parse_agenda(text, require_dates=True)` on record (1.7 RUN, 1.8); stored undated group → `undated_heading`, own band-`always` group, never under a day (2.3, 3.1, 8.4, 8.6b). Mutations T1e, T1f, T2b, T2d. |
| CX-H2 | High | fixed | Decision 14: `parse_closes` over `git log -p --unified=0 -- docs/backlog.md`; `row` items (6.6 RUN, 7.7). Measured: 142 commits, 135 closes, 59 unnamed, 1.8–2.7 s. Bounds in Open decision 2. |
| CX-H3 | High | fixed | Decision 12: `HOUSE_TZ` America/Los_Angeles; `house_stamp`/`house_instant`; git `%cI` converted; `--until=` the build instant plus a Python filter (2.4c, 6.1, 6.4 RUN). |
| CX-H4 | High | fixed | `plan_age_warning` subtracts in UTC and keeps seconds; 24 h + 15 s warns; DST fall-back 24.5 h warns, spring-forward 23.25 h does not (2.4, 2.4b RUN). T2f, T2g seen red. |
| CX-H5 | High | fixed | S1 adds `section.agenda pre.tree{white-space:pre-wrap;overflow-wrap:anywhere}` (3.6, T3d); each slice's FAILS IF claims only what it delivers; row 969 ticked at S3 only. |
| CX-H6 | High | fixed | Rule 2: a single-day plan joins a day group only for today or later; a past one is its own overdue group (8.6b, T8i). |
| CX-M1 | Medium | fixed | An unreadable time gives `Undated — written at an unreadable time (t)`, never a relative word (2.3 RUN). |
| CX-M2 | Medium | fixed | 5.1 compares each `st-title` to the escaped text exactly; 5.2 a literal `st-goals` count; Task 9 compares SHA SETS; 3.3's single-day fixture written in. |
| CX-M3 | Medium | fixed | `section.agenda li{overflow-wrap:anywhere}` covers every li; done items use `st-title`/`st-facts` (5.3, 8.13, T8j). |
| CX-L1 | Low | agreed, no change | Open decisions 3–4 stand as written. |
| CL-H1 | High | fixed | = CX-H1. |
| CL-H2 | High | fixed | `subject_keys` reads every key after a prefix, each once; `landed_goals(row_keys(row))`; 7.4 excludes on it (6.1b, 6.3 RUN, 7.8; T6a seen red). |
| CL-M1 | Medium | fixed | Re-measured: SEVEN anchors removed (one in Task 3, six in Task 5), each named with its new anchor; Task 6 no longer edits `collect`, so backlog #497's anchor stays. New mutations re-counted from the tables: 49; pin 832 + 49 = 881 (S1 +18, S2 +8, S3 +23). |
| CL-M2 | Medium | fixed | = CX-H6. |
| CL-M3 | Medium | fixed | = CX-M3. |
| CL-M4 | Medium | fixed | Case 3.3 asserts `Today — Fri 11-06 (planned)` then `Yesterday — Fri 11-06 (planned)` on a single-day fixture. |
| CL-M5 | Medium | fixed | = CX-B1; the snapshot head vs tip note (8.12). |
| CL-L1 | Low | fixed | A part reads `waits.get(_refset([ref]))`; bound stated; T4c, case 4.4. |
| CL-L2 | Low | rejected | Both ages already name their clock (the meta line the snapshot's, the warning the build's); one zone now applies to both, so they cannot disagree on a day. |
| CL-L3 | Low | fixed | = CX-H2; rule 7.4 also excludes a row a close names. |
| CL-L4 | Low | fixed | Rule 9: the Today heading says `as of this build, <built> America/Los_Angeles`. |
| CL-L5 | Low | fixed | `TL_JS`'s `tlClamp` keeps the fields in 0..`PAST_MAX`, writes the value back and says so (8.1c RUN under node; T8k seen red). |

## Verification

- Extract and run: every `# RUN:` block of the plan, with Task 1 Step 4's two `# REPLACE`/`# WITH` edits applied
  to an in-memory copy of `scripts/goal-tree.py` at `f9221ad60` (each old text found once): **25 of 25 cases
  passed**, also under `TZ=UTC` and `TZ=Asia/Tokyo`.
- Mutations seen red against the plan's own blocks: T1e, T2a–h, T6a–e (T6e only under `TZ=UTC`; stated in the
  plan), T8k.
- Gates: see the commit's run (check-anchors, check-docs, check-plan-file-tags, check-reference-namespace
  `--base origin/master`, check-review-rounds).
