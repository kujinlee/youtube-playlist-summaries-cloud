# Architecture review (Phase 6) — why the goal-tree timeline plan keeps producing time bugs (backlog #969 plan)

Convened 2026-12-17 by round 3 of `goal-tree-timeline-plan`
(`docs/reviews/coordinator/goal-tree-timeline-plan-r3-coordinator.md`): rounds 2 and 3 each carry findings caused by
the fold before them, in the component `clock-zone`. Subject: Decision 12 and Tasks 2, 3, 6, 7 and 8 of
`docs/superpowers/plans/2026-12-17-goal-tree-timeline.md` at `e7ae449c2`. Nothing was implemented in the repository
and the plan is not edited; this document names the change and the fold makes it. No ADR is reopened: none of
`docs/adr/0001`–`0016` decides how a time is represented, and `CONTEXT.md` has no term for it.

## Verdict — REDESIGN, but a narrower one than the brief proposed: ONE typed build clock that owns the zone

The brief's candidate ("aware UTC instants everywhere, convert to America/Los_Angeles only for a day label") was
tested and is **not** recommended as stated: it is what the plan already tries to be, and it is the cause of the
thrash. The script's stamps were process-local wall strings long before this plan; adding a second, fixed zone that
travels in the SAME string shape is what rounds 2 and 3 kept finding.

The recommended redesign:

1. **One type, `Clock(at, tz)`.** `at` is the build's instant, aware, held in UTC. `tz` is the zone every wall time
   of this run is written AND read in; `None` means this machine's own zone, which is the script's convention today.
2. **The clock is the only writer and the only reader of a stored stamp.** `clock.stamp()` writes, `clock.read()`
   reads, in one zone, on one object. They cannot disagree.
3. **Every function that takes the build clock takes a `Clock` or `None` and RAISES on anything else.** No string,
   no naive datetime, no "fall back to `now`".
4. **The fixed zone is deleted from the module.** `HOUSE_TZ`, `house_instant`, `house_stamp`, `build_instant` and
   the module-level `zoneinfo` import go. Cases get a zone by INJECTING one into a `Clock`.
5. **A landed record carries one time**, its aware instant. Its day and its hour are derived when rendered.

Measured on a 108-line prototype (stdlib only): 20 of 20 checks hold under the default zone, `TZ=UTC`,
`TZ=Asia/Tokyo`, `TZ=Europe/London` and a POSIX rule string with no zone database; six mutations of it go red in
all three of the first zones. It makes **3 of the 13** fix-caused findings impossible: all three in `clock-zone`,
which is the whole thrashing component.

⚠ The honest count is 3, not 13. The other ten are not time-representation defects; see *The thirteen findings*.

## The class

Three kinds of time value cross the plan's seams, and two of them look identical:

| Value | Shape | Zone it means |
|---|---|---|
| a stored stamp (`at` of an agenda, a tick, a snapshot; `now`; `judge`) | 16 or 19 characters | the WRITER's process zone (`read_clock`: `datetime.now().strftime`) |
| a "house stamp" (added by the round-1 fold) | the same 16 or 19 characters | America/Los_Angeles |
| the build instant (added by the round-2 fold) | aware datetime | its own |

And one parameter, `built`, accepts all of them: an aware datetime, a house string, a naive datetime (silently
`None`), or `None` with a fallback to the string `now` (`at if built is None else built`, `clk = now if built is
None else built`).

So a value of the wrong kind type-checks at every seam, and is CORRECT on a machine in Los Angeles, where the
process zone and the house zone are one zone. That is where the plan's author, both folds and the owner's page all
run. Each fold made one seam right and left the next seam's caller holding the wrong kind:

| Round | Finding | What the fold added | What that left |
|---|---|---|---|
| 1 | Codex H3: the clock and git's dates share no zone | `HOUSE_TZ`; stamps "read as house wall time" | the build instant now passes through a house string |
| 2 | Codex H1: that string loses the repeated fall-back hour | an aware `clock_at[0]`; `build_instant` accepts three kinds | callers may still pass the string; the stamps are still process-local |
| 3 | Claude M1: Task 8 passes `now`, the string · Claude M2: stamps written process-local, read as house | nothing; this review was convened | — |

**The next turn was already loaded.** R3 M2's natural patch is "cut `read_clock`'s stamps with `house_stamp`".
Run against the script's EXISTING consumers of `now` (probe P3), a worktree changed 5 minutes ago reads as
`worktree change stamped 475 min AFTER this snapshot` under `TZ=UTC` and 1015 min under `TZ=Asia/Tokyo`, and a PR
merged 2 hours ago is −6 h and −15 h old. Those consumers compare `now` with `fromtimestamp(...)` and
`local_minute(iso)` values, which are process-local by construction. A fourth round would have found that.

## The candidates, measured

All runs are against an in-memory copy of `scripts/goal-tree.py` with the plan's 26 `# REPLACE`/`# WITH` edits
applied and its `# RUN:` blocks executed (harness and probes: *Measured and inferred*).

| | Candidate | `clock-zone` findings made impossible (of 3) | Cost |
|---|---|---|---|
| A | The brief's: aware UTC at every seam, the house zone only for labels | 2 by type (H1, M1) **if** refusal is added; M2 only by ALSO converting every existing consumer of `now` (11 `strptime`, 1 `fromtimestamp`, 3 `local_minute`, 1 `format-local` site outside the self-test) or by leaving two conventions at the border | the whole script's time handling, outside row 969; plus the zone database becomes a hard dependency of every command |
| B | Keep the design; add a property test across zones | 0 impossible. It DETECTS M2 (P1 is that property: 30 hours old, no warning under UTC and Tokyo) and detects H1/M1 only if a case is written at the fall-back instant for each seam | cheap, but it names no fix for M2: the two fixes available are A's |
| **C** | **One `Clock(at, tz)`; `tz=None` is the machine's zone; cases inject a zone** | **3 of 3**: H1 (the instant never has a string form), M1 (`TypeError`), M2 (one object writes and reads) | one small type; five plan helpers deleted; no existing consumer changes, because `Clock(tz=None).stamp()` IS today's `read_clock` expression (checked equal) |
| D | No aware time at all: the script's naive strings only, git dates by `--date=format-local` | 3 of 3, by having nothing to confuse | gives up exact elapsed time: 23.5 h computed for 24.5 h elapsed across fall-back (measured); re-opens round-1 Codex H4 as a stated bound |

Why B alone is not enough was also measured: the plan's own 37 extracted cases pass under all three zones **while
M1 and M2 are present**. Running the existing cases in more zones finds nothing; only a new property finds
anything, and only the instance it was written for.

Why A's premise is weaker than it looked: the round-1 finding that introduced the fixed zone imagined "a UTC build
at 00:30". The page is never built in CI (`.github/workflows/ci.yml` runs only `goal-tree.py --self-test`; the log
it renders from is local and ignored by git), and row 969 names no zone. What actually needs to be independent of
the process zone is the CASES, and an injected zone gives that without fixing the product to one city.

## The exact change

For the fold. Signatures are the prototype's, which ran.

**Decision 12 is rewritten:** *the build has ONE clock, a `Clock`. `main` reads it; nothing else constructs one
outside a test. Every stored stamp is wall time in the clock's zone. There is no house zone.*

**Task 2 — delete** `from zoneinfo import ZoneInfo`, `HOUSE_TZ_NAME`, `HOUSE_TZ`, `house_instant`, `house_stamp`,
`_day`, `build_instant`, `_build_day`. **Add:**

