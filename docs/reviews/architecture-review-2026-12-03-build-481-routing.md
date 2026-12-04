# Architecture review (Phase 6) — the mutation early stop's `routing` component (backlog #481)

Convened 2026-12-03 because `scripts/check-review-decision.py` reports THRASHING on the component `routing` of
the subject `build-481`: a fix-induced finding in round 3 (M1) and again in round 4 (L1, L2). Subject:
`scripts/check-plan-code.py` at `3448b567` — `stop_routing`, `_alias_problem`, `STOP_NAMES`, `stop_aliases`,
`exit_path_lines` (design D7 of `docs/superpowers/plans/2026-12-03-mutation-early-stop.md`). The ADRs are not
reopened. The plan's earlier Phase 6 (`architecture-review-2026-12-03-plan-481-stop-probe.md`) is used as
evidence: it moved the stop from the environment to an argument, and its "not removed" list already said the
suite body can now read the stop.

## Verdict — CHANGE THE POLARITY: an edit may be stopped only when it BRINGS IN no identifier

1. **It is thrashing, and the cause is one design choice, not four bugs.** Routing was a list of spellings that
   send an edit to a FULL run. A list over arbitrary Python text is never complete, and every miss fails toward
   a WRONG VERDICT (a false KILLED). Four rounds each added a spelling; each next round found another.
2. **One rule removes the class "the edit introduces a capability nobody listed".** Rule 4 of `stop_routing`,
   built in this commit: an entry is routed FULL when any of its edits brings in an identifier that the text it
   replaces does not hold (`new_names`). It lists nothing. A miss now costs a full run, never a verdict.
3. **The price, MEASURED on the six planned adopters (1,458 manifest entries, 2026-12-03, this commit's
   `stop_routing`): eligible for a stopped run falls from 1,419 (97.3%) to 1,132 (77.6%).** In ESTIMATED sweep
   seconds, using the plan's inferred price and stop position per guard, the saving falls from 67.9% to 53.8%
   of the six guards' full price.
4. **It closes round 1 H1, round 3 M2, round 3 L1 and round 4 L2 by construction** for edits that bring the
   name in, and turns two limits that were pinned as NOT routed (`_h(st)`, `vars(st)[...]`) into routed.
   Round 4 L1 is a different rule (what an opted-in SOURCE may reach on `suite_stop`); it gets the same
   polarity: an allow-list, `STOP_CALLS`. Round 3 M1 was an over-refusal already repaired; its case still holds.
5. **One residual is NOT closed, and no static rule closes it:** an edit that brings nothing in and re-uses a
   name already at its site that carries the stop (a local, a parameter, a helper already called there). A case
   pins it. The construction that removes it is a stop the suite cannot see (out of process). That is a
   redesign of built Tasks 1 and 2, so it is proposed as backlog text and not built.
6. **Candidates (a) and (b) are rejected on measurement**, below.

## The class

> Routing decides "can this edit observe the stop, or end the process after it?" by asking whether its TEXT
> spells a listed name. The set of spellings is open, and an unlisted one is judged by the stopped run.

| Round | Finding | The spelling it found | The fix, and what it left |
|---|---|---|---|
| r1 H1 | `os.execv` after the want: KILLED stopped, SURVIVED full | a process-ending name not in the list | added `exec`, `kill`, `abort`, ...; any other ender is still unlisted |
| r1 M2 | `len(sys.argv) > 2` | the stop read from argv | added `argv`; left every alias of it |
| r1 L2 | exit path reached through an alias | `import suite_stop as m`, `f = _self_test` | `_alias_problem` refuses the source |
| r3 M1 (fix-induced) | 4 of 6 adopters CANNOT RUN | the refusal matched the adopters' own `a.self_test` | allowed a truth test and an alias read |
| r3 M2 | `st.wants` | the stop read from the state object | renamed `_stop_*`, added `_stop_` |
| r3 L1 | `ARGS = sys.argv` | a module-level alias | `stop_aliases`; a function-local alias pinned as a limit |
| r4 L1 (fix-induced) | `ss._collect(...)` accepted | r3's alias allowance admits a helper call | filed (backlog #808) |
| r4 L2 (fix-induced) | `st.__dict__.values()` | r3's `_stop_` rule needs the word spelled | filed (backlog #808) |

