# Review — explain-wave2-plan-amend1 r1 (claude)

Subject: commit `1a2f5d31e`, the amendment to `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`
(Tasks 5b and 5c, plus the re-measurements in Tasks 6 and 7, and the new subset `explain-wave-2`). Checked against
the spec `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`.

## What was re-run

**MEASURED on the worktree, head `1a2f5d31e`:**
- `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-2`
  printed `3 gaps` (`backlog_status.py`, `check-features.py`, `check-page-links.py`), rc 1.
- `--component-closure … gen-backlog-page --subset explain-wave-1` printed
  `gen-backlog-page: 21 components, 13.25 h next-project, 61.5 h public`.
- `--map` printed `0 gaps`.
- `gen-features-page` gave 21 components / 13.25 h, and `regen-pages` gave 25 / 16.25 h. Both match the
  `closure_rule` lines in `scripts/check-explain-waves.py:597-630`.
- All of these agree with the amendment's MEASURED table.

**SIMULATED independently.** I built a copy at `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/amend1-sim`
with `git archive` and its own `git init`. It never touched the repository. In it I wrote:
- a `backlog_vocab.py` that owns the constants, `PENDING`, `RECORD_PATH`, `ROOT` and the helpers;
- a `backlog_status.py` that from-imports the rest, serves `PENDING`/`RECORD_PATH` through a module `__getattr__`, and reads `_V.RECORD_PATH` at its internal sites;
- the generator and `check-docs.py` switched to the new module;
- the component, the `shipping-sets.json` entry and an inventory row.

Results:
- **Subset closure:** `2 gaps` (`check-features.py`, `check-page-links.py`).
- **`gen-backlog-page`:** `11 components, 6.75 h next-project, 29.25 h public`.
- **`--map`:** `0 gaps`.
- This **reproduces the amendment's Task 5b row**.
- A comment in `backlog_vocab.py` that names `backlog_status.py` adds no edge.
- Wave 1's `closure-generator` (`gen-features-page`) drops to `12 components, 7.75 h`. `closure-runner` (`regen-pages`) rises to `26 components, 16.5 h` because `backlog-vocab` joins. Behaviour 13 already expects both pins to move.
- I did not re-simulate the rows for 5b+5c or 5b+5c+7.

**Suites in the simulation:**

| Suite | Result | Notes |
|---|---|---|
| `check-docs` | 21/21 | |
| `gen-status-ask-page` | 28/28 | |
| `gen-backlog-page` | 284/284 | |
| `goal-tree` | only "share one backlog_status" red | expected by the plan |
| `backlog_status` | 87/91 | the four reds are Finding 1 and case 1.2, which the plan expects |

## Findings

### F1 — MEDIUM: three `backlog_status.py` cases break by construction, and the plan names none of them

**Evidence.** In the simulation, `backlog_status.py --self-test` went red on three cases beyond case 1.2:

- **Case 3.22 (`scripts/backlog_status.py:2402`)**, "the CLI and the page parser share one module object". It got `same module: no` on its second probe. The probe now has to answer about `backlog_vocab` too, or about the right object.
- **Case 3.24 (`:2198-2225`)**, "record is found from the script". It copies ONLY `backlog_status.py` into a temp `scripts/` and imports it. The import now fails, because `backlog_vocab.py` is absent (IndexError in the case).
- **Case 3.30 (`:2294-2329`)**. It copies five scripts into a temp tree and runs `--check`. The child crashes for the same reason.

**What the plan says instead.** Task 5b behaviour 6 says "case 3.24's probe still passes" (plan line 587). Behaviour 12 and FAILS IF (line 627) allow edits only to `goal-tree.py`'s one case. The step list (line 609) names only `goal-tree.py`'s case, and behaviour 11 counts only "cases moved".

**Failure scenario.** A builder follows the plan literally and lands at 87/91. Two things then happen:
- They edit three unlisted cases, which behaviour 11's accounting does not cover.
- Or they read "case 3.24 still passes" as a constraint and contort the design so `backlog_status.py` works without its owner beside it. That contradicts the whole move.

