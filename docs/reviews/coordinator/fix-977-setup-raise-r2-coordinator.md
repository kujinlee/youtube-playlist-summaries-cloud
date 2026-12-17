# Round 2 — `fix-977-setup-raise` — coordinator — NOT CONVERGED (Codex HIGH); 3 fixed, all caused by the r1 fold

Halves: [`codex/fix-977-setup-raise-r2-codex.md`](../codex/fix-977-setup-raise-r2-codex.md) (NOT CONVERGED, 1 HIGH,
1 MEDIUM, 1 LOW).

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-977-setup-raise
halves:
  codex: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: true, component: ended-early-reporter, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: true, component: setup-stand-in, disposition: fixed}
  - {id: XL3, severity: Low, aim: deliverable, fix_induced: true, component: ended-early-reporter, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: declined}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: declined}
```

| Id | Finding | Disposition |
|---|---|---|
| XH1 | the r1 format guard in `ended_early` caught `Exception` only: an exception whose `__str__` raises `SystemExit(0)` replaced the report and the run exited 0 | **Fixed.** The guard catches `BaseException` and falls back to the type name; formatting never propagates anything (a `KeyboardInterrupt` landing inside the formatting is swallowed too, and the raise being reported still propagates non-zero — said in the docstring). Case: `Odd.__str__` raises `SystemExit(0)` → one named `[FAIL]` carrying `Odd` and the location, rc non-zero |
| XM2 | the r1 fold made `_Unbuilt.__eq__` False and `__ne__` True, so `case(n, lambda: bad != 1, True)` PASSED on a fixture never built | **Fixed (coordinator decision: restore the raising design).** `__eq__`, `__ne__`, `__bool__`, `__hash__` and attribute access all raise `SetupFailed`. Inside a `got` thunk that fails THAT case by name; outside any case it is the loud, named `the suite ended early` line. The r1 case asserting "compares False" is removed. Cases: `bad != 1` want True, `bad == 1` want False and `hash(bad)` inside cases each FAIL by name; a stand-in returned as `got` (runner compares outside its `try`) ends the suite with the failed setup case and the named ended-early line, rc non-zero, no pass. **Claude r1 M2 is re-dispositioned: declined-as-designed** — loud, not silent; the alternative made false passes |
| XL3 | a generator yielding inside `isolated()` and closed by its caller got an ended-early `[FAIL]` from the normal `GeneratorExit` | **Fixed.** `GeneratorExit` is exempt beside `KeyboardInterrupt`, re-raised unreported. Case: a synthetic generator in a child, closed by its caller → no `[FAIL]`, rc 0, the run goes on |

**Each case goes RED without its fix** (fix reverted on a copy, suite run, restored): XH1 → 80/81, XM2 (the r1
`== False` / `!= True` shape) → 79/81, XL3 → 80/81.

**Mutation evidence.** `scripts/mutations/fixture_git.json` (pin 47 → 50): the two r1 entries bound to the deleted
`__eq__`/`__ne__` methods removed; two r1 entries re-anchored (the KeyboardInterrupt exemption, the unguarded
format); five added, one per new branch, each naming the case that kills it — format guard `except Exception`,
no `GeneratorExit` exemption, `==` False, `!=` True, `__hash__` None.
`check-plan-code.py --mutate . --only scripts/fixture_git.py`: 50 killed, 50 attributed, 0 survivors. The first run
attributed 49: the `GeneratorExit` case printed the child's stray `[FAIL]` line as its `got`, whose `": got "` moved
`parse_fail_names`'s split; the case now compares a bool (as the nested-block case already did), and the re-run
attributed all 50.

**r1's two filed findings, re-recorded as declined on this branch (coordinator, 12-17).** `filed` is not an answer
about this branch before the 4th hunt, so r1's CL1 and CL3 are closed here: **declined** for `fix-977-setup-raise`,
because neither misleads a live suite today (CL1: every live suite's body is named `_self_test*`, so the location
is the raise; CL3: the two reporters write disjoint outputs and no reader compares them). Both stay open as backlog
#991 and #992.
