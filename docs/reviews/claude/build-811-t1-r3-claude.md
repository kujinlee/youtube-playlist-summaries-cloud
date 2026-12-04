Reviewed head: bc3ac34426e78b2f6bccc874d714eba3e29423ad

# Round 3 — `build-811-t1` — Claude half (adversarial code review)

**Subject:** the round-2 fold `bc3ac344`: `_flow_value` scoping in `pull_request_types`, the empty-`what` case,
three new mutations, the `expected_mutations.py` pin 28 -> 31, the `check-selftest-counts.py` comment.
Task 2 code was not reviewed (out of scope). The accepted gap (a flow map with `types` on a different line from
its `pull_request` key) is not reported.

**The bet is refuted.** The decision log bets r3 finds no finding caused by a round-2 fix in trigger-scan. Three
findings below are caused by `bc3ac344`, all in trigger-scan, all Low. Two are UNDER-reports on valid YAML, i.e.
the unsafe direction: the round-1 version reported both inputs (its docstring said over-reporting only turns the
case red), and the round-2 version silently reports nothing. Table-validation: no fix-induced finding.

Method: every input below was run through `pull_request_types` from `775053d1` (round 1's fold, "old") and from
`bc3ac344` ("new"), loaded side by side from scratch copies. Validity of the two key inputs as YAML was checked
with Ruby's Psych (PyYAML is not installed): both parse, and both carry `pull_request.types: [opened]`.

## Findings

### R3-CL-L1 — Low — fix-induced — `scripts/ci-capacity.py:549-567` (`_flow_value`)
**An escaped double quote inside a double-quoted string ends the quote early, so the scan cuts the value before a
real `types` filter (under-report).**
`_flow_value` closes a `"` string at the next `"` and ignores `\`. In YAML `"a\"}}, x"` is ONE string.

| Input | old (775053d1) | new (bc3ac344) |
|---|---|---|
| `on: {pull_request: {branches: ["a\"}}, x"], types: [opened]}}` | reported | `[]` |

Psych: `{"pull_request"=>{"branches"=>["a\"}}, x"], "types"=>["opened"]}}` — a real filter, missed.
**Fix:** inside a `"` string, skip the character after a `\`. Or, the cheaper class fix (see L3): when the scanner
meets anything it does not model, return the whole `rest` — the old, over-reporting answer.

### R3-CL-L2 — Low — fix-induced — `scripts/ci-capacity.py:549-567` (`_flow_value`)
**An apostrophe inside a PLAIN scalar is taken as the start of a quoted string, which can hide a real opening
bracket so a later `,` lands at depth 0 (under-report).**
YAML opens a single-quoted scalar only where a scalar STARTS; `x'y` is a plain scalar containing `'`.

| Input | old | new |
|---|---|---|
| `on: {pull_request: {branches: [x'y, [z'], q], types: [opened]}}` | reported | `[]` |

Psych: `{"pull_request"=>{"branches"=>["x'y", ["z'"], "q"], "types"=>["opened"]}}` — a real filter, missed.
(`[it's]` with a sibling after it over-reports instead — the safe direction, not a finding.)
**Fix:** open a quote only when the previous non-space character is one of `[{,:` or the value's start.

### R3-CL-L3 — Low — fix-induced — `scripts/ci-capacity.py:549-567` (`_flow_value`)
**Unbalanced / mismatched brackets give a silent `[]`, not CANNOT RUN and not a stated safe answer.** Depth is one
counter, so `]` closes a `{`.

| Input | old | new |
|---|---|---|
| `on: {pull_request: {branches: a]}, issues: {types: [x]}}` | reported | `[]` |

This one is invalid YAML (GitHub would refuse the file), so `[]` is not a wrong filter report about a running
workflow — but nothing states that, and the brief's bar is CANNOT RUN or a stated safe answer.
**Fix (covers L1-L3 together):** keep a bracket STACK; on a mismatched closer, a quote opened mid-scalar, a `\` in a
`"` string, or an unterminated quote, return `rest` unchanged (fail toward over-reporting, which the docstring
already names as the safe direction) — or raise `CannotRun`. Add one case per input above.

### R3-CL-L4 — Low — fix-induced (test gap) — `scripts/ci-capacity.py:556-558`, `scripts/mutations/ci-capacity.json`
**Two mutations of load-bearing NEW lines survive the full self-test (148/148 green):**

| Mutation (applied to a temporary copy, deleted after) | Result |
|---|---|
| M-A: `if ch == quote:` -> `if ch == quote and False:` (a quote never closes) | **SURVIVED** rc=0 |
| M-B: `elif ch in "\"'":` -> `elif ch == '"':` (single quotes are not quotes) | **SURVIVED** rc=0 |
| M-C: the depth-0 `,` cut -> `elif False:` | killed by "row 11: a flow-map sibling trigger's types is not pull_request's" |