Two different threats were being handled as one. **Reading the stop** (argv, the state object, introspection)
makes a mutant behave differently only when stopped. **Ending or changing the run after the stop** (exec, exit,
a redirected stdout) is inherent to stopping early: the plan accepts it for authored edits and names the
nightly FULL sweep as the backstop. Both were fenced by the same list, so neither fence could be finished.

## The candidates

| | Rule | Eligible (MEASURED, 1,458 entries) | r1 H1 | r3 M1 | r4 L1 | r4 L2 | Verdict |
|---|---|---|---|---|---|---|---|
| today | list of spellings + place + module alias | 1,419 = 97.3% | listed names only | repaired | open | open | the thrashing design |
| (a) literal | only edits inside the suite or case body | 13 = 0.9% | no | n/a | no | **no** | rejected |
| (a) functions | function bodies; module level routed | 1,311 = 89.9% | no | n/a | no | no | rejected |
| (a) + taint | (a), and route a function whose text spells a member | 892 = 61.2% | partly | n/a | no | no | rejected |
| (b) confirm | accept a stop only if an out-of-process stop agrees | 1,419 run twice to the want | no | n/a | n/a | **yes, any spelling** | too large; proposed |
| **(c) built** | **today's rules + no identifier brought in** | **1,132 = 77.6%** | **yes** | holds | **yes (`STOP_CALLS`)** | **yes** | **built** |
| (c) strings apart | as (c), words in strings and comments ignored | 1,179 = 80.9% | yes | | | yes | not built: a name can be built from a string |
| (c) + pure builtins | as (c), 24 builtins and the exception classes allowed | 1,191 = 81.7% | yes | | | yes | not built: a second list |

