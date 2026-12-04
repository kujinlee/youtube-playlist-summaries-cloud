Reviewed head: 02b06afcf81e03531f82ca1c9ffa03a1558fde1c

# fail-printers-798 — round 2, Claude half

**Subject:** branch `fail-printers-798` (backlog #798), the round-1 fold: `git diff b0530e3b..HEAD` (`4bd52197` fold,
`02b06afc` landing), checked against `docs/reviews/coordinator/fail-printers-798-r1-coordinator.md`. Codex was skipped
this round because the halves alternate.

**Method:** the real `check-plan-code.parse_fail_names` was imported and run every time, never retyped. All 22
runner mutations were applied by hand in place, one at a time and restored in `finally`. Each suite's `--self-test`
was run once unmutated and once mutated. A property test pushed 20,010 messages through `fixture_git.raised`. An AST
scan of `scripts/` looked for the rest of the class. `git status --porcelain` was empty before and after.

## (1) Does putting the old f-string back AT THE RUNNER turn each suite's #798 case red?

Yes, for all 22 suites, not just the 6 the brief asked for. Each edit is the `edits` pair from that suite's manifest
entry "the RUNNER prints a raise with its got-delimiter unbroken… (backlog #798 r1 M2)". Each one restores the
f-string that interpolates the exception raw, at the runner's `except` (or, for batch-ci, page_chrome and
prune-merged-worktrees, inside the new `ran_to_end` / `_ran_to_end`). The failing names were read with the real
`parse_fail_names`.

| suite | unmutated rc | mutated rc | failing case (parsed) |
|---|---|---|---|
| ask_answerer | 0 | 1 | the #798 case only |
| **batch-ci** | 0 | 1 | the #798 case only |
| build-shipped-corpus | 0 | 1 | the #798 case only |
| check-compaction-boundary | 0 | 1 | the #798 case only |
| check-doc-citations | 0 | 1 | the #798 case only |
| check-explain-wave1 | 0 | 1 | the #798 case only |
| check-group-claims | 0 | 1 | the #798 case only |
| check-inventory | 0 | 1 | the #798 case only |
| check-memory-link | 0 | 1 | the #798 case only |
| check-plan-leak | 0 | 1 | the #798 case only |
| check-publishability | 0 | 1 | the #798 case only |
| check-shipping-sets | 0 | 1 | the #798 case only |
| check-stalled-work | 0 | 1 | the #798 case only |
| **check-test-counts** | 0 | 1 | the #798 case only |
| ci-durations | 0 | 1 | the #798 case only |
| mkt_isolate | 0 | 1 | the #798 case only |
| mkt_seed_repo | 0 | 1 | the #798 case only |
| mkt_stage | 0 | 1 | the #798 case only |
| **page_chrome** | 0 | 1 | the #798 case only |
| **prune-merged-worktrees** | 0 | 1 | the #798 case only |
| recall-llm | 0 | 1 | the #798 case only |
| strace_reads | 0 | 1 | the #798 case only |

