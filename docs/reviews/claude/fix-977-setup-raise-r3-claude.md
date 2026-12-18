Reviewed head: 24258086c277454eaa0f351368476cb4f399c008

# Round 3 — `fix-977-setup-raise` — Claude half (adversarial, after the r2 fold 28fde560d)

Scope: the r2 fold (`scripts/fixture_git.py`, `scripts/mutations/fixture_git.json`, `expected_mutations.py`) and
how the branch's other change (`scripts/backlog_status.py`) uses it. Every probe below ran in a scratch directory
outside the repository, with `PYTHONPATH` set to this worktree's `scripts/`; the inputs were synthetic.

## Brief question 1: KeyboardInterrupt inside `__str__` during formatting

Probe: a suite body raises `type("Odd", (Exception,), {"__str__": lambda s: <throw KeyboardInterrupt()>})()`
outside any case. Observed: stdout `ok one`, then
`[FAIL] the suite ended early: a raise outside any case: got RAISED Odd (its message could not be formatted) at probe_kbi.py:7 in _self_test_body`,
**rc 1**. The Ctrl-C is swallowed (`fixture_git.py:158`), and that matches the docstring. The original raise
still propagates, so the run ends non-zero. Every path I traced out of `_reports_a_raise` (`fixture_git.py:121-134`)
exits non-zero:
- an ordinary raise is re-raised;
- `SystemExit(0)`, `SystemExit(None)` and `SystemExit(False)` become `SystemExit(1)`;
- `SystemExit("")` and other non-integer codes exit 1 through the interpreter;
- a `SystemExit` whose code has an `__eq__` that raises puts that raise in place of the original, still non-zero;
- a `print` that raises (a broken pipe, or a KeyboardInterrupt landing there) propagates that raise, still non-zero.

The one interrupt that is lost is one that lands while a dying suite is formatting its report, so the run ends
anyway. **No finding.**

## Brief question 2: operations on `_Unbuilt` that pass silently

### L1 (LOW): identity, type and default-`object` operations answer silently, so a case can PASS on an unbuilt fixture. The suite is still red.

`fixture_git.py:168-186`. The docstring says "EVERY use raises `SetupFailed`". That is not true for operations
Python answers without calling an instance hook, or answers from `object`'s own slots. Probe: a `rec` runner shaped
like `backlog_status`'s `case`, and `bad = setup("a loader", lambda: {}["missing"], rec)`. These cases all printed `ok`:

| Case | Answer |
|---|---|
| `lambda: bad is not None`, want `True` | ok |
| `lambda: isinstance(bad, dict)`, want `False` | ok |
| `lambda: callable(bad)`, want `True` (`__call__` is defined, so `callable` is True) | ok |
| `lambda: str(bad).startswith("<")`, want `True` (`repr`, `str` and `format` come from `object`) | ok |
| `lambda: (bad,) == (bad,)`, want `True` (identity shortcut in container comparison) | ok |
| `lambda: bad in [bad]`, want `True` (identity shortcut) | ok |

These failed by name, as intended: `len`, `<` (TypeError), `json.dumps` (TypeError), `!=`, `==`, `hash`, attribute
access, iteration, and `list + bad` (TypeError).

**Not a false GREEN suite.** Whenever a stand-in exists, the `setup: <name>` case has already FAILED by name. So
the suite's rc is non-zero and a mutant that breaks the build is killed, attributed to the setup case. The defect
is in the claim: one case can read `ok` on a fixture that was never built. The most plausible real shape is
`is not None`, as in "the loader returned something". No live caller does this: every use in
`backlog_status.py` (lines 1106-1107, 1653, 1748, 1789-1802, and every case body that reads them) is attribute
access, iteration or `+`, all of which raise.

**Fix:** narrow the docstring to "every hook-dispatched use". Name `is`, `isinstance`, `callable`, `repr`/`str` and
identity-shortcut containers as answering, and say the setup case's own FAIL is what keeps the suite red.
Optionally, defining `__repr__`, `__str__` and `__format__` as `_refuse` closes the `str()` row; `is` and
`isinstance` cannot be closed.

### Stand-in compared OUTSIDE a case

