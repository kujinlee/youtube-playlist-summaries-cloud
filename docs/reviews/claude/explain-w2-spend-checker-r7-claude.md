Reviewed head: 662da204b47fe49c8b1d77994a61def917f7a2c7

# explain-w2-spend-checker — round 7, Claude half (adversarial)

**Scope.** This review covers `scripts/check-spend-log.py` at head 662da204. The code is unchanged since ce17a31f: the commits after it add only the r6 review documents. The component under review is `typed-times`: `_at`, `_typed_fields`, `_a_year_after`, `_instant`, and `typed_span`, which places the typed times against `now`. I also judge whether the r6 coordinator was right to refute X6-H1. This is round 7, so under the round cap (`review-method.md` §0 Q4c) only a BLOCKER is fixed. A BLOCKER means a wrong spend number reported as correct, a privacy leak, or a crash on real data.

**The mandate was to REFUTE correctness. I could not.** I built about 60 boundary inputs. None of them produced a wrong number, a wrong accept, an uncaught exception, or a transcript value in the output. My only findings are two refusals whose WORDING names the wrong reason. In both cases the line is still refused with rc 1.

## Findings

### CL7-L1 — Low — BLOCKER: no — a refusal names the wrong reason when an earlier candidate year would order the line

- **Where:** `scripts/check-spend-log.py:303-304` (`if spans and not ordered`) and `:320-322` (the `sy is None` refusal).
- **Failing input:** Start `06-01 10:00` with no year, End `2026-06-01 09:00` with its year, and `now = 2026-07-01 00:00`.
  - The candidate years are 2025, 2026 and 2027.
  - Only 2025 is ordered (2025-06-01 10:00 ≤ 2026-06-01 09:00), and 2025 is not plausible.
  - The refusal says: `no year places this Start within the past year … type the full date`.
  - The actual fault is that the End precedes the Start in the year the reader meant.
- **Reproduction:** with `now = 2027-01-01`, the same line gives `End '2026-06-01 09:00' precedes Start '06-01 10:00'`. This is because 2025 is no longer a candidate.
- **Effect:** the line is refused, rc 1, with no number. A reader who follows the fix ("type the full date") then gets the right refusal. The minutes are not affected.
- **Fix:** before the `sy is None` refusal, check whether a candidate year whose Start is plausible has `a > b`. If one does, raise the "precedes" refusal instead.

### CL7-L2 — Low — BLOCKER: no — a year-9999 December Start with a January End says the End "is no date in 9999"

- **Where:** `scripts/check-spend-log.py:323-324`.
- **Failing input:** Start `9999-12-31 23:00`, End `01-01 00:10`, any `now`.
  - The wrap rule reads the End in year 10000.
  - `_at` returns None, because `datetime` raises ValueError for year 10000.
  - `spans` is empty, and the refusal says `End '01-01 00:10' is no date in 9999, its Start's year`. That is false: 01-01 is a date in 9999.