**(a) Where the edit lands.** Place does not constrain what the replacement text DOES. Round 4 L2's attack is
inside a case body, the most "eligible" place there is, so the literal form closes nothing and keeps 0.9% of the
feature (13 of 1,458 entries lie in a suite body; 1,243 lie in ordinary functions, which is where a mutation of
a guard belongs). The function form keeps 89.9% and closes nothing either. Adding a taint ("route any function
whose text spells a member") costs 36 points for a partial answer, because `main` and the dispatch spell `argv`
and `sys.exit` in every guard.

**(b) An empirical check.** The only construction that closes "reads the stop" for every spelling is a stop the
suite is never told about: no argument, no state, the harness ends the child when the wanted `[FAIL]` lines have
arrived. As a CONFIRMATION of today's stop it runs the part before the want twice. ESTIMATE, from the plan's
inferred stop position f per guard, the saving per eligible mutation falls from 1 − f to 1 − 2f:
`check-plan-code` 62% → 23%, `explainer-serve` 64% → 28%, `check-merge-ready` 71% → 42%, `check-shipping-sets`
82% → 65%, `check-usage-pace` 84% → 67%, `check-main-drivable` 93% → 86%. As a REPLACEMENT it costs nothing
extra per run, but it replaces `suite_stop`'s exit hook, rc 5, the nonce and both probes with a reader of an
unbuffered child stream and a process-group kill. That is Tasks 1 and 2 again. It also does not close the
process-ending threat. Proposed as backlog text.

**(c) An allow-list of edit shapes.** The shape that needs no list: *the edit re-arranges what is already at
its site*. Numbers, operators, keywords, deletions and the names the find text holds are allowed; any other
identifier routes the entry FULL. `new_names` reads the RAW text (a word in a string counts, because
`getattr(x, "_st" + "op_wants")` builds a name from one) and widens the find text to whole words on both
sides (an edit that deletes the text between `_ex` and `it` brings in `_exit`).

## Evidence

All counts are MEASURED on 2026-12-03 over `scripts/mutations/{explainer-serve,check-plan-code,
check-merge-ready,check-shipping-sets,check-usage-pace,check-main-drivable}.json` against the six scripts,
with `stop_routing` imported from `scripts/check-plan-code.py`. No adopter has opted in yet, so "eligible"
means "`stop_routing` returns None", which is the upper bound a later opt-in can reach.

| Guard | Entries | Before | Built |
|---|---|---|---|
| `explainer-serve` | 186 | 181 (97.3%) | 141 (75.8%) |
| `check-plan-code` | 400 | 391 (97.8%) | 319 (79.8%) |
| `check-merge-ready` | 212 | 207 (97.6%) | 167 (78.8%) |
| `check-shipping-sets` | 229 | 218 (95.2%) | 180 (78.6%) |
| `check-usage-pace` | 223 | 223 (100.0%) | 166 (74.4%) |
| `check-main-drivable` | 208 | 199 (95.7%) | 159 (76.4%) |
| **all six** | **1,458** | **1,419 (97.3%)** | **1,132 (77.6%)** |

Of the 326 routed entries, 39 are routed by name and 287 by new name; none by place or alias in today's
sources. The identifiers that cost the most are harmless ones (`set` 23 entries, `isinstance` 9, `list` 8,
exception classes, words inside message strings). That is the price of not keeping a list of harmless names.

ESTIMATED sweep seconds (the plan's inferred price per mutation and stop position, not re-measured here): the
six guards cost 35,281 s full; early stop saves 23,956 s (67.9%) under the old rule and 18,997 s (53.8%) under
the built one.

Mutants applied by hand, each on a scratch worktree outside the repository, each RED through the case named
(26 of 26): the 16 manifest entries of `scripts/mutations/check-plan-code.json` that anchor in the routing
region, and 10 new ones (rule 4 removed; keywords counted; no widening left; no widening right; later edits
read in the clean text; any helper callable; a listed call need not be a call; classes and constants refused;
`STOP_CALLS` loses `stop_arg`; a digit starts an identifier).

Not done test-first in the strict order: the new cases and the rule were written in one step. Each new case was
then seen red under the mutant that removes the code it guards.

## What the built rule does not remove

- **A stop read through a name already at the edit's site.** `n = len(st._stop_left)` above the edit, then
  `n >= 0` → `n > 0`: nothing is brought in and no member is spelled. Pinned by a case as NOT routed. For an
  authored manifest edit this needs a clean guard that already reads the stop into a local, which no adopter
  does and Tasks 3–8's inventory step would see.
- **An existing clean path that ends the process, made reachable.** A flipped condition above a clean
  `sys.exit` spells no member in the edit. This is the plan's accepted class (its threat-model table, row 2):
  the nightly FULL sweep answers it.
- **`/proc/self/cmdline`-style reads need `open`,** which rule 4 routes unless `open` is already in the find
  text; then it is the first bullet.

## What was decided in this component and is not written down

1. **The polarity.** Nobody chose "a list of bad names, failing toward a verdict"; it arrived with D7's first
   draft. It is now chosen and stated in `stop_routing`'s docstring: rule 4 is the fence, rules 1–3 cover the
   names already there.
2. **The threat model is authored edits, yet reviewers attacked it as an adversary would** — and the code
   answered each time. The plan says "not written to defeat the harness"; the review prompts did not. A round
   prompt for this component should say which finding class is in scope: a spelling the rule misses that a
   manifest author would plausibly write.
3. **Reading the stop and ending the process are two threats with two backstops.** Only the second has the
   nightly FULL sweep behind it; a mutant that reads the stop is KILLED in the sweep's stopped run as well. The
   plan's table lists them in one row.
4. **`suite_stop.State`'s docstring promised "never judged stopped".** Corrected in this commit to what the
   rule does.
5. **The eligible share is the feature's speed win, and nothing measured it.** The plan's saving table assumes
   every entry is stopped. Tasks 3–8 should record the routed share per adopter.

## The bet, and the stop condition

REDESIGN bet: after this change, a review round finds **no** edit that brings in an identifier and is judged by
a stopped run. If one is found, rule 4 is broken and is fixed where it is. If a round finds another instance of
the pinned residual (no identifier brought in), **it is not patched**: a third list would restart the loop. It
goes to the out-of-process stop's backlog row as evidence. If that row is ever built, rules 1–4 can be deleted.

## Out of scope

- The out-of-process stop (candidate (b) as a replacement): proposed backlog text, in the landing file.
- Winning back eligibility by ignoring strings (80.9%) or allowing pure builtins (81.7%; both together 85.0%):
  measured, not built. Each trades the "no list" property for 3 to 7 points.
- The manifest entries for the 10 new mutants and the sweep-growth line: proposed in the landing file; this
  review edits no manifest.
- Backlog #808's r4 L1 and L2 text: both are closed by this commit; the amendment is proposed, not made.
