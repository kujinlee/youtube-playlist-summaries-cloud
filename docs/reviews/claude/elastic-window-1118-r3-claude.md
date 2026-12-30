Reviewed head: ba4ff67370a4db8e9951cc6707bbb907dde6d5df

Round 3, Claude half. `--self-test` ran: 122 of 122, rc 0. Real transcripts were read by keys, model, usage and times; no message text was printed (one constant was compared for equality only).

## Findings

### CL3-1 — MAJOR — a `<synthetic>` row is taken for a failed call, but 94 of the 96 in the main thread are the normal end of a quiet turn
- **Where:** `scripts/check-compaction-boundary.py`, `scan`: `if m.get("model") == FAILED_CALL: out["switched"] = True`; the comment on `FAILED_CALL` ("the row written for a failed call"); the docstring's "A FAILED CALL's row"; `scan`'s docstring; row 1118's "a `<synthetic>` row (a failed call, ...)".
- **Input:** W 200,000 (the owner's setting); `claude-opus-5-6` at 170,000; an agent running; then `{"type":"assistant","isApiErrorMessage":false,"closesQuietTurn":true,"message":{"model":"<synthetic>","usage":{"input_tokens":0}}}`; then a user row (a notification) 5 s before the offer.
- **What happens:** `allow-ceiling`, `no-headroom`, limit 200,000: the session is compacted while the agent runs. Without that row the same offer is `block-agent` with a ceiling of 300,000.
- **What should happen:** it is held. Nothing failed and the model did not change.
- **Evidence, the rows:** 99 `<synthetic>` rows in this project's transcripts, 96 of them in the main thread. Of those 96, 94 have `isApiErrorMessage: false`, no `error`, `stop_reason: end_turn` and the key `closesQuietTurn: true`. Only 2 in the main thread (and 3 sidechain rows) have `isApiErrorMessage: true` with an `error`. 89 of the 94 follow a `stop_hook_summary` row; 89 hold the harness's constant "No response requested.".
- **Evidence, how often it matters:** the 94 are dated 2026-12-09 to 2026-12-30. Running this branch's `scan` and `signals` over up to 6,000 lines before each, 73 of 94 had an agent or a Monitor open. That is the state the hook exists for: the coordinator ends a turn quietly BECAUSE an agent is running. 13 were already at 160,000 or more, on a 1M model, with a signal open. That count comes from sessions compacted near 160,000 to 188,000; with holds up to 300,000 a session spends longer in the range, so more would fall in it.
- **Evidence, the hook run through `compaction-boundary.sh` in a scratch project:**

| Version | W | no such row | quiet-turn row | real API error row |
|---|---|---|---|---|
| origin/master | 200,000 | allowed | allowed | allowed |
| `7be1a8400` | 200,000 | held | allowed | allowed |
| `ba4ff6737` | 200,000 | held | **allowed** | allowed |
| origin/master, `7be1a8400` | 300,000 | held | held (size read as 0) | held (size read as 0) |
| `ba4ff6737` | 300,000 | held | **allowed** | allowed |
| with the fix below | both | held | held | allowed |

- **Severity:** it errs early, so no session is held past a limit or wedged. It is Major because the stated rule ("held while work is running", "a failed call") is not what the code does on the usual row. Round 1's CL-3 and round 2's ruling both accepted the exception as one for failed calls; the measurement shows that premise is wrong.
- **Fix (tried in a scratch copy, suite 122 of 122):** set the note only when the row is not marked as no error: `out["switched"] = out["switched"] or d.get("isApiErrorMessage") is not False`. Size and model still stay, a switch noted before the row still stands, and a row without the key still errs early. Add a case with a quiet-turn row (held at W 200,000) beside one with `isApiErrorMessage: true` (allowed), one with a switch before the quiet-turn row (allowed), and a mutation. Correct the four sentences named under Where.
- **Caused by the previous round's fix:** in part. At W 300,000 the early compaction is new with it, and so is the name "failed call" in the code. At W 200,000 the result was already the same at `7be1a8400`.

### CL3-2 — MINOR — two clauses of the new rule can be lost with no case red
- **Where:** `scan`, the `<synthetic>` branch and `elif isinstance(u, dict)`; the self-test cases for both.
- **Input and result**, each a change in a scratch copy, suite still 122 of 122:
  - "the model stays" after such a row: adding `out["model"] = FAILED_CALL`, or `= None`, survives. The model also selects `modelSettings[<model>].autoCompactWindow` in `window`, so W would be read from another place.
  - "a row that names no model changes the size": `elif isinstance(u, dict) and m.get("model"):` survives. The size would then stay at an older, smaller value and a hold could pass the ceiling.
- **Why Minor:** the first needs a per-model setting; no row of the second kind exists in this project's transcripts (the count of real-model or unnamed rows with a zero or absent usage was also 0).
- **Fix:** one input with only a `modelSettings` entry for the real model, followed by such a row; and one unnamed row whose size crosses the ceiling, asserted on the logged `ctx`.
- **Caused by the previous round's fix:** yes for the first; the second was the subject of that fix.

### CL3-3 — MINOR — two docstring sentences still say "the last assistant message"
- **Where:** the module docstring: "L comes from the model of the last assistant message", and in the W paragraph "<model> is the last assistant message's model".
- **Input:** a `<synthetic>` row, or an unnamed one, as the last assistant row.
- **What happens:** both use the last row that NAMED a real model, as `scan`'s docstring says. The sentences were true before the fold.
- **Fix:** "the last assistant reply that names a model", in both places.
- **Caused by the previous round's fix:** yes.

## Held

1. **Orders of rows.** A program ran all 41,370 sequences of 1 to 4 rows over 14 row kinds (1M replies at three sizes, 200k replies at two, both switch rows, a `<synthetic>` row with and without usage, unnamed rows at two sizes, two sidechain rows, user text), each at W 180,000, 200,000, 300,000 and 600,000: 165,480 evaluations against a rule written separately. Every shorter suffix is itself in the set, so cut tails are covered. No hold past 90% of the limit or past 1.5 W where the tail names a model, and no early release where that rule says hold. 990 holds were past 180,000 with an unknown model: every one is a tail with NO named reply, at W 300,000 or 600,000. That is the docstring's stated bound for an absent model ("LATE"), and no such row is on disk. The oracle follows the brief in treating `<synthetic>` as a failed call, so it cannot see CL3-1.
2. **Failed calls.** A tail of only such rows is `allow-cannot-run`. No usage field, and 50 in a row, or a user prompt after them: the size and model stay and the limit is 200,000. The next real reply always clears the note, and at W 180,000 or more the compaction is allowed at once, so nothing is wedged. On disk the runs are 1 long (86) or 2 long (5) in the main thread. "Early for so long that it stops doing its job" is CL3-1.
3. **Fail open.** Through the real `.sh`: a bad line, a usage that is text, a missing transcript, a FIFO, broken JSON, an empty payload and a list payload all gave rc 0, no block decision and `allow-cannot-run`, in at most 0.4 s. A held offer printed exactly one decision.
4. **Mutations.** The four newest each went red through the exact case named. Dropping the string test, the non-empty test, the sidechain skip or `not subagent` also goes red. Survivors: CL3-2, and requiring a usage field on a `<synthetic>` row (every real one has it).
5. **Sentences.** The changed sentences on a switch, on an unnamed row, and `scan`'s on `ctx`, `model` and `switched` match the code, apart from CL3-1 and CL3-3. "Usage 0" holds for all 99 rows now on disk.
6. **Loosening.** Over all sequences of 1 to 3 rows, compared with master's script: every offer that master allows and this branch holds is on a 1M model with the agent open, below 1.5 W, at W 180,000 or 200,000. None other.

## Not checked

1. Sequences longer than 4 rows, and a tail cut by the real 8 MB limit; the cut was modelled by leaving rows out.
2. What Claude Code does with a block after a prompt that was too long. At a W below 180,000 (150,000 tried) an offer after a real failed call is still held up to 180,000; master holds it too, so it is not new.
3. A stdin held open and a snapshot that hangs were left to the suite's own cases.
4. The older mutations; `check-plan-code.py --mutate` was not run, as the brief says.
5. The vendor's list of models, and the 682 compactions and 2,498 offers in row 1118, were not re-derived.
6. A subagent's offer: decided, not examined beyond its case.

VERDICT: NOT CONVERGED
