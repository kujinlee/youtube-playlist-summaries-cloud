# Backlog #1037 (the sweep alert run with no values): round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1037
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: High, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "a white-space-only EVENT, SHA or RUN_URL still files a real issue"}
  - {id: CX-2, severity: High, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the ci.yml case passes with the variables nested under another key, and fails on harmless spacing"}
  - {id: CX-3, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "exit code 2 is claimed and no case pins it"}
  - {id: CX-4, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the message says only the CI step sets these values, and another caller can"}
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the same defect as CX-1"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the same defect as CX-3; its other two survivors need no case"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the ci.yml case passes when the job no longer needs the sweep, when env is renamed, and when RUN_URL is cut short"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the heading says it refuses outside CI, and the code tests for missing values"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: backlog, disposition: refuted, evidence: "git show file-ci-rows-1223:docs/backlog.md | grep '| 1037 |'", summary: "the row the commit cites is not in docs/backlog.md: it is on the branch that lands first"}
```

Reviewed head: 168573c15ca5a085b442eb7fbc72c3e17af0f4c6 (both halves). Folded at 55494f1b1 (code, cases, mutations,
the sweep-growth row); the decision-log row and this file are in the commit after it.

Codex: NOT CONVERGED, 2 major, 1 minor, 1 nit. Claude: CONVERGED, 3 minor, 2 nit. None filed.
The block above uses the log's words: major is High; minor and nit are Low.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 major, CL-1 minor: a blank value is accepted | FIX, TDD | The refusal tests `value.strip()`. | The new case was red on the unfixed `main`: a blank EVENT, SHA or RUN_URL each gave exit 0 and an `issue create` on the suite's fake `gh`. A blank SWEEP was already refused, as an unknown word. |
| CX-3 minor, CL-2 minor: exit code 2 unpinned | FIX | Every refusal case expects 2 exactly. | `return 1` now turns seven cases red. The other two survivors CL-2 names (stdout, an extra allowed word) were left, as CL-2 advises. |
| CX-2 major, CL-3 minor: the `ci.yml` case reads text, not wiring | FIX | A new reader, `alert_wiring`, gives the variables directly under the alert step's own `env:` and the `needs:` of the job holding it. The case compares all four whole expressions and asks for `mutation-sweep` in `needs:`. | The table below. |
| CX-4 nit, CL-4 nit: "outside CI" says more than the code does | FIX, wording | The heading is "WITH A VALUE MISSING IT REFUSES", and says that a caller which sets all four reaches `gh`. The message says "The CI alert step sets all four". No CI check was added. | Read in the diff. |
| CL-5 nit: the row is not in `docs/backlog.md` | REFUTED | Nothing here. | `git show file-ci-rows-1223:docs/backlog.md \| grep '\| 1037 \|'` prints the row. That branch lands first. |

## The reader: what was reused

`check-python-pin.py` already splits a workflow into jobs (`job_blocks`) and steps (`_steps`), and drops comments and
block-scalar text. `alert_wiring` loads it and adds only the `env:` and `needs:` reads. No script here imports `yaml`.
`gates-for-pr.py:step_keys` reads a step's own keys but not what is under one, so it did not fit.

## `ci.yml` edits, old case against new

Each edit was made on a copy and the whole suite run there.

| Edit | Should be | Old | New |
|---|---|---|---|
| none | green | green | green |
| EVENT, SHA, SWEEP nested under another key of `env:` | red | green | red |
| `env:` renamed `with:` | red | green | red |
| `needs: mutation-sweep` removed | red | green | red |
| `needs: verify` | red | green | red |
| RUN_URL cut to the server part | red | green | red |
| `needs: [mutation-sweep]` | green | green | green |
| extra spaces inside `${{ }}` | green | red | green |
| no spaces inside `${{ }}` | green | red | green |
| a quoted value | green | red | green |

## Bounds that remain

- The reader is not a YAML parser. `needs:` as a block list, `env:` as a flow mapping, a quoted key, or a comment after
  a value reads as not set. Each turns the case red, never green.
- The case does not cover the step's or the job's `if:`, or what GitHub puts in an expression.
- A caller that sets all four values reaches `gh`.

## Gates

- `sweep-red-alert.py --self-test`: 62/62 (54 before).
- Mutations 46 -> 56. All 19 `#1037` entries (10 new, 9 from the build) were applied one by one on a copy: 19 of 19
  killed, each `expect` matching one red case, beside a control passing 62/62 before and after. The full `--mutate`
  was NOT RUN, and the 37 older entries were checked for their anchors only.
- `check-sweep-growth.py`: 34.3 s predicted against 35 s allowed.

## Thrashing

No finding came from an earlier fold: this is the first round. Round 2 (Codex only) should attack `alert_wiring`: a
`ci.yml` shape GitHub reads as not set and the reader reads as set.
