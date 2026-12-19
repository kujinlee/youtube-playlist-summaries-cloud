# Architecture review (Phase 6) — who reads a workflow to say "CI still runs this step" (branch `explain-w2-s1`, component `ci-pin`)

Convened 2026-12-18 by round 3 of `explain-w2-s1`
(`docs/reviews/coordinator/explain-w2-s1-r3-coordinator.md`): rounds 2 and 3 each carry findings caused by the
fold before them, in the component `ci-pin`. Subject: `PIN_FORM`, `BLOCK_KEY`, `step_runs` and `pin_red`, written
twice with identical text, in `scripts/check-explain-waves.py:1494-1527` and `scripts/check-spend-log.py:121-153`
at `d134ea169`. They answer one question for three self-test cases (W-2 in the spend-log guard; W-3 and W-4 in the
waves guard): *does `.github/workflows/ci.yml` still run the step `<cmd>`?* Nothing was implemented here: this
document names the change, and a fold makes it. No ADR is reopened. Of the 17 files in `docs/adr/`, a search for
workflow, YAML or dependency wording matches four (ADR-0005, ADR-0007, ADR-0008, ADR-0014) and none decides how a
workflow is read; I searched them and did not read them whole. `CONTEXT.md` was searched for "stdlib-only" only.

`python3 scripts/check-review-decision.py` at this head, run for this review, could not answer:

```
CANNOT RUN — a round document for 'explain-w2-s1' cannot be read: finding 'CL1' has disposition='deferred', not one of ['declined', 'filed', 'fixed', 'refuted']
```

Treat the ranker as NOT RUN. The r3 coordinator's statement that `ci-pin` and `wave-arg` tie at two appearances
is that document's claim and is not reproduced here. The cause is in that document: its five findings carry
`disposition: deferred`, a word the reader refuses. That is a defect of the round record, listed in the fold's
scope below. The arming condition does not depend on the ranker: it is read from the round documents, in Question 1.

## Verdict

| Component | Verdict | One-line reason |
|---|---|---|
| `ci-pin` | **THRASHING** | r2's finding was caused by r1's fold (the reader was introduced there), r3's CL1 and CL2 by r2's fold (the block-scalar skip), and CL3 is the same root reached by the same search |
| `wave-arg` | **prose floor** | the one real defect (r2 XM1) was fixed in r2; r3 probed every edge and each held; what is left is two Info lines about a docstring and an echo |

**Root cause of the thrash.** The pin is a *seventh* hand-written reader of GitHub workflow text in this
repository, and it was written from nothing, twice. Each round taught it one more YAML form, and each lesson was
one this repository had already paid for and pinned in `scripts/check-python-pin.py` (its `_structural`,
`_BLOCK_SCALAR`, `unreadable_scalar_openers`, `unreadable_jobs`, `job_blocks`, `_steps`). That file's own
comments record the conclusion the pin then re-derived by rounds: a hand-rolled reader cannot be made correct, it
can be made unable to be silently wrong, by refusing what it cannot read (`scripts/check-merge-ready.py:145`
states the same). The pin's docstring claims exactly that property ("fails CLOSED") and does not have it: nine
inputs measured below make it fail open.

**Recommendation: redesign B — the pin asks the one existing reader, scoped to the `verify` job, and refuses what
that reader refuses.** Both copies of `BLOCK_KEY` and `step_runs` are deleted. It removes every measured false
green, was prototyped and run, and its retreat is pre-agreed below.

## Question 1 — thrashing or prose floor, finding by finding

