Reviewed head: 8a7f353a5eda409918db7b5fae82a2b677bc6477

# transcript-page (PR #699) — round 7, Claude half

Subject: `git diff 4fb39f7c 8a7f353a -- scripts/explainer-serve.py docs/backlog.md` (22 insertions, 3 deletions).
Codex sits this round out by alternation (REVIEW GAP: codex — alternation). Round cap passed: only a BLOCKER is fixed.
Decisions in the Phase 6 review and the r6 coordinator record are taken as settled, not re-litigated.

## (1) Behaviour change? No — comments and docstrings only

Method: parsed both revisions of `scripts/explainer-serve.py` with `ast.parse`, blanked the leading docstring of
the Module and of every FunctionDef/AsyncFunctionDef/ClassDef, and compared `ast.dump`. Result:
`identical_without_docstrings: True` (raw dumps differ, as expected, only through the module docstring and the
`_transcript_module` docstring). `#` comments never reach the AST. The diff to `docs/backlog.md` adds one row (821).

## (2) Are the new comments true of the code?

- THREAT MODEL, `scripts/explainer-serve.py:64-71`. In-scope accidents are handled as claimed:
  absent file -> 404 (`:1573-1574`, `path.exists() or path.is_symlink()`); a directory at the name -> exists, then
  `_resolved_inside` (`:410-420`, `real.is_file()`) returns None -> 500 at `:1583-1585`; failed load -> 500 CANNOT
  RUN at `:1593-1596`. At registration a directory is refused (case "a DIRECTORY named x.py", `:5196`). TRUE.
- "Every ACCEPTED RESIDUAL comment in this file points here": the only two are `:1576` and `:3161`; both end
  "see THREAT MODEL in the module docstring". TRUE. (See I1 for "rather than restating it".)
- PARITY with the runner, `:1570-1572`: the runner path re-checks `_resolved_inside(PAGE_RUNNER, here)` under the
  page lock just before exec and runs the RESOLVED path (`:3165-3182`); the transcript loader re-checks
  `_resolved_inside(path, path.parent)` at `:1582` and hands `real` to `spec_from_file_location` (`:1589`). Same
  rule, same "use what was checked". The docstring now says parity, not race-freedom. TRUE.
- Residual (1) swap between check and load: there is a window between `:1582` and `:1589-1591`. TRUE.
- Residual (2) bytecode cache: `spec_from_file_location` on a `.py` uses `SourceFileLoader`, which reads a
  `scripts/__pycache__/*.pyc` whose recorded source mtime/size match (or an unchecked-hash pyc) without the check
  looking at it. TRUE. The comment correctly scopes this as the runner's residual "widened": the runner is a
  `sys.executable runner` subprocess (`:3182`), and a `__main__` script does not load its own pyc.
- Residual (3) sibling imports: `sys.path.insert(0, ...)` at `:133`, then plain `import ask_answerer`,
  `page_chrome`, `page_markup` at `:134-136`, with no containment check. TRUE.

## (3) Self-test

`python3 scripts/explainer-serve.py --self-test` -> rc 0, `self-test: 456/456 passed`.

## (4) LOOSENING: registration check now accepts runner + transcripts

Code, `:449`: `if not (isinstance(data, dict) and "runner" in data and set(data) <= {"runner", "transcripts"}):`.
Ruled INTENDED by Phase 6. Pinned shapes:
- ACCEPTED, runner only: `not_installed(transcripts=None)` asserts the registered name `_FIX_RUNNER`
  (`:5101-5104`).
- ACCEPTED, runner + transcripts: `registered()` defaults to `{"runner": ..., "transcripts": ...}` (`:5074`);
  `not_installed(source=False)` asserts the name `_FIX_RUNNER` (`:5105-5108`) and `passed_through()` drives GET
  /transcripts to the module's 203 page (`:5121-5127`).
- REFUSED, an extra key with transcripts: `{"runner", "transcripts", "x"}` (`:5197-5198`); without: `{"runner", "x"}`
  (`:4795`).
- REFUSED, transcripts without a runner (`:5199`) — this pins the `"runner" in data` clause that the rewrite
  had to add once `set(data) == {"runner"}` became a subset test.
- REFUSED, not a dict: "7 a JSON list" (`:4794`).
Every clause of the new condition has a refusing case and the widened accept has an accepting case.

## Findings

- **I1 (Info, no fix required)** `scripts/explainer-serve.py:68-69`: "Every ACCEPTED RESIDUAL comment ... points
  here rather than restating it" — both residual comments (`:1581-1582`, `:3162-3163`) do still restate the
  one-line reason ("whoever can write scripts/ can already rewrite this server's own code"). They point here, as
  claimed; "rather than restating it" is slightly overstated. Fix if ever touched: drop "rather than restating it".
- **I2 (Info)** `docs/backlog.md`: row 821 follows row 819; no row 820 exists in this tree. Presumably allocated on
  a parallel branch. `check-docs.py` and `gen-backlog-page.py --self-test` are both green, so no gate cares.

No BLOCKER, HIGH, MEDIUM or LOW.

## Commands

| Command | rc |
|---|---|
| AST compare, docstrings blanked (scratchpad `astcmp.py`) | 0 (identical: True) |
| `python3 scripts/explainer-serve.py --self-test` | 0 (456/456) |
| `python3 scripts/check-docs.py` | 0 |
| `python3 scripts/gen-backlog-page.py --self-test` | 0 (253/253) |
| `python3 scripts/record-review-verdict.py --help` | 0 |

## NOT RUN

- The mutation sweep (`check-plan-code.py --mutate`): the diff changes no code, so no manifest can change verdict.
- `test:integration`, `test:e2e`, the TS suite: no app code in the subject.
- Codex half: alternation.

Loosening ids from `python3 scripts/check-merge-ready.py --flagged-block` (rc 0): `eeea4276a067` (master `:431`,
the condition) and `005385d936d2` (master `:432`, the message). Both are answered as a FINDING, not "not a loosening":
master refused `{"runner", "transcripts"}` and the branch accepts it, so the gate's own definition makes it a
loosening. It is the INTENDED one Phase 6 ruled on, pinned by the cases cited in (4); it is not a BLOCKER.

## Loosening answers
LOOSENING-CHECK eeea4276a067: finding: INTENDED (Phase 6) - a registration with keys runner plus transcripts is now accepted; every other shape master refused is still refused, pinned at explainer-serve.py:4794-4795 and :5197-5199, accept pinned at :5105-5108 and :5121-5127
LOOSENING-CHECK 005385d936d2: finding: INTENDED (Phase 6) - the refusal message now names the optional transcripts key; it is still raised for every shape the new condition refuses

VERDICT: CONVERGED
