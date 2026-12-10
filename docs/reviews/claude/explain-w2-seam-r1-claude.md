Reviewed head: d75629086ae45270e9d12449db97d823dfb8e37d

# explain-w2-seam — review round 1, Claude half (adversarial)

Subject: explain wave 2 Task 2, the acceptance seam (backlog #789), `git diff cb37d4c7..d7562908`.
Plan: `explain-w2-pt:docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Task 2 (cases 1-9).

## What was run (not only read)

| Check | Result |
|---|---|
| `python3 scripts/check-explain-wave1.py --self-test` at d7562908 | 141/141, 47 s |
| `python3 scripts/mkt_isolate.py --self-test` at d7562908 | 73/73, 9 s |
| The 11 `#789` mutations (10 in `check-explain-wave1.json`, 1 in `mkt_isolate.json`), hand-applied one at a time to a scratch clone at d7562908, the script's own `--self-test` run after each, then checked that the NAMED case is among the `[FAIL]` lines | **11/11 killed, each by the case it names** (the mkt_isolate preflight entry included; "drop pages validation" and "step not a string" by case 4, "if True" and "if False" by case 9, "ours = False" by small-world behaviour 9) |
| Constructed inputs through `acceptance()` with a minimal stand-in iso (`scratchpad/w2seam-r1-claude/probe.py`, `standin.py`, `loc_probe.py`) | the findings below |
| `--acceptance --world <scratch> --port 65536`, then the same world with a valid port | CL1-L1 |

No `--allow-long-local`, and the full check-explain-wave1 mutation slice was NOT run. Mutation runs used a private
clone, not the worktree.

## The questions put to this half

- **Does any input still raise a traceback, or read as a false MET?** Yes, both. Three inputs still end in a
  traceback: a non-string `tail` (CL1-M1), a deeply nested JSON line (CL1-M4) and a stand-in whose `CannotRun` is not
  an exception class (CL1-L3). Two inputs read as a false step-3 MET: an absolute page path, and an rc of `false` or
  `0.0` (CL1-M2). None of the plan's own inputs 1-6 does either. The defects are in the same class: values that
  drive.py or the world reports, used without being checked.
- **Can `_kill` / `_started_here` signal a pid this run did not start, or leave one it did start running?** Both.
  It signals a pid named by a line someone added to the audit log (CL1-M3, shown by killing a `sleep` that no run
  started). It leaves a started server running when that server wrote no audit event (CL1-L4), and when the audit
  read raises (CL1-M4).
- **Is the port bound only in `preflight`, and reached on every path?** Yes. `grep 65536|65535` finds the one test
  in `mkt_isolate.preflight`. Every `acceptance` path that uses the port passes `preflight` first (the `LIVE_PORT`
  test before it is an equality, not a range). The cost of moving the bound is CL1-L1.
- **Does each of the 9 plan cases fail when its behaviour is removed?** Cases 1, 2, 3, 4, 6, 7 and 9 each have a
  manifest mutation, and each dies by its case (table above). Case 5 is held by `mkt_isolate`'s mutation, and by
  case 5's exact refusal text, which a restored copy in `accept_main` would change. Case 8 has no mutation of its
  own: it adds up the outputs of cases 1-6, so each of their mutations also turns it red (seen for case 1's).
- **The strict UTF-8 read in place of "through the map reader's decoder".** It keeps the intent of plan case 2:
  0xFF gives NOT MET, and no traceback. It does not keep "read the contract ONCE": the contract is now read twice,
  with two decoders (CL1-L2).

## Findings

### CL1-M1 — MEDIUM — drive.py's `tail` is used unvalidated; a non-string ends in a traceback
`scripts/check-explain-wave1.py:942` and `:950` (`_tail(comp.get('tail', ''))`, `_tail(start.get('tail', ''))`;
`_tail` calls `.splitlines()`). The comment the diff adds at `:936` says *"What drive.py printed ... validated
before use, anything else is NOT MET"*, but only `step`, `pages` and `pid` are validated.
**Failing input:** drive output `{"step": "compose", "rc": 1, "tail": 5, ...}` gives
`AttributeError: 'int' object has no attribute 'splitlines'` from `acceptance`. So does `{"step": "start", "rc": 1,
"tail": [1]}`. These are the same kind of input as §4's `pages: [5]`. drive.py's stdout is not the instrument's
alone: the step 1/2 suites run first in the same world, and `drive.py`'s `sys.path[0]` is `world.tmpdir`, which they
can write to (for example, a `json.py` there).
**Fix:** make `_tail` total (`if not isinstance(out, str): return repr(out)[:120]`), or validate every field read
from `said` in one place. Add a case with a non-string tail.

### CL1-M2 — MEDIUM — step 3 reads MET for a page outside the page root, and for an rc of `false` or `0.0`
`scripts/check-explain-wave1.py:938-940`. `page_ok` checks only that `pages` is a list of one string and that
`repo / PAGE_ROOT / pages[0]` is a file. An absolute string replaces the whole path. `comp.get("rc") == 0` is true
for JSON `false` and for `0.0`.
**Failing inputs (run):** `pages: ["/etc/hosts"]` gives `STEP 3 ... — MET`. `"rc": false` gives
`STEP 3 ... rc False (expected 0) — MET`. `"rc": 0.0` gives MET. In each, compose did not produce one page under
`PAGE_ROOT`. Case 8 ("no false MET") does not cover these inputs.
**Fix:** require `pages[0]` to be a bare file name (`Path(p).name == p and p not in ("", ".", "..")`), or resolve
the path and require it to be relative to `repo / PAGE_ROOT`. Compare each rc as
`type(x) is int and x == 0` (`_usable_pid` already rejects `bool` the same way). Add both inputs to case 4 and
case 8.

### CL1-M3 — MEDIUM — "started here" is read from a file the subject can write, so a forged line gets any pid of the user signalled
`scripts/check-explain-wave1.py:842-860` (`_started_here`) and `:986` (`if ours: _kill(pid)`). The evidence is
`<world.hookdir>/audit.jsonl`. Every Python process in the world holds that file open for appending, and the
subject runs as the same OS user. `_started_here` accepts any line whose `pid` matches, whatever its `run`
token or `ev`.
**Failing input (run):** a live `sleep 30` that no run started, one audit line
`{"ev": "open", "path": "/x", "pid": <sleep pid>, "run": "forged"}`, and a `--status` pid naming it. After
`acceptance` returns, the `sleep` has been killed (`_pid_alive` → False). The plan's choice was "signal only a pid
the instrument itself started". This implementation is "signal a pid the audit log names". It is narrower than
before (naming a pid is no longer enough), but the subject controls it. The docstring's bound lists pid reuse and
not forging.
**Fix:** either make the evidence something the subject cannot write, or state the bound. For the first:
`run_isolated` returns the run tokens it issued, `_started_here` requires `ev["run"]` to be one of them, and the pid
is confirmed live with that token in its environment (`ps -E -p <pid>` / `/proc/<pid>/environ`). For the second, add
"a line written to the audit log by the subject" to the docstring and to `ACCEPT_BOUNDS`, so the claim matches what
the code does.

### CL1-M4 — MEDIUM — a deeply nested JSON line, in the audit log or in drive.py's stdout, is a traceback (RecursionError is not a ValueError)
`scripts/check-explain-wave1.py:857` (`_started_here`, new code) and `:932` (the drive-output loop the diff edits).
Both use `contextlib.suppress(ValueError)` around `json.loads`. On Python 3.14, `json.loads("[" * 200000)`
raises `RecursionError`.
**Failing inputs (run):** an audit log holding one line of `"[" * 200000` gives
`RecursionError: Stack overflow ... while decoding a JSON array`, raised out of `acceptance`. The same line in
drive.py's stdout gives `RecursionError`. In the first case the raise happens while `ours` is being computed, so
`ours` stays False and a server this run did start is also left running.
**Fix:** suppress `(ValueError, RecursionError)` at both sites, or skip lines over a length bound before decoding.
Add a case for each. `mkt_isolate.read_audit` parses the same log and should be checked for the same input (not
measured here).

### CL1-L1 — LOW — a refused port now leaves a world built, and the corrected re-run is refused as "not an empty directory"
`scripts/check-explain-wave1.py:898-899`: `build_world` runs before `preflight`. The case this diff deleted asserted
that the refusal came "before any world is built" (`(work / "bad-port-65536").exists()` → False).
**Failing input (run):** `--acceptance --world W --port 65536` gives rc 2 with preflight's reason, and leaves
`W/world/{bin,home,hook,tmp,pyvenv.cfg}`. Then `--acceptance --world W --port 50777` gives
`CANNOT RUN: --world W is not an empty directory`.
**Fix:** keep one bound in one place, but make it a pure function: `mkt_isolate.port_reason(port) -> str | None`,
called by `preflight` and by `acceptance` before `build_world`. Or say in the refusal that the world must be emptied.
Restore the "no world built" half of the deleted case.

### CL1-L2 — LOW — the contract is read twice, with two decoders; under a non-UTF-8 locale a valid contract is a false NOT MET
`scripts/check-explain-wave1.py:968-969`. `named` comes from `read_text(encoding="utf-8")`. `resolved` comes from
`css.exec_edges`, which reads the file again with `read_text(errors="replace")`, using the locale's encoding.
The row asked for one read, through the reader's decoder.
**Failing input (run, `loc_probe.py`):** a contract with `` `python3 scripts/é.py` `` and the file `scripts/é.py`
present. Under `LC_ALL=en_US.UTF-8`, `missing` is `[]`. Under `LC_ALL=en_US.ISO8859-1`, `named` is
`{'scripts/é.py'}` and `resolved` is `set()`, so step 5 reads NOT MET ("does not resolve") for a contract that is
correct. Strict UTF-8 does keep plan case 2's intent (0xFF gives NOT MET, no traceback), so the deviation is
acceptable for that case.
**Fix:** read the bytes once and decode strictly as UTF-8. Derive `resolved` from that same text: give `exec_edges`
a `text=` parameter, or apply `EXEC_RE` plus the same `is_file` filter here. Then `named` and `resolved` cannot
disagree.

### CL1-L3 — LOW — `ISO_NAMES` checks that each name exists, not what it is; `CannotRun = None` is still a traceback
`scripts/check-explain-wave1.py:878`.
**Failing input (run, `standin.py`):** a stand-in with all six names, `CannotRun=None`, and `port=LIVE_PORT`. The
refusal reaches `except (NotRun, iso.CannotRun, OSError)` and raises
`TypeError: catching classes that do not inherit from BaseException is not allowed`.
**Fix:** also refuse when `not (isinstance(iso.CannotRun, type) and issubclass(iso.CannotRun, BaseException))`.
Add that stand-in to case 6.

### CL1-L4 — LOW — a server this run started but that wrote no audit event is now left running (before this diff it was killed)
`scripts/check-explain-wave1.py:946` and `:986`. `ours` is true only if the pid has a line in the audit log. A
started server that writes none is never signalled. Examples: a forked child that hangs before any `open`
(its GET then fails, step 4 NOT MET), or a server that `exec`s a non-Python program. That defect path is exactly
where the old `_kill(pid)` reaped the server. This is the plan's chosen trade-off and the step is NOT MET with the
"never signalled" line, so nothing is silent. But the docstring's bound names only pid reuse.
**Fix:** add this case to `_started_here`'s bound and to `ACCEPT_BOUNDS`. The CL1-M3 token check would also cover a
non-Python server if it read the process environment rather than the log.

## Not findings (checked)

- Plan case 3 / 2**70: `_usable_pid` gives None, no `os.kill`. Case 3's recording `os.kill` shows nothing sent.
- `pid` given as `True`, `1.5`, `"123"` or `-5`: step 4 NOT MET, no traceback (run).
- `pages` given as `["a\x00b"]`, `["."]` or a relative `../` path: NOT MET (run).
- `preflight`'s early `return` after the range reason skips only the socket probe, which is the one call that
  raised.
- The small-world behaviour 9 case keeps the real-fork path covered: a server this run really started is still
  recognised as `ours` and reaped (the mutation `ours = False` dies by it).

VERDICT: NOT CONVERGED