| Finding | Round | Caused by | Evidence | Verdict |
|---|---|---|---|---|
| XL1 — the pins reject valid syntax (a trailing comment, a quoted value, `run: \|`) | r2, Codex | **r1's fold** `c858b23ba`, which introduced the line reader to answer r1's "a comment is read as a step" | `docs/reviews/codex/explain-w2-s1-r2-codex.md`; the reader does not exist before `c858b23ba` | thrashing |
| CL1 — a block-scalar header with trailing spaces misplaces the block, so a line inside it reads as a step: a FALSE GREEN | r3, Claude | **r2's fold** `fe88367f6`: `block = len(line) - len(s)` counts trailing spaces because `s` is stripped on both sides | `docs/reviews/claude/explain-w2-s1-r3-claude.md` L1; reproduced here on the real `ci.yml` (table in Question 3) | thrashing |
| CL2 — five hand mutations of the block-scalar recognizer survive (four reopen a false green) | r3, Claude | **r2's fold** `fe88367f6`: the recognizer was added with one case | same document, L2 | thrashing (an instrument gap in fold-added code) |
| CL3 — `- \|`, `run: &a \|`, `run: !!str \|`, a quoted key holding a colon, a multi-line quoted value: each a false green | r3, Claude | not the fold: reachable at `c858b23ba` too | same document, L3; all reproduced here | **same class**, pre-existing — it does not arm the trigger, and a redesign must remove it or it is not a redesign |
| r2 XM1 — a 5,000-digit `--wave` reaches `int()` | r2, Codex | r1's fold | fixed in `fe88367f6`; re-run here: rc 2, a 5,039-byte message, no traceback | `wave-arg`, closed |
| r3 CI1, CI2 — the `DRIVE` docstring omits `--wave N`; a long `--wave` is echoed whole | r3, Claude | r2's fold (Info) | re-run here: `''`, `+1`, `'1 '`, an Arabic-Indic digit, `00`, `01x` each rc 2 | `wave-arg`, prose floor |

Two consecutive rounds (r2, r3) carry fold-caused findings in one component. The arming condition in
`docs/review-method.md` (*The arming condition — full account*) is met for `ci-pin` and not for `wave-arg`.

**Is `ci-pin` a prose floor instead?** No, by the method's own test, *can a redesign remove it?* A prose floor is
wording that a reviewer can always improve. These findings are inputs with a wrong answer, and Question 3 shows a
different owner of the reading gives the right answer on every one of them.

## Question 2 — can a redesign remove the class?

### What is already true and not used

- `scripts/check-python-pin.py` already reads a workflow into jobs and steps, and already **refuses** the block
  scalar shapes it cannot place (`unreadable_scalar_openers`, `unreadable_jobs`). Its self-test is 111/111 at
  this head (run here).
- `scripts/gates-for-pr.py` already loads that reader (`_pin()`), already names the job (`CI_JOB = "verify"`) and
  already turns a step into its keys (`step_keys`). `ci_gates` is the same question the pin asks, for a different
  caller.
- Backlog #155 (open) already asks for the structural reader to be one module, `scripts/workflow_structure.py`.
  It is not built. This review does not build it; it stops a seventh copy from growing instead.
- The other readers: `scripts/check-merge-ready.py`, `scripts/compaction-state.py:1015`,
  `scripts/check-plan-code.py` (`_step_items`), `scripts/ci-capacity.py:700`. Each says in a comment that it is a
  line scan because no YAML parser is installed.

### Shape A — a real YAML parse — rejected

| Question | Answer, and how it was established |
|---|---|
| Is PyYAML available? | **No.** `python3 -c "import yaml"` → `ModuleNotFoundError` (measured). CI installs no Python packages for these steps |
| Is js-yaml available? | Present, **undeclared**: `node_modules/js-yaml` 3.14.2 is a transitive dependency (`package-lock.json`, `"js-yaml": "^3.13.1"` under another package), not in `package.json` |
| Could the pin shell out to `node`? | In the `verify` job yes: `setup-node` and `npm ci` run before the pinned steps (measured by reading `ci.yml`). In the mutation sweep the harness stages an allow-list (`HARNESS_TREE` in `scripts/check-plan-code.py`), and js-yaml with its two dependencies is not on it |
| Cost | declare js-yaml in `package.json` (a dependency manifest: a change there selects the WHOLE mutation sweep), stage it in `HARNESS_TREE`, add a `CANNOT RUN` path for a missing `node`, and add a process spawn to three self-test cases |
| Does it remove the class? | Yes, entirely — it was this review's oracle |

Rejected on blast radius, not on merit: three Low-severity pins do not justify a new declared runtime dependency
and a staging change in the mutation harness. It is the right answer to backlog #155 if that row is ever worked
with a parser, and this review's oracle script shows it is about twenty lines.

### Shape C — narrow the claim in prose only — rejected as the fix, kept as the RETREAT

