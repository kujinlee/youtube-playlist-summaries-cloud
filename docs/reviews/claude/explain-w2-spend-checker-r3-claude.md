Reviewed head: 393ec17d36865653206634f67a29bfcb0d62afdf

# Round 3 — `explain-w2-spend-checker` — Claude half (adversarial)

Subject: `scripts/check-spend-log.py`, `scripts/mutations/check-spend-log.json`,
`docs/marketplace/spend-log-wave-1-check.txt` and the ledger rows, diff `9f4d7278...393ec17d`. Mandate: refute that
the r2 fold (X2-H1 privacy, X2-M2 year rule, X2-M3 dropped coordinator records) is correct and complete.

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-spend-log.py --self-test` | 29/29 |
| All 25 mutations, each applied to a scratch copy OUTSIDE the repository (script + `fixture_git.py` + `ci.yml`; control 29/29) | every anchor resolves exactly once; all 25 KILLED, each by its named `expect` case (the named case's line reads FAIL) |
| Wave-1 dry run re-run with the command in the note's header, diffed against the note's body | byte-identical, rc 0 |
| Year-rule probes (`typed_span` driven directly) | below |
| Privacy probes (main/`grade`/`unlisted`/`coordinator_minutes` over planted values) | no transcript-derived value reaches output on any path I could construct; see L-findings for the non-echo gaps |

Year-rule probes (naive local, `typed_span(Run, now)`):

| Line | now | Result | Verdict |
|---|---|---|---|
| `12-09 19:13 → 19:40` | 2026-12-09 19:13 (Start exactly now) | 2026 | correct |
| `02-29 10:00 → 10:30` | 2032-03-01 00:00 | 2032-02-29 | correct |
| `12-31 23:50 → 01-01 00:10` | 2033-01-01 00:00 / 00:05 / 00:20 | 2032-12-31 → 2033-01-01 | correct (End in the following year read on Jan 1) |
| `01-01 00:05 → 00:30` | 2033-01-01 00:40 | 2033 | correct |
| `12-09 19:14 → 19:40` | 2026-12-09 19:13 (Start one minute ahead) | **2025**-12-09 | CL3-M1 |
| `11-01 01:30 → 01:50` | 2026-11-01 01:10 (US fall-back, second pass) | **2025**-11-01 | CL3-M1 |
| `02-28 23:50 → 02-29 00:10` | 2032-02-28 23:45 | **REFUSED** "End '02-29 00:10' is no date in 2031" | CL3-M1 |

The estimate: no attributed record → `(None, 0, 0)` → "not recorded — no tool call in it names a needle"; all
attributed records dropped → `(None, 0, k)` → "estimate NOT RUN"; mixed → "N min … from P attributed records; D
dropped". Case 29 holds all three, and the two rc paths cannot be confused. Correct as far as it goes (CL3-L3).

## Findings

### CL3-M1 — MEDIUM (fix-induced by X2-M2) — a Start any amount after now is silently moved a year back

`scripts/check-spend-log.py:213-219` (`typed_time`), consumed at `:233` and `:247-256` (`typed_span`) and `:410-423`
(`window`).

The fold made the Start's bound `t <= now` with no slack, while the End of the same line keeps a day of slack
(`:254`). So a line whose End may legitimately be up to a day ahead (the slack exists for clock/zone/DST skew) has its
Start — which precedes that End — jump a whole YEAR back the moment it is a minute ahead of now. The End is then read
in that earlier year, so the End's own "later than a day after now" refusal (`:254`) can never fire for that line:
the year shift is silent.

Concrete failing input, end to end through `_run` (the self-test's own driver): one line
`| a | 1 | build | `main` | 06-20 12:01 | 06-20 12:30 | R |`, session `SID` holding cited `agent-main`
(19:01Z → 19:30Z) and an uncited `agent-stray` (19:05Z → 19:10Z, inside the line's true window in this machine's
UTC−7/−8). With `now = 2031-06-20 12:02` the listing reads `… inside the window …: 1` and names `agent-stray`; with
`now = 2031-06-20 12:00` (Start one minute ahead) it reads **`: 0`**, rc 0, no refusal — the window was placed in
2030. That is the same silent-zero class as r1 CL-M5. Realistic triggers: a DST fall-back hour (probe above), a
line typed in a zone ahead of the checker's (a UTC cloud session checked on a UTC−8 machine within 8 h), a Start typed
as the planned start a minute before launching. Leap variant: `02-28 23:50 → 02-29 00:10` read at 2032-02-28 23:45
is REFUSED as "no date in 2031" — a spurious refusal naming the wrong year.

The fold's own docstring (`:209-211`) states the premise "a Start … is never in the future", but the code gives the
End slack for exactly the skew that makes that premise false; the two halves of one line disagree.

Proposed fix: never resolve an ambiguous Start by silently picking a year. When this year's candidate is after now but
within the End's day of slack, the line is genuinely ambiguous (skew today, or a line a year old — case 28's 00:00
and 23:00 readings are the same observation), so REFUSE it, naming the line ("Start is after now: clock, zone or DST
skew, or a year-old line — not placed"); a year shift happens only when this year's candidate is more than a day
ahead. Then update case 28 to expect that refusal (or have it pass a `now` outside the ambiguous day) and add a case:
Start one minute after now → refused, never placed a year back; plus a mutation restoring the silent shift.

### CL3-L1 — LOW (pre-existing) — a coordinator record whose `message` is not an object crashes the estimate

`scripts/check-spend-log.py:474`: `(rec.get("message") or {}).get("content")`. Input: a session-file line
`{"type":"assistant","timestamp":"2031-06-01T10:00:00Z","message":"x"}` → `AttributeError: 'str' object has no
attribute 'get'`, uncaught in `check()`, so the whole run ends in a traceback (no value echoed; loud, so LOW). Fix:
`msg = rec.get("message"); content = msg.get("content") if isinstance(msg, dict) else None`.

### CL3-L2 — LOW (pre-existing; the X2-H1/CL-L4 rule is narrower than stated) — a non-string or undecodable timestamp record in a subagent transcript is skipped, not refused

`scripts/check-spend-log.py:287-292`: a line that is not JSON is skipped (`:290`), and a `timestamp` that is present
but not a string (`1900000000`, `null`) is skipped (`:291-292`). Input: `agent-num.jsonl` with records
`{"timestamp": 1900000000}`, `{"timestamp":"2031-06-01T10:20:00Z"}`, `{"timestamp":"2031-06-01T10:30:00Z"}` →
measured 10.0 min, no refusal; the same with a truncated first line `{"timestamp":"2031-06-01T09:00:00Z", "x": ` →
measured 10.0 min instead of 90. The module docstring says a malformed transcript timestamp is refused. Fix: refuse a
present `timestamp` key whose value is not a string (naming `record n`, never the value), and refuse — or at least
count aloud — a record line that does not parse.

### CL3-L3 — LOW — the coordinator's dropped count misses a record that does not parse at all

`scripts/check-spend-log.py:468-471`: a session-file line that fails `json.loads` is skipped before attribution, so
a truncated tool-call record naming a needle (`{"type":"assistant",…"input":{"command":"cd worktrees/x"` with no
close) yields `(None, 0, 0)` → "not recorded — no tool call in it names a needle", the very wording X2-M3 set out to
stop. An estimate, so LOW. Fix: on `JSONDecodeError`, if any needle is a substring of the raw line, count it as
dropped (it is the same "not placed" outcome X2-M3 counts).

## Not findings (checked)

- Every r2 privacy site: refusal, reconstructed source and unlisted listing now carry `record n` only; the
  non-UTF-8 transcript refusal carries no codec text; `errors="replace"` in the estimate prevents the byte-quoting
  traceback; under `--no-descriptions` no `.meta.json` text is printed. Typed-time refusals quote the SPEND LOG's
  cell (`{s!r}`), which is committed text, not transcript text — by design.
- The committed dry run carries no description text (87 `withheld` markers, no `— "` description) and reproduces.

VERDICT: NOT CONVERGED
