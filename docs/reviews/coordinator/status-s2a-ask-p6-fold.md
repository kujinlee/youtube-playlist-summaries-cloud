# Phase 6 fold — `status-s2a-ask` (backlog #471 slice S2a) — coordinator

The fold of `docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md`. Round 3 found
thrashing in the answer protocol (`status-s2a-ask-r3-coordinator.md`, Q5), so Phase 6 fired. This file is not a
review round: it records what the redesign changed, how each open finding ended, and the measurements behind it.

## What changed

- **`eadb0cc76`**: one total function, `row_states` (`scripts/backlog_status.py`), gives every listed row exactly
  one state: unlisted / gone / decided / superseded / moved / ready / waiting. The first match wins. `--apply` and
  the page's `gather` both read it. The ask's jurisdiction over a row ends when `--apply` writes it.
  - `apply` writes only `ready` rows.
  - `--apply --base <ref>` runs `rederive`. It restores this ask's rows decided since the base, so an answer
    corrected before the merge is applied again from the base.
  - `report_line` states only what it reads, never a cause.
  - `applied_state`, `changed` and `reanswer_line` are deleted.
- **`b8be09acb`**: the mutations follow `row_states`. 28 mutations bound to deleted code were removed and 29
  were added: 22 to `backlog_status.py`, 7 to `gen-status-ask-page.py`. The self-test of `gen-status-ask-page.py`
  gained a seeded property case, `property_classes(0, 200, 22)`.
- **This commit pair**:
  - The pins in `scripts/mutations/expected_mutations.py` were still 92 and 26, so the harness refused before
    measuring anything. They are now 98 and 21.
  - `scripts/sweep-costs.json` re-times both targets: 17 s and 13 s.
  - `scripts/sweep-growth.jsonl` records 173 s.
  - The walkthrough page is rebuilt from the committed code.
- **The fixture-variation gate** found 8 parameters that the suites passed with only one value: the 5 of
  `rederive` and the 3 of `property_classes`. Two calls now vary them:
  - `rederive` is called a second time for the other ask, over a different base.
  - A second, short property case runs seeds 5000–5019 with 30 steps.
  - The suites now pass 74/74 and 28/28.

## Dispositions

```yaml
fold: phase-6
subject: status-s2a-ask
review: docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md
findings:
  - id: R2-CX-H1
    severity: high
    component: ask-answer-protocol
    disposition: fixed          # fixed in r2; the patched mechanism is replaced by row_states, property run 0 classes
  - id: R2-CX-M1
    severity: major
    component: gen-status-ask-page
    disposition: fixed          # fixed in r2, still held: read_answers keeps "item other" apart; self-test case "an Item Other is drawn on the Item card"
  - id: R2-CX-M2
    severity: major
    component: ask-closing
    disposition: fixed          # fixed in r2, still held: the closed-early and follow-up cases in both self-tests
  - id: R2-CX-M3
    severity: major
    component: gen-status-ask-page
    disposition: fixed          # fixed in r2; gather now reads row_states, property run 0 classes
  - id: R3-CL-M1
    severity: major
    component: ask-answer-protocol
    disposition: fixed-by-construction   # a decided row is out of the ask's jurisdiction; apply never rewrites it
  - id: R3-CL-M2
    severity: major
    component: ask-answer-protocol
    disposition: fixed-by-construction   # the Item field no longer gates a correction; --apply --base re-derives
  - id: R3-CL-M3
    severity: major
    component: gen-status-ask-page
    disposition: fixed-by-construction   # a deleted row reads "gone"; gather raises only on an unregistered ask
  - id: R3-CL-m1
    severity: minor
    component: ask-closing
    disposition: fixed          # "unanswered" is gone; an Other answer reads waiting or closed early, not decided
  - id: R3-CL-m2
    severity: minor
    component: ask-answer-protocol
    disposition: fixed-by-construction   # reanswer_line is deleted; report_line names no cause
  - id: R3-CL-m3
    severity: minor
    component: ask-answer-protocol
    disposition: fixed-by-construction   # `changed` is deleted; its successor mutants are all killed (below)
  - id: R3-CL-i1
    severity: info
    component: gen-status-ask-page
    disposition: fixed          # an unlisted row is drawn in its own group (state "unlisted"); self-test case "every row state is drawn, never refused" and property class P8
```

Counts: 11 findings. 6 fixed, 5 fixed by construction, 0 deferred, 0 filed.

## Stop condition §2: each check and its observation

| §2 says it FAILS if | Observation at `b8be09acb` | Result |
|---|---|---|
| `applied_state` or `reanswer_line` exists | `grep` over `scripts/`: neither is defined; the one substring hit is the self-test helper `_applied_states` (gen-status-ask-page.py:808) | holds |
| `gather` raises on a row's state | `gather` has one `raise`, for an unregistered ask; every state renders | holds |
| `apply` writes a non-ready row | the only write sits under `if s["state"] == "ready"`; `rederive` restores base lines by design | holds |
| a report names a cause | `report_line` sentences read state and value only | holds |
| the property run shows any class | 0 classes in both ranges (below) | holds |

## The property-run defects (N1–N4) and N3, one observation each

The observations come from a scratch probe over a copy:

- **N1**: a second `--apply` is idempotent (`True`), and row 5 keeps its 🟠 glyph.
- **N2**: no row reads "unanswered". Rows read "waiting, no item yet" or "CLOSED EARLY … not decided".
- **N3**: `pending_errors` does not raise on a departed row. It returns the recovery sentence
  "`--apply --ask <ask> --base <the PR's base>`".
- **N4**: a plain re-apply after a pre-merge correction leaves the gate red. `--apply --base` turns it green,
  and the row reads "parked".

## Property numbers

| Seeds | Steps | Classes | Wall time |
|---|---|---|---|
| 1000–1599 | 22 | 0 | 30.9 s |
| 2000–2599 | 30 | 0 | 40.2 s |
| self-test 0–199 | 22 | 0 | inside the suite |

## Mutations

Every P6 mutant was run by hand on a detached copy. A mutant counts only if its own named case was in the
`[FAIL]` list.

- `backlog_status.py`: 22 of 22 killed by their named case (98 in the manifest).
- `gen-status-ask-page.py`: 7 of 7 killed by their named case (21 in the manifest).
- No attribution was changed.
- `check-plan-code.py --mutate . --only scripts/gen-status-ask-page.py` was **REFUSED LOCALLY**. It predicted
  13.4 min against the 10-min budget, so the sweep runs on the PR's CI shards.

## The 5-visit simulation

`sim5.py` ran on a detached copy at `b8be09acb`.

- Visit 1: 1 row applied.
- Visit 2: 8 rows applied.
- Visit 3: `--base HEAD` correction. Row #23 changed from open to parked, and `--check` returned 0.
- Visit 4: a hand edit to #20 survives a later "done" line. The card says that answer is not written.
- Follow-up: 73 rows listed, and none overlaps the rows already answered. A second follow-up while one is open is
  REFUSED.
- Visit 5: 73 rows applied.
- Final checks: `--check` returned 0, and `check-ask-store` returned "ok — …".

## Notes

- A detached copy has no `node_modules`, so the page's `node --check` cases report CANNOT RUN there. A symlink
  to the main checkout's `node_modules` fixed it.
- The rebuilt page passes `node --check` over its 3 scripts.
