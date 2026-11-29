#!/usr/bin/env python3
"""ONE bounded reader for the untrusted input five guards read — data, or CANNOT RUN with a reason.

    python3 scripts/bounded_read.py --self-test  # 80 cases
    python3 scripts/bounded_read.py --stdin      # stdin to stdout, bounded; rc 2 = CANNOT RUN (the Stop hook's read)

⛔ WHY THIS EXISTS (PR #440 round 2, the redesign). Five guards read input they do not control — the Stop hook's
payload on stdin, the transcript it names, `gh`'s checks answer, a vendored SKILL.md — and each validated a
different subset of the ways that input can be bad. Every review round found the next way, one step beside the
case that looked: round 1 a NUL byte, a number, undecodable payload bytes; round 2 a 200,000-deep JSON array
(`RecursionError`, which no handler named), a FIFO as `transcript_path` (an unbounded blocking read that hung the
Stop hook), and an undecodable line in mid-transcript that round 1's own fold had made SKIPPABLE, so the hook
returned 0 over a corrupt record. A per-guard fold adds the next check and leaves the class open. So the reading
is done ONCE, here, and every public function below has a CLOSED set of outcomes:

    (value, "")      the input was read; `value` is what it says
    (None,  why)     CANNOT RUN; `why` names the step that failed — never an exception, never a hang

(`parse_json` is the one exception to the `None` rule, because `null` is valid JSON: its failure is `why != ""`.)

THE RULES, each owned here and nowhere else
-------------------------------------------
  * ONLY A REGULAR FILE IS READ, OR STDIN (r2 X4). A path is opened `O_NONBLOCK`, then `fstat`-ed ON THE
    DESCRIPTOR and refused unless `S_ISREG` — so a FIFO is refused without blocking, and nothing can be swapped
    between the check and the read. A directory, a device and a socket are refused the same way.
  * UNDER A BYTE BOUND. A file is read whole only up to `MAX_FILE` bytes (256 MiB). MEASURED 2026-10-30: the
    largest of 614 real transcripts under `~/.claude/projects/*/*.jsonl` was 100,443,912 bytes, a live session
    still growing, so the bound is 2.5x the largest real input and a transcript past it is CANNOT RUN — loud,
    never truncated into a different verdict. Stdin is bounded at `MAX_STDIN` (1 MiB; a Stop payload is a few
    hundred bytes) and in TIME by `STDIN_WAIT`, because `read()` on a pipe that never closes blocks forever.
    ⟳ PR #440 r3 C5: the registered Stop hook used to read its stdin with `INPUT=$(cat)` BEFORE any guard ran, so
    those bounds held for a guard's direct `--decide` and not on the hook path. The hook now reads it through
    `python3 scripts/bounded_read.py --stdin`, the same `read_stream`, and hands each guard the bytes it got.
  * EVERY EXCEPTION FROM A PARSE IS CANNOT RUN (r2 X2). The handler at each public function is `except
    Exception`, DELIBERATELY BROAD, and this module is the one place in the five guards it is allowed: the
    failures that escaped before (`RecursionError`, `ValueError` from a NUL byte, `TypeError` from a number,
    `UnicodeDecodeError`) were each one member missing from a hand-written union, and the next one would be
    `MemoryError`. A broad catch is fail-OPEN when it returns success; here it can only return CANNOT RUN.
    `KeyboardInterrupt` and `SystemExit` are not `Exception` and still propagate.
  * ONLY A TORN FINAL RECORD IS TOLERATED (r2 X1, reverting round 1's m2). A JSONL stream is split on `\n` alone
    — never `splitlines()`, which also breaks on U+2028, U+2029 and `\x85` inside JSON strings (measured over
    580 real transcripts, 16 files and 140 fragments, backlog #331(f)). A record that cannot be decoded or parsed
    is CANNOT RUN — EXCEPT the last one when no newline follows it, which is a write still in progress, not
    corruption, and is dropped. A record that parses to something other than an object is not a record: CANNOT
    RUN wherever it sits.

WHAT THIS MODULE DOES NOT DO, stated rather than implied: it does not decide what a record MEANS (the turn
rule, `check-banner-armed._turn_records`, keeps only records whose `message` is an object), and the three other
regular-file readers in this repo (`session-state._read_whole`, `compaction-state._open_regular` and its
`read_in`) predate it and are not migrated by PR #440 — they are the same rule in three more places.
"""
from __future__ import annotations

import ast
import io
import json
import os
import stat
import sys
from pathlib import Path

MAX_FILE = 256 * 1024 * 1024   # bytes; the measurement behind it is in the docstring
MAX_STDIN = 1024 * 1024        # bytes
STDIN_WAIT = 2.0               # seconds a payload may take to arrive and close
# The words every non-regular-file refusal carries, so a case can tell "refused as not regular" from "read as
# empty and refused for that" — under a dropped S_ISREG check both are rc 2 (PR #440 r3 C4).
NOT_REGULAR = "is not a regular file"


def _failed(step: str, exc: BaseException) -> str:
    text = str(exc)
    if len(text) > 160:
        text = text[:160] + "…"
    return f"{step} ({type(exc).__name__}: {text})" if text else f"{step} ({type(exc).__name__})"


# ── reading: a regular file, or stdin ───────────────────────────────────────────────────────────

def read_file(path: object, cap: int = MAX_FILE) -> tuple[bytes | None, str]:
    """-> (the whole file, "") for a REGULAR file of at most `cap` bytes, else (None, why)."""
    try:
        if isinstance(path, Path):
            path = str(path)
        if not isinstance(path, str) or not path:
            return None, f"the path is not a non-empty string ({type(path).__name__})"
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                return None, f"{path} {NOT_REGULAR} — NOT READ (a FIFO or a device would block, a directory has no bytes)"
            # ONE bound, enforced on the bytes actually read: a pre-check on `st_size` as well would be a second
            # copy that masks this one, and a live transcript can grow after the `fstat`.
            chunks, total = [], 0
            while True:
                block = os.read(fd, min(1 << 20, cap + 1 - total))
                if not block:
                    break
                chunks.append(block)
                total += len(block)
                if total > cap:
                    return None, f"{path} is over the {cap}-byte bound — NOT READ, never truncated"
            return b"".join(chunks), ""
        finally:
            os.close(fd)
    except Exception as exc:          # deliberate: see "EVERY EXCEPTION" in the module docstring
        return None, _failed(f"{path!r} could not be read", exc)


def read_text(path: object) -> tuple[str | None, str]:
    """-> (the file as STRICT UTF-8 text, "") or (None, why). `read_file`, then a decode that may not guess."""
    data, why = read_file(path)
    if data is None:
        return None, why
    try:
        return data.decode("utf-8"), ""
    except Exception as exc:          # deliberate: see "EVERY EXCEPTION" in the module docstring
        return None, _failed(f"{path} is not UTF-8", exc)


