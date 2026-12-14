Reviewed head: 7eb381c6fd9614fa129ae00b6b45fb9a1131e1a2

# goal-tree-changed-since — round 1, Claude half

Subject: branch `goal-tree-changed-since`, commit 7eb381c6f (backlog #392). Diff `origin/master...HEAD`: `scripts/goal-tree.py`,
`scripts/explainer-serve.py`, `scripts/mutations/{goal-tree,explainer-serve}.json`, `scripts/mutations/expected_mutations.py`.

## What was run (against 7eb381c6f, in this worktree)

| Check | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | 812/812 passed, rc 0 |
| `python3 scripts/explainer-serve.py --self-test` | 550/550 passed, rc 0 |
| Real `--since-query` on the main checkout's log (62 MB, 605 snapshots) | `yesterday` 3.07 s, `the last merge` 2.86 s, `2026-10-01` 3.09 s (603 steps, 80 KB answer), `my last query` 2.58 s; **max RSS 746–752 MB every time** (`/usr/bin/time -l`) |
| The 13 new goal-tree mutants, run in-process against `_cases_392` only (module exec'd from the mutated source; no repo file touched) | 13/13 KILLED, each by the case its manifest names |
| The 4 new explainer-serve mutants | NOT RUN; read by hand: each one breaks an assertion in the case it names (argv length 3; `j["ok"]` on `{}`; the `ok`/`say` shape; the 403 code) |
| Probes of `parse_since` / `since_answer` (scratchpad `probe.py`) | the inputs quoted in the findings below |

## Findings

### High

**H1 — A same-minute snapshot hides a change from "my last query". Defect of this diff.**
`scripts/goal-tree.py:2858` (`pick_base`: `if _instant(log[i]["at"]) <= at:`), together with the browser keeping
`asked_at` at second precision (`goal-tree.py:2977`, `keep(j.asked_at)`), while every logged snapshot is stamped to the
MINUTE and floored by `strftime(MINUTE_FMT)` (`read_clock`, about line 5196; all 605 real snapshots are 16-character stamps).
A snapshot stamped `15:20` was taken anywhere in [15:20:00, 15:21:00). `pick_base` treats it as at or before
`15:20:20` even when it was taken at 15:20:40, which is after the query.

The page invites exactly this sequence. Its own "nothing changed" text says *"Refresh takes one"*:
1. At 15:20:20 the reader asks. The newest snapshot is from 15:00. The browser keeps `2026-12-13 15:20:20`.
2. At 15:20:40 they press Refresh, which logs a snapshot stamped `15:20` with PR #1 merged.
3. They ask "my last query".

Measured: `since_answer([snap("…15:00", one_open), snap("…15:20", one_merged)], "my last query", now, last_query="2026-12-13 15:20:20")`
→ `kind: answer, base: 2026-12-13 15:20, lines: []`, and the message *"Nothing changed since 2026-12-13 15:20:20"*. The merge is not
shown. This breaks the backlog row's FAILS IF clause *"a change between T and now missing from the answer"*, and
it is the claim-(3) boundary.
**Fix:** when the snapshot's stamp has minute precision, compare it as the END of its minute:
`_instant(s) + 59 s <= at`, or `stamp_end(s) <= at`. This only moves the base EARLIER, so the window only widens. That
is the same principle `_since_merge` already states. The case "the snapshot logged AT T is the base" changes with it:
a typed `12-12 20:00` would then take the 10:00 snapshot as its base. If keeping "at T" exactly matters, a better
change is for the answer to return what the reader SAW (`newest` plus `len(log)`). The browser would keep that
instead of the wall clock, and "my last query" would become "after the snapshot I last saw". Add a case with a
seconds T inside a minute-stamped snapshot's minute.

### Medium

**M1 — "Nothing changed since T" when T is before the log begins. Defect of this diff; refutes claim (1).**
`scripts/goal-tree.py:2890–2902`. When `pick_base` returns None, `lo = 0` and the answer is `ok: true`. If no
snapshot was logged after the first one, the `say` is the plain *"Nothing changed since {t}"*. Measured:
`since_answer([snap("2026-12-13 09:00", …)], "yesterday", now)` → `ok True, kind answer`, with the message
*"Nothing changed since 2026-12-12 00:00: no snapshot was logged after 2026-12-13 09:00…"*. The `note` saying
*"what changed between the two is NOT in the log"* is shown under it as a warning. But the bold headline still
asserts what the log cannot show. On a multi-snapshot log the same branch reads *"Changed since {t}: …"*, which
claims completeness since T too. It is unreachable on today's real log, which begins 2026-10-28 and has changed
since. It is reachable on any fresh or rotated log, and it is exactly the case claim (1) lists.
**Fix:** when `i is None`, write the headline from the log's start, never from T. For example: *"⚠ The log begins at
{log[0].at}, after {t}: what changed before then is NOT known. Since {log[0].at}: …"*. Never say "Nothing changed
since {t}" in that branch. Add the single-snapshot case to "a T before the log begins".

**M2 — Each query uses about 750 MB, with no limit on how many run at once, and another site can start them.
Defect of this diff (the costly route is new; the Origin rule it uses is pre-existing).**
`scripts/explainer-serve.py:1721` (`since_response`) and `:3668`. The server is a `ThreadingHTTPServer` (line 4033).
Every request spawns its own child, which holds about 750 MB at peak, so N concurrent requests use about N × 750 MB.
`cross_site()` refuses only when `Origin` or `Host` says so. A browser sends no `Origin` on a no-cors GET, so
`<img src="http://127.0.0.1:7391/goal-tree/since?t=x">` × 20 on any page the owner has open passes the check and
starts 20 children, about 15 GB, for 60 s at most. That is not true for every browser: local-network-access
prompts in recent Chrome may block it. It cannot read the answer, so this is about resources, not disclosure. A
double-click on "Show changes" also runs two. The owner's machine has a memory-pressure history (memory
`memwatch-watchdog-fseventsd`).
**Fix:** a module-level lock or `Semaphore(1)` around the child. A request that finds it held gets
`503 _since_unread("another query is still reading the log")`, or waits behind it. Also refuse when
`Sec-Fetch-Site` is present and not `same-origin`/`none`. Or require a custom request header that the page's
`fetch` sends, which an `<img>`/`<script>` cannot send and which a cross-origin `fetch` must preflight. Add a case
for each.

### Low

**L1 — A huge count crashes the child instead of being refused. Defect of this diff.** `scripts/goal-tree.py:2820`.
`"1000000 days ago"` raises `OverflowError: date value out of range`, and `"99999999999 weeks ago"` raises
`OverflowError: Python int too large`. `since_answer` is called OUTSIDE the `try` in `since_request` (`:2930`), so
`--since-query` exits 1 with a traceback and no JSON. That breaks its own docstring (*"Every failure is an `unread`
answer naming why, exit 2"*). The server then reports *"the log was NOT read"*. That is safe, since it never says
"nothing changed", but it is the wrong reason: the T was unreadable, not the log. **Fix:** catch
`OverflowError` in the age branch and return `refused`. Move `since_answer` inside the `try`, or give it its own
handler that returns `unread`.

**L2 — A date with no year that falls later this year is refused, not read as last year. Defect of this diff
(safe).** `_day_of` uses `today.year`. On 2027-01-02, `"12-20"` or `"dec 20"` gives 2027-12-20, which is refused as
"after now". It is refused, never misread, so claim (2) holds. The obvious reading is 2026-12-20, though. **Fix:**
when no year is given and the date is after today, use the previous year, and say so in `understood`.

**L3 — Naive local times across a DST change. Pre-existing (the log's stamps are naive local).** On the fall-back day,
a stamp in the repeated hour such as `01:30` names two instants. `"1 hour ago"` computed by naive subtraction can be
off by an hour around the change. The page itself parses no times: it sends text, and it keeps the server's own
`asked_at`. So the page and the server cannot disagree about time zones. The only mismatch possible is between the
server process's `TZ` and the clock that wrote the log. **Fix:** none needed now. Note it as a bound in the
`parse_since` docstring.

**L4 — Cost grows with the log. Not a defect today.** Each query takes about 3 s and about 750 MB RSS for 62 MB and
605 snapshots, because every line is parsed and resolved even for "the last merge". The log grows about 1.35 MB a
day (62 MB over 46 days), so at this rate it reaches about 10 s around mid-2027, well inside `SINCE_TIMEOUT = 60`.
That is acceptable for a click-driven local page, given M2's limit on concurrency. **Possible later fix:** read lines
from the end and stop at the first snapshot at or before T, plus one more, instead of resolving all 605.

## Claims, one by one

| Claim | Verdict |
|---|---|
| (1) Every failure says NOT read | Holds for: a malformed line anywhere, including a truncated last line (`read_log` raises `Malformed`, caught → `unread`); an empty or missing log; the server down; a non-JSON reply (tested in node). **Refuted** for a T before the first snapshot (M1). A crash on a huge T says "NOT read" for the wrong reason (L1). |
| (2) An unreadable or future T is refused | Holds. Every form is matched whole (a mutant makes it a prefix match, and that mutant is killed). `ok()` refuses a time after now for every form except the merge, which comes from the log. The page parses no time, so there is no time-zone split between page and server (L3). Huge counts crash rather than refuse (L1). |
| (3) The boundary of "at or before T" | Correct for stamps of the SAME precision. **Wrong** when a T with seconds meets a minute-floored snapshot (H1). |
| (4) Server safety | T and last go to the child as JSON on stdin and never reach argv or a path. Each is capped at 200 characters. The script is resolved inside `scripts/`, and a symlink pointing out is refused. The child has a 60 s timeout. The Host and Origin rule refuses DNS rebinding and fetches that carry an `Origin`. **Not** limited in concurrency, and a no-Origin GET passes the check (M2). |
| (5) Do the cases fail without the code they guard, and do the mutants bind? | Yes for the 13 goal-tree mutants (13/13 killed, run). The 4 explainer mutants were read, not run. The gap: no case covers H1 or M1. |
| (6) Is a 62 MB read per query acceptable? | Yes for time (2.6–3.1 s, measured). The memory, about 750 MB per child, is acceptable only with a limit on concurrency (M2, L4). |

VERDICT: NOT CONVERGED