M-A survives because the only quote case ("a quoted bracket inside the pull_request value does not end it")
expects a REPORT, and a never-closing quote also reports (it swallows the rest). M-B survives because no case
uses single quotes inside the value.
**Fix:** a case with a closed quoted string FOLLOWED by a sibling trigger's filter, wanting `[]` — e.g.
`on: {pull_request: {branches: ["a"]}, issues: {types: [x]}}` (kills M-A) and the same with `'a}'` (kills M-B);
a manifest entry for each; pin 31 -> 33.

### Not a finding — pre-existing, not fix-induced (noted for completeness)
`_code` strips a ` #` even inside a quoted string, so
`on: {pull_request: {branches: ["a #b"], types: [opened]}}` gives `[]` at BOTH 775053d1 and bc3ac344. Same
class as L1-L3 (under-report); not caused by round 2.

## Question (1) — the full input sweep, old vs new

| Input (`on:` line or block) | old | new | |
|---|---|---|---|
| nested flow seq `{branches: [[a, b], c], types: [opened]}` | reported | reported | same |
| nested flow map `{paths: {x: {y: 1}}, types: [opened]}` | reported | reported | same |
| single-quoted `'a}b'` then types | reported | reported | same |
| escaped `"a\"}b"` then types | reported | reported | same |
| escaped `"a\""` then sibling `issues: {types}` | reported | reported | same (over-report, safe) |
| escaped `"a\"}}, x"` then types | reported | `[]` | **L1** |
| doubled `'it''s}'` then types | reported | reported | same |
| doubled `'it''s'` then sibling filter | reported | `[]` | correct now |
| `# types` comment after a flow map with sibling filter | reported | `[]` | correct now |
| `pull_request: {branches: [a]} # types later` | `[]` | `[]` | same, correct |
| block form, `types:` on next line | reported | reported | same |
| `pull_request:` with no value, sibling `issues: types` | `[]` | `[]` | same, correct |
| `{pull_request: , issues: {types: [x]}}` | reported | `[]` | correct now |
| `{pull_request, issues: {types: [x]}}` | `[]` | `[]` | same |
| key `"pull_request"` with types | reported | reported | same |
| key `'pull_request': {}` then sibling filter | reported | `[]` | correct now |
| sibling BEFORE, pull_request unfiltered | `[]` | `[]` | same, correct |
| sibling BEFORE, pull_request filtered | reported | reported | same, correct |
| unbalanced open `{branches: [a, types: [x]` | reported | reported | same (safe) |
| mismatched `{branches: a]}, issues: {types}` | reported | `[]` | **L3** |
| unterminated `"a], types: [opened]}}` | reported | reported | same (safe) |
| plain `[it's]` then sibling filter | reported | reported | over-report (safe) |
| plain `[x'y, [z'], q], types` | reported | `[]` | **L2** |
| `branches: [types]` (plain scalar) | reported | reported | over-report, both |
| `on: [pull_request, issues]` | `[]` | `[]` | same |
| round-1 cases: block, inline, flow map, sibling-after-block, `pull_request_target` | — | — | identical old/new |
| comma inside `'a,b'` then types | reported | reported | same |

Every round-1 and round-2 self-test input reads the same at both commits except the intended sibling fix.

## Question (3) — pin vs manifest
`scripts/mutations/ci-capacity.json` holds 31 entries; `expected_mutations.py:2547` pins 31. Equal.

The empty-`what` guard (`ci-capacity.py:149`, `not row["what"]`) predates bc3ac344; the fold adds only its case and
mutation, and the sweep attributes the kill to that case. Correct.

## rc table

| Command | rc | Output |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 148/148 self-test cases passed |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/ci-capacity.py` | 0 | 31 mutations, 31 killed, 31 attributed, 0 survivors (diagnostic slice) |
| self-test under M-A (quote never closes) | 0 | SURVIVED |
| self-test under M-B (single quotes ignored) | 0 | SURVIVED |
| self-test under M-C (comma cut removed) | 1 | killed |

## NOT RUN
- PyYAML validation of inputs (not installed); Ruby Psych used for the two load-bearing inputs only.
- The full mutation sweep (only the `--only scripts/ci-capacity.py` slice, as briefed).
- Task 2 code (out of scope per brief).
- `test:integration` / `test:e2e` (not relevant to this script).

Note: the three M-A/B/C runs wrote a temporary `scripts/_r3mut_tmp.py`, deleted in a `finally`; `git status`
showed no residue under `scripts/`. `node_modules` is a gitignored symlink to the main checkout's.

VERDICT: NOT CONVERGED
