Reviewed head: 68a59bbe26191e3d14afb056057c734ba0a547a5

# Round 3 — `build-811-t2` — Claude half (adversarial code review)

**Subject:** `68a59bbe`, the round-2 fold (R2-CX-L1). Worktree `review-811-t2-r3-cl`, detached at 68a59bbe.
REVIEW GAP: codex — alternation (round 3 is Claude's turn).

## The bet (1): is there a finding CAUSED by this fold?

Behaviour of the new boundary, probed by importing the module and calling `main` with injected runners:

| Input to `main(["--status"], run=...)` | Observed |
|---|---|
| valid `(0, "[]", "")` | rc 0, `CI capacity: 0 heavy runs in flight, limit 1` — a valid answer is NOT turned into CANNOT RUN |
| `(1, "", "HTTP 502")` (CannotRun path) | rc 2, `CANNOT RUN — gh exited 1 ... HTTP 502. Treat the heavy-run count as NOT RUN.` |
| runner raising `RuntimeError("a\n  b"*100)` | rc 2, one line, whitespace collapsed, text cut at 200 chars, `NOT RUN` tail still present |
| runner raising `KeyboardInterrupt()` | escapes (not caught) |
| runner raising `SystemExit(5)` | escapes (not caught) |
| runner raising an exception whose `__str__` itself raises `ValueError` | escapes as `ValueError` from inside the handler (process: rc 1, traceback) |
| no args / `--bogus` (process) | rc 1, usage on stderr — usage errors unchanged |

The `try` wraps only `status_lines(...)` (`scripts/ci-capacity.py:1256-1265`); `--self-test` and usage paths are
untouched. No valid answer becomes CANNOT RUN; every caught crash prints NOT RUN. The behaviour is correct.
What the fold DID cause is two pieces of that behaviour that no case pins — both shown by surviving mutants below.

## Findings

### R3-CL-L1 — Low — the CannotRun branch is no longer pinned; deleting it survives
- **Where:** `scripts/ci-capacity.py:1258-1260` (the `except CannotRun` branch), cases at `:1060-1061`.
- **Evidence:** mutant = delete the three lines of `except CannotRun as exc: ... return 2`. `--self-test`:
  **158/158 passed, rc 0 (survives).** The new `except Exception` now absorbs `CannotRun` and prints
  `CANNOT RUN — crashed with CannotRun: gh exited 1 ...` — rc 2 and both words still present, so the row-7 cases
  (`rc == 2`, `"CANNOT RUN" in text and "NOT RUN" in text`) cannot tell an expected CANNOT RUN from a crash.
  Before the fold the same deletion let `CannotRun` escape (rc 1) and was killed.
- **Fix-induced:** yes — 68a59bbe's catch-all is what makes the branch redundant to the cases.
- **Fix:** in the HTTP-502 case at `:1061`, also assert the line does NOT say `crashed` (e.g.
  `case("T2 row 7: an expected CANNOT RUN is not reported as a crash", "crashed" in text, False)`), and add the
  manifest mutation "the CannotRun branch is deleted" expecting that case.

### R3-CL-L2 — Low — "does not catch KeyboardInterrupt/SystemExit" is true but unpinned
- **Where:** `scripts/ci-capacity.py:1262` (`except Exception as exc:`).
- **Evidence:** mutant = `except Exception` → `except BaseException`. `--self-test`: **158/158 passed, rc 0
  (survives).** Under that mutant a Ctrl-C (or a `sys.exit` inside a reader) during `--status` would be reported
  as `CANNOT RUN — crashed with KeyboardInterrupt` and exit 2 instead of interrupting. The unmutated code lets
  both escape (probed above).
- **Fix-induced:** yes — the catch is new in 68a59bbe.
- **Fix:** a case injecting `KeyboardInterrupt()` via `fake({}, default=KeyboardInterrupt())` asserting it
  propagates (`attempt` catches only `Exception`, so wrap it in its own `try/except KeyboardInterrupt`), and the
  manifest mutation "the --status catch swallows BaseException" expecting it.

### Observations (not findings; reported for completeness)
- The exception TEXT in the crash line is unpinned: mutants "drop the text" (`{...}` → `x`), "no `[:200]`" and
  "no whitespace collapse" each **survive (158/158)**. The plan requires CANNOT RUN / NOT RUN and exit 2, which
  are pinned; the detail is cosmetic.
- An exception whose `__str__` raises escapes from inside the handler (rc 1). Contrived; not a realistic `gh`
  or JSON failure.

## (2) The re-pointed mutation "--status returns 0 on CannotRun"

Anchor `"            return 2\n        except Exception as exc:"` occurs exactly once (counted) and is the
`return 2` at `:1260`, i.e. the last line of the `except CannotRun` branch — the line its name claims. In the
sweep it was killed and attributed to its named case `T2 row 7: --status that cannot run returns 2` (the sweep's
"41 attributed to the case each names"). Control: the same edit on the Exception branch's `return 2` (→ 1) is
killed by the new RuntimeError case (157/158), so the two branches are distinguishable by rc mutation.

## (3) Constructed mutations of the new catch, not in the manifest

| Mutant | Result |
|---|---|
| `except Exception` → `except BaseException` | **survives** (R3-CL-L2) |
| delete the `except CannotRun` branch | **survives** (R3-CL-L1) |
| exception text → `x` | survives (observation) |
| drop `[:200]` | survives (observation) |
| drop the whitespace collapse | survives (observation) |
| Exception branch `return 2` → `return 1` (control) | killed, 157/158 |

## rc table

| Check | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 158/158 passed |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/ci-capacity.py` | 0 | 41 mutations, 41 killed, 41 attributed, 0 survivors (diagnostic slice, 2m06s) |
| usage probes (no args, `--bogus`) | 1 / 1 | usage printed |
| constructed mutants (5) | 0 each | survive (2 findings, 3 observations) |
| control mutant | 1 | killed |

## NOT RUN
- Real GitHub reads (`--status` against live `gh`) — no network, per brief.
- The full mutation sweep (only the `--only scripts/ci-capacity.py` slice was run).
- Task 1 code (table, shards, trigger scan) — out of scope.
- The sweep-growth gate (`check-sweep-growth.py`) — not run; the new row (1 × 11.454 s ≈ 11 s) was checked by hand
  and is arithmetically consistent.

No BLOCKER, no High. 2 Low findings, both fix-induced (test-pinning gaps, behaviour correct).

VERDICT: NOT CONVERGED