In every row the failing case is "a raise whose message carries the got-delimiter still parses back to its case name
(backlog #798)", which matches the manifest's `expect`. No other case went red. The probe's own inner `[FAIL]` line
is captured, so it never leaks into the suite's output.

**Did the new runner functions change a normal run?** No. I compared each with the code it replaced:
- `batch-ci.ran_to_end` and `page_chrome._ran_to_end` keep the same `try` / `except Exception` / `case(name,
  _raised(exc), want)` as the inline blocks they replace (`_e2e(case)` and `_body()`).
- `prune-merged-worktrees` keeps its `try/finally` around `ran_to_end(..., _worlds)`, so `os.chdir(here)` and the
  `rmtree` still run.
- In `check-test-counts`, `run_one` returns `passed` and the loop adds it to `ok`. The `except` path returns `False`
  where it used to `continue`, so the count is the same.
- The counter restores (`ok, fail = _counts`; `failed[:]` in place) leave the totals unchanged. Every unmutated run
  is rc 0, and `check-selftest-counts --only` confirms the pinned count for 21 of the 22 suites (see NOT RUN).

## (2) Does every message from `fixture_git.raised` round-trip through the real `parse_fail_names`?

I used a seeded random generator for 20,000 messages, plus 10 fixed edge cases. The generator mixes atoms: `": got"`,
`": got "`, `got`, `got `, `:got`, a full-width `：got`, `\n`, `\r\n`, ` `, `\x85`, `\x00`, `\t`, quotes,
backslashes, `é`, `😀`, `[FAIL] ` and `want`. Lengths 198–202 are forced so that `": got"` falls across the 200-char
cut. The fixed cases are `got 3 want 4`, `got `, `got`, `x: got`, `: got`, `: got `, `got: got`, and `x`×196/198/199
followed by `": got"`.

Every message was run through `ValueError` and `KeyError`, with `limit` 200 and `None`, printed both `{…!r}` (what
every runner does) and raw. That gives 16 lines per message, parsed with the case names `"a: b"` and `"x"`.

- **Printed with `!r`, as every runner does:** 0 failures.
- **Printed raw:** 9,508 failures. Every one comes from a message holding a line break followed by `[FAIL] `, which
  plants a second `[FAIL]` line. An automated filter confirms all of them are that shape (0 unexplained). No runner
  prints `raised(...)` raw: I checked each call site in the 22 suites, and the value always reaches a `got {…!r}`.
  This is not a finding.

## (3) Can `runner_attributes_raise` fail? Can any case pass for an ambient reason?

It can fail, and the r1 M2 hole is closed:
- `fixture_git`'s own case passes it three runners (prints through `raised`, interpolates the exception, lets the
  raise out) and requires `(True, False, False)`.
- The probe message `got 1: got 2` starts with `got`, so it also catches a runner that breaks up the delimiter only
  inside the message (the r1 M1 shape).
- A runner that prints nothing, prints to an uncaptured stream, or swallows the raise gives `[]`, which is not
  `[name]`, so the result is False. The case cannot pass for an ambient reason.
- Both `fixture_git` mutations went red as part of the `fixture_git` self-test pass.

It would wrongly accept a runner that interpolates only a *transformed* message that happens to lack `": got "`, such
as the type name only or a heavy truncation. Those runners are safe, so accepting them is correct.

## (4) The class, searched again

An AST scan covered every `scripts/**/*.py` that prints `[FAIL]`. It flagged each f-string inside an `except … as X`
handler that interpolates `X`, `str(X)`/`repr(X)`, or `str(…)[…]`: 351 lines, 75 of them assignments or returns.
Excluding `explainer-serve.py:7483`, it found **no runner that prints a raise into a `[FAIL]` line and is missing from
the 22.** Three sites that look like runners are not:
- `check-rc-contract.py:513` and `check-surface-recall.py:483` print the exception on a continuation line, after
  `\n`.
- `strace-measure.py:623` prints `[FAIL] {label}\n got …`, so the name line has no delimiter. The repr escapes the
  message's own newlines.
- `check-review-recorded._or_raised` returns the type only.

## Findings

### L1 (Low) — `runner_attributes_raise` retypes `parse_fail_names`, and nothing ties the two together

`scripts/fixture_git.py:214`, in `runner_attributes_raise`:
`return [l.strip()[7:].rsplit(": got ", 1)[0].strip() for l in … if l.strip().startswith("[FAIL] ")] == [name]`

This is a literal copy of `check-plan-code.parse_fail_names` (`check-plan-code.py:3158`). It was copied so that
`fixture_git` takes no import edge. It is identical today, but no case compares the two. The fix planned for #803
changes exactly this rule ("read the case name from a field the message cannot reach"). Once it lands, all 22 probes
would still pass while checking the retired rule. That is the drift `parse_fail_names`'s own docstring records as
`brief-compose`'s r2 M2.

