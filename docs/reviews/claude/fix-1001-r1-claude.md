Reviewed head: 4a81386c4337e2835391d31e27ec452b60d105f4

# fix-1001 — round 1, Claude half

Subject: backlog #1001. `scripts/check-inventory.py` exited 3 (the D1 checkpoint) forever after the owner answered
Human step H4 on 2026-11-23. Diff reviewed: `git diff origin/master...HEAD` (f02639425, 4a81386c4).

Mandate: refute, not confirm. Every claim below was run in this worktree or in a scratch copy
(`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/1001rev/`).

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-inventory.py --self-test` | 336/336, rc 0 (6.6 s) |
| `python3 scripts/check-inventory.py` (live) | rc 0, `answered 2026-11-23: my next project`. The recorded `fired_over` equals the live sets (33 phase-1 rows, 22 at >= 3x) |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves exactly once: 120 manifests, 9494 entries |
| `python3 scripts/check-fixture-variation.py` | OK |
| `python3 scripts/check-sweep-growth.py --base origin/master` | OK, 18.4 s of growth against a 19 s allowance |
| `python3 scripts/check-selftest-counts.py` | **NOT RUN.** I stopped it after more than 3 minutes. Treat it as not run. The docstring's `336 cases` matches the suite's own count |
| `.github/workflows/ci.yml` | rc 3 is still turned into a `::warning::` and exit 0, and rc 1 and rc 2 still fail the job. Only the comment and the warning text changed. That is correct |

Hand mutations, each applied to a scratch copy of `scripts/` and run with `--self-test`:

| Mutation | Result |
|---|---|
| record date check turned off (`elif False`) | killed (335/336) |
| `_is_date` without `fromisoformat` | killed |
| `_answer_moved` checks only the phase1 key | killed (333/336) |
| `_answer_moved` drops the "no longer" direction | killed |
| the printed bar hard-coded to `my next project` | killed |
| `_is_relpath` allows `..` | killed |
| an absent record raises CannotRun | killed |
| the record loop skips every path | killed |
| `step` accepts any string | killed |
| `_over_3x` uses `>` instead of `>=` | killed (332/336) |
| **`_answer_moved` uses `pop = rows` (no phase-1 filter)** | **SURVIVED, 336/336.** See L2 |

## The exit codes

Each code is reached as documented:

- **rc 0:** the answer holds (`ans-same`, `ans-public`, `ans-repriced`, live), or the checkpoint did not fire (`ans-below`).
- **rc 1:** a record file is absent (`ans-norec`), or the record does not mention the date (`ans-nodate`). The checkpoint is not computed in either case.
- **rc 2:** a missing key, a bad shape, a bad date, an absolute path or a `..` path. Eleven cases.
- **rc 3:** the answer is null, or the answer is set and either id set moved (`ans-crossed`, `ans-fell`, `ans-pop`, `ans-left`, `ans-shrunk`).

The core question was whether a recorded answer can silence a firing that should re-fire. Through the code path, it cannot. The verdict of `_fires` is `2*|over| > |pop|`, which is a function of exactly the two id sets. Any change to either set that could change the verdict therefore moves one of them, and that re-fires. A row whose id is renamed also moves the sets and re-fires. Duplicate ids are refused first by `[duplicate]` (rc 1).

The weakness is not in the code path. It is in what certifies the answer: see M1.

## Findings

### Medium

**M1. A one-line data edit silences a re-fire, and the record check cannot tell.**
`scripts/check-inventory.py:454-462` (the `[answer]` check) and `:618` (`fired_over`).

The only thing that ties `checkpoint_answer` to the owner is this test: `answer["date"] in text` of some
`recorded_in` file. Two scenarios, both measured on a scratch copy of the live inventory:

1. **A crossing is silenced by refreshing `fired_over`.** A row crossed the 3x line, so the checkpoint correctly
   re-fired with rc 3 (`rows at >= 3x now also: goal-tree`). Rewriting `fired_over` to the current sets turns it
   back into rc 0. Nothing else is needed: no new date, no new record line, no new owner answer. The 2026-11-23
   record still "mentions the date". The design's own sentence, "re-fires when either set moves", therefore
   holds only until the next agent that wants a green check edits one JSON list. This is backlog #1001's own
   failure mode in reverse. An agent that misreads the situation does not have to write a duplicate ask. It
   can silence the stop instead, and the diff looks routine.
2. **A self-citing record with the wrong bar is accepted.** Set `recorded_in: ["docs/marketplace/inventory.json"]`
   and `bar: "the public bar"`. The check exits rc 0 and prints `answered 2026-11-23: the public bar ... recorded
   in docs/marketplace/inventory.json`. That is a false statement of the owner's answer, and the guard passes
   it. The inventory contains its own date, so it certifies itself. The real plan file also mentions
   `2026-11-23` in unrelated places (for example line 894, backlog #697), so the substring test does not
   locate the H4 answer even in the genuine record.

*Proposed fix* (cheap, keeps the design):
- (a) Require the record to contain a line that carries `H4`, the date AND the bar together. The plan's H4 row
  does: `ANSWERED 2026-11-23 ... the bar is "my next project"`.
- (b) Refuse `recorded_in` entries that are `MKT/inventory.json` or any other input the guard itself reads.
- (c) Bind `fired_over` to the record. One way: a short digest of the two sorted id sets must appear in the
  record line, printed by the guard on a re-fire ("to re-affirm, record: H4 ... fired_over=<digest>"). Refreshing
  `fired_over` then needs a new, visible line in the record file, which is the owner-facing act, not a
  silent JSON edit.

If (c) is judged too heavy, state the bound in the docstring at least: "an edit to `fired_over` alone
re-answers the checkpoint; the guard cannot tell who made it".

### Low

**L1. The record check follows symlinks out of the repository.**
`scripts/check-inventory.py:719-721`. `_is_relpath` refuses absolute paths and `..`, but `root / path` is
neither resolved nor contained. Measured: `docs/superpowers/plans/2026-11-11-marketplace-inventory.md` was made
a symlink to a file outside the tree containing `2026-11-23`, and the run exited rc 0 with the answer
"recorded" in it. Only a substring test is performed and nothing from the file is printed, so the impact is
small. Still, the brief's question "can it read outside the repo" is answered yes.
*Fix:* `f.resolve().relative_to(root.resolve())` (refuse, rc 2, on `ValueError`), or refuse `f.is_symlink()`
at any segment, as `record-review-verdict.py` does for its review path.

**L2. No case witnesses that `_answer_moved` counts phase-1 rows only.**
`scripts/check-inventory.py:182` (`pop = _phase1(rows)`). Mutating it to `pop = rows` survives the whole suite
(336/336). Every answered fixture is `costed(...)`, which yields three rows, all phase "1", so there is no
non-phase-1 row for the filter to drop. The mutation fails safe (it over-asks: a `later` row would appear as
"phase-1 rows now also"), but the population restriction the docstring states is unwitnessed. The 12-entry
manifest has no mutation on this line either.
*Fix:* add one answered case whose tree also carries a phase-`later` row (a `row(..., phase="later")` with a
cost at either side of the line), expecting rc 0. Add the `pop = rows` mutation to
`scripts/mutations/check-inventory.json`.

**L3. An internally inconsistent `fired_over` re-fires forever instead of being refused.**
`scripts/check-inventory.py:618`. The shape accepts an `over_3x` that is not a subset of `phase1`, and a
`fired_over` that describes a checkpoint which would NOT fire (`2*|over| <= |phase1|`). Neither can ever equal
a live firing, so the result is rc 3 for good, with a "different checkpoint" message that blames moved rows.
This fails safe, but it is a malformed answer, and the docstring says a malformed shape is rc 2.
*Fix:* in the shape, or as an `[answer]` error, require `over_3x ⊆ phase1` and `2*len(over_3x) > len(phase1)`.

### Info

- **I1. Backlog #1001 is not on this branch or on `origin/master`.** It was filed in commit a8481e67f, which is on
  branch `status-stays-current` only, together with `docs/asks/2026-12-18-marketplace-d1-public-bar.md`. The
  `note` in `inventory.json` cites that ask file, which does not exist on this branch. The closure tick
  (`open` → done) therefore cannot ride in this PR. Whoever lands it must order the two branches, or tick the
  row when `status-stays-current` lands, so that `check-backlog-closure.py` does not warn.
- **I2.** A `recorded_in` path that is a directory is reported as "which does not exist"
  (`is_file()` is false). The wording is slightly wrong and the rc 1 is correct.
- **I3.** `note` is an unchecked free-text field. That is fine, but it is also where the "re-affirmed 2026-12-18"
  claim lives, and nothing reads that claim. Under M1's fix (c), the re-affirmation would be a record line,
  not a note.
- **I4.** The accepted limit ("an hours change that crosses no line is never re-asked") is stated in the
  docstring and is true as measured (`ans-repriced`).

## Counts

BLOCKER 0 · High 0 · Medium 1 · Low 3 · Info 4

M1 is a cheap, concrete hardening of the one place the design trusts. Without it, the "re-fires when a set
moves" guarantee can be defeated by an ordinary-looking data edit.

VERDICT: NOT CONVERGED