Already covered by the r2 case "setup()'s stand-in returned as `got` ends the suite LOUDLY". I re-traced the
reflected path: `dict.__eq__(bad)` returns NotImplemented, then `bad.__eq__` raises, outside the runner's `try`.
`isolated()` then prints the named ended-early line and the rc is non-zero. **One exception: the identity
shortcut.** If the runner compares `got` against a `want` that holds the SAME stand-in object, for example
`case(n, lambda: (bad,), (bad,))`, the comparison answers True without raising. That is contrived and is subsumed
by L1.

## Brief question 3: the GeneratorExit exemption

### L2 (LOW): a GeneratorExit raised outside any case, by code that is not a closing generator, is unreported on stdout, as before #977

`fixture_git.py:125`. Probe: a suite body (a plain function, not a generator) does
`raise GeneratorExit("real failure in setup")` between cases. Observed: stdout `ok one` and nothing else, no
`[FAIL]` line, **rc 1**. The rc is non-zero, so no mutant survives on it. But the stdout is exactly the pre-#977
silent shape that this branch exists to remove, for a raise that is not a generator's normal closure. Real code
seldom raises `GeneratorExit` deliberately; one that comes out of a hand-driven `gen.throw(GeneratorExit)` in setup
is the realistic source. **Fix (optional):** exempt `GeneratorExit` only when the frame that entered `isolated()`
is a generator, that is `co_flags & inspect.CO_GENERATOR` on the `with`'s frame. Alternatively, keep the
exemption and add this case to the docstring's stated bounds.

### L3 (LOW): a generator left suspended inside `isolated()` raises the process-wide depth, so the real outermost block thinks it is nested and reports nothing

`fixture_git.py:117` (`_DEPTH`, one counter per process). The r2 GeneratorExit case puts generators that suspend
inside `isolated()` in scope. While such a generator is suspended, `_DEPTH` stays incremented. Probe:

```python
def g():
    with fixture_git.isolated():
        yield 1
held = g(); next(held)                         # suspended at depth 1
# the suite's own `with isolated(): return _self_test_body()` now runs at depth 2
# its body raises {}["missing"] outside any case
```

Observed: stdout `ok one`, no `[FAIL]` line, rc 1. This is the same silent shape as before #977. It needs a
generator suspended inside `isolated()` across the suite's outermost block, and no live suite does that. Threads
share the same counter. **Fix (optional):** keep the depth per thread or in a `contextvars.ContextVar` (a
generator's frame does not carry the caller's context, so that alone does not cure it), or record the entering
frame and treat a block as outermost when no enclosing *active* frame on the current stack holds a depth token.
At minimum, state the bound in the `isolated()` docstring.

## Brief question 4: cases and mutations

- `python3 scripts/fixture_git.py --self-test`: **81/81**, rc 0.
- `python3 scripts/backlog_status.py --self-test`: **71/71**. The declared count is 71, so there is no `[DRIFT]`.
- Each r2 case's red-without-fix is witnessed by the mutation run below. Every r2 mutation (format guard
  `except Exception`, no `GeneratorExit` exemption, `==` False, `!=` True, `__hash__` None) was killed and
  attributed to the case it names.
- The r2 `_closed_gen` and nested cases compare bools rather than the child's stray line. That is correct: a
  stray `": got "` would move `parse_fail_names`'s split.

MUTATION_RESULT: `python3 scripts/check-plan-code.py --mutate . --only scripts/fixture_git.py` (local, scoped,
2m18s) — 50 mutations, 50 killed, 50 attributed to the case each names, 0 survivors, control and re-control
green. This is a diagnostic slice, not the full gate.

## Summary

| Id | Severity | Where | Finding |
|---|---|---|---|
| L1 | LOW | `fixture_git.py:168-186` | `is`, `isinstance`, `callable`, `str`/`repr` and identity-shortcut containers answer silently on a stand-in, so one case can read `ok`. The setup case's FAIL keeps the suite red, so this is a docstring overclaim |
| L2 | LOW | `fixture_git.py:125` | a deliberate or hand-thrown `GeneratorExit` outside any case is unreported on stdout (rc 1) |
| L3 | LOW | `fixture_git.py:117` | a generator suspended inside `isolated()` makes the real outermost block act as nested, so a raise is unreported on stdout (rc 1) |

No BLOCKER, HIGH or MEDIUM. In every probed path the rc stays non-zero, and no probe produced an rc of 0 or a
green suite on an unbuilt fixture.

VERDICT: CONVERGED