```
read_stamp(stamp, tz=None) -> aware UTC datetime | None      # strptime 19 then 16 characters; tz None: t.astimezone()
stamp_day(stamp) -> date | None                              # the day the stamp NAMES: its first ten characters
class Clock:                                                 # __slots__ ("at", "tz"); attributes cannot be set again
    __init__(at, tz=None)     # TypeError unless `at` is an AWARE datetime and `tz` is a tzinfo or None; at -> UTC
    wall(instant=None)        # an aware instant (default: at) in this zone; TypeError on a naive or non-datetime
    stamp(fmt=MINUTE_FMT, instant=None) -> str               # THE writer
    read(stamp)               # read_stamp(stamp, self.tz): THE reader
    day(instant=None) -> date
    midnight(back=0)          # combine(day() - back days, 00:00) read through the zone; NEVER wall() - timedelta
    age(stamp) -> timedelta | None                           # at - read(stamp), both UTC
_clock(clock)                 # returns a Clock or None; TypeError on a str, a datetime, anything else
```

`undated_heading(recorded, clock=None)`, `group_heading(when, recorded, clock=None)` and
`plan_age_warning(recorded, clock)` open with `_clock(clock)`. A stamp's day is `stamp_day(recorded)`; the build's
day is `clock.day()`; the age is `clock.age(recorded)`. The warning and the Today heading name the zone as
`clock.wall():%Z` (`PST`), not a city. `when_dates` is unchanged.

**Task 3.** Every `built=None` parameter becomes `clock=None`. The two fallbacks are DELETED, not reworded:
`render_text` passes `clock`, never `at`; `agenda_html(snap, now=None, clock=None)` uses `clock` only, and `now`
keeps the meaning it has today. `main(argv, *, root, run, now=None, clock=None, zone=None)`; `read_clock` is the
one edge:

- injected `now`: `at = read_stamp(fixed, zone)`; the clock is `Clock(at, zone)` or `None` when `now` is not a time
  (the existing `now="t"` cases); it returns `fixed, fixed` as today. This is a TEST seam with the fold-0 bound; a
  case that needs the repeated hour injects `clock=`.
- otherwise `t = (clock or (lambda: datetime.now(timezone.utc)))()`; a naive `t` (an existing injected test clock)
  becomes `t.astimezone()` HERE and nowhere else; `c = Clock(t, zone)`; it returns `c.stamp(MINUTE_FMT),
  c.stamp(SECOND_FMT)`.

**Task 6.** `parse_landed` and `parse_closes` records carry `instant` only; the `at` key and the
`local_minute(iso, HOUSE_TZ)` call go. `read_landed(root, run, clock, days, fetch)`: `--since` is
`clock.midnight(days).isoformat()`, `--until` is `clock.at.isoformat()`, the filter is `r["instant"] <= clock.at`.

**Task 7.** `past_items(..., clock)`: a tick's or a replacement's day is `stamp_day(at)`; a landed record's day is
`clock.day(instant)` and its shown time `clock.stamp(instant=instant)[11:16]`.

**Task 8.** `timeline(snap, landed, clock, past, nxt)` opens with `_clock(clock)`. Step 4's sentence becomes:
`agenda_html` calls `timeline(snap, landed, clock, past, nxt)`; with `clock` None it renders the plan groups only.

**Fixtures.** One helper in the self-test: `_ck(stamp, tz=_PST)` returning `Clock(read_stamp(stamp, tz), tz)`, with
`_PST = timezone(timedelta(hours=-8))`. Every case that passed `built="2026-12-17 09:30"` passes
`_ck("2026-12-17 09:30")`. Only the daylight-saving cases import `ZoneInfo("America/Los_Angeles")`, inside the
self-test, as `scripts/check-spend-log.py` already does in CI.

### Cases

