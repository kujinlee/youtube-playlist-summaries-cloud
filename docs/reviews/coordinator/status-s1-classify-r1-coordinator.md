# Round 1 — `status-s1-classify` (backlog #471 slice S1) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: status-s1-classify
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: owner-list-cli, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: classifier-suite, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: value-walker, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: owner-list, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: owner-list-cli, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: owner-list, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: owner-list-cli, disposition: fixed}
```

Codex: NOT CONVERGED (2 Medium). Claude: NOT CONVERGED (1 Medium, 5 Low). Both reviewed `f5105d51c`; both
reproduced `--owner-list` at 920 rows (828 settled + 92 to the owner) and found no wrong settlement in their samples.
R1-CX-M1 and R1-CL-L2 are one defect (an `--owner-list` exit that reads clean without having read the backlog) and
are folded once. Self-test 27 → 32 cases; manifest 15 → 28 mutations.

**Folded (one agent), one line per finding — fixed, and the case that now pins it:**

- **R1-CX-M1** — fixed: `owner_list_main` refuses (rc 2, CANNOT RUN … NOT CHECKED) a backlog with no rows, rows that
  do not reconcile with the file's numbered table lines (`row_lines`, read from the text, not from the parse), a
  repeated number, and a `ShapeError` (a short row escaped as a traceback before — found while writing the case).
  Pinned by `the owner list refuses a backlog it cannot read whole` (empty file, no table, a stub parser that drops a
  row); mutation `rows that do not reconcile with the numbered lines are not refused`.
- **R1-CX-M2** — fixed (suite gap): case 1.1 asserts `NEEDS_YOU == "needs-you"`; case 1.3 compares `WORD_MAP` with an
  independent literal map; a parked row beside a tick is asserted contradicted. Pinned by `the four values are these
  four, in this order`, `every mapped word maps to one of the four`, `a parked or needs-you value beside a tick is the
  owner's`; mutations `NEEDS_YOU names another value`, `the word map sends FILED to done`, `a parked value beside a
  tick is not contradicted` — each the reviewer's surviving mutation.
- **R1-CL-M1** — fixed: the walker skips every function whose name STARTS with a suite name, so `_self_test_body`
  and `_self_test_cases*` are skipped. Pinned by `no other script states the four values` (two new temp-tree forms);
  mutation `the walker skips only the exact suite names`.
- **R1-CL-L1** — fixed (suite gap): case 2.4 asserts the `owner` split for 1.14's stacked row (`unmapped` 1, the item
  reason 0). Pinned by `the counts add up to the rows read`; mutation `counts files a row under its last reason`.
- **R1-CL-L2** — fixed with R1-CX-M1: the unread-line, short-row, no-`.git` and no-commit exits each have an input.
  Pinned by `the owner list refuses a backlog it cannot read whole`; mutations `a line the parser left unread is not
  refused`, `a failed git rev-parse is not refused`. ⚠ The first sweep left the rev-parse mutation SURVIVING: with no
  `.git` the new `git status` refusal answers the same input. The `no commit` input (rev-parse fails, status succeeds)
  isolates it; with the mutation applied by hand it reads `rc 0, 2 rows read` — red.
- **R1-CL-L3** — fixed (suite gap), three parts: the cap (`an ask over the store's cap is refused, and nothing is
  written`, cap+1 refused with its size named, cap written; mutation `the ask's size cap is not checked`); the 80-char
  head (`a long status is cut to 80 characters in the ask's table`; mutation `the status head is not cut`); the
  stacked-reason sort (`the list is grouped by first reason then row number` gains row 15; mutation `the owner list
  sorts on the last reason`).
- **R1-CL-L4** — fixed: the tick contradiction is `value in STATUSES and value not in CLOSED`, so `needs-you` beside
  a tick is the owner's. Pinned by `a parked or needs-you value beside a tick is the owner's`; mutation `a needs-you
  value beside a tick is not contradicted`. Moves no real count (0 rows settle needs-you).
- **R1-CL-L5** — fixed: the plan's interface reads the WORKING TREE, so the label is kept and marked —
  `Measured at <HEAD>+dirty` when `git status --porcelain -- docs/backlog.md` is non-empty (a failing `git status`
  is refused). Pinned by `a count over an edited backlog says its file is not the commit's`; mutation `an edited
  backlog is labelled with the bare HEAD`.

**Red before the fix, shown:** with the cases written and the code unchanged the suite ran 28/32 — R1-CL-M1, R1-CL-L4,
R1-CX-M1/R1-CL-L2 (`RAISED ShapeError`) and R1-CL-L5 red. The suite-gap findings (R1-CX-M2, R1-CL-L1, R1-CL-L3) had
correct code; their red is each named mutation, killed by the scoped sweep.

**`--owner-list` after the fold:** unchanged — `920 rows read. Settled: open 521, parked 3, needs-you 0, done 304.
Left to you: unmapped 56, contradicted-by-tick 25, done-word-reads-open 2, needs-you-candidate 0,
item-tick-without-severity 9`; the reconciliation passes on the real file (920 numbered lines, 920 rows).

Round 2: one half (alternation).
