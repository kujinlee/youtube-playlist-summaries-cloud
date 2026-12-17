# Round 1 — `fix-977-setup-raise` — coordinator — NOT CONVERGED (Codex HIGH); 4 fixed, 2 filed

Halves: [`codex/fix-977-setup-raise-r1-codex.md`](../codex/fix-977-setup-raise-r1-codex.md) (NOT CONVERGED, 1 HIGH, 2 MEDIUM) and
[`claude/fix-977-setup-raise-r1-claude.md`](../claude/fix-977-setup-raise-r1-claude.md) (CONVERGED, 2 MEDIUM, 3 LOW), both at `52e3ca5e4`.
Codex HIGH and Claude M1 are the same defect; Codex M2 and Claude L2 are the same defect (listed once each below,
at the higher severity).

```yaml
round: 1
fixes_nontrivial: true
subject: fix-977-setup-raise
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: fixed}
  - {id: XM3, severity: Medium, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: fixed}
  - {id: CM2, severity: Medium, aim: deliverable, fix_induced: false, component: setup-stand-in, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: filed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: filed}
```

| Id | Finding | Disposition |
|---|---|---|
| XH1 (= Claude M1) | `_reports_a_raise` caught `Exception` only: `sys.exit(0)` between two cases ended the suite with no `[FAIL]` and rc 0 — row #977's FAILS IF verbatim | **Fixed.** Every `BaseException` but `KeyboardInterrupt` is reported; a `SystemExit(0)`/`(None)` is re-raised as `SystemExit(1)`. Verified first that `suite_stop`'s `Stopped`/`Fatal` cannot reach it: `suite_stop._collect` catches both, and every other raise, around the body. Cases: SystemExit(0) → rc 1 + one named `[FAIL]`, SystemExit(2) → rc 2 + one named `[FAIL]`; KeyboardInterrupt → no `[FAIL]`, rc non-zero |
| XM2 (= Claude L2) | an exception whose `__str__` raises replaced the report with that second raise | **Fixed.** `ended_early` guards `raised(exc)` and falls back to the type name. Case: an `Odd` exception with a raising `__str__` prints one named `[FAIL]` carrying `Odd` and the location |
| XM3 | a multi-line message put `  [FAIL] unrelated case` on its own line, a second name for `parse_fail_names` | **Fixed.** The formatted message is collapsed to one line (every `str.splitlines` break written `\n`). Case: `ValueError("bad\n  [FAIL] unrelated case")` parses to exactly `[ENDED_EARLY]`, the location on that line |
| CM2 | `_Unbuilt.__eq__` raised, so a stand-in returned as `got` or passed as `want` raised in the runner's comparison, outside its `try`, and ended the suite | **Fixed.** `__eq__`/`__ne__` return False/True (unequal to everything, itself included); `setup`'s docstring says the fixture may be USED only inside a `got` thunk, since an eager argument is evaluated outside any case. Case: the reviewer's runner shape (comparison outside the `try`) — both shapes are failed cases and the next case runs |
| CL1 | the ended-early location is the dispatch wrapper's line when the body is not named `_self_test*` | **Filed** as backlog #981 (no live suite misled today) |
| CL3 | two reporters for "the suite ended early" (`suite_stop._collect` counted, `fixture_git` uncounted) | **Filed** as backlog #982 |

**Mutation evidence.** 8 new mutations in `scripts/mutations/fixture_git.json` (pin 39 → 47), one per new branch, each
naming the case that kills it: `except Exception`, no `KeyboardInterrupt` exemption, no `SystemExit(1)` re-raise, only
`None` re-raised, unguarded formatting, no line collapse, `__eq__` raising (the pre-r1 shape), `__ne__` False. A ninth
(`__eq__` True) was refused by `--anchors` as a repeat of the `__eq__` anchor and dropped.
`check-plan-code.py --mutate . --only scripts/fixture_git.py`: 47 killed, 47 attributed, 0 survivors.
