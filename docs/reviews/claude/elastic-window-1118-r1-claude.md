Reviewed head: b1bd203c3489b69ec9bb34d858728dae1e637089

`python3 scripts/check-compaction-boundary.py --self-test` ran here: 115/115, 0.5 s. The hook was run as a process over a
scratch project and a scratch HOME, the commit's version and its parent's side by side. "ctx" is the hook's own count.

## Findings

### CL-1 — BLOCKER — after a switch from a 1M model to a 200k one, the hook holds the session past the new model's limit
- **Where:** `scripts/check-compaction-boundary.py:508` (`native_limit(... scanned["model"] ...)`), with `scan`, which
  takes the model from the last assistant row only.
- **Input:** W 200,000; last assistant row `claude-opus-5-6`, ctx 250,000, one agent open; then the user rows
  `<command-name>/model</command-name>`, `<local-command-stdout>Set model to ... Haiku 4.5 ...`, and a new prompt 5 s old.
- **What happens:** new: `block-agent`, ctx 250000, ceiling 300000. Parent commit: `allow-ceiling`, ceiling 180000.
  So this is new at this setting. The next request carries 250k tokens to a model that takes 200k.
- **What should happen:** allow. The model that will be called is not the one the last row names.
- **Reach, stated so the severity can be weighed:** it is a Blocker by the brief's definition (held past the model's
  limit), not because it is frequent. The 7 main transcripts on disk hold one model switch, Opus 5.5 to Opus 5.6, both 1M.
  It is not a permanent wedge IF the failed call writes a `<synthetic>` row with zero usage, as the 94 such rows on disk
  have: with that row added the hook answers `allow-ceiling`. What Claude Code does between the block and that row was
  not observed. The 5-minute idle rule does not help, since the new prompt is fresh activity. At W 300,000 the same
  input is held by both versions (ceiling 450,000), so there the hole is older than this commit.
- **Fix:** the transcript does record the switch before the first call on the new model (seen: `/model` rows at
  02:50:54, first row of the new model at 02:51:15). Have `scan` note a `/model` record that comes after the last assistant
  usage, and pass `None` to `native_limit` then. Add a case with that input, and one where a later assistant row on
  a 1M model restores the hold. A switch the transcript does not record stays a bound to state in the docstring.

### CL-2 — MAJOR — "keeps the older rule ... which is early, never late" is false for a 200k model at a W above 200k
- **Where:** `scripts/check-compaction-boundary.py:25-27`, a sentence this commit rewrote to cover "any other id (older,
  undocumented, ...)"; the code is `ceiling`, `native or min(n for n in CONTEXT_LIMITS if n >= w)`. The same promise is in
  `docs/optimization-register.md:46` ("nor 90% of the model's limit").
- **Input:** W 300,000 at the top level of the settings, model `claude-haiku-4-5-20251001` (also `claude-opus-4-6`), ctx
  199,000, one agent open.
- **What happens:** `block-agent`, ceiling 450000, for both ids. That is late: past 90% of 200k and on past the limit.
  The parent commit gives the same verdict, so the BEHAVIOUR is not a regression; the statement is wrong. The hook reads
  the raw setting, while Claude Code caps it at the model's window, so W does not prove that the model holds W.
- **What should happen:** the sentence and the code agree.
- **Fix:** smallest: say that it is early only while W is at most 200k, and that above it a 200k model is held too long.
  Or close it: have `native_limit` return 200,000 for an id that `MODEL_RE` parses and that is not on the 1M list, and
  keep `None` for ids it cannot parse. Every hold on such a model then ends at 180k.