| # | Case | Dies with it |
|---|---|---|
| C1 | a `str`, a naive datetime and a bare aware datetime handed as the clock each raise `TypeError`, at `plan_age_warning`, `undated_heading`, `read_landed` and `timeline` | K1 the `_clock` check removed |
| C2 | `Clock(naive)` and `Clock("2026-12-17 09:30")` raise | K2 |
| C3 | for an injected zone, `clock.read(clock.stamp(SECOND_FMT)) == clock.at` at two distinct instants in one case, and a plan stamped by one clock is 30 h old to a clock 30 h later (warns) and 20 h old to one 20 h later (silent) | K3 the writer stamps in another zone than the reader reads |
| C4 | a clock built at `2026-11-01T09:30Z` (the second 01:30) keeps that instant; a record at `09:10Z` is inside its cut | K4 the build instant goes through its own stamp |
| C5 | `Clock(2026-11-03T18:00Z, Los Angeles).midnight(7)` is `2026-10-27T07:00Z` | K5 midnight by subtracting days from an aware time |
| C6 | a plan stamped `02:00` the day before fall-back is 24.5 h old at the second 01:30, and warns | K6 the age is wall-clock (subsumes T2f) |
| C7 | END TO END through `main`: `--record-agenda` with `clock=` at instant R, then `--page` with `clock=` at R + 30 h, `zone=` injected: the page holds the age warning; at R + 20 h it does not | the wiring: any seam that drops or replaces the clock |
| C8 | in a CHILD process with `TZ=PST8PDT,M3.2.0,M11.1.0` (needs no zone database), `Clock(tz=None)` round-trips and `midnight(7)` crosses fall-back correctly | the `tz=None` branch of `read_stamp` and `midnight` |