def read_stream(stream: object, wait: float | None = None, cap: int = MAX_STDIN) -> tuple[bytes | None, str]:
    """-> (everything on `stream` up to EOF, "") or (None, why). Bounded in bytes AND in time.

    Three ways there is nothing safely readable, each CANNOT RUN rather than a crash or a hang: `stream is None`
    (stdin CLOSED, `0<&-`), a TTY (reading would wait on a human), and a pipe that does not reach EOF within
    `wait` seconds (a harness holding stdin open; `read()` would block forever). A stream with no file
    descriptor — a `StringIO` in a case — cannot block, and is read directly under the same byte bound.
    """
    try:
        if stream is None:
            return None, "stdin is closed"
        if stream.isatty():
            return None, "stdin is a terminal, not a payload"
        try:
            fd = stream.fileno()
        except (OSError, ValueError, AttributeError, io.UnsupportedOperation):
            fd = None
        if fd is None:
            got = stream.read(cap + 1)
            data = got.encode("utf-8") if isinstance(got, str) else bytes(got)
            if len(data) > cap:
                return None, f"stdin carries more than the {cap}-byte bound — NOT READ"
            return data, ""
        import select
        import time
        deadline = time.monotonic() + (STDIN_WAIT if wait is None else wait)
        chunks: list[bytes] = []
        total = 0
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return None, f"stdin did not close within {STDIN_WAIT if wait is None else wait}s — NOT READ"
            ready, _, _ = select.select([fd], [], [], left)
            if not ready:
                return None, f"stdin did not close within {STDIN_WAIT if wait is None else wait}s — NOT READ"
            block = os.read(fd, 65536)
            if not block:
                return b"".join(chunks), ""          # EOF — the whole payload is in hand
            chunks.append(block)
            total += len(block)
            if total > cap:
                return None, f"stdin carries more than the {cap}-byte bound — NOT READ"
    except Exception as exc:          # deliberate: see "EVERY EXCEPTION" in the module docstring
        return None, _failed("stdin could not be read", exc)


# ── parsing: JSON, and JSON Lines ───────────────────────────────────────────────────────────────

def parse_json(data: bytes | str) -> tuple[object, str]:
    """-> (the value, "") or (None, why). ⚠ `null` parses to None, so the failure signal is `why`, never the value."""
    try:
        text = data.decode("utf-8") if isinstance(data, (bytes, bytearray)) else data
        if not isinstance(text, str):
            return None, f"the input is not text ({type(data).__name__})"
        return json.loads(text), ""
    except Exception as exc:          # deliberate: RecursionError, MemoryError, UnicodeDecodeError, ValueError
        return None, _failed("the input is not JSON", exc)


def parse_jsonl(data: bytes) -> tuple[list[dict] | None, str]:
    """-> (every record, each a JSON OBJECT, "") or (None, why). Only a torn FINAL record is dropped.

    "Torn" is exact: the last piece after `split(b"\\n")`, non-blank (so no newline follows it), whose bytes fail
    to DECODE or to PARSE. A final piece that parses to a non-object, or raises anything but a decode or parse
    error (a 200,000-deep array raises RecursionError), is not a write in progress and is CANNOT RUN.
    """
    try:
        pieces = bytes(data).split(b"\n")
        last = len(pieces) - 1
        records: list[dict] = []
        for i, piece in enumerate(pieces):
            if not piece.strip():
                continue
            try:
                obj = json.loads(piece.decode("utf-8"))
            except ValueError as exc:            # UnicodeDecodeError and JSONDecodeError are both ValueError
                if i == last:
                    break                         # a torn final record: the writer has not finished it
                return None, _failed(f"record {i + 1} of {last + 1} is not JSON, and it is not the last", exc)
            if not isinstance(obj, dict):
                return None, f"record {i + 1} of {last + 1} is a JSON {type(obj).__name__}, not an object"
            records.append(obj)
        return records, ""
    except Exception as exc:          # deliberate: see "EVERY EXCEPTION" in the module docstring
        return None, _failed("the records could not be parsed", exc)


# ── the Stop hook's payload and the transcript it names ────────────────────────────────────────

def stop_transcript(payload: bytes | str) -> tuple[dict, list[dict] | None, str]:
    """-> (payload object, the transcript's records, "") or (payload object or {}, None, why).

    The ONE read of a Stop payload for the three transcript guards. The payload must be a JSON OBJECT (empty is
    read as `{}`, which then names no transcript); `transcript_path` must be a non-empty string; the file is
    read by `read_file` and parsed by `parse_jsonl`; and a transcript with no record is CANNOT RUN, because a
    guard that reads nothing has not looked.
    """
    try:
        if isinstance(payload, (bytes, bytearray)):
            empty = not bytes(payload).strip()
        else:
            empty = not str(payload).strip()
        data, why = ({}, "") if empty else parse_json(payload)
        if why:
            return {}, None, f"the hook payload: {why}"
        if not isinstance(data, dict):
            return {}, None, f"the hook payload is JSON but not an object ({type(data).__name__})"
        path = data.get("transcript_path")
        if not isinstance(path, str) or not path:
            return data, None, "the hook payload names no transcript_path string"
        raw, why = read_file(path)
        if raw is None:
            return data, None, f"the transcript: {why}"
        records, why = parse_jsonl(raw)
        if records is None:
            return data, None, f"the transcript: {why}"
        if not records:
            return data, None, "no record in the transcript parses, so there is no turn to read"
        return data, records, ""
    except Exception as exc:          # deliberate: see "EVERY EXCEPTION" in the module docstring
        return {}, None, _failed("the hook payload could not be read", exc)


# ── the hostile inputs, ONE list for every guard's cases ───────────────────────────────────────

def hostile_payloads(d: Path) -> list[tuple[str, bytes]]:
    """SELF-TEST FIXTURE: every Stop payload a review round has found, as (name, bytes), its files made under `d`.

    Each must be CANNOT RUN at each transcript guard's REAL `--decide` — rc 2, no traceback, no hang. ONE list,
    so the next input a reviewer finds is added once and every guard's case is red until it is handled; three
    hand-kept copies is how round 1's inputs were tested in one guard and missed one step beside it.
    """
    def rec(kind: str, text: str, uuid: str = "") -> bytes:
        msg = {"role": kind, "content": text if kind == "user" else [{"type": "text", "text": text}]}
        return json.dumps({"type": kind, "uuid": uuid or kind, "message": msg}).encode()
    turn = [rec("user", "go", "u1"), rec("assistant", "see #291"), rec("user", "again", "u2"), rec("assistant", "x")]
    files = {
        # r2 X1: an undecodable record in mid-transcript (round 1's m2 had made it skippable; the hook returned 0)
        "undecodable.jsonl": turn[0] + b"\n\xff\n\xfe\n",
        # r2 X1: the JUDGED assistant record truncated, with a whole record after it (warn 1 -> 0 under m2)
        "truncated.jsonl": b"\n".join([turn[0], turn[1][:-3], turn[2], turn[3]]) + b"\n",
        # r1 m3 / backlog #331(e): one good record, then three that are not JSON
        "not-json.jsonl": turn[0] + b"\nnot json\nnot json\nnot json\n",
    }
    for name, data in files.items():
        (d / name).write_bytes(data)
    fifo = d / "hostile.fifo"
    if not fifo.exists():
        os.mkfifo(fifo)
    path = lambda p: json.dumps({"transcript_path": str(p), "session_id": "s"}).encode()
    return [
        ("r1 X1: a NUL byte in transcript_path", b'{"transcript_path": "x\\u0000y"}'),
        ("r1 X1: a number as transcript_path", b'{"transcript_path": 123}'),
        ("r1 m1: undecodable payload bytes", b'{"transcript_path": "/x\xff"}'),
        ("r1 M2: null", b"null"), ("r1 M2: true", b"true"), ("r1 M2: 1", b"1"), ('r1 M2: "s"', b'"s"'),
        ("#357(2): []", b"[]"),
        ("r2 X2: a 200,000-deep array", b"[" * 200000 + b"]" * 200000),
        ("r2 X4: a FIFO with no writer as transcript_path", path(fifo)),
        ("a directory as transcript_path", path(d)),
        # r3 C4: a DEVICE. Read without the S_ISREG check it is not empty, as a writer-less FIFO is: it is 256 MiB.
        ("r3 C4: /dev/zero, a device, as transcript_path", path("/dev/zero")),
        ("r2 X1: an undecodable record mid-transcript", path(d / "undecodable.jsonl")),
        ("r2 X1: the judged record truncated mid-transcript", path(d / "truncated.jsonl")),
        ("r1 m3: one good record then three non-JSON", path(d / "not-json.jsonl")),
    ]