### CL-3 — MINOR — the main session is not held when its last assistant row is `<synthetic>`, against row 1118's own "Fails if"
- **Where:** `scan` (a synthetic row's zero usage and its model replace the real ones); row 1118 of `docs/backlog.md`.
- **Input:** W 200,000; `claude-opus-5-6` at 170,000 with an agent open, then a `<synthetic>` row with usage 0.
- **What happens:** `allow-ceiling`, ctx 0, ceiling 180000. The docstring does list `<synthetic>` under the older rule, so
  this is a stated choice and errs early. But row 1118 fails "if, on such a model and an agent running, an offer below
  300,000 is allowed", and this is one.
- **How often:** 46 of the 2,504 logged offers at W 200,000 have ctx 0, most of them probably subagents' offers. At least two
  look like main-session compactions with an agent running: 12-10 04:10 (compacted 102 s later at 171,286) and 12-28 05:26
  (32 s later at 167,585), with no other offer from that session in between.
- **Fix:** name the exception in the row. Do NOT simply skip synthetic rows in `scan`: that row is what ends CL-1's hold.

### CL-4 — MINOR — the version limits of Sonnet and Fable are not pinned by any case
- **Where:** `scripts/check-compaction-boundary.py:133`; the cases at `:925` and `:929`.
- **Input and result:** in a scratch copy, each of these left the suite at 115/115: `"sonnet": (4, 6)`, `(5, 1)`,
  `(5, 6)`; `"fable": (5, 2)`. The first matters most: it would give Sonnet 4.6 a 1M limit and hold it to 300k. Opus has
  both neighbours pinned (4.6 out, 4.7 in); Sonnet has only 4.5 out and 5.6 in.
- **Why not Major:** the line is covered, the shipped values are what the docstring says, and only the exact edge is open.
- **Fix:** add `claude-sonnet-5` and `claude-fable-5` to the 1M case, `claude-sonnet-4-6` to the not-1M case, and move
  the Sonnet mutation from `(4, 5)` to `(4, 6)`.

### CL-5 — MINOR — the list of settings with no headroom is incomplete
- **Where:** `scripts/check-compaction-boundary.py:35`: "a W of 180k-200k under a 200k L, or 900k-1M".
- **Input:** `CLAUDE_CODE_DISABLE_1M_CONTEXT=1`, W 300,000, ctx 199,000, an agent open.
- **What happens:** `allow-ceiling`, ceiling 180000, no headroom. Under a 200k L that is so for EVERY W from 180k up
  (run: 180,000 to 1,000,000), because the variable now makes L 200k whatever W is. The behaviour is right.
- **Fix:** "a W of 180k or more under a 200k L, or of 900k or more under a 1M L".

### CL-6 — MINOR — three clauses of the new lines can be lost with no case red
- **Input and result:** scratch copy, suite still 115/115: (a) `"no"` removed from the false values of the disabling
  variable, which the docstring names; (b) `SUFFIX_1M_RE` widened to `claude-.+\[1m\]`; (c) `agent_type` also read as the mark
  of a subagent, although `agent_id` alone is the rule. (a) and (c) fail early; (b) admits only odd ids. None can cause
  harm alone.
- **Fix:** add `"no"` to the false-value case and an offer with only `agent_type` to the subagent case.

## Held

1. **Refuted by CL-1** (and by CL-2 above W 200k, as before the change). The other inputs were run and are safe: a sidechain
   row last is ignored, in both directions; a `<synthetic>` row last is allowed at W 200k; `us.anthropic...-v1:0` and `@date`
   ids get 180k; `-YYYYMMDD` is not read as a minor version; the disabling variable gives 180k; a last assistant row over
   8 MB back, a cut last record and an empty transcript are `allow-cannot-run`. A row with no model keeps the earlier
   row's. `claude-haiku-4-5[1m]` is held to 300k, as the stated suffix rule says; no row of the 7 transcripts carries `[1m]`.
2. **Held.** A model that is a list or a number, and an `agent_id` that is a list, a dict or a number, all exit 0 with one line
   of output. Every run took 0.09 to 0.18 s. Through the real `.sh`: one block decision; with the check made to exit 3, exit
   0, no decision, and the snapshot ran. The change adds no file read, no wait and no process.
3. **Held.** Through the process at W 200k on a 1M model with an agent: 299,999 blocked, 300,000 allowed; idle and
   no-signal allowed. Grid of 13 values of W by ctx 0 to 1,100,000:
   - unknown model: `ceiling` and `decide` identical to the parent at every point.
   - 1M model: same above W 200,000. At 100,000 and 120,000 only the logged limit differs. At 130,000 and 150,000 the ceiling
     goes from 180k to 195k and 225k (1.5 x W, no longer cut by a 200k limit). At 180,000, 199,999 and 200,000 it goes
     from no headroom to 270,000, 299,998 and 300,000, which is the purpose.
   - variable set: same up to 200,000; above it the ceiling drops to 180k and nothing is held, which is safer.
   - idle or without a signal, nothing was blocked anywhere in the grid.
4. **Held.** `compaction-state.py:25-30` records the measurement and says the main agent's PreCompact payload and a named
   teammate's were NOT observed. The captures made since then supply both: under the live session's folder, 15 subagent
   folders, 14 of them named teammates, all from `trigger auto`; and the session's own capture of 12-29 15:39, also
   `trigger auto`, in the main agent's place. At W 200k a subagent's offer is allowed whatever its parent's model is. At W
   300k it is still judged by the parent's size and signals, unchanged, and the docstring says so.
5. **Held for the manifest.** All 15 new mutations applied in a scratch copy; each went red through every case name it
   lists; the control was green. The manifest has 83 entries, as pinned. Of 23 changes of my own to the new lines, 8 went
   unnoticed: four are CL-4, three are CL-6, and the last (the variable ignored for a subagent's offer) matters only
   at a W above 200k. One more, calling `.strip()` on a non-string `agent_id`, also passed and only fails open.
6. **Mostly held;** the exceptions are CL-2, CL-3 and CL-5. Checked against the data: all 2,504 offers at W 200k (2,498 when
   the row was written) are `no-headroom`; 169 held at 300k, the largest at 334,664; 683 automatic main-session compactions
   since 11-06, at 160,429 to 187,920 (682 when written). Note, not a finding: those sizes are Claude Code's own
   count, and the hook's ctx for the same moment was about 15,000 lower at the median of 313 pairs, so a compaction
   forced at ctx 300,000 is really somewhat larger. On a 1M model that is harmless.

## Not checked

- The vendor's documentation itself: no network. The list of models was taken as given, as the brief says.
- That Claude Code, at a setting of 200,000, goes on past it when blocked. The log shows it only for a setting of 300,000.
- What Claude Code does when a blocked compaction is followed by a call over the model's limit (CL-1).
- Which spelling a cloud provider's reply puts in the transcript. A bare `claude-opus-4-7` from one would be read as 1M.
- That the disabling variable reaches the hook's environment; the docstring already says this is not measured.
- The pairing of log rows with compactions in CL-3 and point 6 is by session and time, since the log does not record
  `agent_id`; it is an estimate.
- `check-plan-code.py --mutate` and the other CI gates were not run, by instruction. Row 1118 still says `PR #NNN`.

VERDICT: NOT CONVERGED