- **Effect:** the line is refused, rc 1, with no crash and no number. The input is absurd, and year 9999 is outside `READABLE_YEARS` anyway.
- **Fix:** name the year the End was actually read in (`sy + wrap`). Or check `READABLE_YEARS` on a typed year inside `_typed_fields`, so that the year-range refusal (CL5-L1's wording) is the first one this input reaches. That would also answer the ordering point behind X6-H1.

Neither finding is fix-induced. Both belong to the year-placement branch that has been in place since the Phase 6 redesign. Neither is a BLOCKER, so both are FILED under the round cap. Since they are cosmetic, the coordinator may instead mark them WONTFIX.

## X6-H1 — I agree with the refutation

- **The privacy rule protects transcript text only.** The module docstring (lines 36-40) and `transcript_span`'s docstring (lines 344-347, "r2 X2-H1") scope it to transcript text: the `.meta.json` descriptions and a transcript value that will not parse.
- **A Run never holds transcript text.** Every Run is built by `parse_runs` from the spend-log table alone. Every typed-time echo — lines 238, 242, 304, 324 and 325 — echoes `run.start` or `run.end`, which are spend-log cells.
- **The spend log is committed.** The default `--spend-log` is `docs/marketplace/spend-log.md`, and `git ls-files` lists it.
- **Such echoes predate the fold and nobody flagged them.** The "unparsable time …" refusal has echoed a typed cell since round 1. The run name, Task and Row cells are printed on every graded line.
- **The `_instant` docstring is not a broader privacy rule.** Its "never the typed text" describes that refusal's own wording.
- **No transcript text reaches a refusal.** No path carries a transcript value into one: `transcript_span` names only the field and the record number, and `unlisted` prints that same message.
- **Correctness holds too.** The year-9999 End really is later than a day after now, so the refusal is true. X6-H1 is neither a leak nor a wrong result.

## Probes (all with `typed_span` called directly; `now` naive local, as `check()` passes it)

**Injected zone** (`tz=ZoneInfo(...)` / UTC):

- **New Year wrap.** `12-31 23:50 → 01-01 00:10` gives 20 min whether `now` is 2027-01-01 00:20, 2026-12-31 23:55 (End in the slack) or 2027-06-01. The typed-year Start variant and the typed-year End variant also give 20 min.
  - A December→January span of 18 days is accepted, which the docstring's bound allows.
  - A November→January line is refused as "precedes", correctly: wrap applies to Dec→Jan only.
  - A wrap from Start `9998-12-31` is refused as "later than a day after now".
- **Leap day.**
  - A bare `02-29` is placed in 2028 when `now` is 2028-03-01 or 2029-02-28 23:00.
  - It is refused when `now` is 2029-03-01 11:00 (more than a year after) or 2027-03-01 (no leap year is plausible).
  - `02-28 23:50 → 03-01 00:10` in 2027 gives 20 min. `02-28 23:50 → 02-29 00:10` in 2028 gives 20 min.
  - `2027-02-29` is refused as "no such date".
  - With a typed `2027` Start and an End of `02-29`, the line is refused because the End is no date in 2027.
- **Start = now, End = Start.**
  - Start equal to `now` gives 0 min.
  - An End exactly one day after `now` is accepted (1440 min); one minute more is refused.
  - A Start exactly one calendar year before `now` is placed, not doubly placed.
  - A Start in the day after `now` is refused as ambiguous (2026 and 2027).
  - A Start more than a day ahead is placed a year back. That gives the same minutes, and the docstring states the bound.
- **Years 2, 9998, 1, 0, 9999.**
  - A year-2 line at UTC gives 60 min. Under Pacific/Kiritimati (LMT −10:29:20) it gives 60 min, and under Etc/GMT+12 it gives 60 min.
  - A 9998-12-31 line gives 30 min under Etc/GMT+12, whose instant lands in 9999-01-01 UTC with no overflow. Under Kiritimati it gives 30 min.
  - A year-1 Start is refused, naming Start.
  - `0000` is refused as "no such date".
  - A year-9999 End is refused as later than a day after now (X6-H1).
- **DST, America/Los_Angeles 2026.**
  - The spring gap `03-08 02:30` is refused as "does not exist".
  - `01:30 → 03:30` across the gap gives 60 min, as elapsed time.
  - The fall-back `11-01 01:30` is refused as "occurs twice".
  - `00:30 → 02:30` gives 180 min, and `00:59 → 02:00` gives 121 min.
  - `02:00 → 02:00` gives 0 min.
- **DST, Australia/Lord_Howe 2026 (30-minute shift).**
  - `04-05 01:40` is refused as "occurs twice".
  - `01:20 → 02:10` gives 80 min, which correctly includes the repeated half-hour.
  - `10-04 02:10` is refused as "does not exist".
  - `01:50 → 02:40` gives 20 min.
- **DST, Europe/London.** `03-29 00:30 → 02:30` gives 60 min. `10-25 01:30` is refused as "occurs twice".
- **Pacific/Apia, which skipped 2011-12-30.** `2011-12-29 23:00 → 2011-12-31 01:00` gives 120 min of elapsed time. A Start of `2011-12-30 12:00` is refused as "does not exist".
- **Parsing.** A seconds suffix `(:30)` and `(:45)` is accepted. `24:00` is refused as "no such date". A blank End returns None. `13-01` and `bad` are both named in one refusal.

**Machine zone** (`tz=None`, the path real use takes), under `TZ=` America/Los_Angeles, Australia/Lord_Howe, Pacific/Kiritimati, Etc/GMT+12 and Etc/GMT-14:

- Year 2 and year 9998 convert without overflow in every zone, including the probe a day either side.
- The LA and Lord_Howe gap and repeat cases are refused exactly as on the injected path, and Etc/Kiritimati accept them.
- 1901-12-13, 2038-01-19 (both 32-bit `time_t` edges) and an LA 2100 spring gap all behave correctly. The 2100 gap is refused, because the POSIX rule extends past the explicit tzdata table.

**Ordering invariant.** I checked by reasoning and by the LA and Lord_Howe probes that two unambiguous local times with `a ≤ b` always give UTC instants with `a ≤ b`. Any backward offset step creates the ambiguous window that `_instant` refuses, so an accepted span is never negative.

## Commands run

| Command | Result |
|---|---|
| `python3 scripts/check-spend-log.py --self-test` (plain) | 40/40, rc 0 |
| same, `TZ=UTC` | 40/40, rc 0 |
| same, `TZ=America/Los_Angeles` | 40/40, rc 0 |
| same, `TZ=Australia/Lord_Howe` | 40/40, rc 0 |
| the header command of `docs/marketplace/spend-log-wave-1-check.txt` | rc 0, 0 refusals; output **byte-identical** to the recorded body (`cmp`, 106 lines) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-spend-log.py` | rc 0; 41 mutations, 41 killed, 41 attributed to the case each names, 0 survivors (a diagnostic slice, not the gate); 60 s |
| boundary probes (scratchpad scripts importing the module; injected zones + 5 machine zones) | as above: no wrong number, no wrong accept, no crash, no transcript echo |

The tree is unchanged since the r5 fold, apart from the r6 review documents. I found no BLOCKER and two Low wording findings, both filed under the round cap. The r6 refutation of X6-H1 holds.

VERDICT: CONVERGED
