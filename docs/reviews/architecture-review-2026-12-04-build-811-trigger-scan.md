# Architecture review (Phase 6) — the capacity gate's `trigger-scan` component (backlog #811, S1 Task 1)

Convened 2026-12-04 on THRASHING. Round 2 of the build subject `build-811-t1` carried a `trigger-scan`
finding caused by round 1's fix (R2-CX-M1); round 3 carried four caused by round 2's fix (R3-CL-L1 to L4).
Subject: `scripts/ci-capacity.py` at `167e9865` (branch `fold-811-t1-r2`), the two workflow scans
`pull_request_types` and `dispatch_triggers` and the reader under them (`_on_block`, `_flow_value`,
`scripts/ci-capacity.py:525-596`). No code is changed by this review. The spec
(`docs/superpowers/specs/2026-12-03-concurrency-control-design.md`, owner-approved) and the plan
(`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`) are not changed, and none of their
decisions is moved. `CONTEXT.md` and the sixteen ADRs in `docs/adr/` were read; no ADR decides this question
and none is reopened.

## Verdict — REDESIGN: the reader is inverted, and `_flow_value` is deleted

**The scan stops reading YAML values. It models ONE form, the block mapping written in closed one-line
values, and reports every line it does not model as `unread`.** A form nobody listed now costs a red
self-test case that names the line. It can no longer cost a silent `[]`.

1. **Delete** `_flow_value`, `_PR_KEY`, `_TYPES_KEY` and the quoted-`on` and inline-`on:` branches of
   `_on_block` (`scripts/ci-capacity.py:525-567`). Nothing replaces the bracket, comma and quote handling.
2. **Replace `_on_block` with a closed-line reader** (the six rules under *The redesign*). Both scans are
   built on it, so `dispatch_triggers` gets the same direction.
3. **Both scans return the unread lines too**, each as `unread: <line>`, beside what they return today.
4. **The self-test reads every workflow file in the directory**, not three names typed into the loop
   (`scripts/ci-capacity.py:822`).
5. **R3-CL-L1, L2, L3 and L4 are removed by the redesign.** None is fixed piecemeal, none is filed, none is
   declined. The pre-existing miss round 3 noted (a ` #` inside a quoted string) is removed too.
6. **R2-CX-M1's input changes answer, and that is the stated price:** `on: {pull_request: {}, issues:
   {types: [opened]}}` is reported again, this time as `unread`, never as a pull-request filter.
7. **Nothing is NEEDS OWNER.** Plan Task 1 rows 11 and 12 hold as written. The scan is still a line scan
   over text, in the standard library.

## What the scan is for

**Its only consumer is this script's own self-test.** The two functions are called from
`_self_test_body` and nowhere else: a search of `scripts/`, `.claude/hooks/` and `.github/workflows/` for
`pull_request_types` and `dispatch_triggers` finds only `scripts/ci-capacity.py` and one name registry
(`scripts/check-fixture-variation.py:508-511`). No push is refused by it and no query reads it.

It is a **drift detector**. The gate's rule assumes that a pull-request event starts a `CI` run and that no
manual start exists. The spec says the workflows carry no `types:` line today and that "a self-test fails if a
workflow gains a `types:` line the gate does not know" (spec line 486). So:

| Direction | What happens | Cost |
|---|---|---|
| **A miss** (a real filter or dispatch trigger, the scan returns `[]`) | the self-test stays green while the gate's rule is no longer true of the workflows | **unsafe**: nothing ever says so |
| **A false report** (no filter, the scan returns a line) | one red case in `--self-test`, naming the line, on the pull request that edited the workflow | the author rewrites that `on:` block in block form, or adds the form to the reader with a case |

The false report lands on a workflow edit and nowhere else, because the scan reads three files that change
rarely. **MEASURED:** 105 commits in this branch's history touch `.github/workflows`, giving 108 distinct
workflow file versions; the prototype below reads 108 of 108 with no unread line. That is this repository's
own history. It bounds nothing about a workflow copied in from elsewhere.

## The class

**A reader that decides "no filter here" by failing to find one, over a grammar it reads by hand. Every
YAML form it has not met is a silent `[]`.**

- Round 1's fold made the scan see inline flow maps and quoted keys, by searching for `types` anywhere on
  the line after the `pull_request` key.
- Round 2 (R2-CX-M1) showed that reads a sibling trigger's `types`. The fold added `_flow_value`: end the
  value at a comma or closing bracket at depth 0, skip quoted strings.
- Round 3 showed `_flow_value` is a partial flow parser: an escaped quote (L1), an apostrophe in a plain
  scalar (L2), mismatched brackets (L3), and two new lines no case pins (L4).

Each fix was right about its input. Each widened a hand-written YAML flow parser, and the next input was
the next piece of YAML it did not implement.

**The class is wider than the four findings.** Fifteen inputs written for this review return `[]` from
`pull_request_types` as built, where the wanted answer is a report. Ten carry a real `types` filter under
`pull_request`, confirmed valid by an independent parser (Ruby's Psych; PyYAML is not installed): R3-CL-L1,
R3-CL-L2, the ` #` inside quotes, and seven new ones. The seven:

| Input | Why the built scan misses it |
|---|---|
| `pull_request:` then `{types: [opened]}` on the NEXT line | `_TYPES_KEY` wants the line to start with `types` |
| the key written `"pull\x5frequest"` | `_PR_KEY` matches the letters, not the escaped spelling |
| `pull_request: *pr`, the filter held by an anchor elsewhere | the value is an alias |
| `? on` on one line, `: {pull_request: {types: …}}` on the next | no `on:` line is found, so nothing is scanned |
| the whole document as one flow map, `{on: {pull_request: …}}` | the same |
| a quoted string under `push` that continues at column 0 (`branches: ["a` / `b"]`), filter after it | the column-0 line ends the `on:` block early |
| the same with a flow list (`branches: [a,` / `b]`) | the same |

The other five are forms a parser refuses or a later duplicate `on` key (R3-CL-L3, a tab indent, no `on:`
at all, a column-0 continuation that reads as a key, a later `? on`). `dispatch_triggers` has the class as
well: 4 of 10 inputs tried (an escaped key, a ` #` inside quotes, `? on`, no `on:`) return no report where
one is wanted.

**Can a redesign remove it?** Yes. Not one of those inputs needs the reader to understand it. Each only needs
the reader to notice that it did not. That is the test in `docs/review-method.md` (*Can a redesign remove
it?*), and it is the answer this repository already wrote down: `CONTEXT.md` defines **Structural line**
("the terminating move is therefore not a wider pattern but a soundness check: refuse what cannot be
classified") and **Soundness check** ("a hand-rolled parser CANNOT be made correct. It CAN be made unable to
be silently wrong"). The 2026-09-21 review of the workflow readers
(`docs/reviews/architecture-review-2026-09-21-workflow-readers.md`) found three guards had each built that
distinction privately. This is the fourth.

**Does the same-day `classifier` verdict apply?** The mechanism is the same (a positive reader over an open
set, the gap on the unsafe side) and so is the move (invert). One difference matters and makes this case
cheaper: the classifier reads commands a person types all day, so its false refusals had to be measured
over 40,012 commands and bought down with a list of proofs. This scan reads three files. It needs no proof
list at all: the block form is the only form the repository has ever used.

## The candidates

| Candidate | Price | Verdict |
|---|---|---|
| Patch L1 to L4 as round 3 proposes (a bracket stack, `\` in a double-quoted string, quotes only at a scalar's start) | a fourth widening of the same parser. The seven inputs above stay missed; five of them are not flow-value defects at all | **Rejected** |
| Go back to round 1's rule (`types` anywhere after the key on its line) | over-reports the sibling filter with no label, which is R2-CX-M1 again, and still misses the next-line map, the escaped key, the alias, `? on` and the column-0 forms | **Rejected** |
| A real YAML parser | PyYAML is barred (plan, Global Constraints: one stdlib script; Step 1: "PyYAML is not installed"). Writing a complete one is the thrashing path taken to its end | **Rejected** |
| Refuse unmodelled forms as `CannotRun` | the same direction as the chosen one. An exception inside a `case(...)` argument crashes the suite before the case can name the line, where a returned value gives a red case that prints it | **Rejected** in favour of a returned report |
| **Model the block form in closed lines; report every other line as `unread`** | the valid, filter-free forms `on: push`, `on: [push, pull_request]`, a block sequence under `on:` and any flow map are reported until someone rewrites them or adds them. 0 of 108 versions in this repository's history pay it | **Chosen** |

## The redesign

A **closed line** is one whose text cannot open anything a later line would continue: no backslash, no
unpaired quote, no brace, no block indicator, no anchor, alias or tag. The reader accepts a line only when
the WHOLE line matches the grammar below, so a line boundary it reads is a real one. That property is what
the column-0 inputs break in the built scan, and it is why the rule covers every line of the `on:` block and
not only the lines under `pull_request`.

The grammar, as the prototype holds it (the fold may respell it; the accepted set is the contract):

```python
_KEYW = r"[A-Za-z_][A-Za-z_-]*"
_BARE = r"[A-Za-z0-9_.][A-Za-z0-9_./*-]*"
_ITEM = rf"""(?:{_BARE}|'[^'"\\#]*'|"[^'"\\#]*")"""
_LIST = rf"\[\s*{_ITEM}(?:\s*,\s*{_ITEM})*\s*\]"
_CLOSED = re.compile(rf"^(?P<dash>- +)?(?:(?P<key>{_KEYW}):(?: +(?:{_ITEM}|{_LIST}))?|(?P<item>{_ITEM}))$")
```

A bare item with no dash before it is not accepted. A quoted item holds no quote of either kind, no
backslash and no `#`, so `_code`'s comment split cannot cut inside one that was accepted.

The six rules. Every line that fails one is returned as `unread`; nothing is skipped in silence.

1. **Before `on:`**, every top-level code line is a bare `key: plain words` line. A string opened there
   could hold a false `on:`.
2. **The `on:` line is exactly `on:`**, bare, at column 0, with no value. No such line: one `unread` entry
   saying so. A workflow always has one.
3. **Every code line of its block is a closed line**, at any depth, under every event. A tab in the
   indentation is unread.
4. **The lines at the block's first indent are the events**, each exactly `name:` with no value. A line
   indented less than that is unread.
5. **After the block**, a top-level code line that is not a bare key, or that is `on` again, is unread.
6. **Under the event `pull_request`**, the lines at its first descendant's indent are its keys. One with a
   dash, or indented less than the first, is unread. One whose key is `types` is the filter. Deeper lines
   are values and are not read. `dispatch_triggers` reports the event named `workflow_dispatch`.

**What each scan returns.** `pull_request_types`: the filter line as today (`types: [opened]`), plus one
`unread: <line>` per unread line. `dispatch_triggers`: `workflow_dispatch:` as today, plus the same unread
entries. The two kinds must be tellable apart in the output, because a reader told "a types filter" about
`on: push` is misled. The signatures and names do not change.

**The files.** The self-test loop enumerates `.github/workflows/*.yml` and `*.yaml` and asserts the list is
not empty. Today a fourth workflow file is never read, which is the same silent miss one level up.

## The cases that must hold

`report` means a non-empty answer. `unread only` means every entry starts `unread:`.

| Input | Built at `167e9865` | After |
|---|---|---|
| The repository's `ci.yml`, `schema-gates.yml`, `strace-measure.yml` | `[]` | `[]` from both scans' unread half; `dispatch_triggers(ci.yml)` is `[]` |
| Each of the three with `types: [opened]` injected under its `pull_request:` | `["types: [opened]"]` | the same, and nothing unread |
| Plan row 11's fixture (`types: [ready_for_review]` under `pull_request`, a `types: x` under `jobs`) | reported | the filter line, nothing unread |
| `types:` under `jobs` only; under a sibling `issues:`; under `pull_request_target:` | `[]` | `[]` |
| `paths:` items `src/types/**` and `- types: x` under `pull_request`; `branches: [types]` | `[]` | `[]` |
| Round 1: `pull_request: {types: [opened]}`; `on: {pull_request: {types: [opened]}}`; a `"pull_request"` key; a `'pull_request'` key | reported | report (unread) |
| **R2-CX-M1:** `on: {pull_request: {}, issues: {types: [opened]}}` | `[]` | **unread only** (the price) |
| Round 2: a filtered flow `pull_request` before a filtered sibling; `["a}b"]` then `types` | reported | report (unread) |
| **R3-CL-L1:** `on: {pull_request: {branches: ["a\"}}, x"], types: [opened]}}` | `[]` | report |
| **R3-CL-L2:** `on: {pull_request: {branches: [x'y, [z'], q], types: [opened]}}` | `[]` | report |
| **R3-CL-L3:** `on: {pull_request: {branches: a]}, issues: {types: [x]}}` | `[]` | report |
| **R3-CL-L4** inputs: `["a"]` then a sibling filter; `['a}']` then a sibling filter | `[]` | unread only |
| Round 3's note: `["a #b"]` then `types` | `[]` | report |
| The seven new misses in *The class*, plus a tab indent, no `on:`, a later `? on` | `[]` | report |
| A quoted `"types"` key; `types :` with a space before the colon | reported | report (unread) |
| `on: push`; `on: [push, pull_request]`; `on:` then `- push` | `[]` | **unread only** (the price, pinned so a change in it shows as a red case) |
| Plan row 12's fixture; `ci.yml` with `workflow_dispatch:` injected | reported | `["workflow_dispatch:"]` |
| `workflow_dispatch` only in a comment; only under `jobs` | `[]` | `[]` |
| `"workflow\x5fdispatch":` under `on:`; `on: [push, workflow_dispatch]` | `[]`; reported | report; report |

**Mutations.** The two manifest entries anchored in the deleted code (`scripts/mutations/ci-capacity.json`,
the `_PR_KEY.search` and `_flow_value` anchors) go with it. Each of the six rules gets an entry that names
its case, and each alternative of the grammar gets one that loosens it and is killed by an `unread` case.
The pin in `expected_mutations.py` and the self-test count in the docstring move with them.

## Evidence

All from scratch scripts run during this review against the worktree at `167e9865`. Nothing was built.

- **Prototype of the closed-line reader** (it is NOT the built code): 43 `pull_request_types` inputs, the 3
  real files with and without an injected filter, and 10 `dispatch_triggers` inputs. 0 mismatches against
  the wanted answers in the table above.
- **The built scan on the same inputs:** 15 of the 43 return `[]` where a report is wanted; 4 of the 10
  dispatch inputs do.
- **Independent parse:** 13 inputs given to Ruby 2.6's Psych. Ten parse with `pull_request.types ==
  ["opened"]` or the dispatch key present; three are refused (a column-0 plain-scalar continuation, a tab
  indent, a child shallower than the first). Psych is libyaml. GitHub's own parser was not consulted.
- **The price, MEASURED:** 108 of 108 workflow file versions in this branch's history read with no unread
  line (105 commits).
- **The built suite:** `python3 scripts/ci-capacity.py --self-test` is 148 of 148, rc 0, at `167e9865`.
- **NOT measured:** the mutation sweep (no code changed); what GitHub does with a duplicate `on` key or a
  column-0 continuation; any workflow outside this repository.

## What the redesign does not remove

- **The grammar is a positive list again, a short one.** A line that matches it and means something else in
  YAML is a miss. It is one expression of four alternatives, each with a case and a mutation.
- **Only `types` and `workflow_dispatch` are looked for.** A `branches:` or `paths:` filter also means some
  pull-request event starts no run. The gate's rule handles that elsewhere or not at all; this scan says
  nothing about it.
- **A filter GitHub applies from outside the file** (a ruleset, a disabled workflow) is not text.
- **The other text readers in this script** (`_shards`, `_job_block`, `ci_schedule_parallel`,
  `scripts/ci-capacity.py:598-653`) are not in this component. They read counts that the table must equal,
  so a misread shows as a drift line. They were not examined here.

## For the coordinator to file

Not folded here, and not a finding against this subject: **four guards now read workflow text with a private
reader** (`check-python-pin.py`, `check-merge-ready.py`, `check-ratchet-contract.py`, and this one). The
2026-09-21 review counted three and named the missing shared primitive. A backlog row and a roadmap line are
owed in the same turn that this verdict is folded.

## What was decided this milestone and not written down

- **The direction.** Round 1's docstring said over-reporting only turns a case red. Round 2 graded an
  over-report Medium and the fold traded it for misses. Nobody wrote which direction is the unsafe one.
  It is written now: a miss is unsafe, a false report is the price.
- **The scan has one consumer, the self-test.** The docstring half-says it ("the case wants the repository's
  files to report none"). It should say that nothing at run time reads the scan.
- **Workflow `on:` blocks are written in block form with one-line values.** This becomes a rule the reader
  enforces. It belongs in the reader's docstring and in the `unread` text a person will meet.
- **Round 3's brief accepted a gap** (a flow map whose `types` sits on a different line from its
  `pull_request` key) without recording it anywhere but the brief. The redesign closes it.
- **"The repository's own three workflow files"** (plan row 11) was built as three typed names. The row is
  about the repository's workflows, however many there are.

## The REDESIGN bet, and the stop condition

**The bet:** the next review round finds no workflow text, valid for an independent YAML parser, that
carries a `types` key under `on.pull_request` or a `workflow_dispatch` event and for which the scan returns
`[]`.

**It FAILS if** a later round shows such a text, outside the bounds stated above. A false report is not a
failure of the bet: it is the stated price. **Stop condition:** if a miss arrives through the closed-line
grammar twice, the grammar is the wrong tool. Pin each workflow's `on:` block as literal expected text in
the self-test, so that any edit to it is a red case a person reads.

## Out of scope

The spec, the ADRs, the plan's other tasks, the table and shard readers, Task 2's code, and the three other
workflow-reading guards.
