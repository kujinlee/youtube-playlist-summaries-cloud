#!/usr/bin/env python3
"""Grade every run line of one spend-log section from the harness record it cites (explain wave 2, plan Task 4).

    python3 scripts/check-spend-log.py --self-test  # 44 cases
    python3 scripts/check-spend-log.py --wave "Wave 2 (backlog page)" [--transcripts DIR] [--verdicts DIR]
        [--spend-log FILE] [--sessions ID,ID] [--coordinator NEEDLE,NEEDLE] [--legacy-columns] [--no-descriptions]

WHY THIS EXISTS — spec `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` §7, items 1–7
--------------------------------------------------------------------------------------------------------
A line the coordinator types at the time and the same line typed an hour later are byte-identical, so a typed
Start and End can never be shown to be live. Wave 2's spend log is therefore a declared list of runs in which
each line CITES ONE RECORD THE HARNESS WROTE, by its exact id, and this script reads the minutes from that
record:

  * an agent id `<id>` names the ONE file `agent-<id>.jsonl` under `<transcripts>/<session>/subagents/`; the
    run's span is its first record's `timestamp` to its last, and the `description` of the `.meta.json` beside
    it is printed so a reader can see what the cited run was;
  * a review id names `<verdicts>/<review-id>.verdict.json`; it is read only when its `tool` is `codex-review`
    and it carries `started_at` and `ended_at` (prerequisite P-T, plan Task 3); the span is between them.

A run whose record is found is `measured`. Any other run is `reconstructed`, and only then are the line's own
typed Start and End used. Nothing is found by pattern: a cite either names a file or it does not.

The unlisted-run listing (spec §7 item 4) prints every subagent run of the section's coordinating sessions
that no line cites and whose first record falls inside the window of the lines' typed times. It is for a reader
and never changes the exit code. The coordinator row (spec §7 item 6) is an ESTIMATE, printed apart and never
added to a row: a coordinating-session record counts when it is a tool call whose input names one of the
`--coordinator` needles (the wave's slice branches or worktree paths); attributed records less than 5 minutes
apart form one span; the row is the sum of spans. An attributed record whose timestamp is missing, unparsable
or zoneless is dropped and counted aloud; when all are dropped the row says NOT RUN. `gitBranch` is not read.

`--legacy-columns` reads wave 1's table (`Run | Task | Kind … | Start | End | Minutes | Source`), which predates
this design: its Source cell holds a transcript id TRUNCATED in the table, so a cite there is resolved to the
one transcript whose id it begins, labelled `legacy prefix`, and refused when it begins two. Its rows are keyed
by the Task cell. It exists for the wave-1 dry run (`docs/marketplace/spend-log-wave-1-check.txt`).

`--no-descriptions` withholds every `.meta.json` description, for output that is committed: the transcripts are
private to the machine that ran the work, and no text of theirs enters the repository (ids and times do). A
transcript value that will not parse is never printed, flag or no flag: the refusal names the run, the field and
the record's line number (r2 X2-H1).

EXIT CODES
----------
  0  every line graded, no refusal
  1  a refusal, each named by its line: a run-table row has the wrong number of cells; two lines cite one
     record (compared after a cite is resolved, so two legacy prefixes of one transcript are one record); an
     agent id matches two transcript files; a cited transcript holds a line that is no JSON object, or a
     `timestamp` that is not a string or does not parse, or its last precedes its first; a `reconstructed` line
     has no typed Start and End; a typed Start or End is unparsable (each is read on its own); an End precedes
     its Start; a line typed without a year that two years, or none, could hold (below); an End typed with its
     Start's year that is later than a day after now; a placed Start or End that the zone's clock change makes
     ambiguous (the fall-back hour occurs twice) or nonexistent (the spring-forward gap); a placed Start or End
     in a year outside 2 to 9998
  2  CANNOT RUN, never a pass: the transcript folder or the verdicts directory is unreadable, the spend log is
     unreadable, or the section is absent or holds no run line (nothing was graded)

FAILS IF
--------
  * a run is graded `measured` from anything but the one record its line cites;
  * it exits 0 on any refusal above, or on CANNOT RUN;
  * the unlisted listing changes the exit code.

BOUNDS — what this does not prove: that every run of the wave is listed, or that a listed run is the wave's
(both are the coordinator's declaration; the listing is the audit aid); that a span holds no idle time; that a
committed verdict was not edited afterwards; that a typed run of up to a year (`01-01` → `12-31`) is real. A
typed time is read in the MACHINE'S zone at the time of the check (the self-test injects one): a line typed in
another zone, or before the machine's zone changed, is read wrong and not detected. A typed time inside a clock
change (the fall-back hour that occurs twice, the spring-forward hour that does not exist) is REFUSED, never
guessed (r4 X4-H1), so a run that only such a time can describe can be logged only by citing its record.

TYPED TIMES — the year is never guessed (Phase 6 redesign after rounds 1–3). A typed time is a local clock time,
`MM-DD HH:MM` (`date '+%m-%d %H:%M'`) or, with its year, `YYYY-MM-DD HH:MM` (`date '+%Y-%m-%d %H:%M'`). A Start
typed without a year is tried in last year, this year and next; a year is plausible when it puts the Start within
the past year and the End no later than a day after now (the End is read in its Start's year, or the next when a
December Start has a January End). Exactly ONE plausible year places the line. Two refuse it as ambiguous — that
is every Start in the day after now, which is also the same date a year ago: clock, zone or clocks-back skew, or
a year-old line — and none refuses it too (`02-29` with no leap year near; an End past the slack). The refusal
names the fix, the full date; a typed year is taken as typed, and is the only way to log a line over a year old.
A line older than a year typed WITHOUT its year is not detectable. Once placed, each end is made a UTC instant in
the zone, and the span is their difference, so a span across a clock change counts the minutes that elapsed; an
end inside the change (the hour repeated or skipped) is refused instead (r4 X4-H1). With no line carrying both
typed times, or none that can be placed, the unlisted listing says NOT RUN.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime as dt
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

COLUMNS = ("Run", "Task", "Kind", "Cites (agent id or review id)", "Start", "End", "Row")
LEGACY_COLUMNS = ("Run", "Task", "Kind (build / fold / review)", "Start", "End", "Minutes", "Source")
SPAN_GAP = dt.timedelta(minutes=5)
TYPED = re.compile(r"^(?:(\d{4})-)?(\d\d)-(\d\d) (\d\d):(\d\d)(?: \(:(\d\d)\))?$")
END_SLACK = dt.timedelta(days=1)
FULL_DATE = "type the full date, `YYYY-MM-DD HH:MM`"
CLOCK_CHANGE = ("type a time outside the stretch the clock repeats or skips (split the run there), or cite the "
                "run's record so it is measured")
# A placed year the conversion can hold in every zone: year 1 or 9999 shifted by a zone offset, or by the machine
# zone's probe a day either side, leaves the years `datetime` holds (r5 CL5-L1).
READABLE_YEARS = range(2, 9999)
FAR_YEAR = (f"is a date in a year this checker cannot read (it reads {READABLE_YEARS[0]} to {READABLE_YEARS[-1]}), "
            f"so its minutes cannot be known — {FULL_DATE}")
VERDICT_TIME = "%Y-%m-%dT%H:%M:%SZ"
SESSION_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
CI_STEP = "python3 scripts/check-spend-log.py --self-test"
WITHHELD = "(description withheld: --no-descriptions)"


PIN_FORM = ("the pin reads only a single-line, unquoted `run:` value with no trailing comment, in any job (not a "
            "quoted value, not a `run: |` block, not `run: <cmd> # note`)")
BLOCK_KEY = re.compile(r"[^\s#][^:#]*: *[|>][0-9+-]*(?: +#.*)?")


def step_runs(workflow: str) -> list:
    """The command of every step's single-line `run:` in a workflow's text (`run: <cmd>` or `- run: <cmd>`). A
    commented-out line is no step, so a command kept only in a comment is not here (explain-w2-s1 r1, the same rule
    as `check-explain-waves.step_runs`; this file does not import that one, which would be a new load edge); nor is
    a line inside a block scalar (any `key: |` or `key: >`), which is text (r2 Codex L). A line reader, not a YAML parser, and it FAILS OPEN: it guards against
    deleting or commenting out the step, not against a reshaped workflow. Measured false greens (Phase 6 review
    2026-12-18, backlog #1005): the step in any job counts, not only `verify`; a matrix entry; a block scalar
    whose indicator has trailing spaces or another form `BLOCK_KEY` misses; a `run:` line inside a multi-line
    quoted or flow value; a step with `if: false`. The ONE form it reads is a single-line, unquoted `run:` value
    with no trailing comment; a quoted value or a trailing `# comment` makes it red (a false red), and `pin_red`
    says so."""
    runs, block = [], None
    for line in workflow.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        if block is not None and (not line.strip() or indent > block):
            continue                       # a line of a block scalar: text, never a step
        block = None
        s = line.strip()
        s = s[2:].lstrip() if s.startswith("- ") else s
        if BLOCK_KEY.fullmatch(s):
            block = len(line) - len(s)     # the key's own column: deeper lines are the scalar's text
            continue
        if s.startswith("run: "):
            runs.append(s[len("run: "):].strip())
    return runs


def pin_red(workflow: str, cmd: str):
    """None when a step of `workflow` runs `cmd`; else the red message, which names the one form the pin reads."""
    if cmd in step_runs(workflow):
        return None
    return f"no step runs `{cmd}`: {PIN_FORM} — write the step as `run: {cmd}`"


class CannotRun(Exception):
    """Nothing can be graded: rc 2."""


@dataclasses.dataclass
class Run:
    line: int          # 1-based line number in the spend log
    name: str
    task: str
    kind: str
    cite: str
    start: str
    end: str
    row: str


@dataclasses.dataclass
class Graded:
    run: Run
    grade: str                         # `measured` or `reconstructed`
    seconds: float | None              # None when a reconstructed run has no usable typed times
    source: str                        # what the minutes were read from, or why there was no record
    description: str | None = None     # the cited agent's `.meta.json` description
    record: str | None = None          # the full agent id or review id the minutes came from
    errors: list[str] = dataclasses.field(default_factory=list)


# ── parsing ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _section(text: str, section: str) -> tuple[int, list[str]]:
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == f"## {section}":
            body = []
            for ln2 in lines[i + 1:]:
                if ln2.startswith("## "):
                    break
                body.append(ln2)
            return i + 2, body
    raise CannotRun(f"section `## {section}` is absent from the spend log")


def _cells(ln: str) -> list[str]:
    return [c.strip() for c in ln.strip().strip("|").split("|")]


def _legacy_cite(source: str) -> str:
    m = re.search(r"subagent transcript `agent-([^`]+)`", source)
    if m:
        return m.group(1)
    m = re.search(r"Codex session `([^`]+)`", source)
    return m.group(1) if m else ""


def _separator(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-+:?", c) for c in cells)


def parse_runs(text: str, section: str, legacy: bool = False, malformed: list[str] | None = None) -> list[Run]:
    """The run lines of the table under `## <section>`; CannotRun when the section is absent. A row of the run
    table whose cell count differs from the header's is appended to `malformed` (a refusal), never skipped."""
    first, body = _section(text, section)
    want = LEGACY_COLUMNS if legacy else COLUMNS
    runs: list[Run] = []
    in_table = False
    for off, ln in enumerate(body):
        if not ln.startswith("|"):
            in_table = False
            continue
        cells = _cells(ln)
        if tuple(cells) == want:
            in_table = True
            continue
        if not in_table or _separator(cells):
            continue
        if len(cells) != len(want):
            if malformed is not None:
                malformed.append(f"line {first + off}: a run-table row has {len(cells)} cells, the table has "
                                 f"{len(want)} — not graded")
            continue
        if legacy:
            name, task, kind, start, end, _minutes, source = cells
            runs.append(Run(first + off, name, task, kind, _legacy_cite(source), start, end, f"task {task}"))
        else:
            name, task, kind, cite, start, end, row = cells
            runs.append(Run(first + off, name, task, kind, cite.strip("`").strip(), start, end, row))
    return runs


def parse_sessions(text: str, section: str) -> list[str]:
    """The session ids on the section's `Coordinating sessions:` line (none when it says `none yet.`)."""
    _, body = _section(text, section)
    for ln in body:
        if ln.startswith("Coordinating sessions:"):
            return SESSION_ID.findall(ln)
    return []


# ── time ────────────────────────────────────────────────────────────────────────────────────────────────────────

def _blank(s: str) -> bool:
    return s.strip() in ("", "—", "-")


def _at(year: int, fields: tuple[int, ...]) -> dt.datetime | None:
    """The typed fields (month, day, hour, minute, second) in `year`; None when that year holds no such date."""
    try:
        return dt.datetime(year, *fields)
    except ValueError:
        return None


def _typed_fields(s: str) -> tuple[int | None, tuple[int, ...]]:
    """(the typed year, or None; (month, day, hour, minute, second)). ValueError when the text does not parse or
    is a date in no year (2000 is a leap year, so a bare `02-29` is a date)."""
    m = TYPED.match(s.strip())
    if not m:
        raise ValueError(f"unparsable time {s!r}")
    year = int(m.group(1)) if m.group(1) else None
    fields = tuple(int(g) if g else 0 for g in m.groups()[1:])
    if _at(2000 if year is None else year, fields) is None:
        raise ValueError(f"unparsable time {s!r} (no such date)")
    return year, fields


def _a_year_after(t: dt.datetime) -> dt.datetime:
    """The same clock time one calendar year on; 03-01 for a 02-29, which the next year does not hold."""
    return (_at(t.year + 1, (t.month, t.day, t.hour, t.minute, t.second))
            or dt.datetime(t.year + 1, 3, 1, t.hour, t.minute, t.second))


def _instant(t: dt.datetime, tz: dt.tzinfo | None, label: str) -> dt.datetime:
    """The typed local wall time `t` in the zone `tz` (None: the machine's own), as a UTC instant.

    ⛔ r4 X4-H1: a wall time the zone's clock change makes AMBIGUOUS (the fall-back hour, which occurs twice) or
    NONEXISTENT (the spring-forward gap) is never guessed: the zone gives it a different UTC offset at `fold=0`
    and `fold=1`, and it is refused (ValueError naming the field and the fix, never the typed text). Every
    accepted span is then a difference of UTC instants, so a span across a clock change counts the minutes
    that elapsed, not the wall-clock difference. A year outside `READABLE_YEARS` is refused first, in this
    script's words naming the field (r5 CL5-L1): converting it raised Python's own error, or escaped the line."""
    if t.year not in READABLE_YEARS:
        raise ValueError(f"{label} {FAR_YEAR}")
    two = [t.replace(fold=f, tzinfo=tz) if tz is not None else t.replace(fold=f).astimezone() for f in (0, 1)]
    if two[0].utcoffset() == two[1].utcoffset():
        return two[0].astimezone(dt.timezone.utc)
    back = two[0].astimezone(dt.timezone.utc).astimezone(tz).replace(tzinfo=None)
    what = "occurs twice" if back == t else "does not exist"
    raise ValueError(f"{label} is a local time that {what} where the clock changes, so its minutes cannot be "
                     f"known — {CLOCK_CHANGE}")


def typed_span(run: Run, now: dt.datetime, tz: dt.tzinfo | None = None) -> tuple[dt.datetime, dt.datetime] | None:
    """The line's typed (start, end) as UTC instants, read in the zone `tz` (None: the machine's own) and placed
    against `now`, a naive local time; None when either is blank. Start and End are each parsed
    on their own, so a blank one never silences the other. ValueError, ONE per line naming every fault.

    ⛔ THE YEAR IS NEVER GUESSED (Phase 6 redesign after r1–r3, each of which replaced one year-picking rule with
    another that misplaced a different boundary). A Start typed without a year is tried in last year, this year
    and next; a year is PLAUSIBLE when the Start is within the past year (a calendar year after it is later than
    now) and the End is no later than a day after now. Exactly one plausible year places the line. Two — a Start
    in the day after now is also the same date a year ago — or none refuse it, and the refusal names the fix: type
    the full date. A typed year is taken as typed. Whatever the year, the End is read in its Start's year (the
    next when a December Start has a January End) unless it carries its own. A placed Start or End the zone's clock
    change makes ambiguous or nonexistent is refused (`_instant`, r4 X4-H1)."""
    faults: list[str] = []
    got: dict[str, tuple[int | None, tuple[int, ...]]] = {}
    for label, s in (("Start", run.start), ("End", run.end)):
        if _blank(s):
            continue
        try:
            got[label] = _typed_fields(s)
        except ValueError as e:
            faults.append(str(e))
    if faults:
        raise ValueError("; ".join(faults))
    if len(got) < 2:
        return None
    (sy, sf), (ey, ef) = got["Start"], got["End"]
    wrap = 1 if ef < sf and sf[0] == 12 and ef[0] == 1 else 0
    years = (sy,) if sy is not None else (now.year - 1, now.year, now.year + 1)
    spans = [(a, b) for a, b in ((_at(y, sf), _at(y + wrap if ey is None else ey, ef)) for y in years) if a and b]
    ordered = [(a, b) for a, b in spans if a <= b]
    if spans and not ordered:
        raise ValueError(f"End {run.end!r} precedes Start {run.start!r}")
    # `b - now` here and `a - now` below, never `now + END_SLACK`: that sum overflows on the last day `datetime`
    # holds (r1 CL-4, r2 CX-2).
    plausible = [(a, b) for a, b in ordered
                 if (sy is not None or _a_year_after(a) > now) and b - now <= END_SLACK]
    if len(plausible) == 1:
        got_at: list[dt.datetime] = []
        for label, t in zip(("Start", "End"), plausible[0]):
            try:
                got_at.append(_instant(t, tz, label))
            except ValueError as e:
                faults.append(str(e))
        if faults:
            raise ValueError("; ".join(faults))
        return got_at[0], got_at[1]
    if plausible:
        raise ValueError(f"ambiguous: {' and '.join(str(a.year) for a, _ in plausible)} each place this Start "
                         f"within the past year or the day after now, and its End no later than a day after now — "
                         f"{FULL_DATE}")
    if sy is None:
        # backlog #909: only a typed End year reaches here with a backwards reading. No bound on how OLD the Start is:
        # an earlier year is ordered (else the refusal above), so a backwards one is this year's or the next's.
        back = [a for a, b in spans if b < a and a - now <= END_SLACK]
        if back:
            ahead = " or the day after now" if back[-1] > now else ""       # r1 CX-1: the last year may be the next's
            raise ValueError(f"End {run.end!r} precedes Start {run.start!r} read in "
                             f"{' or '.join(str(a.year) for a in back)}, which puts the Start within the past year"
                             f"{ahead} — if the line is right, {FULL_DATE}")
        raise ValueError("no year places this Start within the past year with its End no later than a day after "
                         f"now — if the line is right, {FULL_DATE}")
    if not spans:
        if wrap:        # backlog #909: every year holds a January date but 10000, after a December 9999 Start
            raise ValueError(f"End {run.end!r}, read in {sy + wrap}, {FAR_YEAR}")
        raise ValueError(f"End {run.end!r} is no date in {sy}, its Start's year")
    raise ValueError(f"End {run.end!r} is later than a day after now")


def _ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


# ── records ─────────────────────────────────────────────────────────────────────────────────────────────────────

def transcript_index(transcripts: pathlib.Path) -> dict[str, list[pathlib.Path]]:
    """Every `<session>/subagents/agent-<id>.jsonl`, by `<id>`."""
    idx: dict[str, list[pathlib.Path]] = {}
    for p in sorted(transcripts.glob("*/subagents/agent-*.jsonl")):
        idx.setdefault(p.name[len("agent-"):-len(".jsonl")], []).append(p)
    return idx


def transcript_span(path: pathlib.Path) -> tuple[dt.datetime, dt.datetime] | None:
    """First and last `timestamp` of the transcript's records, in file order (UTC); None when it holds none.
    ValueError when a line is not a JSON object, a `timestamp` is not a string, does not parse or carries no zone,
    or the file is not UTF-8. ⛔ r2 X2-H1: the
    message names the FIELD and the record's line number, never the value — a transcript is private, and its
    text must not reach output that is committed (nor does the codec's report of the bytes it choked on)."""
    first = last = None
    with path.open("rb") as fh:
        for n, raw in enumerate(fh, 1):
            try:
                ln = raw.decode("utf-8")
            except UnicodeDecodeError:
                raise ValueError(f"undecodable record (not UTF-8) (record {n})") from None
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                rec = None
            if not isinstance(rec, dict):     # r3 CL3-L2: REFUSED — skipped, it could hide the first timestamp
                raise ValueError(f"unparsable record (record {n})")
            if "timestamp" not in rec:
                continue
            ts = rec["timestamp"]
            if not isinstance(ts, str):       # r3 CL3-L2: present and not a string is malformed, not absent
                raise ValueError(f"unparsable `timestamp` (record {n}: not a string)")
            try:
                t = _ts(ts)
            except ValueError:
                raise ValueError(f"unparsable `timestamp` (record {n})") from None
            if t.tzinfo is None:
                raise ValueError(f"unparsable `timestamp` (record {n}: no zone)")
            first = first or t
            last = t
    return (first, last) if first else None


def description(path: pathlib.Path) -> str | None:
    meta = path.with_name(path.name[:-len(".jsonl")] + ".meta.json")
    try:
        return json.loads(meta.read_text(encoding="utf-8")).get("description")
    except (OSError, ValueError, AttributeError):
        return None


def grade(run: Run, transcripts: pathlib.Path, verdicts: pathlib.Path, *, legacy: bool = False,
          index: dict[str, list[pathlib.Path]] | None = None, now: dt.datetime | None = None,
          tz: dt.tzinfo | None = None) -> Graded:
    """Grade one run from the one record its line cites, else from its typed times."""
    now = now or dt.datetime.now()
    idx = transcript_index(transcripts) if index is None else index
    errors: list[str] = []
    where = f"line {run.line} ({run.name})"

    # A typed time that is present must parse and be in order, whatever the grade. Read ONCE: its refusal is
    # appended here and nowhere else (r1 CL-L1).
    typed: tuple[dt.datetime, dt.datetime] | None = None
    typed_bad = False
    try:
        typed = typed_span(run, now, tz)
    except ValueError as e:
        errors.append(f"{where}: {e}")
        typed_bad = True

    def reconstructed(why: str) -> Graded:
        if typed_bad:
            return Graded(run, "reconstructed", None, why, errors=errors)
        if typed is None:
            return Graded(run, "reconstructed", None, why,
                          errors=errors + [f"{where}: reconstructed ({why}) and has no typed Start and End"])
        return Graded(run, "reconstructed", (typed[1] - typed[0]).total_seconds(), why, errors=errors)

    if not run.cite:
        return reconstructed("the line cites no record")
    paths = idx.get(run.cite, [])
    label = "transcript"
    if not paths and legacy:
        hits = sorted(k for k in idx if k.startswith(run.cite))
        if len(hits) > 1:
            errors.append(f"{where}: legacy cite `{run.cite}` begins {len(hits)} transcript ids")
            return reconstructed(f"legacy cite `{run.cite}` is ambiguous")
        if hits:
            paths, label = idx[hits[0]], f"transcript (legacy prefix of `{hits[0]}`)"
    if len(paths) > 1:
        errors.append(f"{where}: agent id `{run.cite}` matches {len(paths)} transcript files: "
                      + ", ".join(p.parent.parent.name for p in paths))
        return reconstructed(f"agent id `{run.cite}` is ambiguous")
    if paths:
        rid = paths[0].name[len("agent-"):-len(".jsonl")]
        try:
            span = transcript_span(paths[0])
        except ValueError as e:
            errors.append(f"{where}: transcript agent-{rid} has an {e}")
            return reconstructed(f"transcript agent-{rid} has an {e}")
        if span is None:
            return reconstructed(f"transcript agent-{run.cite} holds no timestamp")
        if span[1] < span[0]:
            errors.append(f"{where}: transcript agent-{rid} ends before it starts (last timestamp "
                          f"{span[1]:%m-%d %H:%M:%S}Z precedes first {span[0]:%m-%d %H:%M:%S}Z)")
            return reconstructed(f"transcript agent-{rid} ends before it starts")
        return Graded(run, "measured", (span[1] - span[0]).total_seconds(),
                      f"{label} {paths[0].parent.parent.name}/agent-{rid}", description(paths[0]), rid, errors)
    vpath = verdicts / f"{run.cite}.verdict.json"
    if vpath.is_file():
        try:
            rec = json.loads(vpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return reconstructed(f"verdict {vpath.name} is unreadable")
        if not isinstance(rec, dict) or rec.get("tool") != "codex-review":
            return reconstructed(f"verdict {vpath.name} is not a codex-review record")
        a, b = rec.get("started_at"), rec.get("ended_at")
        if not (isinstance(a, str) and isinstance(b, str)):
            return reconstructed(f"verdict {vpath.name} carries no started_at/ended_at")
        try:
            ta, tb = (dt.datetime.strptime(x, VERDICT_TIME) for x in (a, b))
        except ValueError:
            errors.append(f"{where}: verdict {vpath.name} has an unparsable started_at/ended_at")
            return reconstructed(f"verdict {vpath.name} has unparsable times")
        if tb < ta:
            errors.append(f"{where}: verdict {vpath.name} ended_at precedes started_at")
            return reconstructed(f"verdict {vpath.name} ends before it starts")
        return Graded(run, "measured", (tb - ta).total_seconds(), f"verdict {vpath.name}", None, run.cite, errors)
    return reconstructed(f"no record `{run.cite}`: no transcript agent-{run.cite}.jsonl, "
                         f"no verdict {run.cite}.verdict.json")


def duplicates(graded: list[Graded]) -> list[str]:
    """Two lines naming one RECORD (r1 X-H2/CL-M3): the record a cite resolved to, else the cite itself, so two
    different legacy prefixes of one transcript are a duplicate."""
    seen: dict[str, Run] = {}
    out = []
    for g in graded:
        r = g.run
        if not r.cite:
            continue
        key = g.record or r.cite
        if key in seen:
            same = "" if key == r.cite else f" (record `{key}`)"
            out.append(f"line {r.line} ({r.name}): cites `{r.cite}`{same}, already cited on line {seen[key].line}")
        else:
            seen[key] = r
    return out


def window(runs: list[Run], now: dt.datetime, tz: dt.tzinfo | None = None) -> tuple[dt.datetime, dt.datetime] | None:
    """The earliest typed Start to the latest typed End, as UTC; None when no line has both."""
    spans = []
    for r in runs:
        try:
            s = typed_span(r, now, tz)
        except ValueError:
            continue
        if s:
            spans.append(s)
    if not spans:
        return None
    return min(a for a, _ in spans), max(b for _, b in spans)


def unlisted(runs: list[Run], sessions: list[str], transcripts: pathlib.Path, *,
             cited: set[str] | None = None, now: dt.datetime | None = None,
             descriptions: bool = True, tz: dt.tzinfo | None = None) -> list[str] | None:
    """Every subagent run in the sessions' folders that no line cites and whose first record falls inside the
    window of the lines' typed times, with its description and span. A listing, never a check. None when no line
    has both typed times, so there is no window and the listing did NOT run (r1 CL-M5)."""
    now = now or dt.datetime.now()
    win = window(runs, now, tz)
    if win is None:
        return None
    cited = set(cited or ()) | {r.cite for r in runs if r.cite}
    out = []
    for sid in sessions:
        for p in sorted((transcripts / sid / "subagents").glob("agent-*.jsonl")):
            rid = p.name[len("agent-"):-len(".jsonl")]
            if rid in cited:
                continue
            try:
                span = transcript_span(p)
            except ValueError as e:
                out.append(f"{sid[:8]}/agent-{rid}  {e} — could not be placed against the window")
                continue
            if span is None or not (win[0] <= span[0] <= win[1]):
                continue
            mins = (span[1] - span[0]).total_seconds() / 60
            out.append(f"{sid[:8]}/agent-{rid}  {span[0]:%m-%d %H:%M}Z → {span[1]:%m-%d %H:%M}Z  "
                       f"{mins:.1f} min  — {(description(p) or '(no description)') if descriptions else WITHHELD}")
    return out


def coordinator_minutes(session_file: pathlib.Path, worktrees: set[str]) -> tuple[int | None, int, int]:
    """Minutes of the coordinating session attributed to the wave (an ESTIMATE): tool-call records whose input
    names a needle; consecutive attributed records less than 5 minutes apart form one span; the sum of spans.
    Returns (minutes, placed, dropped): minutes is None when no attributed record could be placed. ⛔ r2 X2-M3:
    an attributed record whose timestamp is missing, unparsable or zoneless is DROPPED and COUNTED, never lost in
    silence — the caller prints the count, and says NOT RUN when every attributed record was dropped. ⛔ r3
    CL3-L1/L3: so is a record that cannot be READ and whose line names a needle — a line that is no JSON object
    (a truncated tool call), or an assistant record whose `message` is not an object."""
    times: list[dt.datetime] = []
    dropped = 0
    # errors="replace": a byte that is not UTF-8 must not crash the estimate with a traceback quoting it (r2
    # X2-H1's sweep); the record it sits in still parses, or is unreadable like any other unparsable line.
    with session_file.open(encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                rec = None
            is_call = isinstance(rec, dict) and rec.get("type") == "assistant"
            msg = rec.get("message") if is_call else None
            if not isinstance(rec, dict) or not isinstance(msg, (dict, type(None))):
                if any(n in ln for n in worktrees):
                    dropped += 1              # unreadable and naming a needle: COUNTED (r3 CL3-L1/L3)
                continue
            if not is_call:
                continue
            content = msg.get("content") if msg else None
            if not isinstance(content, list):
                continue
            calls = [json.dumps(c.get("input"), ensure_ascii=False) for c in content
                     if isinstance(c, dict) and c.get("type") == "tool_use"]
            if any(n in text for text in calls for n in worktrees):
                try:
                    t = _ts(rec["timestamp"])
                except (KeyError, TypeError, ValueError, AttributeError):
                    t = None
                if t is None or t.tzinfo is None:
                    dropped += 1              # not placed, and COUNTED (r2 X2-M3)
                    continue
                times.append(t)
    if not times:
        return None, 0, dropped
    times.sort()
    total = dt.timedelta()
    start = prev = times[0]
    for t in times[1:]:
        if t - prev >= SPAN_GAP:
            total += prev - start
            start = t
        prev = t
    total += prev - start
    return round(total.total_seconds() / 60), len(times), dropped


# ── the command ─────────────────────────────────────────────────────────────────────────────────────────────────

def _default_transcripts() -> pathlib.Path:
    """The Claude Code project folder of the MAIN checkout (a worktree's own folder holds no coordinator)."""
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True)
    main_root = pathlib.Path(r.stdout.strip()).parent if r.returncode == 0 and r.stdout.strip() else ROOT
    return pathlib.Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(main_root))


def _readable_dir(p: pathlib.Path) -> bool:
    return p.is_dir() and os.access(p, os.R_OK | os.X_OK)


def check(text: str, section: str, transcripts: pathlib.Path, verdicts: pathlib.Path, *, legacy: bool = False,
          sessions: list[str] | None = None, needles: set[str] | None = None,
          now: dt.datetime | None = None, descriptions: bool = True, tz: dt.tzinfo | None = None) -> int:
    now = now or dt.datetime.now()
    for label, d in (("transcript folder", transcripts), ("verdicts directory", verdicts)):
        if not _readable_dir(d):
            print(f"CANNOT RUN: the {label} {d} is not a readable directory — treat this as NOT RUN")
            return 2
    malformed: list[str] = []
    try:
        runs = parse_runs(text, section, legacy, malformed)
        sess = parse_sessions(text, section) if sessions is None else sessions
    except CannotRun as e:
        print(f"CANNOT RUN: {e} — treat this as NOT RUN")
        return 2
    if not runs and not malformed:
        print(f"CANNOT RUN: `## {section}` holds no run line — nothing was graded; treat this as NOT RUN")
        return 2
    idx = transcript_index(transcripts)
    graded = [grade(r, transcripts, verdicts, legacy=legacy, index=idx, now=now, tz=tz) for r in runs]
    errors = malformed + duplicates(graded) + [e for g in graded for e in g.errors]

    print(f"spend log `## {section}`: {len(runs)} run lines{' (legacy columns)' if legacy else ''}")
    for g in graded:
        mins = "   ?   " if g.seconds is None else f"{g.seconds / 60:7.1f}"
        desc = (f' — "{g.description}"' if g.description else "") if descriptions else f" — {WITHHELD}"
        print(f"  {g.grade:<13} {mins} min  [{g.run.row}]  {g.run.name}  ← {g.source}{desc}")

    print("\nrows (measured and reconstructed minutes apart):")
    rows: dict[str, list[Graded]] = {}
    for g in graded:
        rows.setdefault(g.run.row, []).append(g)
    for row, gs in rows.items():
        m = [g for g in gs if g.grade == "measured"]
        r = [g for g in gs if g.grade == "reconstructed"]
        mm = sum(g.seconds or 0 for g in m) / 60
        rm = sum(g.seconds or 0 for g in r) / 60
        verdict = ("graded measured" if not r else
                   f"graded reconstructed: {rm:.1f} of {mm + rm:.1f} min reconstructed ({len(r)} of {len(gs)} runs)")
        print(f"  {row}: measured {mm:.1f} min ({len(m)} runs), reconstructed {rm:.1f} min ({len(r)} runs) — {verdict}")

    cited = {g.record for g in graded if g.record}
    listing = unlisted(runs, sess, transcripts, cited=cited, now=now, descriptions=descriptions,
                       tz=tz)
    named = ', '.join(s[:8] for s in sess) or '(none named)'
    if listing is None:
        print(f"\nunlisted runs in sessions {named}: listing NOT RUN — no line has a typed Start and End, so "
              f"there is no window (a listing, not a check)")
    else:
        print(f"\nunlisted runs in sessions {named} inside the window (a listing, not a check): {len(listing)}")
    for ln in listing or ():
        print(f"  {ln}")

    if needles:
        print("\ncoordinator row (estimated, never added to a ratio):")
        for sid in sess:
            f = transcripts / f"{sid}.jsonl"
            if not f.is_file():
                print(f"  {sid[:8]}: not recorded — its transcript is absent")
                continue
            got, placed, dropped = coordinator_minutes(f, needles)
            if got is not None:
                print(f"  {sid[:8]}: {got} min attributed, from {placed} attributed records; {dropped} dropped "
                      f"(record unreadable, or its timestamp missing, unparsable or zoneless — not placed)")
            elif dropped:
                print(f"  {sid[:8]}: estimate NOT RUN — all {dropped} attributed records are unreadable or have "
                      f"a missing, unparsable or zoneless timestamp, so none could be placed")
            else:
                print(f"  {sid[:8]}: not recorded — no tool call in it names a needle")

    for e in errors:
        print(f"REFUSED: {e}")
    print(f"\n{len(errors)} refusals; rc {1 if errors else 0}")
    return 1 if errors else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser(prog="check-spend-log.py")
    ap.add_argument("--wave", required=True, help="the section title, e.g. 'Wave 2 (backlog page)'")
    ap.add_argument("--spend-log", type=pathlib.Path, default=ROOT / "docs" / "marketplace" / "spend-log.md")
    ap.add_argument("--transcripts", type=pathlib.Path)
    ap.add_argument("--verdicts", type=pathlib.Path, default=ROOT / "docs" / "reviews" / "verdicts")
    ap.add_argument("--sessions", help="comma-separated session ids; default: the section's own line")
    ap.add_argument("--coordinator", help="comma-separated needles (slice branches, worktree paths)")
    ap.add_argument("--legacy-columns", action="store_true")
    ap.add_argument("--no-descriptions", action="store_true",
                    help="withhold every .meta.json description (for output that is committed)")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    try:
        text = a.spend_log.read_text(encoding="utf-8")
    except OSError as e:
        print(f"CANNOT RUN: the spend log is unreadable ({e}) — treat this as NOT RUN")
        return 2
    return check(text, a.wave, a.transcripts or _default_transcripts(), a.verdicts, legacy=a.legacy_columns,
                 sessions=None if a.sessions is None else [s for s in a.sessions.split(",") if s],
                 needles={n for n in (a.coordinator or "").split(",") if n} or None,
                 descriptions=not a.no_descriptions)


# ── self-test ───────────────────────────────────────────────────────────────────────────────────────────────────

HEADER = "| " + " | ".join(COLUMNS) + " |\n|" + "---|" * len(COLUMNS) + "\n"
LEGACY_HEADER = "| " + " | ".join(LEGACY_COLUMNS) + " |\n|" + "---|" * len(LEGACY_COLUMNS) + "\n"
NOW = dt.datetime(2031, 6, 20, 12, 0)
SID = "11111111-2222-3333-4444-555555555555"


def _transcript(base: pathlib.Path, session: str, rid: str, stamps: list[str], desc: str | None) -> None:
    d = base / session / "subagents"
    d.mkdir(parents=True, exist_ok=True)
    recs = [{"type": "user", "timestamp": s} for s in stamps] + [{"type": "attachment"}]
    (d / f"agent-{rid}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    if desc is not None:
        (d / f"agent-{rid}.meta.json").write_text(json.dumps({"description": desc}))


def _verdict(base: pathlib.Path, rid: str, rec: dict) -> None:
    (base / f"{rid}.verdict.json").write_text(json.dumps(rec))


def _local(utc: str) -> str:
    """A UTC instant as the typed local `MM-DD HH:MM` the coordinator would have written."""
    return f"{_ts(utc).astimezone().replace(tzinfo=None):%m-%d %H:%M}"


def _run(lines: str, *, world: pathlib.Path, section: str = "Wave T", sessions_line: str = "none yet.",
         legacy: bool = False, needles: set[str] | None = None, descriptions: bool = True,
         sessions: list[str] | None = None, now: dt.datetime = NOW,
         tz: dt.tzinfo | None = None) -> tuple[int, str]:
    text = (f"# log\n\n## {section}\n\nCoordinating sessions: {sessions_line}\n\n"
            f"{LEGACY_HEADER if legacy else HEADER}{lines}\n## Next\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = check(text, section, world / "projects", world / "verdicts", legacy=legacy, needles=needles,
                   now=now, descriptions=descriptions, sessions=sessions, tz=tz)
    return rc, buf.getvalue()


def _any_measured(out: str) -> bool:
    """True when a GRADED line (above the row totals) reads `measured`."""
    return any(ln.startswith("  measured") for ln in out.split("\nrows (")[0].splitlines())


def self_test() -> int:
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases = failures = 0

    def check_case(name, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            print(f"[FAIL] {name}: got {got!r} want {want!r}")
        else:
            print(f"  ok     {name}")

    def world() -> pathlib.Path:
        w = pathlib.Path(tempfile.mkdtemp(prefix="spend-log-"))
        (w / "projects").mkdir()
        (w / "verdicts").mkdir()
        return w

    def line(name, cite, start="06-01 10:00", end="06-01 10:30", row="R"):
        return f"| {name} | 1 | build | `{cite}` | {start} | {end} | {row} |\n"

    def safe(fn):
        try:
            return fn()
        except Exception as e:  # a crash is a red case, never a pass
            return f"raised {type(e).__name__}: {e}"

    # 1 — an agent run with one transcript: measured, first to last timestamp, the description printed. The
    # typed times (30 min) are NOT used; an uncited transcript with other times beside it is NOT read.
    def c1():
        w = world()
        _transcript(w / "projects", SID, "aaa1", ["2031-06-01T10:00:00Z", "2031-06-01T10:12:00Z"], "build task 1")
        _transcript(w / "projects", SID, "aaa2", ["2031-06-01T10:00:00Z", "2031-06-01T11:00:00Z"], "other")
        rc, out = _run(line("T1 build", "aaa1"), world=w)
        _, hidden = _run(line("T1 build", "aaa1"), world=w, descriptions=False)
        return (rc, "measured         12.0 min" in out, '"build task 1"' in out, "60.0 min" in out,
                "build task 1" in hidden, WITHHELD in hidden)
    check_case("an agent run with one transcript is measured from its first to its last timestamp",
               safe(c1), (0, True, True, False, False, True))

    # 2 — a Codex run with P-T fields: measured, started_at to ended_at.
    def c2():
        w = world()
        _verdict(w / "verdicts", "t1-r1-codex", {"tool": "codex-review", "started_at": "2031-06-01T10:00:00Z",
                                                 "ended_at": "2031-06-01T10:04:00Z"})
        _verdict(w / "verdicts", "t1-r2-codex", {"tool": "codex-review", "started_at": "2031-06-01T10:00:00Z",
                                                 "ended_at": "2031-06-01T10:44:00Z"})
        rc, out = _run(line("T1 r1 Codex", "t1-r1-codex"), world=w, section="Wave 2 (backlog page)")
        return rc, "measured          4.0 min" in out, "44.0" in out
    check_case("a Codex run whose verdict carries started_at and ended_at is measured between them",
               safe(c2), (0, True, False))

    # 3 — a verdict with no P-T fields, or another tool: reconstructed from the typed Start/End.
    def c3():
        w = world()
        _verdict(w / "verdicts", "no-pt", {"tool": "codex-review"})
        _verdict(w / "verdicts", "claude-half", {"tool": "record-review-verdict",
                                                 "started_at": "2031-06-01T10:00:00Z",
                                                 "ended_at": "2031-06-01T10:01:00Z"})
        rc, out = _run(line("a", "no-pt") + line("b", "claude-half", "06-01 11:00", "06-01 11:20"), world=w)
        return (rc, "reconstructed    30.0 min" in out, "reconstructed    20.0 min" in out, _any_measured(out))
    check_case("a verdict without P-T fields, or written by another tool, is reconstructed from the typed times",
               safe(c3), (0, True, True, False))

    # 4 — a transcript that is absent: reconstructed, by name.
    def c4():
        w = world()
        rc, out = _run(line("gone", "zzz9"), world=w)
        return rc, "reconstructed    30.0 min" in out, "no record `zzz9`" in out
    check_case("a cited transcript that is absent grades the run reconstructed, naming the id",
               safe(c4), (0, True, True))

    # 5 — reconstructed with no typed Start and End: rc 1. Control: the same line with them is rc 0.
    def c5():
        w = world()
        rc, out = _run(line("untimed", "zzz9", "", ""), world=w)
        rc_ok, _ = _run(line("timed", "zzz9"), world=w)
        return rc, "has no typed Start and End" in out, rc_ok
    check_case("a reconstructed line with no typed Start and End is refused (rc 1)", safe(c5), (1, True, 0))

    # 6 — two lines cite one id: rc 1.
    def c6():
        w = world()
        _transcript(w / "projects", SID, "dup", ["2031-06-01T10:00:00Z", "2031-06-01T10:05:00Z"], "d")
        rc, out = _run(line("one", "dup") + line("two", "dup"), world=w)
        return rc, "already cited on line" in out
    check_case("two lines citing one id are refused (rc 1)", safe(c6), (1, True))

    # 7 — an agent id matching two transcript files (two session folders): rc 1.
    def c7():
        w = world()
        for s in (SID, SID.replace("1", "9")):
            _transcript(w / "projects", s, "twin", ["2031-06-01T10:00:00Z", "2031-06-01T10:05:00Z"], "t")
        rc, out = _run(line("twin", "twin"), world=w)
        return rc, "matches 2 transcript files" in out, _any_measured(out)
    check_case("an agent id matching two transcript files is refused (rc 1) and not measured",
               safe(c7), (1, True, False))

    # 8 — the transcript folder or the verdicts directory unreadable: rc 2, CANNOT RUN.
    def c8():
        got = []
        for gone in ("projects", "verdicts"):
            w = world()
            (w / gone).rmdir()
            rc, out = _run(line("x", "zzz9"), world=w)
            got.append((rc, "CANNOT RUN" in out))
        return got
    check_case("a missing transcript folder or verdicts directory is CANNOT RUN (rc 2)",
               safe(c8), [(2, True), (2, True)])

    # 9 — the section absent, or holding no run line: rc 2 (nothing was graded).
    def c9():
        w = world()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_absent = check("# log\n\n## Other\n", "Wave T", w / "projects", w / "verdicts", now=NOW)
        rc_empty, out = _run("", world=w)
        return rc_absent, "is absent" in buf.getvalue(), rc_empty, "holds no run line" in out
    check_case("an absent section, or one with no run line, is CANNOT RUN (rc 2)", safe(c9), (2, True, 2, True))

    # 10 — row totals: measured and reconstructed minutes printed apart, per row.
    def c10():
        w = world()
        _transcript(w / "projects", SID, "m1", ["2031-06-01T10:00:00Z", "2031-06-01T10:10:00Z"], "m1")
        _transcript(w / "projects", SID, "m2", ["2031-06-01T10:00:00Z", "2031-06-01T10:20:00Z"], "m2")
        _transcript(w / "projects", SID, "m3", ["2031-06-01T10:00:00Z", "2031-06-01T10:05:00Z"], "m3")
        rc, out = _run(line("a", "m1", row="A") + line("b", "m2", row="A") + line("c", "m3", row="B")
                       + line("d", "gone", "06-01 12:00", "06-01 12:15", row="B"), world=w)
        return (rc, "A: measured 30.0 min (2 runs), reconstructed 0.0 min (0 runs) — graded measured" in out,
                "B: measured 5.0 min (1 runs), reconstructed 15.0 min (1 runs) — graded reconstructed: "
                "15.0 of 20.0 min reconstructed (1 of 2 runs)" in out)
    check_case("row totals print measured and reconstructed minutes apart, per row", safe(c10), (0, True, True))

    # 11 — unlisted runs: an uncited agent inside the window is listed with description and span; one outside
    # the window and a cited one are not; the listing does not change the rc.
    def c11():
        w = world()
        p = w / "projects"
        _transcript(p, SID, "cited", ["2031-06-01T10:00:00Z", "2031-06-01T11:00:00Z"], "cited one")
        _transcript(p, SID, "inside", ["2031-06-01T10:30:00Z", "2031-06-01T10:40:00Z"], "stray inside")
        _transcript(p, SID, "outside", ["2031-06-02T10:30:00Z", "2031-06-02T10:40:00Z"], "stray outside")
        ln = line("cited", "cited", _local("2031-06-01T10:00:00Z"), _local("2031-06-01T11:00:00Z"))
        rc, out = _run(ln, world=w, sessions_line=f"`{SID}`")
        listing = out.split("unlisted runs", 1)[-1].split("REFUSED", 1)[0]
        _, hidden = _run(ln, world=w, sessions_line=f"`{SID}`", descriptions=False)
        _, overridden = _run(ln, world=w, sessions=[])          # --sessions given, and naming none
        _, named = _run(ln, world=w, sessions=[SID])            # --sessions naming the one the line does not
        return (rc, "agent-inside" in listing and "stray inside" in listing and "10.0 min" in listing,
                "agent-outside" in listing, "agent-cited" in listing, "stray inside" in hidden,
                "agent-inside" in overridden, "agent-inside" in named)
    check_case("an uncited run inside the window is listed with its description and span; the rc is unchanged",
               safe(c11), (0, True, False, False, False, False, True))

    # 12 — an End before its Start, or an unparsable time: rc 1, the line named.
    def c12():
        w = world()
        rc_order, out_order = _run(line("backwards", "zzz9", "06-01 10:30", "06-01 10:00"), world=w)
        rc_bad, out_bad = _run(line("garbled", "zzz9", "6/1 10am", "06-01 10:00"), world=w)
        return (rc_order, "(backwards): End '06-01 10:00' precedes Start '06-01 10:30'" in out_order, rc_bad,
                "(garbled)" in out_bad)
    check_case("an End before its Start, or an unparsable time, is refused (rc 1) naming the line",
               safe(c12), (1, True, 1, True))

    # 13 — W-2: a step of the workflow runs this suite; the same workflow with that step's `run:` made "true" and the
    # command kept as a comment still holds the text, and is red (explain-w2-s1 r1: a substring match passed on it).
    def c13():
        wf = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        off = re.sub(rf"^( *)run: {re.escape(CI_STEP)}$", lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {CI_STEP}', wf,
                     flags=re.M)
        return pin_red(wf, CI_STEP), CI_STEP in off, pin_red(off, CI_STEP) is None
    check_case("W-2: a step of ci.yml runs `check-spend-log.py --self-test`; with that step disabled and the command "
               "left in a comment, the pin is red", safe(c13), (None, True, False))

    # 13b — W-2 reads one form (r2 Codex L): the step written `run: <cmd> # note` still runs the command, yet the pin
    # is red, and its message names the supported form; `run:` text inside another step's block scalar never counts.
    def c13b():
        wf = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

        def reformed(form):
            return re.sub(rf"^( *)run: {re.escape(CI_STEP)}$",
                          lambda m: m[1] + form.format(CI_STEP).replace("\n", "\n" + m[1]), wf, flags=re.M)
        noted = reformed("run: {} # CI pin")
        return (CI_STEP in noted,
                pin_red(noted, CI_STEP) == f"no step runs `{CI_STEP}`: {PIN_FORM} — write the step as `run: {CI_STEP}`",
                pin_red(reformed('run: "true"\nenv:\n  NOTE: |\n    run: {}'), CI_STEP) is None,
                pin_red(reformed("run: |\n  echo\n  run: {}"), CI_STEP) is None,
                [pin_red("  - run: echo a\n", c) for c in ("echo a", "echo b")]
                == [None, f"no step runs `echo b`: {PIN_FORM} — write the step as `run: echo b`"])
    check_case("W-2 r2 Codex L: the pin reads one form — a step written `run: <cmd> # note` is red and its message "
               "names the supported form; `run:` text inside a block scalar never satisfies it",
               safe(c13b), (True, True, False, False, True))

    # 14 — the coordinator estimate: tool calls naming a needle, spans under 5 minutes apart, summed; a text
    # message naming it does not count; nothing attributed is None.
    def c14():
        w = world()
        f = w / "session.jsonl"

        def call(ts, cmd, kind="tool_use"):
            item = ({"type": "tool_use", "input": {"command": cmd}} if kind == "tool_use"
                    else {"type": "text", "text": cmd})
            return json.dumps({"type": "assistant", "timestamp": ts, "message": {"content": [item]}}) + "\n"
        f.write_text(call("2031-06-01T10:00:00Z", "cd worktrees/wave-x-s1")
                     + call("2031-06-01T10:02:00Z", "git -C worktrees/wave-x-s1 log")
                     + call("2031-06-01T10:03:00Z", "ls elsewhere")
                     + call("2031-06-01T10:04:00Z", "git push origin wave-x-s2")
                     + call("2031-06-01T10:20:00Z", "cd worktrees/wave-x-s1")
                     # r1 CL-L3: 4 min after the 10:04 call, so COUNTING it would stretch that span to 8 min
                     + call("2031-06-01T10:08:00Z", "worktrees/wave-x-s1", kind="text")
                     + call("2031-06-01T10:24:00Z", "cd worktrees/wave-x-s1"))
        empty = w / "empty.jsonl"
        empty.write_text("")
        (w / "projects" / f"{SID}.jsonl").write_text(f.read_text())
        absent = SID.replace("5", "6")
        rc, out = _run(line("x", "zzz9"), world=w, sessions_line=f"`{SID}`, `{absent}`",
                       needles={"worktrees/wave-x-s1", "wave-x-s2"})
        return (coordinator_minutes(f, {"worktrees/wave-x-s1", "wave-x-s2"}),
                coordinator_minutes(f, {"never-named"}), coordinator_minutes(empty, {"wave-x-s2"}),
                rc, f"{SID[:8]}: 8 min attributed, from 5 attributed records; 0 dropped" in out, f"{absent[:8]}: not recorded — its transcript is absent" in out)
    check_case("the coordinator estimate sums spans of needle-naming tool calls under 5 minutes apart",
               safe(c14), ((8, 5, 0), (None, 0, 0), (None, 0, 0), 0, True, True))

    # 15 — legacy columns: a truncated transcript id resolves to the one transcript it begins (measured,
    # labelled); one beginning two is refused; a Codex session cite is reconstructed from the typed times.
    def c15():
        w = world()
        p = w / "projects"
        _transcript(p, SID, "aw1-build-0123456789", ["2031-06-01T10:00:00Z", "2031-06-01T10:07:00Z"], "b")
        _transcript(p, SID, "aw1-twin-01", ["2031-06-01T10:00:00Z", "2031-06-01T10:01:00Z"], "t1")
        _transcript(p, SID, "aw1-twin-02", ["2031-06-01T10:00:00Z", "2031-06-01T10:01:00Z"], "t2")

        def leg(name, src, start="06-01 10:00 (:10)", end="06-01 10:03 (:40)"):
            return f"| {name} | 2 | build | {start} | {end} | 3 | {src} |\n"
        rc, out = _run(leg("b", "subagent transcript `agent-aw1-build-01`")
                       + leg("c", "Codex session `rollout-2031-06-01T10-00`"), world=w, legacy=True)
        rc2, out2 = _run(leg("t", "subagent transcript `agent-aw1-twin-0`"), world=w, legacy=True)
        return (rc, "legacy prefix of `aw1-build-0123456789`" in out and "measured          7.0 min" in out,
                "reconstructed     3.5 min" in out, rc2, "begins 2 transcript ids" in out2)
    check_case("legacy columns resolve a truncated id to the one transcript it begins, refuse an ambiguous one",
               safe(c15), (0, True, True, 1, True))

    # 16 — the command line: a spend log that is unreadable is CANNOT RUN; argparse errors are rc 2; a spend log
    # the case writes, over a world it builds, is read through main() and graded (r1 CL-H3: main() is driven).
    def c16():
        w = world()
        _transcript(w / "projects", SID, "cli1", ["2031-06-01T10:00:00Z", "2031-06-01T10:09:00Z"], "via main")
        log = w / "spend-log.md"
        log.write_text(f"# log\n\n## Wave T\n\nCoordinating sessions: none yet.\n\n{HEADER}"
                       f"{line('cli', 'cli1')}\n## Next\n", encoding="utf-8")
        buf, got = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc_missing = main(["--wave", "Wave T", "--spend-log", str(w / "none.md"),
                               "--transcripts", str(w / "projects"), "--verdicts", str(w / "verdicts")])
            rc_usage = main(["--bogus"])
        with contextlib.redirect_stdout(got):
            rc_world = main(["--wave", "Wave T", "--spend-log", str(log),
                             "--transcripts", str(w / "projects"), "--verdicts", str(w / "verdicts")])
        return (rc_missing, "CANNOT RUN" in buf.getvalue(), rc_usage, rc_world,
                "measured          9.0 min" in got.getvalue())
    check_case("main() reads a spend log it is given and grades it; an unreadable one or a bad argument is rc 2",
               safe(lambda: c16()), (2, True, 2, 0, True))

    # 17 — typed times carry no year: a December line read in January is last year's, and a run from 12-31 to
    # 01-01 spans the new year instead of being refused as an End before its Start.
    def c17():
        w = world()
        jan = dt.datetime(2032, 1, 2, 9, 0)
        rc, out = _run(line("new year", "zzz9", "12-31 23:50", "01-01 00:10"), world=w, now=jan)
        rc_late, out_late = _run(line("december", "zzz9", "12-30 10:00", "12-30 10:45"), world=w, now=jan)
        return rc, "reconstructed    20.0 min" in out, rc_late, "reconstructed    45.0 min" in out_late
    check_case("a typed time carries no year: a December run read in January is last year's; 12-31 → 01-01 spans it",
               safe(c17), (0, True, 0, True))

    # 18 — r1 X-H1/CL-H2: inside the run table, a row with the wrong number of cells (a missing cell, or an
    # unescaped `|`) is a refusal naming its line, never skipped; the well-formed line beside it is still graded.
    def c18():
        w = world()
        _transcript(w / "projects", SID, "ok1", ["2031-06-01T10:00:00Z", "2031-06-01T10:05:00Z"], "ok")
        short = "| six | 1 | build | `zzz8` | 06-01 10:00 | 06-01 10:30 |\n"
        long_ = "| eight | 1 | build | `zzz7` | 06-01 10:00 | 06-01 10:30 | R | extra |\n"
        rc, out = _run(line("good", "ok1") + short + long_, world=w)
        rc_only, out_only = _run(short, world=w)
        return (rc, "line 10: a run-table row has 6 cells, the table has 7" in out,
                "line 11: a run-table row has 8 cells, the table has 7" in out, "measured          5.0 min" in out,
                rc_only, "CANNOT RUN" in out_only)
    check_case("a run-table row with the wrong number of cells is refused (rc 1) naming its line, never skipped",
               safe(c18), (1, True, True, True, 1, False))

    # 19 — r1 X-H2/CL-M3: two legacy cites that are different strings but resolve to ONE transcript are refused
    # as a duplicate (the RECORD is compared, not the cite text).
    def c19():
        w = world()
        _transcript(w / "projects", SID, "aw1-build-0123456789", ["2031-06-01T10:00:00Z", "2031-06-01T10:07:00Z"], "b")

        def leg(name, src):
            return f"| {name} | 2 | build | 06-01 10:00 | 06-01 10:07 | 7 | {src} |\n"
        rc, out = _run(leg("one", "subagent transcript `agent-aw1-build-01`")
                       + leg("two", "subagent transcript `agent-aw1-build-012`"), world=w, legacy=True)
        return rc, "already cited on line 9" in out and "aw1-build-0123456789" in out
    check_case("two cites resolving to one record are refused as a duplicate (rc 1)", safe(c19), (1, True))

    # 20 — r1 CL-M2: outside --legacy-columns a cite is an EXACT id: a cite that merely begins a transcript id is
    # not measured from it (spec §7 item 1, "nothing is found by pattern").
    def c20():
        w = world()
        _transcript(w / "projects", SID, "aw1-build-0123456789", ["2031-06-01T10:00:00Z", "2031-06-01T10:07:00Z"], "b")
        rc, out = _run(line("prefix", "aw1-build-01"), world=w)
        return rc, _any_measured(out), "reconstructed    30.0 min" in out, "no record `aw1-build-01`" in out
    check_case("outside --legacy-columns a cite that only begins a transcript id is NOT measured from it",
               safe(c20), (0, False, True, True))

    # 21 — r1 X-M3: Start and End are parsed independently: a blank Start does not silence an unparsable End
    # (on a MEASURED line, where neither is otherwise used). Control: both blank on a measured line is rc 0.
    def c21():
        w = world()
        _transcript(w / "projects", SID, "m21", ["2031-06-01T10:00:00Z", "2031-06-01T10:05:00Z"], "m")
        rc, out = _run(line("half", "m21", "—", "nonsense"), world=w)
        rc_blank, _ = _run(line("blank", "m21", "—", "—"), world=w)
        rc_s, out_s = _run(line("halfs", "m21", "nonsense", ""), world=w)
        return (rc, "unparsable time 'nonsense'" in out, rc_blank, rc_s, "unparsable time 'nonsense'" in out_s)
    check_case("a blank Start or End does not silence the other: an unparsable one is refused (rc 1)",
               safe(c21), (1, True, 0, 1, True))

    # 22 — r1 CL-H1: an End before its Start is refused even when the months straddle the reading date (no
    # year-roll turns it into a year-long run), and an End later than a day after now is refused: no year places
    # the line when its year is not typed, and the End is named when it is.
    def c22():
        w = world()
        jan = dt.datetime(2032, 1, 2, 9, 0)
        rc_swap, out_swap = _run(line("swapped", "zzz9", "01-01 00:10", "12-31 23:50"), world=w, now=jan)
        jun = dt.datetime(2031, 6, 15, 9, 0)
        rc_fut, out_fut = _run(line("future", "zzz9", "06-01 10:00", "07-01 10:00"), world=w, now=jun)
        rc_typed, out_typed = _run(line("future", "zzz9", "2031-06-01 10:00", "07-01 10:00"), world=w, now=jun)
        return (rc_swap, "(swapped): no year places" in out_swap and "527" not in out_swap,
                rc_fut, "(future): no year places" in out_fut,
                rc_typed, "(future): End '07-01 10:00' is later than a day after now" in out_typed)
    check_case("an End before its Start across the year, or an End in the future, is refused (rc 1)",
               safe(c22), (1, True, 1, True, 1, True))

    # 23 — r1 CL-L1: one bad typed time is ONE refusal, not two.
    def c23():
        w = world()
        _, out = _run(line("backwards", "zzz9", "06-01 10:30", "06-01 10:00"), world=w)
        return out.count("REFUSED:"), "1 refusals; rc 1" in out
    check_case("one bad typed time is refused once", safe(c23), (1, True))

    # 24 — r1 X-M4: a transcript whose last timestamp precedes its first is refused, never a negative measure.
    def c24():
        w = world()
        _transcript(w / "projects", SID, "rev", ["2031-06-01T10:05:00Z", "2031-06-01T10:00:00Z"], "r")
        rc, out = _run(line("reversed", "rev"), world=w)
        return rc, _any_measured(out), "(reversed): transcript" in out and "ends before it starts" in out
    check_case("a transcript whose last timestamp precedes its first is refused (rc 1), not measured",
               safe(c24), (1, False, True))

    # 25 — r1 CL-L4: a transcript timestamp that does not parse (or carries no zone) is a refusal naming the run,
    # not a traceback.
    def c25():
        w = world()
        _transcript(w / "projects", SID, "bad", ["not-a-time", "2031-06-01T10:00:00Z"], "b")
        _transcript(w / "projects", SID, "naive", ["2031-06-01T10:00:00", "2031-06-01T10:05:00"], "n")
        rc, out = _run(line("garbled", "bad"), world=w)
        rc_n, out_n = _run(line("zoneless", "naive"), world=w)
        return (rc, "(garbled): transcript agent-bad has an unparsable `timestamp` (record 1)" in out,
                _any_measured(out),
                rc_n, "(zoneless): transcript agent-naive has an unparsable `timestamp` (record 1: no zone)" in out_n)
    check_case("an unparsable transcript timestamp is a named refusal, not a traceback",
               safe(c25), (1, True, False, 1, True))

    # 26 — r1 CL-M5: with no line carrying both typed times there is no window, and the listing says it did NOT
    # run — never `0`, which reads as "looked, found none".
    def c26():
        w = world()
        p = w / "projects"
        _transcript(p, SID, "m26", ["2031-06-01T10:00:00Z", "2031-06-01T11:00:00Z"], "m")
        _transcript(p, SID, "stray", ["2031-06-01T10:30:00Z", "2031-06-01T10:40:00Z"], "s")
        rc, out = _run(line("untimed", "m26", "", ""), world=w, sessions_line=f"`{SID}`")
        return rc, "listing NOT RUN" in out, "(a listing, not a check): 0" in out
    check_case("with no typed window the unlisted listing says NOT RUN, never 0", safe(c26), (0, True, False))

    # 27 — r2 X2-H1: a malformed transcript timestamp is NEVER echoed — not in the refusal, the reconstructed
    # source, or the unlisted listing, on stdout or stderr, with or without --no-descriptions; the run and the
    # field are named. A transcript that is not UTF-8 is refused the same way, without the codec's byte report.
    def c27():
        w = world()
        p = w / "projects"
        secret = "PRIVATE TRANSCRIPT CONTENT"
        _transcript(p, SID, "leak", [secret, "2031-06-01T10:00:00Z"], "l")
        _transcript(p, SID, "stray", [secret], "s")                       # uncited: the unlisted path
        d = p / SID / "subagents"
        (d / "agent-bin.jsonl").write_bytes(b'{"timestamp": "2031-06-01T10:00:00Z", "x": "\xff' + secret.encode()
                                            + b'"}\n')
        log = w / "spend-log.md"
        log.write_text(f"# log\n\n## Wave T\n\nCoordinating sessions: `{SID}`\n\n{HEADER}"
                       f"{line('leaky', 'leak')}{line('binary', 'bin', '06-02 10:00', '06-02 10:20')}\n## Next\n",
                       encoding="utf-8")
        outs = []
        for extra in ([], ["--no-descriptions"]):
            so, se = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                rc = main(["--wave", "Wave T", "--spend-log", str(log), "--transcripts", str(p),
                           "--verdicts", str(w / "verdicts")] + extra)
            outs.append((rc, so.getvalue() + se.getvalue()))
        both = "".join(o for _, o in outs)
        return ([rc for rc, _ in outs], secret in both, "PRIVATE" in both, "0xff" in both or "codec" in both,
                "(leaky): transcript agent-leak has an unparsable `timestamp` (record 1)" in outs[1][1],
                "(binary): transcript agent-bin has an undecodable record (not UTF-8)" in outs[1][1],
                "agent-stray  unparsable `timestamp` (record 1)" in outs[1][1])
    check_case("a malformed transcript timestamp is never echoed: the run and the field are named, not the value",
               safe(c27), ([1, 1], False, False, False, True, True, True))

    # 28 — Phase 6 redesign (r1 CL-H1/CL-L4, r2 X2-M2, r3 CL3-M1): the year of a typed time is never guessed. ONE
    # rule answers every counterexample of rounds 1–3: a line is placed when exactly one year puts its Start within
    # the past year and its End no later than a day after now, and refused as ambiguous (two years) or as
    # unplaceable (none) otherwise. Each row: Start, End, now → the placed span, or the refusal's kind.
    # The rows are read in UTC, which has no clock change, so they test the YEAR rule on any machine (a row on the
    # US clocks-back day would otherwise be refused for its hour on a machine in a US zone; r4 X4-H1, cases 34–36).
    def place(start, end, now, tz=dt.timezone.utc):
        try:
            a, b = typed_span(Run(9, "x", "1", "build", "", start, end, "R"), dt.datetime(*now), tz)
        except ValueError as e:
            return str(e).split(":")[0].split(" this Start")[0]
        return f"{a.astimezone(tz):%Y-%m-%d %H:%M} → {b.astimezone(tz):%Y-%m-%d %H:%M}"

    def c28():
        ny = ("12-31 23:50", "01-01 00:10")
        leap = ("02-29 10:00", "02-29 10:30")
        rows = [
            (("12-09 19:13", "12-09 19:40"), (2026, 12, 9, 19, 13), "2026-12-09 19:13 → 2026-12-09 19:40"),  # Start = now
            (("12-09 19:14", "12-09 19:40"), (2026, 12, 9, 19, 13), "ambiguous"),           # CL3-M1: a minute after now
            (("06-20 12:01", "06-20 12:30"), (2031, 6, 20, 12, 0), "ambiguous"),            # CL3-M1's own input
            (("06-20 11:59", "06-20 12:30"), (2031, 6, 20, 12, 0), "2031-06-20 11:59 → 2031-06-20 12:30"),
            (("11-01 01:30", "11-01 01:50"), (2026, 11, 1, 1, 10), "ambiguous"),            # the clocks-back hour
            (("02-28 23:50", "02-29 00:10"), (2032, 2, 28, 23, 45), "2032-02-28 23:50 → 2032-02-29 00:10"),
            (leap, (2032, 3, 1, 0, 0), "2032-02-29 10:00 → 2032-02-29 10:30"),
            (leap, (2033, 2, 28, 23, 0), "2032-02-29 10:00 → 2032-02-29 10:30"),            # under a year ago
            (leap, (2033, 6, 20, 12, 0), "no year places"),                                 # over a year ago
            (leap, (2031, 6, 20, 12, 0), "no year places"),                                 # r1 CL-L4: no leap year near
            (ny, (2033, 1, 1, 0, 0), "2032-12-31 23:50 → 2033-01-01 00:10"),                # read as the End falls
            (ny, (2033, 1, 1, 0, 20), "2032-12-31 23:50 → 2033-01-01 00:10"),
            (ny, (2032, 12, 31, 0, 0), "2031-12-31 23:50 → 2032-01-01 00:10"),              # X2-M2, read at 00:00
            (ny, (2032, 12, 31, 23, 0), "ambiguous"),                                       # X2-M2, read at 23:00
            (("12-31 10:00", "12-31 10:30"), (2032, 12, 31, 23, 0), "2032-12-31 10:00 → 2032-12-31 10:30"),
            (("01-01 00:05", "01-01 00:30"), (2033, 1, 1, 0, 40), "2033-01-01 00:05 → 2033-01-01 00:30"),
            (("01-01 00:05", "01-01 00:30"), (2032, 12, 31, 23, 50), "ambiguous"),          # next year's 01-01, or last
        ]
        wrong = [(args, now, place(*args, now)) for args, now, want in rows if place(*args, now) != want]
        w = world()
        rc, out = _run(line("ahead", "zzz9", "06-20 12:01", "06-20 12:30"), world=w)
        rc_none, out_none = _run(line("leap", "zzz9", *leap), world=w)
        # a Start that WOULD be ambiguous, beside a blank End: there is no span to place, so nothing is refused
        half = typed_span(Run(9, "half", "1", "build", "", "06-20 12:01", "—", "R"), NOW)
        return (wrong, half, rc, "(ahead): ambiguous: 2030 and 2031 each place" in out, FULL_DATE in out,
                rc_none, "(leap): no year places" in out_none, FULL_DATE in out_none, "reconstructed" in out,
                "REFUSED:" in out.split("\nrows (")[0])
    check_case("a typed time is placed only when exactly ONE year is plausible; two, or none, refuse it (rc 1)",
               safe(c28), ([], None, 1, True, True, 1, True, True, True, False))

    # 29 — r2 X2-M3: the coordinator estimate never drops a record in silence. An attributed tool call whose
    # timestamp is unparsable, zoneless or missing is COUNTED and printed as dropped; when every attributed
    # record is dropped the estimate says it did NOT RUN — never 0, never "no tool call names a needle".
    def c29():
        w = world()
        p = w / "projects"

        def call(ts):
            rec = {"type": "assistant", "message": {"content": [{"type": "tool_use",
                                                                 "input": {"command": "cd worktrees/wave-x-s1"}}]}}
            if ts is not None:
                rec["timestamp"] = ts
            return json.dumps(rec) + "\n"
        mixed = p / f"{SID}.jsonl"
        mixed.write_text(call("2031-06-01T10:00:00Z") + call("garbage") + call("2031-06-01T10:02:00Z")
                         + call("2031-06-01T10:03:00") + call(None))
        bad = SID.replace("5", "7")
        (p / f"{bad}.jsonl").write_text(call("garbage") + call("2031-06-01T10:03:00"))
        binary = w / "binary.jsonl"
        binary.write_bytes(b"\xff\n" + call("2031-06-01T10:00:00Z").encode())
        rc, out = _run(line("x", "zzz9"), world=w, sessions_line=f"`{SID}`, `{bad}`",
                       needles={"worktrees/wave-x-s1"})
        return (coordinator_minutes(mixed, {"worktrees/wave-x-s1"}),
                coordinator_minutes(p / f"{bad}.jsonl", {"worktrees/wave-x-s1"}), rc,
                f"{SID[:8]}: 2 min attributed, from 2 attributed records; 3 dropped" in out,
                f"{bad[:8]}: estimate NOT RUN — all 2 attributed records" in out,
                f"{bad[:8]}: not recorded — no tool call" in out, f"{bad[:8]}: 0 min" in out,
                coordinator_minutes(binary, {"worktrees/wave-x-s1"}))
    check_case("the coordinator estimate counts and prints dropped records; all dropped is NOT RUN, never 0",
               safe(c29), ((2, 2, 3), (None, 0, 2), 0, True, True, False, False, (0, 1, 0)))

    # 30 — the fix a refusal names WORKS: a Start typed with its year is taken as typed, never tried in another
    # year, so each ambiguous line of case 28 is placed; a year-old line is placed in its year; an End still may
    # not be later than a day after now. End to end, CL3-M1's own world: a Start one minute after now is refused
    # and its window is NOT RUN (never placed a year early, where the listing read 0), and with the full date
    # the listing finds the stray run inside the window.
    def c30():
        rows = [
            (("2031-06-20 12:01", "06-20 12:30"), (2031, 6, 20, 12, 0), "2031-06-20 12:01 → 2031-06-20 12:30"),
            (("2030-06-20 12:01", "06-20 12:30"), (2031, 6, 20, 12, 0), "2030-06-20 12:01 → 2030-06-20 12:30"),
            (("2026-11-01 01:30", "11-01 01:50"), (2026, 11, 1, 1, 10), "2026-11-01 01:30 → 2026-11-01 01:50"),
            (("2032-12-31 23:50", "01-01 00:10"), (2032, 12, 31, 23, 0), "2032-12-31 23:50 → 2033-01-01 00:10"),
            (("2031-12-31 23:50", "2032-01-01 00:10"), (2032, 12, 31, 23, 0), "2031-12-31 23:50 → 2032-01-01 00:10"),
            (("2028-02-29 10:00", "02-29 10:30"), (2031, 6, 20, 12, 0), "2028-02-29 10:00 → 2028-02-29 10:30"),
            (("2031-06-25 10:00", "06-25 10:30"), (2031, 6, 20, 12, 0), "End '06-25 10"),
            (("2031-02-28 23:50", "02-29 00:10"), (2031, 6, 20, 12, 0), "End '02-29 00"),
            (("2031-02-29 10:00", "03-01 10:00"), (2031, 6, 20, 12, 0), "unparsable time '2031-02-29 10"),
        ]
        wrong = [(args, now, place(*args, now)) for args, now, want in rows if place(*args, now) != want]
        w = world()
        p = w / "projects"
        _transcript(p, SID, "main", ["2031-06-20T19:01:00Z", "2031-06-20T19:30:00Z"], "m")
        _transcript(p, SID, "stray", ["2031-06-20T19:05:00Z", "2031-06-20T19:10:00Z"], "s")
        start, end = _local("2031-06-20T19:01:00Z"), _local("2031-06-20T19:30:00Z")
        now = _ts("2031-06-20T19:00:00Z").astimezone().replace(tzinfo=None)       # one minute before the Start
        rc, out = _run(line("ahead", "main", start, end), world=w, sessions_line=f"`{SID}`", now=now)
        rc_full, out_full = _run(line("ahead", "main", f"{now.year}-{start}", end), world=w,
                                 sessions_line=f"`{SID}`", now=now)
        return (wrong, rc, "(ahead): ambiguous" in out, "listing NOT RUN" in out,
                "(a listing, not a check): 0" in out, rc_full, "(a listing, not a check): 1" in out_full,
                "agent-stray" in out_full)
    check_case("a time typed with its year is taken as typed: the line a refusal sends back is placed",
               safe(c30), ([], 1, True, True, False, 0, True, True))

    # 31 — r3 CL3-L1: a coordinator record whose `message` is not an object does not crash the estimate. Naming a
    # needle it is counted as dropped; naming none it is passed over; nothing of it is printed.
    def c31():
        w = world()
        p = w / "projects"
        good = json.dumps({"type": "assistant", "timestamp": "2031-06-01T10:00:00Z", "message": {"content": [
            {"type": "tool_use", "input": {"command": "cd worktrees/wave-x-s1"}}]}}) + "\n"

        def odd(message):
            return json.dumps({"type": "assistant", "timestamp": "2031-06-01T10:01:00Z", "message": message}) + "\n"
        f = p / f"{SID}.jsonl"
        f.write_text(good + odd("PRIVATE cd worktrees/wave-x-s1") + odd("PRIVATE elsewhere") + odd(7) + odd(None)
                     + odd(["worktrees/wave-x-s1"]))
        rc, out = _run(line("x", "zzz9"), world=w, sessions_line=f"`{SID}`", needles={"worktrees/wave-x-s1"})
        return (coordinator_minutes(f, {"worktrees/wave-x-s1"}), rc,
                f"{SID[:8]}: 0 min attributed, from 1 attributed records; 2 dropped (record unreadable" in out,
                "PRIVATE" in out)
    check_case("a coordinator record whose message is not an object is counted as dropped, never a traceback",
               safe(c31), ((0, 1, 2), 0, True, False))

    # 32 — r3 CL3-L2: in a cited transcript, a line that is no JSON object, or a `timestamp` that is present and
    # not a string, is REFUSED naming the record — never skipped, which shrank the measure (90 → 10 min) when the
    # skipped record held the first timestamp. Nothing of the record is printed. Control: a record with NO
    # timestamp key is passed over, and the run is measured.
    def c32():
        w = world()
        d = w / "projects" / SID / "subagents"
        d.mkdir(parents=True)
        tail = ('{"timestamp": "2031-06-01T10:20:00Z"}\n{"timestamp": "2031-06-01T10:30:00Z"}\n')
        (d / "agent-cut.jsonl").write_text('{"timestamp": "2031-06-01T09:00:00Z", "x": "PRIVATE\n' + tail)
        (d / "agent-num.jsonl").write_text('{"timestamp": 1900000000}\n' + tail)
        (d / "agent-null.jsonl").write_text(tail + '{"timestamp": null, "x": "PRIVATE"}\n')
        (d / "agent-list.jsonl").write_text(tail + '["PRIVATE"]\n')
        (d / "agent-fine.jsonl").write_text('{"type": "attachment"}\n\n' + tail)
        got = []
        for rid, want in (("cut", "unparsable record (record 1)"),
                          ("num", "unparsable `timestamp` (record 1: not a string)"),
                          ("null", "unparsable `timestamp` (record 3: not a string)"),
                          ("list", "unparsable record (record 3)")):
            rc, out = _run(line("r", rid), world=w)
            got.append((rc, f"(r): transcript agent-{rid} has an {want}" in out, _any_measured(out),
                        "PRIVATE" in out or "1900000000" in out))
        rc_fine, out_fine = _run(line("r", "fine"), world=w)
        return got, rc_fine, "measured         10.0 min" in out_fine
    check_case("a transcript line that is no JSON object, or a non-string timestamp, is refused, never skipped",
               safe(c32), ([(1, True, False, False)] * 4, 0, True))

    # 33 — r3 CL3-L3: a coordinating-session line that does not parse (a truncated tool call) and names a needle
    # is counted as dropped, so the row never reads "no tool call names a needle"; one naming no needle is not.
    def c33():
        w = world()
        p = w / "projects"
        cut = '{"type":"assistant","timestamp":"2031-06-01T10:00:00Z","message":{"content":[{"type":"tool_use",' \
              '"input":{"command":"cd worktrees/wave-x-s1"\n'
        other = '{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":"ls elsewhere"\n'
        f = p / f"{SID}.jsonl"
        f.write_text(cut + other + "\n")
        clean = SID.replace("1", "8")
        (p / f"{clean}.jsonl").write_text(other)
        rc, out = _run(line("x", "zzz9"), world=w, sessions_line=f"`{SID}`, `{clean}`",
                       needles={"worktrees/wave-x-s1"})
        return (coordinator_minutes(f, {"worktrees/wave-x-s1"}), coordinator_minutes(p / f"{clean}.jsonl",
                                                                                     {"worktrees/wave-x-s1"}),
                rc, f"{SID[:8]}: estimate NOT RUN — all 1 attributed records are unreadable or" in out,
                f"{SID[:8]}: not recorded" in out, f"{clean[:8]}: not recorded — no tool call" in out)
    check_case("a truncated coordinator line naming a needle is counted as dropped, not read as no tool call",
               safe(c33), ((None, 0, 1), (None, 0, 0), 0, True, False, True))

    # 34–36 — r4 X4-H1: a typed time is read in a ZONE, injected here (America/Los_Angeles, never the machine's), and
    # the minutes are the difference of two UTC instants. Codex's input: a run from the first 01:10 to the second
    # 01:50 of the US clocks-back day read 40 minutes when it lasted 100; a wall time in the hour the clock repeats
    # cannot say which, so it is REFUSED (rc 1, the line and the field named, the fix named). So is one in the hour
    # the clock skips. A span ACROSS the change whose ends are each unambiguous counts the elapsed minutes.
    from zoneinfo import ZoneInfo
    la = ZoneInfo("America/Los_Angeles")

    twice = "is a local time that occurs twice where the clock changes, so its minutes cannot be known — "
    skipped = "is a local time that does not exist where the clock changes, so its minutes cannot be known — "

    def c34():
        w = world()
        rc, out = _run(line("fall", "zzz9", "11-01 01:10", "11-01 01:50"), world=w,
                       now=dt.datetime(2026, 11, 1, 2, 30), tz=la)
        refused = [ln for ln in out.splitlines() if ln.startswith("REFUSED:")]
        return (rc, refused, " 40.0 min" in out, "01:10" in "".join(refused),
                place("11-01 01:10", "11-01 02:10", (2026, 11, 1, 2, 30), la))
    check_case("a typed time in the hour the clock repeats is refused, never read as 40 of 100 minutes (rc 1)",
               safe(c34), (1, [f"REFUSED: line 9 (fall): Start {twice}{CLOCK_CHANGE}; End {twice}{CLOCK_CHANGE}"],
                           False, False, f"Start {twice}{CLOCK_CHANGE}"))

    def c35():
        w = world()
        rc, out = _run(line("spring", "zzz9", "2027-03-14 01:40", "03-14 02:20"), world=w,
                       now=dt.datetime(2027, 3, 14, 4, 0), tz=la)
        refused = [ln for ln in out.splitlines() if ln.startswith("REFUSED:")]
        return rc, refused, " 40.0 min" in out, "02:20" in "".join(refused)
    check_case("a typed time in the hour the clock skips is refused (rc 1), never read as a 40-minute run",
               safe(c35), (1, [f"REFUSED: line 9 (spring): End {skipped}{CLOCK_CHANGE}"], False, False))

    def c36():
        w = world()
        rc, out = _run(line("across", "zzz9", "11-01 00:30", "11-01 03:00"), world=w,
                       now=dt.datetime(2026, 11, 1, 3, 30), tz=la)
        rc_spring, spring = _run(line("across", "zzz9", "03-14 01:40", "03-14 03:20"), world=w,
                                 now=dt.datetime(2027, 3, 14, 4, 0), tz=la)
        return (rc, "reconstructed   210.0 min" in out, rc_spring, "reconstructed    40.0 min" in spring,
                place("03-14 01:40", "03-14 03:20", (2027, 3, 14, 4, 0), la))
    check_case("a span across a clock change with unambiguous ends counts the elapsed minutes (210 and 40, not 150 "
               "and 100)", safe(c36), (0, True, 0, True, "2027-03-14 01:40 → 2027-03-14 03:20"))

    # 37–38 — r5 CL5-M1: cases 34–36 inject a zone, so they drive only the injected branch of `_instant`; real use
    # passes none and takes the MACHINE-zone branch. These run THIS FILE as a child under `TZ=America/Los_Angeles`
    # through `main()` (no `tz`, no `--now`: every line carries its year, so the real clock places it), so the
    # machine branch is witnessed whatever zone CI itself runs in. A child whose zone did not take reads 40 minutes
    # for the fall line and refuses nothing, so it goes red, never green.
    def machine_zone():
        w = world()
        log = w / "spend-log.md"
        log.write_text("# log\n\n## Wave T\n\nCoordinating sessions: none yet.\n\n" + HEADER
                       + line("fall", "zzz7", "2026-11-01 01:10", "2026-11-01 01:50")
                       + line("spring", "zzz8", "2026-03-08 01:40", "2026-03-08 02:20")
                       + line("across", "zzz9", "2026-11-01 00:30", "2026-11-01 03:00") + "\n## Next\n")
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--wave", "Wave T",
                            "--spend-log", str(log), "--transcripts", str(w / "projects"),
                            "--verdicts", str(w / "verdicts")],
                           env={**os.environ, "TZ": "America/Los_Angeles"}, capture_output=True, text=True,
                           timeout=120)
        return r.returncode, r.stdout

    machine: list = []

    def c37():
        machine.append(machine_zone())
        rc, out = machine[0]
        refused = [ln for ln in out.splitlines() if ln.startswith("REFUSED:")]
        return rc, refused, " 40.0 min" in out, any(s in "".join(refused) for s in ("01:10", "01:50", "02:20"))
    check_case("in the MACHINE zone (TZ=America/Los_Angeles, no injected zone) a time the clock repeats or skips is "
               "refused (rc 1)", safe(c37),
               (1, [f"REFUSED: line 9 (fall): Start {twice}{CLOCK_CHANGE}; End {twice}{CLOCK_CHANGE}",
                    f"REFUSED: line 10 (spring): End {skipped}{CLOCK_CHANGE}"], False, False))

    def c38():
        _, out = machine[0] if machine else machine_zone()
        return "reconstructed   210.0 min  [R]  across" in out
    check_case("in the MACHINE zone a span across the clock change counts the elapsed minutes (210, not 150)",
               safe(c38), True)

    # 39–40 — r5 CL5-L1: a typed year the conversion cannot hold (year 1: its UTC instant, or the machine zone's
    # probe a day either side, falls in year 0) is refused with THIS script's words naming the field, never
    # Python's text, never the typed text, rc 1. In the machine zone that was a `ValueError` naming no field; with
    # a zone east of UTC it was an `OverflowError` that escaped the line.
    far = "is a date in a year this checker cannot read (it reads 2 to 9998), so its minutes cannot be known — " \
          + FULL_DATE

    def c39():
        rc, out = _run(line("ancient", "zzz9", "0001-01-01 00:10", "0001-01-01 00:20"), world=world())
        refused = [ln for ln in out.splitlines() if ln.startswith("REFUSED:")]
        return rc, refused, "0001" in "".join(refused)
    check_case("a year-1 typed time in the machine zone is refused naming Start and End, not in Python's words",
               safe(c39), (1, [f"REFUSED: line 9 (ancient): Start {far}; End {far}"], False))

    def c40():
        rc, out = _run(line("ancient", "zzz9", "0001-01-01 00:10", "0001-01-01 00:20"), world=world(),
                       tz=ZoneInfo("Asia/Tokyo"))
        refused = [ln for ln in out.splitlines() if ln.startswith("REFUSED:")]
        return rc, refused, "0001" in "".join(refused)
    check_case("a year-1 typed time in a zone east of UTC is refused naming Start and End, never an OverflowError",
               safe(c40), (1, [f"REFUSED: line 9 (ancient): Start {far}; End {far}"], False))

    # 41–42 — backlog #909 (r7 CL7-L1, CL7-L2): a refusal names the line's own fault.
    def why(start, end, now):
        try:
            return typed_span(Run(9, "x", "1", "build", "", start, end, "R"), dt.datetime(*now), dt.timezone.utc)
        except ValueError as e:
            return str(e)

    # The second row's 2033 reading is an hour ahead of now, so its reason names the day after now too (r1 CX-1). The
    # third is read on the last day `datetime` holds: a refusal, never an OverflowError (r1 CL-4).
    # The last two rows are never called backwards: the End precedes only a Start still in the future (07-01 is
    # eleven days off), or it is the End that lies in the future.
    def c41():
        return [why("06-01 10:00", "2026-06-01 09:00", (2026, 7, 1, 12, 0)),
                why("01-01 00:05", "2031-06-01 09:00", (2032, 12, 31, 23, 0)),
                why("08-24 21:21", "9999-08-12 06:59", (9999, 12, 31, 23, 30)),
                why("07-01 10:00", "2031-06-25 10:00", (2031, 6, 20, 12, 0)).split(" this Start")[0],
                why("06-01 10:00", "07-01 10:00", (2031, 6, 15, 9, 0)).split(" this Start")[0]]
    past, fix = "which puts the Start within the past year", f" — if the line is right, {FULL_DATE}"
    check_case("backlog #909: an End typed with its year that precedes its Start is refused as preceding it, naming "
               "the year; a Start still in the future is not called backwards", safe(c41),
               [f"End '2026-06-01 09:00' precedes Start '06-01 10:00' read in 2026, {past}{fix}",
                f"End '2031-06-01 09:00' precedes Start '01-01 00:05' read in 2032 or 2033, {past} or the day after "
                f"now{fix}",
                f"End '9999-08-12 06:59' precedes Start '08-24 21:21' read in 9999, {past}{fix}",
                "no year places", "no year places"])

    def c42():
        return [why("9999-12-31 23:00", "01-01 00:10", (2031, 6, 20, 12, 0)),
                why("9999-12-01 23:00", "02-29 00:10", (2031, 6, 20, 12, 0))]
    check_case("backlog #909: the January End of a December 9999 Start is refused naming the year it was read in, "
               "10000; a date its Start's own year lacks still names that year", safe(c42),
               [f"End '01-01 00:10', read in 10000, {far}",
                "End '02-29 00:10' is no date in 9999, its Start's year"])

    # 43 — r2 CX-2: the End test on an ORDERED line; c41's third row reads a backwards one.
    check_case("backlog #909: a dated line read on the last day datetime holds is refused for its year, never an OverflowError",
               safe(lambda: why("9999-12-30 10:00", "9999-12-30 11:00", (9999, 12, 31, 23, 30))),
               f"Start {far}; End {far}")

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