# The hostile payloads whose refusal must NAME a non-regular file (r3 C4). Writer-less, a FIFO reads as EMPTY
# and a directory raises, so without the S_ISREG check each is still rc 2 — for a different reason.
NON_REGULAR = ("r2 X4: a FIFO with no writer as transcript_path", "a directory as transcript_path",
               "r3 C4: /dev/zero, a device, as transcript_path")


def non_regular_payloads(d: Path) -> list[tuple[str, bytes]]:
    """SELF-TEST FIXTURE: the members of `hostile_payloads` named in `NON_REGULAR` — the same list, filtered."""
    return [(n, b) for n, b in hostile_payloads(d) if n in NON_REGULAR]


def _spawn(argv: list[str], stdin: bytes, timeout: float):
    """-> the CompletedProcess, or None past `timeout`. PYTHONIOENCODING pins STRICT UTF-8 stdin: under the C
    locale Python reads stdin with surrogateescape, which would hide an undecodable payload on one machine and
    not another (r1 m1)."""
    import subprocess
    try:
        return subprocess.run([sys.executable, *argv], input=stdin, capture_output=True, timeout=timeout,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        return None


def run_cli(argv: list[str], stdin: bytes, timeout: float = 30) -> tuple[object, bool]:
    """SELF-TEST HELPER: run a guard's REAL entry point as the Stop hook does — raw stdin BYTES, a subprocess.
    -> (rc, printed a traceback?), or ("HUNG", False) past `timeout`, so a hang is a NAMED red, not a dead suite."""
    p = _spawn(argv, stdin, timeout)
    if p is None:
        return "HUNG", False
    return p.returncode, b"Traceback" in p.stderr


def run_cli_naming(argv: list[str], stdin: bytes, reason: str, timeout: float = 30) -> tuple[object, bool, bool]:
    """SELF-TEST HELPER: `run_cli`, and whether the output NAMES `reason` -> (rc, traceback?, named?), or
    ("HUNG", False, False). rc 2 alone cannot tell which refusal fired; this can (PR #440 r3 C4)."""
    p = _spawn(argv, stdin, timeout)
    if p is None:
        return "HUNG", False, False
    return p.returncode, b"Traceback" in p.stderr, reason.encode() in p.stdout + p.stderr


def main_stdin() -> int:
    """`--stdin`: copy THIS process's stdin to stdout, bounded by `read_stream` — rc 0 — or print CANNOT RUN and
    return 2 with nothing on stdout. The registered Stop hook's one read of its payload (PR #440 r3 C5)."""
    data, why = read_stream(sys.stdin)
    if data is None:
        print(f"CANNOT RUN — the Stop hook's stdin: {why}. Every guard after this gets an EMPTY payload, so each is "
              f"CANNOT RUN too. Treat this stop's checks as NOT RUN.", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
    return 0


# ── The Stop hook's warning code is RESERVED (backlog #756 r2, Y1a) ─────────────────────────────
# `.claude/hooks/block-idle-stop.sh` shows an observer's rc 3 (with visible output) as a WARNING, not a
# failure. That is only sound while 3 cannot mean anything else. Python itself never exits 3 (an uncaught
# exception is 1, argparse usage is 2), so the remaining risk is the scripts' OWN code: a diagnostic
# `sys.exit(3)`, a `return 3` that flows to `sys.exit(main())`, or a second constant equal to 3. This
# parse makes the reservation ENFORCED: each observer must bind `WARN = 3` exactly once at module level
# and produce 3 through no other name or literal. It reads the exit plumbing as the observers have it —
# `sys.exit(<call or name>)` under `__main__`, `raise SystemExit(main(...))`, `return WARN` chains.
# BOUND, stated: a 3 COMPUTED from non-constant values at run time (`x = 2; x += 1`, a dict lookup) is
# not visible to a parse; an alias of `WARN` (`code = WARN`) is the WARN constant and is allowed.
WARN_OBSERVERS = ("check-banner-armed.py", "check-transcript-references.py", "check-closing-table.py",
                  "check-ci-watched.py", "check-plan-progress.py")
_EXIT_CALLS = {"sys.exit", "exit", "quit", "os._exit", "SystemExit", "builtins.exit"}


def _folds_to(node: ast.AST | None) -> int | None:
    """The int a CONSTANT expression folds to (`3`, `-(-3)`, `1 + 2`, `0b11`), or None. Never raises."""
    if isinstance(node, ast.Constant):
        return node.value if type(node.value) is int else None
    if isinstance(node, ast.UnaryOp):
        v = _folds_to(node.operand)
        if v is None:
            return None
        return {ast.USub: -v, ast.UAdd: v, ast.Invert: ~v}.get(type(node.op))
    if isinstance(node, ast.BinOp):
        a, b = _folds_to(node.left), _folds_to(node.right)
        if a is None or b is None:
            return None
        try:
            ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                   ast.FloorDiv: lambda: a // b, ast.Mod: lambda: a % b, ast.BitOr: lambda: a | b,
                   ast.BitAnd: lambda: a & b, ast.BitXor: lambda: a ^ b,
                   ast.LShift: lambda: a << b if 0 <= b < 64 else None, ast.RShift: lambda: a >> b}
            fn = ops.get(type(node.op))
            return fn() if fn else None
        except (ZeroDivisionError, ValueError, OverflowError):
            return None
    return None


def _outcomes(node: ast.AST) -> list[ast.AST]:
    """The expressions a value can BE: through a conditional (`3 if x else 0`), a boolean (`rc or 3`) and a
    returned tuple's elements (`return 3, msg`). Anything else is itself."""
    if isinstance(node, ast.IfExp):
        return _outcomes(node.body) + _outcomes(node.orelse)
    if isinstance(node, ast.BoolOp):
        return [x for v in node.values for x in _outcomes(v)]
    if isinstance(node, ast.Tuple):
        return [x for v in node.elts for x in _outcomes(v)]
    return [node]


def warn_code_leaks(source: str, warn: int = 3) -> list[str]:
    """PURE. Every way `source` can produce `warn` OTHER than its one module-level `WARN` constant; [] = none.

    A file that does not parse is a leak too (it cannot be read, so it is not cleared)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as exc:
        return [f"does not parse ({type(exc).__name__}: {exc}) — the reservation cannot be read"]
    leaks: list[str] = []
    module_level = {id(n) for n in tree.body}
    warn_lines: list[int] = []

    def pairs(target: ast.AST, value: ast.AST):
        if (isinstance(target, (ast.Tuple, ast.List)) and isinstance(value, (ast.Tuple, ast.List))
                and len(target.elts) == len(value.elts)
                and not any(isinstance(e, ast.Starred) for e in target.elts + value.elts)):
            for t, v in zip(target.elts, value.elts):
                yield from pairs(t, v)
        else:
            yield target, value

    for node in ast.walk(tree):
        bound: list[tuple[ast.AST, ast.AST]] = []
        if isinstance(node, ast.Assign):
            for t in node.targets:
                bound.extend(pairs(t, node.value))
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            bound.extend(pairs(node.target, node.value))
        elif isinstance(node, ast.NamedExpr):
            bound.append((node.target, node.value))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = node.args
            positional = a.posonlyargs + a.args
            bound.extend(zip(positional[len(positional) - len(a.defaults):], a.defaults))
            bound.extend((k, d) for k, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None)
        for target, value in bound:
            name = target.arg if isinstance(target, ast.arg) else ast.unparse(target)
            if name == "WARN" and not (isinstance(target, ast.Name) and id(node) in module_level):
                leaks.append(f"line {node.lineno}: `WARN` is re-bound outside the module-level constant")
            elif _folds_to(value) == warn:
                if name == "WARN" and isinstance(target, ast.Name) and id(node) in module_level:
                    warn_lines.append(node.lineno)
                else:
                    leaks.append(f"line {node.lineno}: `{name}` is bound to {warn} — a second name for the warning code")
            elif name == "WARN" and isinstance(target, ast.Name) and id(node) in module_level:
                leaks.append(f"line {node.lineno}: module-level `WARN` is bound to `{ast.unparse(value)}`, not {warn}")
        if isinstance(node, ast.Call) and ast.unparse(node.func) in _EXIT_CALLS:
            args = list(node.args[:1]) + [k.value for k in node.keywords if k.arg == "code"]
            if any(_folds_to(x) == warn for a in args for x in _outcomes(a)):
                leaks.append(f"line {node.lineno}: `{ast.unparse(node)}` exits {warn} with a literal, not `WARN`")
        if isinstance(node, ast.Return) and node.value is not None:
            if any(_folds_to(x) == warn for x in _outcomes(node.value)):
                leaks.append(f"line {node.lineno}: `{ast.unparse(node)}` returns a literal {warn}, not `WARN`")
    if len(warn_lines) != 1:
        leaks.append(f"`WARN = {warn}` must be bound exactly ONCE at module level; found it on lines {warn_lines}")
    return leaks


# ── --self-test ─────────────────────────────────────────────────────────────────────────────────

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import subprocess
    import tempfile
    import threading

    cases: list[tuple[str, bool]] = []

    def case(name: str, got: object, want: object) -> None:
        cases.append((name, got == want))
        print(f"  ✓ {name}" if got == want else f"  [FAIL] {name}: got {got!r} want {want!r}")

    def outcome(fn, secs: float = 5.0) -> object:
        """Run `fn` on a daemon thread. A raise is a VALUE ("RAISED <type>") and a block past `secs` is "HUNG", so a
        mutant that crashes or hangs is a NAMED red case — never a dead suite the harness cannot attribute."""
        box: list = []
        def run() -> None:
            try:
                box.append(fn())
            except Exception as exc:                   # noqa: BLE001 — a crash is a named red, not a dead suite
                box.append(f"RAISED {type(exc).__name__}")
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(secs)
        return box[0] if box else "HUNG"

    def rc(result) -> str:
        """`(value, why)` -> "data" or "CANNOT RUN", so a case names the OUTCOME, not a message's wording."""
        return "CANNOT RUN" if result[-1] else "data"

    deep = b"[" * 200000 + b"]" * 200000

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        good = d / "good.jsonl"
        good.write_bytes(b'{"type": "user", "n": 1}\n{"type": "assistant", "n": 2}\n')
        n_good = len(good.read_bytes())
        fifo = d / "fifo"
        os.mkfifo(fifo)

        # ── read_file: only a regular file, under a bound ─────────────────────────────────────────
        case("read_file reads a regular file whole", outcome(lambda: read_file(good)), (good.read_bytes(), ""))
        case("read_file takes a Path as well as a str", outcome(lambda: read_file(Path(good))[1]), "")
        case("read_file: a missing file is CANNOT RUN", outcome(lambda: rc(read_file(str(d / "absent")))), "CANNOT RUN")
        case("read_file: a directory is CANNOT RUN", outcome(lambda: rc(read_file(str(d)))), "CANNOT RUN")
        # ⛔ r2 X4: a FIFO with NO WRITER. A blocking open or read waits forever.
        case("⭐ r2 X4: a FIFO with no writer is refused at once, never a blocking read",
             outcome(lambda: rc(read_file(str(fifo)))), "CANNOT RUN")
        case("read_file: a NUL byte in the path is CANNOT RUN, never ValueError",
             outcome(lambda: rc(read_file("x\x00y"))), "CANNOT RUN")
        case("read_file: a number as the path is CANNOT RUN, never TypeError", outcome(lambda: rc(read_file(123))), "CANNOT RUN")
        case("read_file: an empty path is CANNOT RUN", outcome(lambda: rc(read_file(""))), "CANNOT RUN")
        case("⭐ read_file: a file of exactly `cap` bytes is read", outcome(lambda: read_file(good, cap=n_good)[1]), "")
        case("⭐ read_file: one byte over `cap` is CANNOT RUN, never truncated",
             outcome(lambda: read_file(good, cap=n_good - 1)[0]), None)
        case("the file bound is 256 MiB, 2.5x the largest real transcript measured", MAX_FILE, 268435456)
        denied = d / "denied"
        denied.write_bytes(b"x")
        denied.chmod(0)
        try:
            readable_anyway = os.access(denied, os.R_OK)      # root reads a mode-0 file; the case says so
            case("read_file: a permission-denied file is CANNOT RUN (root: read)",
                 outcome(lambda: rc(read_file(denied))), "data" if readable_anyway else "CANNOT RUN")
        finally:
            denied.chmod(0o600)

        # ── read_text: strict UTF-8 ───────────────────────────────────────────────────────────────
        utf = d / "skill.md"
        utf.write_bytes("names .remember/remember.md — ok\n".encode("utf-8"))
        case("read_text decodes UTF-8", outcome(lambda: read_text(utf)), ("names .remember/remember.md — ok\n", ""))
        bad = d / "bad.md"
        bad.write_bytes(b"ok\xff\n")
        case("read_text: an undecodable byte is CANNOT RUN, never a guess", outcome(lambda: rc(read_text(bad))), "CANNOT RUN")
        case("read_text: a FIFO is CANNOT RUN through it too", outcome(lambda: rc(read_text(fifo))), "CANNOT RUN")

        # ── parse_json: every exception is CANNOT RUN ─────────────────────────────────────────────
        case("parse_json reads an object", outcome(lambda: parse_json(b'{"a": 1}')), ({"a": 1}, ""))
        case("parse_json reads `null` as None with NO failure — the signal is `why`", outcome(lambda: parse_json("null")),
             (None, ""))
        case("⭐ r2 X2: a 200,000-deep array is CANNOT RUN, never RecursionError",
             outcome(lambda: rc(parse_json(deep))), "CANNOT RUN")
        case("parse_json: bad JSON is CANNOT RUN", outcome(lambda: rc(parse_json("{not json"))), "CANNOT RUN")
        case("parse_json: undecodable bytes are CANNOT RUN", outcome(lambda: rc(parse_json(b'{"a": "\xff"}'))), "CANNOT RUN")
        case("parse_json: a non-text input is CANNOT RUN", outcome(lambda: rc(parse_json(5))), "CANNOT RUN")

        # ── parse_jsonl: only a torn FINAL record is tolerated ────────────────────────────────────
        case("parse_jsonl reads every record", outcome(lambda: parse_jsonl(good.read_bytes())),
             ([{"type": "user", "n": 1}, {"type": "assistant", "n": 2}], ""))
        case("⭐ r2 X1: an undecodable record in the MIDDLE is CANNOT RUN, never skipped",
             outcome(lambda: rc(parse_jsonl(b'{"a": 1}\n\xff\n\xfe\n'))), "CANNOT RUN")
        case("⭐ r2 X1: a non-JSON record in the middle is CANNOT RUN (backlog #331(e))",
             outcome(lambda: rc(parse_jsonl(b'{"a": 1}\nnot json\n{"b": 2}\n'))), "CANNOT RUN")
        case("...and an undecodable LAST record that a newline FOLLOWS is complete, so it is corrupt: CANNOT RUN",
             outcome(lambda: rc(parse_jsonl(b'{"a": 1}\n{"b": "x\xff"}\n'))), "CANNOT RUN")
        case("⭐ a torn FINAL record cut mid-character is dropped, its predecessors kept",
             outcome(lambda: parse_jsonl(b'{"a": 1}\n{"b": "ab\xe2\x9b')), ([{"a": 1}], ""))
        case("⭐ a torn FINAL record cut on ASCII is dropped too — one class, one verdict (r1 m2)",
             outcome(lambda: parse_jsonl(b'{"a": 1}\n{"b": "ab')), ([{"a": 1}], ""))
        case("a final record that PARSES to a non-object is not torn: CANNOT RUN",
             outcome(lambda: rc(parse_jsonl(b'{"a": 1}\n5'))), "CANNOT RUN")
        case("a record that is a JSON number, mid-stream, is CANNOT RUN",
             outcome(lambda: rc(parse_jsonl(b'5\n{"a": 1}\n'))), "CANNOT RUN")
        case("⭐ a deep final record raises RecursionError, which is not a torn write: CANNOT RUN",
             outcome(lambda: rc(parse_jsonl(b'{"a": 1}\n' + deep))), "CANNOT RUN")
        case("⭐ records split on \\n ALONE — a U+2028 inside a string keeps its record whole (backlog #331(f))",
             outcome(lambda: parse_jsonl('{"t": "a\u2028b"}\n{"t": "c\x85d"}\n'.encode("utf-8"))),
             ([{"t": "a\u2028b"}, {"t": "c\x85d"}], ""))
        case("blank lines between records are not records, and not corruption",
             outcome(lambda: parse_jsonl(b'{"a": 1}\n\n  \n{"b": 2}\n')), ([{"a": 1}, {"b": 2}], ""))

        # ── stop_transcript: the payload, then the file ───────────────────────────────────────────
        p = json.dumps({"transcript_path": str(good), "session_id": "s"})
        case("stop_transcript returns the payload object and the records", outcome(lambda: stop_transcript(p)[0:2]),
             ({"transcript_path": str(good), "session_id": "s"}, [{"type": "user", "n": 1}, {"type": "assistant", "n": 2}]))
        hostile = hostile_payloads(d) + [("bad JSON", b"{not json"), ("empty", b""), ("no path", b'{"session_id": "s"}')]
        case("⭐ every r1/r2 payload — NUL, number, bad bytes, non-objects, deep, FIFO, directory, corrupt records — "
             "is CANNOT RUN", outcome(lambda: [(n, rc(stop_transcript(b))) for n, b in hostile], 30),
             [(n, "CANNOT RUN") for n, _ in hostile])
        empty = d / "empty.jsonl"
        empty.write_bytes(b"\n")
        case("⭐ a transcript with NO record is CANNOT RUN — nothing read is not quiet (backlog #331(a))",
             outcome(lambda: rc(stop_transcript(json.dumps({"transcript_path": str(empty)})))), "CANNOT RUN")
        corrupt = d / "corrupt.jsonl"
        corrupt.write_bytes(b'{"a": 1}\nnot json\n{"b": 2}\n')
        case("the payload object survives a failed transcript read — missing, corrupt or empty — so the session id is "
             "not lost", outcome(lambda: [stop_transcript(json.dumps({"transcript_path": str(t), "session_id": "s"}))[0]
                                          .get("session_id") for t in (d / "absent", corrupt, empty)]), ["s"] * 3)
        # ⚠ The OUTCOME of a non-object payload is CANNOT RUN even without the type check — `None.get` raises into
        # the boundary's broad catch. So the check is held by its MESSAGE: the reader names the step that failed.
        case("a non-object payload is refused BY NAME, at two distinct types — not by the broad catch's fallback",
             outcome(lambda: [stop_transcript(b)[2] for b in (b"null", b"5")]),
             ["the hook payload is JSON but not an object (NoneType)", "the hook payload is JSON but not an object (int)"])
        # ⛔ r3 C4: rc 2 alone passed for an AMBIENT reason — with the S_ISREG check dropped, a writer-less FIFO
        # reads as empty ("no record") and a directory raises, both still CANNOT RUN. So the reason is asserted.
        case("⭐ r3 C4: each non-regular transcript_path — a FIFO, a directory, /dev/zero — is refused AS not "
             "regular, never read and refused for something else",
             outcome(lambda: [(n, NOT_REGULAR in stop_transcript(b)[2]) for n, b in non_regular_payloads(d)], 30),
             [(n, True) for n in NON_REGULAR])

        # ── read_stream: bytes AND time ───────────────────────────────────────────────────────────
        class _Tty:
            def isatty(self):
                return True
            def read(self, n=-1):
                return '{"session_id": "typed"}'
        case("read_stream: a closed stdin is CANNOT RUN", outcome(lambda: rc(read_stream(None))), "CANNOT RUN")
        case("read_stream: a TERMINAL is CANNOT RUN — reading would wait on a human", outcome(lambda: rc(read_stream(_Tty()))),
             "CANNOT RUN")
        case("read_stream: a StringIO is read directly", outcome(lambda: read_stream(io.StringIO('{"a": 1}'))), (b'{"a": 1}', ""))
        case("read_stream: a stream with no descriptor over the byte bound is CANNOT RUN",
             outcome(lambda: rc(read_stream(io.BytesIO(b"x" * 11), cap=10))), "CANNOT RUN")

        def _pipe(data: bytes, close: bool, wait: float, cap: int = MAX_STDIN):
            r, w = os.pipe()
            try:
                os.write(w, data)
                if close:
                    os.close(w)
                with os.fdopen(r, "rb") as fh:
                    return read_stream(fh, wait=wait, cap=cap)
            finally:
                if not close:
                    os.close(w)
        case("read_stream: a pipe that closes is read to EOF",
             outcome(lambda: _pipe(b'{"session_id": "s"}', True, 5.0)), (b'{"session_id": "s"}', ""))
        case("read_stream: a PIPE over the byte bound is CANNOT RUN", outcome(lambda: rc(_pipe(b"x" * 11, True, 2.0, cap=10))),
             "CANNOT RUN")
        case("⭐ read_stream: a pipe that NEVER closes is CANNOT RUN after `wait`, never a hang",
             outcome(lambda: rc(_pipe(b"", False, 0.2))), "CANNOT RUN")
        # ⛔ r3 C3: the bound's VALUES and its exact-cap edge were unpinned — three mutants survived every suite.
        case("⭐ r3 C3: the stdin bound is 1 MiB", MAX_STDIN, 1048576)
        case("⭐ r3 C3: the stdin wait is 2 s", STDIN_WAIT, 2.0)
        case("⭐ r3 C3: read_stream: a PIPE of exactly `cap` bytes is read",
             outcome(lambda: _pipe(b"x" * 10, True, 2.0, cap=10)), (b"x" * 10, ""))
        case("⭐ r3 C3: read_stream: a descriptor-less stream of exactly `cap` bytes is read",
             outcome(lambda: read_stream(io.BytesIO(b"x" * 10), cap=10)), (b"x" * 10, ""))

        def _late(data: bytes, after: float):
            """A pipe whose writer sends `data` and closes `after` seconds in, read under the DEFAULT wait."""
            r, w = os.pipe()
            def send() -> None:
                import time
                time.sleep(after)
                os.write(w, data)
                os.close(w)
            threading.Thread(target=send, daemon=True).start()
            with os.fdopen(r, "rb") as fh:
                return read_stream(fh)
        case("⭐ r3 C3: a payload that arrives 0.5 s late is read under the DEFAULT wait",
             outcome(lambda: _late(b'{"a": 1}', 0.5)), (b'{"a": 1}', ""))
        # Through a real process, as a hook runs it: stdin held open by the parent.
        child = subprocess.Popen([sys.executable, "-c",
                                  "import sys; sys.path.insert(0, sys.argv[1]); import bounded_read as b; "
                                  "print(b.read_stream(sys.stdin, wait=0.2)[1] != '')", str(Path(__file__).resolve().parent)],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            child.wait(timeout=30)            # stdin is still OPEN here: nothing has written or closed it
            said = child.stdout.read().strip()
        except subprocess.TimeoutExpired:
            child.kill()
            said = "HUNG"
        finally:
            child.stdin.close()
            child.stdout.close()
        case("read_stream in a child whose stdin pipe is EMPTY and OPEN refuses rather than hanging", said, "True")

        # ── --stdin, and the registered Stop hook that reads its payload through it (r3 C5) ──────────
        me = [str(Path(__file__).resolve()), "--stdin"]
        payload = b'{"transcript_path": "/t.jsonl", "session_id": "s", "x": "\\u00e9"}'
        got = _spawn(me, payload, 30)
        case("--stdin copies a closed payload to stdout byte for byte, rc 0",
             None if got is None else (got.returncode, got.stdout), (0, payload))
        got = _spawn(me, b"x" * (MAX_STDIN + 1), 30)
        case("--stdin: a payload over MAX_STDIN is rc 2, NOTHING on stdout, CANNOT RUN on stderr",
             None if got is None else (got.returncode, got.stdout, b"CANNOT RUN" in got.stderr), (2, b"", True))

        # The REAL hook file, in a fake checkout whose five scripts are stubs that record the stdin they get, so
        # nothing is written into this checkout's `.claude/`. Its subject is the hook's OWN read, before any guard.
        root = Path(__file__).resolve().parent.parent
        hook = root / ".claude" / "hooks" / "block-idle-stop.sh"
        if not hook.exists():
            case("the hook cases NOT CHECKED — no .claude/ in this tree (a real checkout missing the hook FAILS here)",
                 (root / ".claude").exists(), False)
        else:
            fake = d / "checkout"
            (fake / ".claude" / "hooks").mkdir(parents=True)
            (fake / "scripts").mkdir()
            (fake / ".claude" / "hooks" / hook.name).write_bytes(hook.read_bytes())
            (fake / "scripts" / "bounded_read.py").write_bytes(Path(__file__).resolve().read_bytes())
            readers = ("check-banner-armed.py", "check-transcript-references.py", "check-closing-table.py",
                       "check-ci-watched.py")
            # ⟳ backlog #756: each stub exits with the code (and writes the stderr) named in its `.rc` control
            # file, so the hook's exit arithmetic can be driven through every outcome; no control file = rc 0.
            exit_as = ("import pathlib, sys\nc = pathlib.Path(__file__ + '.rc')\nif c.exists():\n"
                       "    rc, _, msg = c.read_text().partition('\\n')\n    sys.stderr.write(msg)\n"
                       "    sys.exit(int(rc))\n")
            for name in readers:
                (fake / "scripts" / name).write_text(
                    "import sys\nopen(__file__ + '.in', 'wb').write(sys.stdin.buffer.read())\n" + exit_as)
            (fake / "scripts" / "check-plan-progress.py").write_text(exit_as + "sys.exit(0)\n")
            stubs = readers + ("check-plan-progress.py",)

            def outcome(**codes):
                """Arm the stubs: `outcome(TABLE=(1, "msg"))`; every stub not named exits 0 silently."""
                short = dict(zip(("BANNER", "TRANSCRIPT", "TABLE", "CI", "PROGRESS"), stubs))
                for name in stubs:
                    (fake / "scripts" / (name + ".rc")).unlink(missing_ok=True)
                for key, (rc, msg) in codes.items():
                    (fake / "scripts" / (short[key] + ".rc")).write_text(f"{rc}\n{msg}")

            def through_hook(data: bytes, close: bool, secs: float = 15.0):
                """-> (rc, stderr, stdout) of the hook with `data` on stdin, held OPEN unless `close`; "HUNG" past
                `secs`. (stdout is only collected when `close`.)"""
                out = b""
                for name in readers:
                    (fake / "scripts" / (name + ".in")).unlink(missing_ok=True)
                h = subprocess.Popen(["bash", str(fake / ".claude" / "hooks" / hook.name)], cwd=fake,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    if close:
                        out, err = h.communicate(data, timeout=secs)
                    else:
                        h.stdin.write(data)
                        h.stdin.flush()
                        h.wait(timeout=secs)          # stdin still OPEN: nothing has closed it
                        err = h.stderr.read()
                    return h.returncode, err, out
                except subprocess.TimeoutExpired:
                    h.kill()
                    h.wait()
                    return "HUNG"
                finally:
                    for f in (h.stdin, h.stdout, h.stderr):
                        if f and not f.closed:
                            f.close()
            def seen() -> list:
                """What each stub guard was handed on stdin; None for one that never ran."""
                return [(fake / "scripts" / (n + ".in")).read_bytes() if (fake / "scripts" / (n + ".in")).exists()
                        else None for n in readers]
            got = through_hook(payload, True)
            case("the REAL hook hands every guard the payload byte for byte when stdin closes, and exits 0",
                 got if got == "HUNG" else (got[0], seen()),
                 (0, [payload] * len(readers)))
            got = through_hook(payload, False)
            case("⭐ r3 C5: the REAL hook with stdin held OPEN finishes on the bound — CANNOT RUN, exit 1 — never "
                 "the unbounded `$(cat)` that waited for the pipe to close",
                 got if got == "HUNG" else (got[0], b"did not close" in got[1],
                                            seen()),
                 (1, True, [b""] * len(readers)))
            got = through_hook(b"x" * (MAX_STDIN + 1), True)
            case("⭐ r3 C5: the REAL hook refuses a payload over MAX_STDIN — exit 1, the bound named — and passes "
                 "nothing on", got if got == "HUNG" else (got[0], b"byte bound" in got[1],
                                                          seen()),
                 (1, True, [b""] * len(readers)))

            # ── backlog #756: a WARNING is not a failure — the channel the hook picks per outcome ───────────
            def system_message(stdout: bytes):
                """The `systemMessage` of stdout parsed as ONE JSON object, or a string naming why it is not."""
                try:
                    obj = json.loads(stdout.decode("utf-8"))
                except (UnicodeDecodeError, ValueError) as exc:
                    return f"NOT JSON: {exc}"
                return obj.get("systemMessage") if isinstance(obj, dict) else "NOT AN OBJECT"
            # Quotes, a backslash and a newline: a printf-escaped builder would emit invalid JSON here.
            warn_text = 'CLOSING TABLE MISSING — "quoted" \\ back\nsecond line'
            outcome(TABLE=(3, warn_text))
            got = through_hook(payload, True)
            msg = None if got == "HUNG" else system_message(got[2])
            case("⭐ #756: a WARN-only outcome exits 0 and stdout is ONE JSON object whose systemMessage is non-empty, "
                 "says WARNING (not a failure), and carries the warning byte for byte",
                 got if got == "HUNG" else (got[0], isinstance(msg, str) and msg.startswith(
                     "Stop hook WARNING (not a failure):"), isinstance(msg, str) and warn_text in msg, got[1]),
                 (0, True, True, b""))
            outcome(TABLE=(3, "table warning"), PROGRESS=(3, "paused plan moved"))
            got = through_hook(payload, True)
            msg = None if got == "HUNG" else system_message(got[2])
            case("#756: two WARNs — an observer's 3 and the blocking check's 3 — are one systemMessage, exit 0",
                 got if got == "HUNG" else (got[0], isinstance(msg, str) and "table warning" in msg
                                            and "paused plan moved" in msg),
                 (0, True))
            outcome(PROGRESS=(3, "paused plan moved"))
            got = through_hook(payload, True)
            msg = None if got == "HUNG" else system_message(got[2])
            case("#756: the blocking check's WARN (3) ALONE is a warning too — exit 0, systemMessage carries it",
                 got if got == "HUNG" else (got[0], isinstance(msg, str) and "paused plan moved" in msg), (0, True))
            outcome(TABLE=(3, "table warning"))
            got = through_hook(payload, False)
            case("⭐ #756: a LOST payload beside an observer's WARN stays exit 1 — the lost payload is a failure",
                 got if got == "HUNG" else (got[0], b"did not close" in got[1]), (1, True))
            outcome(TABLE=(3, "table warning"), CI=(2, "CANNOT RUN: no gh"))
            got = through_hook(payload, True)
            case("⭐ #756: a CANNOT RUN beside a WARN stays exit 1 ('failed'), stdout empty, BOTH messages on stderr",
                 got if got == "HUNG" else (got[0], got[2], b"CANNOT RUN: no gh" in got[1],
                                            b"table warning" in got[1]),
                 (1, b"", True, True))
            outcome(TABLE=(1, "Traceback (most recent call last):\n  File x\nKeyError: 'k'"))
            got = through_hook(payload, True)
            case("⭐ #756: rc 1 that is a TRACEBACK is not a warning — exit 1, stdout empty",
                 got if got == "HUNG" else (got[0], got[2], b"KeyError" in got[1]), (1, b"", True))
            outcome(TABLE=(3, "table warning"), PROGRESS=(5, "BLOCKED: 2 steps unticked"))
            got = through_hook(payload, True)
            case("⭐ #756: the blocking check still BLOCKS — exit 2, its reason on stderr, stdout empty",
                 got if got == "HUNG" else (got[0], got[2], b"BLOCKED: 2 steps unticked" in got[1]),
                 (2, b"", True))
            outcome(BANNER=(4, "thread has no plan"))
            got = through_hook(payload, True)
            case("#756: the banner thread block (rc 4) still exits 2",
                 got if got == "HUNG" else (got[0], got[2]), (2, b""))
            # ── backlog #756 r1 (X1/F1, F2, F4): a warning is POSITIVELY identified — rc 3 with output ─────
            # A real SyntaxError: the stub is replaced by a file that does not parse, so Python prints
            # `File …, line N` / `SyntaxError: …` with NO `Traceback` header and exits 1.
            table_stub = fake / "scripts" / "check-closing-table.py"
            table_src = table_stub.read_bytes()
            outcome()
            table_stub.write_text("<<<<<<< HEAD\ndef (:\n")
            try:
                got = through_hook(payload, True)
            finally:
                table_stub.write_bytes(table_src)
            case("⭐ #756 r1 X1: an observer that does not PARSE (a SyntaxError, no Traceback header, rc 1) is a "
                 "FAILURE — exit 1, stdout empty, the observer NAMED on stderr — never a warning",
                 got if got == "HUNG" else (got[0], got[2], b"SyntaxError" in got[1],
                                            b"check-closing-table.py exited 1" in got[1]),
                 (1, b"", True, True))
            outcome(TABLE=(1, "looks like a warning but is rc 1"))
            got = through_hook(payload, True)
            case("⭐ #756 r1 X1: rc 1 is never a warning, whatever it printed — exit 1, stdout empty",
                 got if got == "HUNG" else (got[0], got[2], b"check-closing-table.py exited 1" in got[1]),
                 (1, b"", True))
            outcome(TABLE=(1, ""), CI=(3, "CI not watched"))
            got = through_hook(payload, True)
            case("⭐ #756 r1 X1: a SILENT rc 1 beside a real warning does not vanish — exit 1, stdout empty, the "
                 "failed observer NAMED and the warning still shown on stderr",
                 got if got == "HUNG" else (got[0], got[2], b"check-closing-table.py exited 1" in got[1],
                                            b"CI not watched" in got[1]),
                 (1, b"", True, True))
            for key, script in (("BANNER", b"check-banner-armed.py"), ("TRANSCRIPT", b"check-transcript-references.py")):
                outcome(**{key: (2, f"CANNOT RUN: {key} blind"), "TABLE": (3, "table warning")})
                got = through_hook(payload, True)
                case(f"⭐ #756 r1 F2: a CANNOT RUN from {key} beside a warning stays exit 1, stdout empty, BOTH "
                     "shown and the blind observer named",
                     got if got == "HUNG" else (got[0], got[2], f"CANNOT RUN: {key} blind".encode() in got[1],
                                                b"table warning" in got[1], script + b" exited 2" in got[1]),
                     (1, b"", True, True, True))
            outcome(TABLE=(3, " \n\t "))
            got = through_hook(payload, True)
            case("⭐ #756 r1 F2: the EMPTY-message refusal — a warning code (3) with only blank output, alone, is a "
                 "FAILURE: exit 1, stdout empty, named on stderr",
                 got if got == "HUNG" else (got[0], got[2], b"printed NOTHING" in got[1]), (1, b"", True))
            outcome(TABLE=(3, ""), CI=(3, "CI not watched"))
            got = through_hook(payload, True)
            case("#756 r1 F2: a SILENT warning code beside a real warning is a failure too — exit 1, stdout empty",
                 got if got == "HUNG" else (got[0], got[2], b"printed NOTHING" in got[1],
                                            b"CI not watched" in got[1]), (1, b"", True, True))
            outcome(PROGRESS=(0, "ALLOWED: every step is ticked. Clearing .claude/executing-plan."),
                    CI=(3, "CI not watched"))
            got = through_hook(payload, True)
            msg = None if got == "HUNG" else system_message(got[2])
            case("#756 r1 F4: a check that returned 0 contributes NOTHING to the warning — its routine chatter is "
                 "not in the systemMessage",
                 got if got == "HUNG" else (got[0], isinstance(msg, str) and "CI not watched" in msg,
                                            isinstance(msg, str) and "Clearing" not in msg), (0, True, True))
            # ── backlog #756 r2 (Y1b): "visible" is tested AFTER escape and control characters are stripped ──
            for label, junk in (("only ANSI escape sequences", "\x1b[31m\x1b[0m\x1b[2K"),
                                ("only control characters", "\x01\x02\x7f\x1b]0;title\x07\u200b")):
                outcome(TABLE=(3, junk))
                got = through_hook(payload, True)
                case(f"⭐ #756 r2 Y1b: a warning code (3) whose output is {label} is a FAILURE — exit 1, stdout "
                     "empty, the observer NAMED on stderr",
                     got if got == "HUNG" else (got[0], got[2], b"printed NOTHING visible" in got[1],
                                                b"check-closing-table.py returned its warning code" in got[1]),
                     (1, b"", True, True))
            outcome(TABLE=(3, "\x1b[31mtable warning\x1b[0m"))
            got = through_hook(payload, True)
            msg = None if got == "HUNG" else system_message(got[2])
            case("#756 r2 Y1b control: a COLOURED warning with visible text is still a warning — exit 0, systemMessage",
                 got if got == "HUNG" else (got[0], isinstance(msg, str) and "table warning" in msg), (0, True))
            outcome()
            got = through_hook(payload, True)
            case("#756: every check quiet — exit 0, stdout and stderr EMPTY",
                 got if got == "HUNG" else got, (0, b"", b""))

    # ── backlog #756 r2 (Y1a): exit code 3 is RESERVED for each observer's WARN constant — ENFORCED here ──
    here = Path(__file__).resolve().parent
    real = {name: (warn_code_leaks((here / name).read_text(encoding="utf-8")) if (here / name).is_file()
                   else ["MISSING — the hook runs it, so its reservation cannot be read"])
            for name in WARN_OBSERVERS}
    case("⭐ #756 r2 Y1a: every observer the Stop hook runs produces exit code 3 ONLY through its `WARN` constant "
         "(parsed with ast: no literal exit/return 3, no second name bound to 3)",
         real, {name: [] for name in WARN_OBSERVERS})
    shaped = ("import argparse, os, sys\nQUIET, WARN, CANNOT_RUN = 0, 3, 2\n"
              "def decide(x):\n    return (WARN, 'msg') if x else (QUIET, '')\n"
              "def run_decide(raw):\n    code = QUIET\n    if raw:\n        code = WARN\n    return code\n"
              "def main(argv):\n    return run_decide(argv)\n"
              "if __name__ == '__main__':\n    sys.exit(main(sys.argv[1:]))\n")
    case("#756 r2 Y1a control: an observer shaped like the real ones (a tuple-bound WARN, `code = WARN`, "
         "`sys.exit(main())`) has NO leak", warn_code_leaks(shaped), [])
    main_tail = "if __name__ == '__main__':\n    sys.exit(main(sys.argv[1:]))\n"
    shaped_main = shaped.replace(main_tail, "")
    leaky = {
        "a diagnostic sys.exit(3) under __main__": shaped_main + "if __name__ == '__main__':\n    sys.exit(3)\n",
        "raise SystemExit(3)": shaped_main + "if __name__ == '__main__':\n    raise SystemExit(3)\n",
        "os._exit(3)": shaped + "def die():\n    os._exit(3)\n",
        "exit(code=3)": shaped + "def die():\n    exit(code=3)\n",
        "a `return 3` that reaches main": shaped.replace("    return run_decide(argv)\n",
                                                        "    if not argv:\n        return 3\n    return run_decide(argv)\n"),
        "a `return 3, msg` tuple": shaped.replace("    return (WARN, 'msg') if x else (QUIET, '')\n",
                                                  "    if x:\n        return 3, 'msg'\n    return QUIET, ''\n"),
        "a conditional `return 3 if ... else ...`": shaped.replace("(WARN, 'msg')", "(3, 'msg')"),
        "a boolean `sys.exit(rc or 3)`": shaped.replace("sys.exit(main(sys.argv[1:]))", "sys.exit(main(sys.argv[1:]) or 3)"),
        "another constant equal to 3": shaped + "RC_DIAG = 3\n",
        "a second name bound to 3 in a tuple": shaped + "A, B = 0, 3\n",
        "a local bound to 3": shaped.replace("    code = QUIET\n", "    code = 3\n"),
        "a folded constant (1 + 2)": shaped + "OOPS = 1 + 2\n",
        "a default argument of 3": shaped + "def bail(rc=3):\n    return rc\n",
        "an attribute bound to 3": shaped + "class S:\n    def __init__(self):\n        self.rc = 3\n",
        "WARN bound twice": shaped + "WARN = 3\n",
        "WARN re-bound inside a function": shaped + "def f():\n    WARN = 1\n    return WARN\n",
        "no WARN constant": shaped.replace("QUIET, WARN, CANNOT_RUN = 0, 3, 2", "QUIET, CANNOT_RUN = 0, 2"),
        "WARN bound to something other than 3": shaped.replace("0, 3, 2", "0, 1, 2"),
        "a file that does not parse": "<<<<<<< HEAD\nWARN = 3\n",
    }
    case("⭐ #756 r2 Y1a: EVERY way to produce 3 other than `WARN` is caught — each leaky shape reports a leak",
         {label: bool(warn_code_leaks(src)) for label, src in leaky.items()}, {label: True for label in leaky})
    # the code is the PARAMETER, not a literal 3 baked into the scan (check-fixture-variation): at warn=4 an
    # observer whose WARN is 4 is clean, a literal exit(4) leaks, and a literal exit(3) is no longer the warning
    shaped4 = shaped.replace("0, 3, 2", "0, 4, 2")
    case("#756 r2 Y1a: the scan reads its `warn` PARAMETER — at warn=4: WARN=4 clean, exit(4) leaks, exit(3) does not",
         (warn_code_leaks(shaped4, warn=4), bool(warn_code_leaks(shaped4 + "def d():\n    sys.exit(4)\n", warn=4)),
          warn_code_leaks(shaped4 + "def d():\n    sys.exit(3)\n", warn=4)), ([], True, []))

    failed = sum(1 for _, ok in cases if not ok)
    print(f"\n{len(cases) - failed}/{len(cases)} self-test cases passed")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        sys.exit(_self_test())
    if sys.argv[1:] == ["--stdin"]:
        sys.exit(main_stdin())
    print(__doc__.split("\n\n")[0], file=sys.stderr)
    sys.exit(2)
