Reviewed head: df212b0cc4f9fec56692e8cf7d5290183b6b9b80

# fix-895-harness-version, round 1, Claude half

Range: `f80fc68e..df212b0c`. The Codex half of this round was not read. No High, no Medium, three Lows. No BLOCKER.

## Findings

### CL1-L1 (Low, not a BLOCKER): two `claude --version` headers that disagree are reported as `current` when the first one matches

- Where: `scripts/check-publishability.py`, `listed_version` (about line 975). `re.search` takes the first header.
- Input (RUN, the whole CLI on a scratch clone): the real list with `# claude --version: 2.1.340 (Claude Code)` inserted
  above the existing `# claude --version: 2.1.323 (Claude Code)`, and a fake `claude` printing `2.1.340 (Claude Code)`.
- Result: rc 0, no line after the summary, and `"tool_list": {"installed": "2.1.340", "listed": "2.1.340", "status": "current"}`.
  With the two headers in the other order (RUN at function level) the status is `stale`.
- Two variants, RUN at function level: a header below the first tool name is accepted, and because `\s*` crosses a newline,
  a bare `#` line followed by an unprefixed `claude --version: 2.1.340` is read as the header.
- Expected: a list that states two versions has no single known age, so `not checked`. The docstring of `tool_list_age`
  states that rule for a text that is not exactly one version.
- Why Low: it takes a malformed hand edit of one tracked file; the committed file has one header, and the WARNING says to
  replace the headers. Any edit that changes the header and not the names gives the same false `current`, and no header
  check can see that.
- Base: the base compares nothing, so it has no `current` to get wrong. Not caused by a previous fold (round 1).
- Suggested fix: `re.findall(r"^#[ \t]*claude --version:(.*)$", ...)` and return the text only when there is exactly one
  match; add one case with two headers. No case currently varies the number of headers.

### CL1-L2 (Low, not a BLOCKER): a `claude` whose interpreter is missing is reported as "there is no `claude` on PATH"

- Where: `installed_claude`, the `except FileNotFoundError` branch (about line 985).
- Input (RUN): PATH holds one directory with an executable `claude` whose first line is `#!/nonexistent/node`.
- Result: `('', 'there is no `claude` on PATH')`. The file is there; the kernel's ENOENT is about the interpreter.
- Expected: a reason that does not deny the file exists. The status (`not checked`) is right; only the reason is wrong.
- Base: no such code. Not caused by a previous fold.
- Suggested fix: word it "no `claude` on PATH could be started", or test `shutil.which("claude")` in that branch.

### CL1-L3 (Low, not a BLOCKER): the answer is bounded in time but not in size

- Where: `installed_claude`, `capture_output=True` (about line 984), and `VERSION_RE`, whose suffix has no length limit.
- Input (RUN, in process): a `claude` that prints without end (`exec /usr/bin/yes 2.1.323`). Peak memory of the scanning
  process was 657 MB with a 0.25 s limit and 2403 MB with a 1 s limit. The shipped limit is 20 s; I did not run that, and
  expect tens of GB from the two points (an extrapolation, not a measurement).
- Second input (RUN): `2.1.323-` followed by 3,000,000 letters `a` is accepted as a version, and the WARNING is 6,000,289
  characters long.
- Why Low: the program is the user's own `claude`; nobody but a broken or hostile one does this. 50 MB of NULs took 0.13 s
  and gave `not checked`.
- Base: no such code. Not caused by a previous fold.
- Suggested fix: limit the suffix (for example `{1,64}`). A size limit on the read is probably not worth its code.

## The departure from the row: NOT CHECKED in place of CANNOT RUN

I judge it an honest substitute. Read from the diff and `.github/workflows/ci.yml`: the scan step is
`check-publishability.py --out /dev/null`, "red on CANNOT RUN", and the comparison only says how old one detector's input
is. The line begins `NOT CHECKED:`, names the file and the reason, and the report holds a status that is not `current`.
The row's own FAILS IF (a differing version with no warning) is met: both `2.1.340` and `2.2.0` produced the WARNING.

Who could take it for a pass:
- A reader of the rc alone. rc 0 never claimed the list was current, and the docstring now says so.
- `scripts/check-inventory.py`, the one program I found that reads `scan-<date>.json`. It ignores `tool_list`, so an
  inventory built on a stale or unchecked scan is judged exactly as before. That is unchanged from the base, and the
  committed scans predate the key. It is a bound of this branch, not a defect I raise.

## What I tried, and what held

| Attack | Result |
|---|---|
| (a) stale or unreadable read as current | two lines, version on stderr only, `v` prefix, `(Other)` suffix, colour codes, NUL, invalid UTF-8, non-ASCII digit: all `not checked`. `-beta` suffix: `stale`. Only CL1-L1 got through |
| (b) current read as stale | CRLF, leading and trailing spaces, a tab in the header, extra text on stderr: all `current` |
| (c) hang, grandchild, signals | a sleeper, a parent that exits while its child holds the pipe, one that ignores TERM: each given up at the limit (3.0 s for a 3 s limit). Through the CLI with the 20 s limit: 61 s against 42 s for the base |
| (c) printing untrusted text | output is printed only after a whole match of an ASCII pattern; no line held a control character |
| (d) the report's reader | `check-inventory.py` gave the same rc (3, its existing checkpoint) and the same output with no key and with each of the three statuses, and for a fresh base report against a fresh head report |
| (e) rc and other output | see below |
| (f) the mutations | all 11 applied one at a time to a scratch copy; in each, the case it names went red. The unmutated control was 185/185 |

For (e), base and head were run over the whole map. Same version, different version, absent `claude` and hanging `claude`:
rc 0 in all, as in the base; stdout differs only by the one added last line (none for the same version); the JSON is equal
once `tool_list` is removed. A declaration that lacks a package: rc 2 in both, with the WARNING added. A map that does not
exist: rc 2 in both, no added line.

For the claim that the self-test never asks the installed `claude`: I ran the control and all 11 mutants with a logging
`claude` on PATH in the place of the installed one. It was called 0 times.

One detail, not a finding: when the first `claude` on PATH cannot be started, Python goes on to the next one, so the version
compared can be that of a second installation.

## What I ran

- `python3 scripts/check-publishability.py --self-test`: 185/185 on Python 3.14.4 (53 s) and on Python 3.12 (56 s).
- 24 fake `claude` programs and 8 header layouts against `installed_claude`, `listed_version`, `tool_list_age`, `age_lines`.
  Three of the 24 (a junk binary, a missing interpreter, an empty file) fell through to the real `claude` further along
  PATH, so they tested that fall-through only; the missing interpreter was run again with nothing else on PATH (CL1-L2).
- The full CLI on a scratch clone, base and head, as described above, and once with two headers.
- All 11 mutations and the control; `check-inventory.py` on five versions of the scan report.
- `check-fixture-variation.py` rc 0, `check-ratchet-contract.py` rc 0, `check-sweep-growth.py` rc 0 (15 s allowance covers it).

## Not run

- `check-selftest-counts.py`: started, and stopped by me after more than 6 minutes without a result. Treat as NOT RUN.
- `check-shipping-sets.py --closure`: CANNOT RUN here (rc 2), because `node_modules/markdown-it` is absent in this worktree.
- The other 233 mutations of this manifest, and the endless-output probe at the shipped 20 s limit.
- Linux. Everything above ran on macOS.

VERDICT: CONVERGED