Change the two docstrings to list the forms that fail open, change no code. It removes nothing: the nine false
greens measured below ship. It is honest, cheap and reversible, which makes it the right place to fall back to.

### Shape D — patch CL1 with `rstrip()` and add a case and a mutation per form — rejected

This is what the r3 reviewer proposed, and it is the fourth step of the chain the trigger exists to stop. It also
writes into two files a third and fourth copy of knowledge `check-python-pin.py` already holds.

### Shape B — the pin asks the one existing reader — recommended

A function `job_step_runs(workflow, job=CI_JOB)` in `scripts/gates-for-pr.py`, built only from parts that exist:
refuse if `unreadable_scalar_openers` or `unreadable_jobs` reports anything, refuse if the job is absent, then
return the single-line `run:` value of each step of that job (`_steps` over `job_blocks`, then `step_keys`),
dropping a value that opens with `|`, `>`, `&` or `!`. A refusal is an exception, `UnreadableWorkflow`. In both
guards `pin_red` keeps its name and its red message, loads `gates-for-pr.py`, and returns a `CANNOT READ the
workflow` red on a refusal.

What changes in the claim, on purpose:

| | Today | With B |
|---|---|---|
| Which steps count | any `- run:`-shaped line anywhere in the file | steps of the **`verify`** job |
| A shape the reader cannot place | read anyway (fails open) | **refused**, and the case is red |
| Where YAML knowledge lives | two new copies | the one reader, which has a self-test of its own |

## Question 3 — the prototype, run

All of it is outside the repository, in
`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/p6-cipin/`: `truth.js` (a js-yaml parse, the
oracle), `proto.py`, `adversarial.py`, `quoted.py`, `real_ci.py`, `flow.py`, and `tree/` (a `git archive` copy of
`d134ea169` with B applied). The worktree stayed clean throughout.

**The three real workflows — single-line `run:` steps per job, B against the oracle.**

| Workflow | Job | Oracle | B |
|---|---|---|---|
| `ci.yml` | `verify` | 133 | 133, the same list |
| `ci.yml` | `mutation-sweep` | 3 | 3 |
| `ci.yml` | `mutation-sweep-complete` | 1 | 1 |
| `schema-gates.yml` | `schema-gates` | 5 | 5 |
| `schema-gates.yml` | `prod-drift` | 3 | 3 |
| `strace-measure.yml` | its one job | 5 | 5 |

**27 synthetic workflows (`adversarial.py`).**

| | Today's `step_runs` | B |
|---|---|---|
| False green (the oracle says the step does not run; the pin is green) | **9** | **0** |
| False red (the step runs; the pin is red) | 3 | 3 — the same three forms: a trailing comment, a flow-style step, a quoted value |
| Refused | 0 | 4 — `- \|`, an explicit `?` key, a bare `\|` on the next line, a second document |

The nine: CL1; CL3's `- |`, `&a |`, `!!str |` and quoted key; an explicit key; a bare indicator; **the step
sitting in another job**; and **`- run:` under `strategy.matrix.include`**. The last two were reported by no
round. Every CL2 form (`|-`, `>+`, `|2`, `>`, a blank line in the block, `| # note`) is red in both.

**The real `ci.yml` (1,911 lines) with the spend-log step rewritten ten ways that stop it running (`real_ci.py`).**
Today: green on 8 of 10. B: red on 8, refused on 1 (`- |`), **green on 1** — the residual below.

**The residual, measured rather than assumed (`quoted.py`, `flow.py`).** A value that spans lines without a block
indicator hides a `run:` line from any line scan. Today's reader is fooled wherever the continuation sits: 14 of
14 valid inputs, columns 0 to 12. B is fooled only when the continuation sits at the step's own key column: 2 of
14. That is not one form but a family, and `flow.py` enumerates seven members (a double-quoted or single-quoted
value over three lines, on the dash line, after an anchor, as a list item, a flow mapping, a flow sequence): B is
a false green on all seven.

One refusal closes the family: *a structural line whose value opens a quoted scalar or a flow collection and does
not close it on that line is unreadable.* Prototyped in `flow.py`: all seven refused, the control (a one-line
quoted value followed by a real step) still green, and it fires on **0 of 575** structural lines of the three real
workflows (454 + 69 + 52). **The fold includes this refusal**, inside `job_step_runs`. It was run as a standalone
filter in `flow.py`, not inside the two suites.