**Fix.** Name 3.22, 3.24 and 3.30 as cases this task edits: add `backlog_vocab.py` to the copied sets, and give 3.22's probe its new subject. Let behaviour 11 count edited cases as well as moved ones.

### F2 — MEDIUM: `backlog_vocab.py` run as `__main__` needs Decision 9's `sys.modules` alias; the plan is silent

**Evidence.** `backlog_status.py:35` does `sys.modules.setdefault("backlog_status", sys.modules[__name__])` for exactly this reason. I probed it in the simulation:
- I ran `backlog_vocab.py` as `__main__` without that alias. A `bound_pending` entered there was NOT visible through `backlog_status.PENDING` (`False`), because `import backlog_status` loads a second `backlog_vocab` object.
- With the alias, it was visible (`True`).

**Why it matters.** W-8 (plan line 172) and behaviour 10 make `backlog_vocab.py --self-test` a suite. Choice 18 and the mutation move put moved cases there.

**Failure scenario.** Behaviours 4 and 5, or any moved case that binds `PENDING` and reads it through an importer, go red in `backlog_vocab`'s own suite. A builder may then "fix" this by moving the case back, or by loosening the assertion.

**Fix.** Task 5b should state that `backlog_vocab.py` carries the same `setdefault` alias. A behaviour should pin it: run as `__main__`, `backlog_status.PENDING` sees a binding entered in the vocab.

### F3 — MEDIUM: "three names that are rebound" is incomplete; `STATUSES` and `CLOSED` are rebound too

**Evidence.**
- `scripts/gen-backlog-page.py` assigns `_BS.STATUSES` at `:3067` and `:4808`, and `_BS.CLOSED` at `:4702`.
- `backlog_status.py` reads bare `STATUSES`/`CLOSED` inside its functions at `:120, 134, 147, 157, 250, 284, 333, 589, 655, 712, 739, 1090, 1271`.
- `goal-tree.py:9051` reads `_BS.STATUSES`.

**The gap in the plan.** Plan line 569 lists only `PENDING`, `ROOT` and `RECORD_PATH` as rebound. Behaviour 3 checks `is`-identity only at rest. FAILS IF (line 625) covers only `PENDING` and `RECORD_PATH`.

**Failure scenario.** The generator now imports `backlog_vocab` (behaviour 8), so its rebinding cases assign `backlog_vocab.STATUSES`. Meanwhile `backlog_status`'s from-import snapshot, and every `backlog_status` function that reads the bare name, keep the old tuple during the rebinding. Any generator case that rebinds `STATUSES`/`CLOSED` and then exercises a path through `backlog_status` silently tests the old vocabulary. In the simulation the generator's 284 cases stayed green, so no case today exercises that path. That is the reason it would not be caught.

**Fix.** Either list all five as rebound names and give them the same one-binding treatment, or require the rebinding cases to bind the owner and assert that no `backlog_status` function they reach reads a snapshot. Extend FAILS IF to "any name of *Produces*".

### F4 — MEDIUM: `ROOT` is "one binding" and also "the root backlog_status.py keeps"; FAILS IF contradicts the needed design

**Evidence.**
- Plan lines 572-574 say that for the three rebound names "there is ONE binding, the owner's", yet `_apply_cli` rebinds the owner's `ROOT` "together with the root `backlog_status.py` keeps for its own work".
- *Produces* (line 552) includes `ROOT`, and FAILS IF (line 624) refuses "a name of *Produces* defined in both modules".
- `backlog_status.py` has 19 bare `ROOT` uses (for example `:411, 688, 1102, 1213, 1242, 1289, 1321, 1344, 1361, 1440, 2190, 2203`). A module `__getattr__` cannot serve bare global lookups inside the module. So `backlog_status.py` must either bind its own `ROOT`, which the FAILS IF forbids, or rewrite 19 sites to `backlog_vocab.ROOT`, which the plan does not price or list.