**Fix:** `check-plan-code` already imports `fixture_git` (`check-plan-code.py:3393`).
- Lift the comprehension into a named `fixture_git.fail_names(out)`.
- Add a `check-plan-code` self-test case asserting `fail_names(out) == parse_fail_names(out)` over a small corpus,
  including a delimiter inside the message.

Or, at minimum, name `runner_attributes_raise` in #803's row as a second copy the fix must move. **Classification:**
transitional, filed, not blocking.

### L2 (Low) — row 798's site line numbers point at unrelated lines at HEAD

In `docs/backlog.md`, row 798's "Sites:" list was written before the fold moved the runners. At HEAD:
- `batch-ci.py:1873` is a `guarded(lambda: …classify…)` line.
- `page_chrome.py:2802` is a `contrast_ratio` tuple.
- `prune-merged-worktrees.py:865` is `for i in range(ARCHIVE_WARN):`.
- `check-shipping-sets.py:1533` is blank.
- `check-test-counts.py:374` is `def _absent_message_guides`.
- `ask_answerer.py:1381` is `else:`.

The row's file column still says "the ten lines listed", but 22 suites are listed. **Fix:** cite symbols, not
lines: "each suite's case runner", plus `ran_to_end` / `_ran_to_end` / `run_one` for the four that gained one.

### L3 (Low) — #803's description and FAILS-IF cover helper *returns* only; part of the population is inline assignments

Row 803 says "About 60 helper RETURNS in about 30 scripts", and its FAILS-IF reads "a case whose helper returns
exception text…". The same layer-2 shape also occurs as **inline `except` assignments** whose value is printed
`got {…!r}`. Examples:
- `check-merge-ready.py:4635` and `:4668`: `_got1x = f"{exc.__class__.__name__}: {exc}"`, passed to `check(...)`,
  which prints `[FAIL] {name}: got {got!r}` (`check-merge-ready.py:2368`).
- `sweep-costs.py:744/844/895/944/961/974/987`: `f"RAISED {exc!r}"`. The repr keeps a message's `": got "`.
- `check-plan-code.py:5577/6311`, `batch-ci.py:2456`, `gen-goals-page.py:1597`.

The structural fix in `parse_fail_names` covers these anyway, so the plan is sound. Only the wording and the
falsifier are narrower than the population. **Fix:** say "helper returns and inline `except` assignments that reach
a case's `got`", and phrase FAILS-IF over any case's `got`.

## Gate rc table

| gate | rc | note |
|---|---|---|
| 22 suites `--self-test`, unmutated | 0 ×22 | |
| 22 suites `--self-test`, runner mutation applied | 1 ×22 | each one red on the #798 case only |
| `fixture_git.py --self-test` | 0 | |
| `check-selftest-counts.py --only <f>` for 22 changed suites, plus fixture_git | 0 ×22 | prune-merged-worktrees rc 2, see NOT RUN |
| `check-plan-code.py --self-test` | 0 | 508/508 |
| `check-fixture-variation.py` | 0 | |
| `check-ratchet-contract.py` | 0 | 73 guards |
| `check-docs.py` | 0 | |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| `check-sweep-growth.py` | 0 | 105.5 s growth, within a 108 s allowance |
| all-manifest anchor resolve (`anchor_problems` over every `scripts/mutations/*.json`) | — | 7,194 mutations, **0 problems** |
| property test, `raised` → real `parse_fail_names` | — | 0 failures when printed `!r`; raw failures are all injected line breaks |

## NOT RUN

- `check-selftest-counts.py --only scripts/prune-merged-worktrees.py` returned rc 2, "not in POPULATION — no
  declared count to check". The suite declares no pinned count, so the gate **did not run** for it. That is
  pre-existing and not caused by this branch. Its `--self-test` itself is rc 0 unmutated and rc 1 mutated (above).
- The full `check-plan-code.py --mutate .` sweep was not run. I applied the 22 runner mutations by hand instead.
  `fixture_git`'s two mutations were not each applied by hand. Its self-test cases that they name pass at HEAD, and
  their anchors resolve.
- Integration and e2e suites: not relevant to `scripts/`.

VERDICT: CONVERGED