**The suites, in the scratch tree with B applied (without the open-value refusal).** `check-spend-log.py
--self-test` 40/41 and `check-explain-waves.py --self-test` 184/185 (31.9 s). The one failure in each is the same
fixture, `pin_red("  - run: echo a\n", c)`, a workflow with no job, which B now refuses. Every case that reads
the real `ci.yml` passes unchanged. That one fixture per suite is the whole migration of the cases.

**Cost.** One `pin_red` call on the real `ci.yml`: 1.2 ms today, 12.7 ms with B. Each guard loses 14 lines.

## The fold's scope

1. `scripts/gates-for-pr.py` — add `UnreadableWorkflow` and `job_step_runs`, with the open-value refusal. Cases,
   each on a workflow built in the case: CL1; the four CL3 forms; the step in another job; `- run:` under
   `matrix.include`; each refusal by its message; the seven open-value forms; the three real workflows' counts are
   NOT asserted (they move with every CI edit). `scripts/mutations/gates-for-pr.json` (12 entries today) gains one
   entry per clause of `job_step_runs`.
2. `scripts/check-explain-waves.py` and `scripts/check-spend-log.py` — delete `BLOCK_KEY` and `step_runs`;
   `pin_red(workflow, cmd)` delegates; rewrite the jobless fixture to carry a `verify` job; rewrite `PIN_FORM` and
   the docstrings to state the claim in the table above; update the declared self-test counts wherever
   `scripts/check-selftest-counts.py` reads them.