**Failure scenario.** The builder keeps `ROOT = backlog_vocab.ROOT`, which is what the prose describes. The FAILS IF then fires against a correct implementation, and the reviewer and builder argue over which line governs. Alternatively the builder satisfies FAILS IF literally and rewrites 19 sites, outside the 2.5 h estimate.

Note also that FAILS IF does not cover `ROOT` diverging, only `PENDING`/`RECORD_PATH`. Behaviour 7 covers it only for `_apply_cli`.

**Fix.** Pick one:
- (a) `ROOT` has two bindings, synchronised by `_apply_cli`; exempt it in FAILS IF and add "`backlog_status.ROOT` can differ from the owner's" as a failure.
- (b) Every site reads the owner's `ROOT`; list the sites.

### F5 — LOW: `check-docs.py`'s docstring names `backlog_status`, so behaviour 8 will catch an unplanned edit

**Evidence.** `scripts/check-docs.py:506` has the docstring text "`backlog_status.PENDING`". Behaviour 8 (plan line 589) forbids any `backlog_status` substring in that file. The step at line 609 names only the generator's page text (`gen-backlog-page.py:2672`) for rewording.

**Scenario.** It is harmless but surprising: behaviour 8 goes red on a comment. Name it in the step.

### F6 — LOW: the plan-shape checkers do not see "Task 5b"/"Task 5c"

**Evidence.**
- `scripts/check-plan-task-order.py:83` splits on `^### Task (\d+):`, so 5b and 5c fold into Task 5's block. Only the first `**Interfaces:**` of a block is parsed, so their Consumes/Produces are never checked. On this plan it prints `16 tasks produce, 16 consume — ✅ no forward references` (rc 0). That is a pass that cannot fail for 5b/5c, and CI runs it at `.github/workflows/ci.yml:778`.
- `scripts/check-plan-progress.py:112` (`_TASK_RE = ^### (Task \d+:.*)$`) reports any unticked step of 5b or 5c as belonging to "Task 5". Its blocking count over `- [ ]` is still correct, so only the message is wrong.

**Scenario.** A forward reference introduced by 5b/5c, for example Consumes naming a symbol only Task 6 produces, ships green.

**Fix.** Do one of the following:
- renumber to integer tasks;
- note the bound in the plan;
- or file a row to widen the regex to `\d+[a-z]?`.

Another plan (`2026-12-12-explainer-subject-backlinks.md`) already uses lettered tasks, so this is a pre-existing bound that the amendment newly relies on.

### F7 — LOW: duplicated mutation line

Plan lines 616-617 list "*`_apply_cli` rebinds only its own root* → behaviour 7" twice under `backlog_status.json`. This is cosmetic, but a builder counting mutations gets one too many.

### Checked and not refuted

- **Ordering.** 5b and 5c before Task 6 is stated (plan lines 688-689). Task 6's `--expect` set of eight after 5b, 5c and 7 is consistent with my 5b simulation's direction. Wave 1's tallies are covered by behaviour 13.
- **W-8** is registered at line 172.
- **Mutations.** Each listed mutation I traced has a case that can kill it:
  - a from-import of `PENDING` fails behaviour 4;
  - `skip` left as the old owner fails behaviour 2;
  - the reader re-importing the old module fails behaviour 8.
  - Caveat: behaviour 4 placed in `backlog_vocab`'s suite needs the alias in F2 first.
- **MEASURED vs SIMULATED.** The amendment labels the post-5b, 5c and 7 rows as simulated (lines 46-48, 656, 701). I found nothing stated as measured that was only simulated.

## Verdict

No BLOCKER or HIGH. F1-F4 are MEDIUM. Each is a place where a builder who follows the plan literally hits a red the plan did not predict, or a FAILS IF that contradicts the design the prose describes. They should be folded before Task 5b is dispatched, but they do not invalidate the amendment's numbers or its ordering.

VERDICT: CONVERGED
