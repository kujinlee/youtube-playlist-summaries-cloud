# Round 3 — `fix-977-setup-raise` — coordinator — CONVERGED (Claude); 3 LOW fixed in documentation

Half: [`claude/fix-977-setup-raise-r3-claude.md`](../claude/fix-977-setup-raise-r3-claude.md) (CONVERGED, 3 LOW), at `24258086c`.
REVIEW GAP: codex — alternation (round 2 was the Codex half).

```yaml
round: 3
fixes_nontrivial: false
subject: fix-977-setup-raise
halves:
  claude: ran
findings:
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: true, component: setup-stand-in, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: true, component: ended-early-reporter, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: ended-early-reporter, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| CL1 | `_Unbuilt`'s docstring claimed EVERY use raises; `is`, `isinstance`, `callable`, `str`, and a container holding the same stand-in on both sides answer without raising | **Fixed (docstring).** It now lists what raises and states the bound; the suite still exits non-zero because `setup: <name>` has already failed by name. `is`/`isinstance` cannot be intercepted |
| CL2 | a plain body raising `GeneratorExit` outside any case ends rc 1 with no `[FAIL]` line | **Fixed (stated bound)** beside `_DEPTH`: no live suite raises it; the exit code is not silent |
| CL3 | a generator left suspended inside `isolated()` keeps the per-process depth raised, so the real outermost block reports nothing (rc 1) | **Fixed (stated bound)** beside `_DEPTH`: no live suite does this; the exit code is not silent |

The fold is comment-only (`scripts/fixture_git.py`): `fixture_git.py --self-test` 81/81, anchors resolve; the reviewer's
scoped mutation run at `24258086c`: 50 killed, 50 attributed, 0 survivors.