3. Mutation manifests, a two-file edit each time:
   - `scripts/mutations/check-explain-waves.json` — entry 114 ("a commented-out `run:` line is read as a step") and
     entry 119 ("a line inside a block scalar is read as a step") anchor on lines that are deleted: **drop them**,
     and add two that anchor on the call site ("`pin_red` returns green on a refusal", "`pin_red` ignores the
     job"). Entry 120 (the red message names the form) is **re-anchored**. Entry 115 binds to the W-4 case, not
     the reader: unaffected.
   - `scripts/mutations/check-spend-log.json` — entries 41 and 42 dropped and replaced the same way; entry 43
     re-anchored.
   - then `python3 scripts/check-plan-code.py --anchors .`, the expected-mutation count wherever it is pinned (I
     did not locate that pin), and a row in `scripts/sweep-growth.jsonl`.
4. `scripts/check-shipping-sets.py` and `docs/marketplace/components.json` — two new load edges
   (each guard → `gates-for-pr.py`, which loads `check-python-pin.py`). `components.json:998-1003` records today
   that `gates-for-pr.py` is "loaded only by check-plan-code.py's self-test"; that sentence becomes false and the
   edge pin moves. **INFERRED** that a self-test-only load counts as an edge, from the recorded `fixture_git.py`
   edges; the fold must run the three `check-shipping-sets.py` commands CI runs and read what they say. This is
   the fold's largest unknown: `check-spend-log.py:129` declined a sibling import because it "would be a new load
   edge". Whether either guard is in a shipped subset was **not checked** (neither name appears in
   `components.json` or `shipping-sets.json` by a plain search, which is not the gate's own answer).
5. `docs/reviews/coordinator/explain-w2-s1-r3-coordinator.md` — replace `disposition: deferred` with a word
   `check-review-decision.py` accepts, so the decision reader can run on this subject again.
6. `docs/backlog.md` — one row for CI1 and CI2; one note on backlog #155 that the pin is now a consumer of the
   shared reader and that `job_step_runs` is the function to move.

**FAILS IF**, after the fold: `grep -n "BLOCK_KEY\|def step_runs" scripts/check-explain-waves.py
scripts/check-spend-log.py` prints anything; or any of the ten `real_ci.py` rewrites, or any of the seven
`flow.py` forms, makes a pin green.

## STOP CONDITION — the pre-agreed retreat

The next round is the fourth bug hunt, so the round cap already applies: findings are FILED unless a BLOCKER. On
top of that, **abandon B and fall back to shape C** if that round, or the fold itself, shows any one of:

| # | Observation | Why it ends B |
|---|---|---|
| a | a false green in any pin: a workflow in which the `verify` job does not run the command and the pin is green without a refusal | B's whole claim is "red or refused"; one counterexample means the shared reader is thrashing too, and that is backlog #155's problem, not this branch's |
| b | a finding whose fix needs a pattern or an indent rule over workflow lines added to `check-explain-waves.py` or `check-spend-log.py`, or a **second** new refusal in the shared reader beyond the open-value one named here | that is the chain restarting in a new file |
| c | the fold cannot make the shipping-set and load-edge gates green without widening a shipped subset to include `gates-for-pr.py` and `check-python-pin.py` | the pin is not worth growing what ships |
| d | the fold turns red any suite other than the two guards' own and `gates-for-pr.py`'s | the shared reader has callers B must not disturb |

**The retreat, exactly:** restore the pin code in both guards to `a6b28f494`; change only the two docstrings and
`PIN_FORM` to say the pin *fails open* on the listed forms and counts a step in any job; file CL1, CL2 and CL3 as
one backlog row citing this review and backlog #155; add no reader logic. The pins then stand as what they
measurably are: a guard against deleting or commenting out a step, not against a reshaped workflow.

## Question 4 — what did we decide in this work that is not written down?

1. **Which job must run the command.** The pin never said. Today any job satisfies it, including one that is not
   a required check: a measured false green no round reported. B decides `verify`; the docstring must say so.
2. **"Fails CLOSED" was asserted, never measured.** The r2 fold wrote it into `PIN_FORM` while nine inputs fail
   open.
3. **A new workflow reader is a decision, and it was made by a fold.** r1's finding was "a comment is read as a
   step"; the fold answered with a reader instead of asking who already reads workflows. No rule says "a new
   reader of workflow text needs a reason the existing one cannot serve". Backlog #155 is the place for it.
4. **A step that is present and does not run.** `if: false` or `continue-on-error: true` on the pinned step is
   green today and with B. `compaction-state.py`'s reader refuses such a step; the readers disagree, and nothing
   records which is intended.
5. **`deferred` is not a disposition.** The r3 coordinator needed a word for "held for Phase 6" and the reader has
   none, so the decision reader went dark on the subject at the moment it was needed. Either the word is added to
   the reader or the method says which existing word to use.

## What this review did not do

- It ran **no mutation**. That `check-python-pin.py`'s reader clauses are each mutation-pinned is **not verified**;
  its manifest has 52 entries and I counted, by string match only, one naming the block-scalar clauses.
- It did not check GitHub's own workflow parser against js-yaml. The oracle is js-yaml 3.14.2; where the two
  differ (js-yaml accepts a quoted continuation at column 0), the oracle may be wrong about what CI runs.
- It did not run the open-value refusal inside the suites, the full CI guard set against the prototype, the
  shipping-set gates, or `check-plan-code.py --anchors` on the scratch tree.
- It did not read the ADRs or `CONTEXT.md` whole.
- It did not reproduce the ranker's output (see the top).

## Measured, and inferred

| Statement | Status |
|---|---|
| PyYAML is absent; js-yaml 3.14.2 is present and transitive | measured |
| B equals the oracle on all six jobs of the three workflows | measured |
| 27 synthetic inputs: false greens 9 today, 0 with B; refusals 4; false reds 3 in both | measured |
| Real `ci.yml`, ten rewrites: green on 8 today; with B red 8, refused 1, green 1 | measured |
| The residual is a family of seven; one refusal closes it and fires on 0 of 575 real structural lines | measured, standalone |
| Suites with B: 40/41 and 184/185, one jobless fixture each | measured, without the open-value refusal |
| `check-python-pin.py --self-test` 111/111 at this head | measured |
| `--wave` edges return rc 2 with no traceback | measured |
| The load-edge pin and the shipped subset are affected by B | **inferred** |
| The mutation sweep gets cheaper in the waves guard (two 30 s mutations dropped, two added) | **inferred**, not costed |
| The shared reader's clauses are mutation-pinned | **not verified** |
| GitHub parses these inputs as js-yaml does | **not verified** |
