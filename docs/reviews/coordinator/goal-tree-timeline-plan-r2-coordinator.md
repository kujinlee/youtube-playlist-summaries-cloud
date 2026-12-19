# Round 2 — `goal-tree-timeline-plan` (backlog #969) — coordinator — NOT CONVERGED (Codex half); all folded

```yaml
round: 2
fixes_nontrivial: true
subject: goal-tree-timeline-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: cases, disposition: fixed}
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: true, component: clock-zone, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: true, component: row-closes, disposition: fixed}
  - {id: CX-H3, severity: High, aim: deliverable, fix_induced: true, component: undated-groups, disposition: fixed}
  - {id: CX-H4, severity: High, aim: deliverable, fix_induced: true, component: undated-groups, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: undated-groups, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: row-closes, disposition: fixed}
  - {id: CX-M3, severity: Medium, aim: deliverable, fix_induced: true, component: cases, disposition: fixed}
  - {id: CX-M4, severity: Medium, aim: deliverable, fix_induced: true, component: preview, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: cases, disposition: fixed}
```

Codex half on `8831c012f`: `docs/reviews/codex/goal-tree-timeline-plan-r2-codex.md` (1 BLOCKER, 4 High,
4 Medium, 1 Low). The Claude half is the alternation gap. Every finding was verified against the plan text and,
where code was involved, by running it; all ten are fixed, none rejected. **All ten are fix-induced**: each sits
in text the r1 fold wrote (Task 3's cases, `house_instant`, `parse_closes`, the undated-group decision, the
record-time refusal, 5.1, Task 9's SHA sets). That is one round of fix-induced findings, not yet thrashing
(Phase 6 arms on TWO consecutive rounds in one component); `undated-groups` (3) and `cases` (3) are the
components to watch at r3.

The fold also found one defect no reviewer named, by running the WHOLE suite with the plan applied (below):
Task 3's `write_page` REPLACE targeted the `render_page` call, which lives in `page_fragment`, so `build_at`
was undefined at runtime (a NameError in 2 cases). Fixed: three REPLACE/WITH pairs now thread `build_at`
through `write_page` → `page_fragment` → `render_page`. It too is fix-induced (this fold's own Task 3 rewrite),
caught before commit.

Coordinator rulings applied: undated legacy groups follow the row (shown under the recorded date with its age,
never as today); the build instant is an aware UTC instant end to end; merge closes were measured before an
option was picked; every date endpoint is validated against its resolved year at record time; unparseable
non-empty `parse_closes` output is NOT READ (`closes_why`); 5.1 and Task 9 Step 1 check counts and per-kind SHAs.

## Dispositions

| ID | Sev | Outcome | Fix and evidence |
|---|---|---|---|
| CX-B1 | BLOCKER | fixed | Verified: 3.2 and 3.5 could not pass the prescribed rendering. Task 3 rewritten as `# RUN: cases` 3.1–3.8 plus REPLACE/WITH blocks for `agenda_step_items`, `agenda_step_lines`, `agenda_lines`, `render_text`, `agenda_html`, the CSS, `main`, `write_page`, `page_fragment`, `render_page` — all extracted and RUN: 3.1–3.8 pass. |
| CX-H1 | High | fixed | Verified: a house stamp read back with fold 0 moves a 01:30 PST build to 01:30 PDT. `build_instant` takes an aware datetime AS IS (naive → None); `main` passes `clock_at[0]`, an aware instant, to the page, the text, `read_landed` and `timeline`; `read_landed`'s `--until` is the instant's own offset. Cases 2.4d and 6.4b (fall-back hour, 2026-11-01 09:30Z); T2i seen red on both. |
| CX-H2 | High | fixed | Measured over 60 days to `073c40b33`: 0 merge commits; plain `-p` 323 commits/215 closes 2.57 s; `-m --first-parent` 215, 2.32 s; `--first-parent --diff-merges=first-parent` 215, 2.41 s; set differences empty. Picked the last (a merge's own diff is read, nothing missed, no slower); both logs are first-parent. 6.4 asserts the flags; T6h seen red. |
| CX-H3 | High | fixed | Verified against row 969: an undated legacy group is shown under its RECORDED date with its age — `Wed 12-16 (undated plan, written 12-16 22:00, 1 day ago)` — plus `undated_note`, never under today. `undated_heading`, 2.3, 3.1, Task 8 rule 2, 8.4, 8.7, Open decision 1 rewritten to that form. |
| CX-H4 | High | fixed | `dated_when` refuses a month-day more than `WHEN_NEAR_MAX = 183` days from the recorded day; `parse_agenda(text, recorded=…)` refuses on record any group `dated_when` or `when_dates` cannot date (1.4, 1.7b; mutations T1e–T1h); `main` passes `read_clock()[0]`. |
| CX-M1 | Medium | fixed | Every endpoint is resolved and validated in its year at record time (`when_dates(when, recorded)` is None → refused); 1.4 adds `02-29` in a leap year and five refusals including `02-29` in 2027. |
| CX-M2 | Medium | fixed | `parse_closes` accepts only commit lines and git's patch lines (`_PATCH_LINE`); anything else is `Malformed`. `read_landed` reads rows and closes in separate trys: a bad patch log gives `closes_why` "… NOT READ" and keeps the rows. 6.6b; T6i seen red. The strict parser read the real 60-day (323 commits, 215 closes) and 365-day (501, 264) logs with no malformed line. |
| CX-M3 | Medium | fixed | 5.1 adds the LITERAL `st-title` count 5 (`_sn509`'s five steps, read from the fixture); T5f (a group's last step dropped) dies on it. |
| CX-M4 | Medium | fixed | Task 9 Step 1 compares first-parent SHAs to `data-kind="pr"`/`"commit"` items only, and checks the count PER KIND; `row` items are counted against `parse_closes` on their own. |
| CX-L1 | Low | fixed | Task 3 Step 4 now asserts the escaped words `&lt;b&gt;t&lt;/b&gt;` in the `ag-note` after the computed title and `<b>t</b>` nowhere; and lists all 11 existing cases the full-suite run turned red, with their cause. |

## Verification

- Extract and run, plan at this commit, against `scripts/goal-tree.py` at `8831c012f`: 62 python blocks; 26
  REPLACE/WITH edits applied in order to an in-memory copy (each old text found exactly once); 4 impl blocks,
  6 case blocks: **37 of 37 cases passed** under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`. Cases 2.4d
  and 6.4b hold an instant inside the 2026-11-01 fall-back hour.
- Whole suite with the plan applied (every REPLACE/WITH plus the impl blocks of Tasks 1, 2, 6 and 8 inserted
  into the module, run from a scratch copy of `scripts/`): first run 87/90 then a NameError — the
  `page_fragment` defect above, fixed; second run **841 of 852**. The 11 red cases are the expected re-reads
  (6 from the computed titles, 5 because `main`'s end-to-end fixture records the undated `AG`, now refused),
  listed by name in Task 3 Step 4 with the fixture fix. Unpatched control: 852 of 852.
- Mutations seen red in this fold against the plan's own blocks: T2i (dies on 2.4d and 6.4b), T6h (6.4), T6i
  (6.6b). T5f needs Task 5's code.
- Merge-close measurement: see CX-H2. Real strict-parse: see CX-M2 (counts only; no row text read out).
- Mutation total re-counted from the plan's tables: 56 unique IDs (S1 22, S2 9, S3 25); pin 832 + 56 = 888.
- Gates: check-anchors, check-docs, check-plan-file-tags, check-reference-namespace `--base origin/master`,
  check-review-rounds — run on this commit.

REVIEW GAP: claude — alternation
