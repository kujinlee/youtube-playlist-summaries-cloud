#!/usr/bin/env python3
"""Grade every run line of one spend-log section from the harness record it cites (explain wave 2, plan Task 4).

    python3 scripts/check-spend-log.py --self-test  # 29 cases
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
     agent id matches two transcript files; a cited transcript's timestamp does not parse, or its last precedes
     its first; a `reconstructed` line has no typed Start and End; a typed Start or End is unparsable (each is
     read on its own); an End precedes its Start, or is later than a day after now
  2  CANNOT RUN, never a pass: the transcript folder or the verdicts directory is unreadable, the spend log is
     unreadable, or the section is absent or holds no run line (nothing was graded)

FAILS IF
--------
  * a run is graded `measured` from anything but the one record its line cites;
  * it exits 0 on any refusal above, or on CANNOT RUN;
  * the unlisted listing changes the exit code.

BOUNDS — what this does not prove: that every run of the wave is listed, or that a listed run is the wave's
(both are the coordinator's declaration; the listing is the audit aid); that a span holds no idle time; that a
committed verdict was not edited afterwards. Typed times are local clock times (`date '+%m-%d %H:%M'`) with no
year: a Start takes the latest year that holds its date and puts it no later than now (so `02-29` read in a
non-leap year is the last leap year's); its End is read in the Start's year, or the next when a December Start
has a January End, and is refused when later than a day after now (the day is slack for the End only). With no line carrying both typed times the unlisted listing says NOT RUN.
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
TYPED = re.compile(r"^(\d\d)-(\d\d) (\d\d):(\d\d)(?: \(:(\d\d)\))?$")
VERDICT_TIME = "%Y-%m-%dT%H:%M:%SZ"
SESSION_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
CI_STEP = "python3 scripts/check-spend-log.py --self-test"
WITHHELD = "(description withheld: --no-descriptions)"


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


def _typed_fields(s: str) -> tuple[int, int, int, int, int]:
    m = TYPED.match(s.strip())
    if not m:
        raise ValueError(f"unparsable time {s!r}")
    mo, d, h, mi, sec = (int(g) if g else 0 for g in m.groups())
    return mo, d, h, mi, sec


def typed_time(s: str, now: dt.datetime) -> dt.datetime:
    """A typed `MM-DD HH:MM` (wave 1 may add ` (:SS)`) as a naive LOCAL time, in the latest year that holds the
    date and puts it no later than now (so `02-29` read in a non-leap year is the last leap year's); ValueError
    when unparsable or no such date. ⛔ r2 X2-M2: NOW, not a day after it — a Start is typed when its run begins,
    so it is never in the future; with a day's slack a 12-31 23:50 Start read on the next 12-31 took the year
    ahead, and its 01-01 End was then refused (read at 00:00) or the run placed a year late (read at 23:00)."""
    mo, d, h, mi, sec = _typed_fields(s)
    for year in range(now.year, now.year - 9, -1):
        try:
            t = dt.datetime(year, mo, d, h, mi, sec)
        except ValueError:
            continue
        if t <= now:
            return t
    raise ValueError(f"unparsable time {s!r} (no such date)")


def typed_span(run: Run, now: dt.datetime) -> tuple[dt.datetime, dt.datetime] | None:
    """The line's typed (start, end), local and naive; None when either is blank. Start and End are each parsed
    on their own, so a blank one never silences the other. The Start takes the latest year that puts it no later
    than now; the End is read in the Start's year (the next one when a December Start has a January End). ValueError, ONE per line naming every fault, on a bad time, an End
    before its Start, or an End later than a day after now."""
    faults, a, end = [], None, None
    for label, s in (("Start", run.start), ("End", run.end)):
        if _blank(s):
            continue
        try:
            t = typed_time(s, now)
        except ValueError as e:
            faults.append(str(e))
            continue
        if label == "Start":
            a = t
        else:
            end = t
    if faults:
        raise ValueError("; ".join(faults))
    if a is None or end is None:
        return None
    mo, d, h, mi, sec = _typed_fields(run.end)
    try:
        b = dt.datetime(a.year, mo, d, h, mi, sec)
    except ValueError:
        raise ValueError(f"End {run.end!r} is no date in {a.year}, its Start's year") from None
    if b < a and a.month == 12 and b.month == 1:
        b = b.replace(year=a.year + 1)
    if b < a:
        raise ValueError(f"End {run.end!r} precedes Start {run.start!r}")
    if b > now + dt.timedelta(days=1):
        raise ValueError(f"End {run.end!r} is later than a day after now")
    return a, b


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
    ValueError when a timestamp does not parse or carries no zone, or the file is not UTF-8. ⛔ r2 X2-H1: the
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
                continue
            ts = rec.get("timestamp") if isinstance(rec, dict) else None
            if isinstance(ts, str):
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
          index: dict[str, list[pathlib.Path]] | None = None, now: dt.datetime | None = None) -> Graded:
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
        typed = typed_span(run, now)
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


def window(runs: list[Run], now: dt.datetime) -> tuple[dt.datetime, dt.datetime] | None:
    """The earliest typed Start to the latest typed End, as UTC; None when no line has both."""
    spans = []
    for r in runs:
        try:
            s = typed_span(r, now)
        except ValueError:
            continue
        if s:
            spans.append(s)
    if not spans:
        return None
    return (min(a for a, _ in spans).astimezone(dt.timezone.utc),
            max(b for _, b in spans).astimezone(dt.timezone.utc))


def unlisted(runs: list[Run], sessions: list[str], transcripts: pathlib.Path, *,
             cited: set[str] | None = None, now: dt.datetime | None = None,
             descriptions: bool = True) -> list[str] | None:
    """Every subagent run in the sessions' folders that no line cites and whose first record falls inside the
    window of the lines' typed times, with its description and span. A listing, never a check. None when no line
    has both typed times, so there is no window and the listing did NOT run (r1 CL-M5)."""
    now = now or dt.datetime.now()
    win = window(runs, now)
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
    silence — the caller prints the count, and says NOT RUN when every attributed record was dropped."""
    times: list[dt.datetime] = []
    dropped = 0
    # errors="replace": a byte that is not UTF-8 must not crash the estimate with a traceback quoting it (r2
    # X2-H1's sweep); the record it sits in still parses, or is skipped like any other unparsable line.
    with session_file.open(encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict) or rec.get("type") != "assistant":
                continue
            content = (rec.get("message") or {}).get("content")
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
          now: dt.datetime | None = None, descriptions: bool = True) -> int:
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
    graded = [grade(r, transcripts, verdicts, legacy=legacy, index=idx, now=now) for r in runs]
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
    listing = unlisted(runs, sess, transcripts, cited=cited, now=now, descriptions=descriptions)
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
                      f"(timestamp missing, unparsable or zoneless — not placed)")
            elif dropped:
                print(f"  {sid[:8]}: estimate NOT RUN — all {dropped} attributed records have a missing, "
                      f"unparsable or zoneless timestamp, so none could be placed")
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
         sessions: list[str] | None = None, now: dt.datetime = NOW) -> tuple[int, str]:
    text = (f"# log\n\n## {section}\n\nCoordinating sessions: {sessions_line}\n\n"
            f"{LEGACY_HEADER if legacy else HEADER}{lines}\n## Next\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = check(text, section, world / "projects", world / "verdicts", legacy=legacy, needles=needles,
                   now=now, descriptions=descriptions, sessions=sessions)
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
        return rc_order, "(backwards)" in out_order, rc_bad, "(garbled)" in out_bad
    check_case("an End before its Start, or an unparsable time, is refused (rc 1) naming the line",
               safe(c12), (1, True, 1, True))

    # 13 — W-2: the CI step that runs this suite is in the workflow text.
    def c13():
        wf = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        return CI_STEP in wf, CI_STEP in wf.replace(CI_STEP, "")
    check_case("W-2: ci.yml runs `check-spend-log.py --self-test`", safe(c13), (True, False))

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
    # year-roll turns it into a year-long run), and an End later than a day after now is refused.
    def c22():
        w = world()
        jan = dt.datetime(2032, 1, 2, 9, 0)
        rc_swap, out_swap = _run(line("swapped", "zzz9", "01-01 00:10", "12-31 23:50"), world=w, now=jan)
        jun = dt.datetime(2031, 6, 15, 9, 0)
        rc_fut, out_fut = _run(line("future", "zzz9", "06-01 10:00", "07-01 10:00"), world=w, now=jun)
        return (rc_swap, "(swapped): End '12-31 23:50'" in out_swap and "527" not in out_swap,
                rc_fut, "(future)" in out_fut and "later than a day after now" in out_fut)
    check_case("an End before its Start across the year, or an End in the future, is refused (rc 1)",
               safe(c22), (1, True, 1, True))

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
    # not a traceback; a `02-29` typed time read in a non-leap year resolves to the last leap year.
    def c25():
        w = world()
        _transcript(w / "projects", SID, "bad", ["not-a-time", "2031-06-01T10:00:00Z"], "b")
        _transcript(w / "projects", SID, "naive", ["2031-06-01T10:00:00", "2031-06-01T10:05:00"], "n")
        rc, out = _run(line("garbled", "bad"), world=w)
        rc_n, out_n = _run(line("zoneless", "naive"), world=w)
        rc_leap, out_leap = _run(line("leap", "zzz9", "02-29 10:00", "02-29 10:30"), world=w)
        return (rc, "(garbled): transcript agent-bad has an unparsable `timestamp` (record 1)" in out,
                _any_measured(out),
                rc_n, "(zoneless): transcript agent-naive has an unparsable `timestamp` (record 1: no zone)" in out_n,
                rc_leap, "reconstructed    30.0 min" in out_leap)
    check_case("an unparsable transcript timestamp is a named refusal; 02-29 resolves to a leap year",
               safe(c25), (1, True, False, 1, True, 0, True))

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

    # 28 — r2 X2-M2: a 12-31 → 01-01 line read on 12-31 of the FOLLOWING year is last year's crossing, at the
    # start of that day and late in it, never refused and never placed a year late. Control: a line typed earlier
    # the same 12-31 is this year's.
    def c28():
        ny = Run(9, "new year", "1", "build", "", "12-31 23:50", "01-01 00:10", "R")
        today = Run(9, "today", "1", "build", "", "12-31 10:00", "12-31 10:30", "R")
        got = []
        for now in (dt.datetime(2032, 12, 31, 0, 0), dt.datetime(2032, 12, 31, 23, 0)):
            got.append(typed_span(ny, now) == (dt.datetime(2031, 12, 31, 23, 50), dt.datetime(2032, 1, 1, 0, 10)))
        got.append(typed_span(today, dt.datetime(2032, 12, 31, 23, 0))[0].year)
        w = world()
        rc, out = _run(line("new year", "zzz9", "12-31 23:50", "01-01 00:10"), world=w,
                       now=dt.datetime(2032, 12, 31, 0, 0))
        return got, rc, "reconstructed    20.0 min" in out
    check_case("a 12-31 → 01-01 line read on the next 12-31 is the crossing just past, early or late that day",
               safe(c28), ([True, True, 2032], 0, True))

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

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