K1–K6 were run against the prototype: each is red under the default zone, UTC and Tokyo. T2h, T2i and T6e are
retired with the code they mutate; T2f becomes K6. C7 and C8 were not run (they need the tasks' code).

**The fold's exit check (not part of the redesign).** Before the fold hands over, re-run every block and every
plan-time mutation against the folded plan. Run today, that check finds three survivors: T1e (R3 M3), T6f (R3 L1)
and T6e under the default zone, which the plan itself notes dies "only under `TZ=UTC`" — a mutation whose death
depends on the machine's zone is this review's class in miniature.

## The thirteen findings

"Fix-caused" is the coordinator's mark. "Thrashing" is used only where the same component recurs.

| # | Finding | Component | Thrashing or prose floor | Made impossible by C |
|---|---|---|---|---|
| 1 | r2 Codex B1: cases 3.2 and 3.5 could not pass the prescribed code | cases | prose floor: code the round-1 fold wrote and never ran | no; the exit check runs it |
| 2 | r2 Codex H1: the build instant loses the repeated hour | clock-zone | **thrashing** | **yes** |
| 3 | r2 Codex H2: a merge commit's patch is not read | row-closes | prose floor: first review of new text | no |
| 4 | r2 Codex H3: the undated group's heading departs from row 969 | undated-groups | prose floor: a spec reading | no |
| 5 | r2 Codex H4: a month-day far from the recorded day takes a year | undated-groups | prose floor: calendar validation | no |
| 6 | r2 Codex M1: a range endpoint (`02-29`) is not validated in its year | undated-groups | prose floor: calendar validation | no |
| 7 | r2 Codex M2: `parse_closes` accepts lines that are not patch lines | row-closes | prose floor | no |
| 8 | r2 Codex M3: 5.1 held no literal count | cases | prose floor | no |
| 9 | r2 Codex M4: the preview check counts a row close as a merge | preview | prose floor | no |
| 10 | r2 Codex L1: an escaping assertion was missing | cases | prose floor | no |
| 11 | r3 Claude M1: Task 8 Step 4 passes `now` for the clock | clock-zone | **thrashing** | **yes** |
| 12 | r3 Claude M2: stamps written process-local, read as house time | clock-zone | **thrashing** | **yes** |
| 13 | r3 Claude M3: mutation T1e cannot go red behind T1h's branch | cases | prose floor: a "seen red" claim not re-run after the fold | no; the exit check finds it (measured) |

**Both, then.** Three findings are thrashing and a redesign removes them. Ten are the first-review findings of a fold that
rewrote large parts of the plan; no redesign of the clock touches them. The exit check
would have shown two of the ten (1 by inference, 13 measured) before a reviewer was paid to. Findings 5 and 6 are
about dates but not about zones or instants: a stored `MM-DD` has no year, the plan already resolves it once
against the recorded day, and a `Clock` adds nothing there.

`cases` also recurs in both rounds (1, 8, 10, then 13). It is a label for four unrelated defects, not a component
with a mechanism, so it is answered by the exit check and not by a design.

## Bounds that remain, to be stated in the plan

1. **A stamp written inside the repeated fall-back hour reads one hour early.** Measured: 1 of 8,760 hourly
   instants of 2026 does not round-trip. The stamp stores no offset; only a change to the stored format removes
   this, and that is outside row 969.
2. **A stored stamp is read in the READER's zone.** A log written in one zone and rendered on a machine in another
   (the owner travelling, a zone change on the machine) reads every old stamp shifted by the difference.
3. **`tz=None` is tested as far as C8's rule string goes.** No case runs the real zone database through that branch.
4. **An injected `now` string builds its clock through `read_stamp`,** so a test using it inherits bound 1.

## Stop condition

1. The fold applies this document to Decision 12 and Tasks 2, 3, 6, 7 and 8, re-derives the cases and the mutation
   table, and runs the exit check under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`.
2. ONE review round reads the fold (the round cap applies: `docs/review-method.md` §0 Q4c).
3. **Pre-agreed retreat.** If that round carries a `clock-zone` finding caused by this redesign — a seam where two
   zones or two kinds of time value can still meet, a `Clock` method that must guess, or a case whose result
   depends on the machine's zone — the route is not retried. The plan falls back to **candidate D**: no aware
   datetime in the agenda or the timeline at all. Stamps stay the script's naive strings; git dates are read with
   `--date=format-local`; a day is a stamp's first ten characters; an age is a naive subtraction. Two bounds are
   then WRITTEN on the page's notes and in the plan: an age is up to one hour off across a daylight-saving change,
   and a merge inside the repeated hour can sit on the wrong side of one build's cut. Row 969 names neither zone
   nor that precision, so D does not move the goal: notify and continue, no ask.
4. This review FAILS if, after the fold, any of these can be observed in the plan: `HOUSE_TZ` or a module-level
   `zoneinfo` import; a function taking the build clock that accepts a `str` or a datetime; an expression of the
   form `x if clock is None else clock` that substitutes a stamp; a landed record with both `at` and `instant`; a
   mutation whose table entry names a zone it needs in order to die; the 37 (or successor) extracted cases giving a
   different result under any of the three zones.

## Not written down until now

1. **A stored stamp means the writer's process zone.** Every `at`, `now` and `judge` in `scripts/goal-tree.py` is
   `datetime.now().strftime(...)` or `fromtimestamp(...)`. No document says so, and the plan's Decision 12 said the
   opposite ("every stored `at` is read as house wall time") without changing a writer.
2. **Who "the house" is.** The round-1 fold chose America/Los_Angeles. Row 969 names no zone and the owner was not
   asked. Under this redesign the question does not need an answer.
3. **A module-level `ZoneInfo(...)` makes the zone database a requirement of EVERY goal-tree command.** Measured:
   with no database the import raises `ZoneInfoNotFoundError`. `scripts/check-usage-pace.py` already works around
   "a slim image with no tzdata" for its own cases; the plan never weighed it.
4. **The page is never built in CI,** so "a build under UTC" is a case fixture, not a deployment.
5. **The fall-back hour is read as its first occurrence.** The plan states it as a BOUND on `house_instant`; nobody
   decided it against the alternative of storing an offset.
6. **`judge` is a second clock reading, not the build clock.** `render_page` passes `built if judge is None else
   judge` as `now`. The plan threads a third value beside both and never says which of the three a heading obeys.
   Under this redesign: headings and ages obey `clock`; `now` and `judge` keep their existing consumers.
7. **A done item's day comes from two sources** — a tick's stored stamp and a merge's git instant — grouped under
   one heading. They agree only because both are rendered in the clock's zone; the plan grouped them without
   saying what makes them comparable.
8. **A mutation may be allowed to die in only one zone.** T6e's table entry accepted it. Nothing in the process
   says a mutation must die wherever the sweep runs AND wherever the author runs it.

## Measured and inferred

Harness and probes: `scratchpad/plan-969/p6/` (`run.py`, `probe.py`, `clock.py`, `clock_probe.py`, `mid.py`,
`muts.sh`), Python 3.14.4, machine zone America/Los_Angeles, 2026-12-17.

| Claim | Status | How |
|---|---|---|
| the plan's 37 extracted cases pass under default, UTC and Tokyo, with M1 and M2 present | MEASURED | `run.py`, 26 edits applied, 3 runs |
| R3 M2: a 30-hour-old plan gets no warning under UTC and Tokyo; it does under the default zone | MEASURED | P1 |
| R3 M1 / r2 H1: `build_instant(now)` at the second 01:30 is −1.0 h on this machine, +8.0 h under UTC, +17.0 h under Tokyo; the aware instant is kept | MEASURED | P2 |
| R3 M2's patch breaks existing consumers: 475 and 1015 min "AFTER this snapshot"; ages −6 h and −15 h | MEASURED | P3, calling `worktree_build`, `local_minute`, `_age_hours` as the script calls them |
| a naive datetime as the clock is a silent `None`; a string clock type-checks | MEASURED | P4 |
| the prototype: 20 of 20 checks under 5 zone settings; imports and stamps with no zone database | MEASURED | `clock_probe.py`; `PYTHONTZPATH=/nonexistent` |
| 1 of 8,760 hourly instants does not round-trip (the repeated hour), in every zone that has one | MEASURED | Q1 |
| `Clock(tz=None).stamp()` equals today's `read_clock` expression | MEASURED | Q5, one instant |
| `wall() - timedelta(days=7)` is one hour off across fall-back when `tz` is None; `midnight` is not | MEASURED | `mid.py` |
| K1–K6 go red under default, UTC and Tokyo | MEASURED | six one-edit mutants of `clock.py` |
| of the 32 mutations the round-3 reviewer listed as runnable at plan time, 29 red and 3 survive (T1e, T6e, T6f) under the default zone | MEASURED | `muts.sh` |
| a module-level `ZoneInfo("America/Los_Angeles")` raises with no database | MEASURED | one import |
| naive subtraction gives 23.5 h for 24.5 h across fall-back (candidate D's bound) | MEASURED | one expression |
| counts of process-local sites outside the self-test: 11 / 1 / 3 / 1 | MEASURED | `grep -c -F` above the self-test's first line |
| C makes findings 2, 11, 12 impossible | MEASURED on the prototype; INFERRED for the folded plan | the plan's functions were not ported whole |
| no existing case changes meaning under C | INFERRED | `now` strings are byte-identical when `tz` is None; the suite was not run |
| the exit check would have caught finding 1 | INFERRED | the round-1 fold's blocks were not re-run at that commit |
| the ten other findings are not a class | INFERRED | read, per finding, from the round documents |
| candidate A needs every `now` consumer converted | INFERRED from P3 | A was not prototyped |
| candidate D prevents the three | INFERRED | D was not prototyped |

## Not verified

- **The full self-test was not run with the redesign.** FAILS IF, after Task 3, any existing case that injects
  `now=` or `clock=` (19 and 10 call sites in the self-test) changes result for a reason other than its heading.
- **C7 and C8 were not run.** FAILS IF C7 cannot be written without a seam the redesign did not name.
- **The seven mutation re-binds the plan lists** were not re-resolved against the redesigned functions.
- **No page was built.** Every measurement used the plan's blocks, fixtures and one prototype file; the local
  agenda log was read for no content.
