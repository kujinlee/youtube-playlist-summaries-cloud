Reviewed head: 0a38e5f5a5cdf98c1a647d4a9cebd0fc6b30a0c1

# build-997, round 3, Claude half: the combined goal-tree batch

Subject: `git diff tooling-fixes-1224...HEAD -- scripts/`, the combination of backlog #997, #999, #1030, #1032 and #1036.

## Findings

### CL-1 (MINOR): after a new agenda is recorded, a replayed snapshot says "EXPIRED — no current agenda"

- **Where:** `scripts/goal-tree.py`, `main`: `shown = live if live is not None else (log[-1] if log else None)` for `--print`,
  and `write_page(..., live=None, ...)` for a bare `--page`. The words come from `agenda_heading` and `needs_lines`.
- **Input (run through `main` on a temporary root, `gh` and `git fetch` stubbed to fail):**
  1. `--record-agenda A` at 08:00, A ending 09:30; one snapshot logged at 08:01.
  2. `--record-agenda B --print` at 10:01, B ending 12-25 02:00.
  3. `--print` at 10:02, and `--page --out <file>` at 10:04, with no `--snapshot`.
- **What happens:** step 2 prints `agenda recorded at 2026-12-24 10:01`, and a few lines below it
  `NEEDS YOU — no decision waits on you, and the agenda EXPIRED 2026-12-24 09:30 — no current agenda` and
  `AGENDA — EXPIRED 2026-12-24 09:30 — no current agenda (set 2026-12-24 08:00 · A)`. Step 3 says the same, in the text
  and on the page. It lasts until a COMPLETE run logs a snapshot; an incomplete one is not logged.
- **What should happen:** these modes should not state that there is no current agenda from a snapshot older than the
  agenda log. Either read the agenda log's newest record beside the replayed snapshot, or say that a newer agenda was
  recorded at 10:01 and is not in this snapshot.
- **Bound:** a reading that derives is right: at 10:02 `--agenda` and `--snapshot --print`, and at 10:03
  `--snapshot --page`, all showed B as current although each run was incomplete. The replay does print
  `age: set 0 h 01 m before this snapshot (2026-12-24 08:01)`, so its age can be found.
- **Who meets it:** the owner's `/agenda` script rebuilds the page and then runs a bare `--print`, and it drops the
  `age:` line. When that rebuild is incomplete, it reports no current agenda after one was recorded. (Read, not run.)
- **Cause:** the replay is older than this branch (the same `shown = …` line is in `tooling-fixes-1224`), which showed
  the old agenda as "the current plan". Backlog #997's wording turned that into a statement that no agenda is current.
  No merge caused it. It is not covered by a ruling I read.

## Held

1. **Expiry.** One agenda was drawn in `--print`, `--agenda`, the page's agenda section and NEEDS YOU, with the clock at
   2026-12-24 10:00. All four agreed each time:

   | `until:` | Result |
   |---|---|
   | 10:00 (exactly now), 09:59, 2025-12-31 23:59 | EXPIRED |
   | 10:01, 2027-01-01 00:00 | current |
   | absent | current, `end NOT DECLARED`; NEEDS YOU says nothing of it |
   | `2026-12-24 9:59`, `5`, empty, 2026-02-29 | MALFORMED, and NEEDS YOU says the agenda was NOT READ |

   Through `main`, `--record-agenda` refused a file with no `until:` and one with an unpadded hour (rc 1). With an
   expired agenda logged and an incomplete live run holding a new one, all four showed the new one.
2. **One reading.** With a current agenda logged and a live run whose agenda was malformed, absent or expired, NEEDS YOU
   and the agenda section described the live run's agenda on the page, never one each.
3. **`--landed` and `--status`.** `landed_report`'s lines were passed to `run_status` over one 11-task plan in five
   states (named, failed merged log, phrase nobody carries, undeclared, `tasks-from:` a missing file). `--status`
   quoted the same count or the same NOT READ each time. Named: 1, 2, 3, 5b, 8. Not named, correctly: `Other Task 6`, a
   subject with no PR number, `Tasks 12026-12-23`, `Task 3rd pass`, `Tasks 1-1-1`, `Zeta planning Task 10`, and a range
   with a 5,000-digit end, which did not raise. Neither command says done. All 11 boxes were ticked, and that count
   stayed labelled hand-ticked, NOT VERIFIED. On the real wave 2 plan `--landed` says 15 of 18, Tasks 3 and 4 by PR #731.
4. **Merges.** All five branches are ancestors of HEAD. Compared by set, per branch:
   - No backlog row number lost or duplicated; no line of `sweep-growth.jsonl` or `decision-log.jsonl` lost.
   - `goal-tree.json` lost no mutation name against build-997, fix-1036, fix-1030 or tooling-fixes-1224, and three
     against build-999: the 2 + 1 that fix-1036's growth rows say were retired. The batch's other manifests lost none.
     One name in `check-explain-waves.json` is missing against the four older branches; tooling-fixes-1224 lacks it
     too, so this batch did not lose it.
   - In `goal-tree.py`, two case names differ (`--print leads with …`, `no agenda derives to None …`); both are present
     reworded for the new behaviour. The other lost strings read as replaced wording or patterns, not cases.
   - Edge pin: measured alone, the edge set is 468 with hash `7d67951db32a75f7`, equal to the pin. The four edges its
     comment names are all there.
5. **Rows 997, 999, 1030, 1032, 1036** say what the tree does. Row 1032 says the owner's script does not use `--agenda`
   yet, which is true. The PR numbers are provisional, as the brief says.
6. **Docstrings and help.** The stated case counts of the six suites that passed equal what they ran (below). The
   `--landed` exit 2 and the `--agenda` exit 2 over a hole, as their help says, were both observed.

**Suites and gates run:**

| Command | Result |
|---|---|
| `goal-tree.py --self-test`, whole, HOME temporary | 1101/1101, rc 0; no backlog #862 case red, so no rerun |
| `check-plan-progress.py --self-test` | 73/73 |
| `begin-plan.py --self-test` | 153/153 |
| `gen-work-lines.py --self-test` | 58/58 |
| `check-plan-task-order.py --self-test` | 23/23 |
| `backfill-work-lines.py --self-test` | 269/269 |
| `check-shipping-sets.py --self-test` | **201/241, NOT a pass** (see Not checked) |
| `check-plan-code.py --anchors .` | rc 0, 122 manifests, 10,239 entries |
| `check-docs.py`, `check-ratchet-contract.py` | rc 0 |
| `check-sweep-growth.py` | rc 0, growth 2,728.7 s within an allowance of 2,756 s |

## Not checked

- `check-shipping-sets.py --self-test` had 40 red cases. This worktree has no `node_modules`, and most of the failures
  name the quote check that needs its CommonMark renderer; the rest are `--closure` runs that exited 2 the same way or
  gave no output. I infer one cause and did not prove it: I did not run the suite with `node_modules` present, so CI
  has to settle it. Only the edge pin was measured apart from it.
- No mutation was executed. Names, counts and anchors were compared; whether each still goes red is the sweep's to say.
- `--status` through its real child process: its input was `landed_report`'s own output, not a spawned `--landed`.
- A live `--agenda` or `--snapshot` against real GitHub data, and the served page.
- Case names of 14 characters or fewer, and names built from an f-string beyond their literal parts.

VERDICT: CONVERGED
