Reviewed head: ebda46cddbaa06ad5c8e9d6df00aefe014d2b0d0

# explain-w2-spend-checker — round 5, Claude half (adversarial)

Scope: the round-4 fold only, `git diff c9fc0721..ebda46cd`, which answers Codex r4 X4-H1. A typed time that falls
inside a clock change (a repeated or skipped wall time) is REFUSED. A span is the difference of two aware UTC
instants. `tz=` injects a zone for the self-test. This is round 5, so under the round cap (`review-method.md` §0 Q4c)
only a BLOCKER is fixed. Everything else is filed.

## What was run

- `python3 scripts/check-spend-log.py --self-test` at ebda46cd gives **36/36**. It also gives 36/36 with the machine
  zone forced to each of UTC, America/Los_Angeles, America/New_York, Europe/London, Australia/Lord_Howe,
  Pacific/Chatham and Asia/Kolkata (`TZ=… python3 …`). No pre-existing case depends on the machine's zone missing a
  clock change.
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-spend-log.py` ran on a `git archive` copy of
  ebda46cd outside the repo, with `node_modules` linked in. Result: **38 mutations, 38 killed, 38 attributed to the
  case each names, 0 survivors**. It measured only this file, a diagnostic slice and not the gate.
- I re-ran the wave-1 command recorded in `docs/marketplace/spend-log-wave-1-check.txt` at ebda46cd. It exits 0,
  and its output is **byte-identical** to the recorded output, so the fold's new header claim holds.

## Probes, and what held

A probe script called `typed_span` directly with an injected `ZoneInfo`. I also ran it on the production path
(`tz=None`) with the machine zone forced to America/Los_Angeles and then to Europe/London.

(a) The transitions:
- **US fall-back, 2026-11-01 and 2027-11-07 (LA, NY).**
  - `00:59 → 02:00` gives 121 min. A span crossing the change counts the minutes that elapsed.
  - `01:00`, `01:30` and `01:59` are each refused as "occurs twice". So are both 2027 times.
  - `00:30 → 03:00` gives 210 min (LA, NY and 2027 alike).
- **US spring-forward, 2026-03-08.**
  - `01:59 → 03:00` gives 1 min.
  - `02:00` and `02:59` are refused as "does not exist".
- **Europe/London.**
  - 2026-10-25: `01:30` is refused (twice), and `00:30 → 02:30` gives 180 min.
  - 2026-03-29: `01:30` is refused (does not exist), and `00:30 → 02:30` gives 60 min.
- **Australia/Lord_Howe, with its 30-minute shift.**
  - 2026-04-05 fall-back:
    - `01:40` is refused (twice).
    - `01:20 → 02:10` gives 80 min.
    - `01:00 → 02:10` gives 100 min. `01:00` is correctly accepted, because only 01:30–02:00 repeats.
  - 2026-10-04 spring-forward:
    - `02:10` is refused (does not exist).
    - `01:50 → 02:40` gives 20 min.
- **Pacific/Apia, 2011-12-30.** The whole skipped day is refused as "does not exist".
- **Production path (`tz=None`).** With the machine zone at LA, `11-01 01:30` is refused (twice), `03-08 02:30` is
  refused (does not exist), and `00:30 → 03:00` gives 210 min. With the machine zone at London, the same LA-day
  times are accepted as they should be: 90, 30 and 150 min. `10-25 01:30` is refused. **The production path is
  correct today.** CL5-M1 concerns its guard, not its behaviour.

I found no miscounted span. I found no accepted time that should have been refused, and no refused time that is fine.

(b) Year placement composes with the refusal. Placement (`spans` → `ordered` → `plausible`) works on naive wall
times, and only the ONE placed candidate reaches `_instant`. So an ambiguous time in a rejected candidate year cannot
cause a refusal, and an ambiguous time cannot change which year is picked:
- `11-07 01:30` typed with now = 2026-11-08 is placed in 2026, a day that has no clock change, and reads 90 min.
  The 2027 date of the same text would be ambiguous, but that candidate was never in play.
- With now = 2027-11-08, the same text places in 2027 and is refused.
- With now = 2027-10-31, `11-01 01:30` is refused as an ambiguous YEAR (2026 and 2027). This refusal is reached
  before the clock check.

The End-before-Start check is also on wall times. Wall order and instant order can disagree only inside the
repeated hour, and that hour is refused, so the check is not weakened.

(c) The switch to UTC inside `place()` hides no behaviour change. Placement is unchanged and happens before any
conversion. Converting to UTC and back with `astimezone(tz)` returns the same wall time. So for every row that is
accepted, the string is what the old naive return gave. Only a row whose time falls in a clock change could differ.
In the machine zone such a row is now correctly refused, which is why the rows moved. The machine-zone path stays
exercised (without a clock change) by every `_run` case that passes no `tz`. What it loses is a clock-change witness,
which is CL5-M1.

(d) The refusal names the line and the field, and never echoes the typed text. One example is
`REFUSED: line 9 (fall): Start is a local time that occurs twice … — <fix>`. Cases 34 and 35 assert that the typed
text is absent. One edge does not name its field: CL5-L1.

(e) The three new mutations are meaningful, and each is killed by its named case. The two re-anchored mutations still
mutate the plausibility decision and are killed. However, all three new mutations edit the injected-zone branch only,
and the third would be EQUIVALENT on the production path. The reason is in CL5-M1.

## Findings

### CL5-M1 — Medium — BLOCKER: no — the production path of the X4-H1 refusal is witnessed by no case

`main()` never passes `tz` (`check(…)` at the `def main` call). So in real use every typed time goes through the
`tz is None` branch of `_instant`: `t.replace(fold=f).astimezone()`, the naive machine-zone conversion. Cases 34–36
inject `ZoneInfo("America/Los_Angeles")` and so exercise only the `tz is not None` branch. CI runs in a zone with no
clock change. I applied two mutants by hand, with `scripts/` on `PYTHONPATH`:

- **A:** `else t.replace(fold=f).astimezone()` → `else t.astimezone()` (the fold is ignored on the machine path).
- **B:** `if two[0].utcoffset() == two[1].utcoffset():` → `if tz is None or …` (no refusal at all on the machine
  path).

Both **survive**. The self-test reports 35/36 with the machine zone at UTC and at America/Los_Angeles. The one
failure is W-2, which fails only because the mutant file sat in scratch and could not find `.github/workflows/ci.yml`.
The fold's own third mutation (`return two[0]`, leaving the instant in its zone) is equivalent on the machine path:
`astimezone()` returns fixed-offset tzinfos, and two different fixed offsets subtract by UTC. So the fix that X4-H1
asked for is verified on a code path production does not take. On the path it does take, it is verified only by hand
(the probes above).

Not a BLOCKER: the behaviour is correct today, measured above under two machine zones, and no wrong number is
reported. **File it.** Two possible fixes:
- Add a case that runs the script in a subprocess with `env TZ=America/Los_Angeles` and no `tz`, reusing case 34's
  input. It must go red under mutants A and B.
- Alternatively, resolve `tz=None` through ONE function that the self-test can swap, so a single branch remains.

### CL5-L1 — Low — BLOCKER: no — a typed year-1 time is refused without naming its field

On the machine path, `Start 0001-01-01 00:10`, `End 0001-01-01 00:20` is refused as
`year must be in 1..9999, not 0; year must be in 1..9999, not 0`. That is Python's own text, given once per end,
naming neither Start nor End. The `ValueError` from the naive `astimezone()` underflow is caught in `typed_span`'s
loop and appended without `label`.
- This is an improvement on c9fc0721. There, `typed_span` accepted the line and `window()` then raised the same
  `ValueError` uncaught.
- With an injected `ZoneInfo` east of UTC (Asia/Tokyo) the same input raises `OverflowError`, which escapes
  `typed_span`. Only the self-test injects a zone, so this cannot happen in production.
- The input is absurd and the result is a refusal, never a pass. **File it.** A fix: prefix `label` to any non-clock
  `ValueError` from `_instant`, or bound a typed year to the past few years.

### Note (no finding)

The refusal text says "the hour the clock repeats or skips". Lord_Howe's repeated span is 30 minutes and Apia's
skipped span is a whole day. The fix the message names (type a time outside the change, or cite the record) still
applies. Only "hour" is loose.

## Verdict

The fold answers X4-H1 correctly. I found no miscounted span, no wrong acceptance and no wrong refusal across the US,
UK and Lord_Howe transitions in 2026–2027, and year placement composes with the refusal. The suite and the
mutation slice are green, and the wave-1 record is byte-identical. The two findings are filed under the round cap.
Neither is a BLOCKER.

VERDICT: CONVERGED
