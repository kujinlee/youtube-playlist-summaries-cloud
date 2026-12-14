# Round 1 — `goal-tree-changed-since` (backlog #392) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-changed-since
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: fixed}
  - {id: R1-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: since-route, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: declined}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: since-route, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: since-route, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: declined}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: declined}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree-since, disposition: declined}
```

Codex: NOT CONVERGED (2 High, 2 Medium). Claude: NOT CONVERGED (1 High, 2 Medium, 4 Low). Both reviewed 7eb381c6f.
Every fixed finding was first reproduced by a case that went red on the unfixed code (11 in goal-tree.py, 7 in
explainer-serve.py), then fixed and green.

**Fixed:**
- **R1-CX-H1** — reproduced: `[garbage, 12:00]` asked for 13:00 answered "Nothing changed". `since_answer` now reads
  EVERY stamp and requires time order (equal stamps allowed) before any is used; an unreadable or out-of-order
  stamp is `unread`. Two cases (unread stamp first / in the middle / missing; out of order, with in-order and
  same-minute controls).
- **R1-CX-H2** — reproduced: `{"ok":true,"say":"Nothing changed"}` and a nonzero exit with a valid-looking answer
  were both passed on. The answer's schema is ONE table, `SINCE_FIELDS` + `SINCE_EXIT` in goal-tree.py; explainer-serve
  keeps a copy (two files, no import) and a goal-tree case reads that copy with `ast` and requires it EQUAL.
  `since_fault` refuses an unknown kind, `ok` disagreeing with the kind, an exit disagreeing with it, and a missing or
  mistyped field; any of these is `unread`. The page's `valid()` checks the same table, filled into `SINCE_JS` from
  goal-tree.py, so the page also shows only a whole answer. A goal-tree case asserts every answer it produces fits the schema.
- **R1-CL-H1** — reproduced with the reviewer's scenario (asked 15:20:20, a snapshot stamped 15:20 taken after it):
  the merge was missing. `pick_base` now compares a stamp's END (`_stamp_end`: a minute stamp ends a minute later, a
  seconds stamp a second later), so the base moves only earlier. The existing "snapshot logged AT T" case is
  re-pinned: the 20:00 snapshot is the base from 20:01.
- **R1-CL-M1** — reproduced: a one-snapshot log asked "yesterday" said "Nothing changed since 2026-12-12 00:00". With
  T before the log begins, the headline now opens "⚠ The log begins at X, which is not at or before T: what changed
  before X is NOT known." and is worded "since X", never "since T".
- **R1-CX-M2 + R1-CL-M2 (M2)** — reproduced: a no-Origin request with `Sec-Fetch-Site: cross-site` was answered, and
  `since_response` had no concurrency bound. The route now refuses (403, NOT read) a `Sec-Fetch-Site` that is present
  and neither `same-origin` nor `none`. A module lock allows one child at a time, and a second request gets
  503 "busy … NOT read" without running a child. The lock is released in `finally`, which a case pins after an
  answer and after a timed-out child.
- **R1-CL-L1** — reproduced: `1000000 days ago` raised `OverflowError` out of `--since-query`. The age form now
  refuses a count too large for a date. `since_request` also wraps `since_answer`, so any failure computing the
  answer becomes a named `unread`, exit 2, never a traceback.

**Declined:**
- **R1-CX-M1** (time zone) — the server binds 127.0.0.1, so the browser and the server run on one machine and use
  its zone. As a cheap visible bound, every answer's "Read as" text now ends `(this machine's time zone, <zone>)`.
  This is pinned by a case and a mutation.
- **R1-CL-L2** (yearless date later this year) — it is refused, never misread. A bound comment is in `_day_of`.
- **R1-CL-L3** (DST) — naive local times like the log's. A bound is in the `parse_since` docstring.
- **R1-CL-L4** (cost grows with the log) — about 3 s and 750 MB per query today, and M2 now runs one at a time.
  A bound is in the `since_request` docstring.

Mutations: goal-tree 769 → 780 (11 new, 1 re-bound), explainer-serve 305 → 312 (7 new, 2 re-bound). Each of the 21 new or re-bound
mutants was killed by the case it names, on a tree staged by the sweep's own `stage_tree` outside the repository,
with a green control per file (823/823, 559/559). Anchors, fixture-variation, ratchet-contract and check-docs are OK;
the 1053 s sweep growth of the whole branch is recorded in `scripts/sweep-growth.jsonl`.
