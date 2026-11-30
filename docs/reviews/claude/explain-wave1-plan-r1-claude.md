Reviewed head: 0587e5d05187a4bf415cf4108ca424546371d426

# Round 1 — `explain-wave1-plan` — Claude adversarial half

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `0587e5d0`. It implements the approved spec
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

Method:
- I extracted Task 1's closure algorithm to a script and ran it on a `git archive HEAD` copy. It reproduced the
  spec's *Today* figures:
  - `skill-explain-topic`: 22 components, 15.75 h, 14 of them outside the set.
  - `explainer-serve`, `gen-features-page` and `regen-pages`: 20 components, 14.75 h each.
  - `brief-compose`: 3 components, 1.5 h.
- The wave-1 inventory rows sum to 4.25 h next-project and 19.75 h public, which matches target 1.
- I traced Task 2's move against `scripts/regen-pages.py` and `scripts/explainer-serve.py`. That trace produced the
  main findings.

Counts: **0 BLOCKER, 2 MAJOR, 3 MINOR, 2 NIT.**

## Findings

### M1 — MAJOR — Task 2 puts the rename on the function that reads no flag. Its "two guards stay two" property and behaviour 4 do not describe the code
**Where:** the plan's Task 2 *Interfaces* ("Two suite guards stay two", plan :336-338), behaviour 4 (:350) and the
FAILS IF (:364-366).

The plan says:
- the moved `_inside_suite_tmp` "reads its own flag, renamed `_COPY_IN_SUITE`";
- the server's `_suite_owns` keeps `_IN_SUITE`.

The code does not match. `_inside_suite_tmp` (`regen-pages.py:516-524`) reads **no flag**: it checks only
`tempfile.tempdir`'s `fixture-tmp-` prefix.

These are the moved functions that do read `_IN_SUITE`:
- `_suite_may_write`, at `regen-pages.py:236` (`if not _IN_SUITE: return`);
- `refresh_serve_copy`, at `regen-pages.py:534` and `:536`.

`fresh`, at `:441`, also reads it, and `fresh` stays in the runner.

A move with "text unchanged except `ROOT` → `REPO`" has this effect:
- `_suite_may_write` and `refresh_serve_copy` end up reading the **server's** module global `_IN_SUITE`.
- `serve_state` reads that same global at `explainer-serve.py:2072` to arm `_suite_owns`.

So the plan's stated property inverts. One mutant (`_IN_SUITE = False`, or its assignment deleted in the server's
`_self_test`, `:3460`) now disarms both guards:
- the server's fetcher gate;
- the copy's write guard.

The comment at `explainer-serve.py:2041-2044` names that single point of failure as the reason the two guards exist
("a mutant that disables either one leaves the other standing").

Behaviour 4's trigger, "`_COPY_IN_SUITE = False` with `_IN_SUITE = True`", tests a flag that no moved function reads
after a faithful move. Two outcomes are possible, and both are wrong:
- The implementer renames the reads in `_suite_may_write` and `refresh_serve_copy`. The diff then changes lines
  that Task 2's FAILS IF calls "the flag's name". That is ambiguous; it does not say which reads get renamed.
- The implementer renames nothing. Behaviour 4 is then green for an ambient reason.

**Failure scenario:**
1. The implementer follows the Interfaces bullet literally and adds `_COPY_IN_SUITE` to `_inside_suite_tmp`. That is
   a new read that changes nothing, because the function had no flag to rename.
2. `_suite_may_write` and `refresh_serve_copy` keep reading `_IN_SUITE`, which now means the server's flag.
3. Behaviour 4 passes.
4. The harness mutant "the suite does not arm regen-pages' refusal" (the server entry Task 2 re-binds) now removes
   both guards at once.
5. Nothing reports it, because the cases that would catch it are the ones relying on the second guard.

**Fix direction:** name the actual readers:
- `_suite_may_write`'s `:236` read and `refresh_serve_copy`'s `:534` and `:536` reads become `_COPY_IN_SUITE`;
- `fresh` (`:441`) stays on the runner's `_IN_SUITE`.

Then rewrite behaviour 4 against those reads, and make the FAILS IF list the renamed lines.

### M2 — MAJOR — Task 2's "its callers and its suite are unchanged" is false. Rebinding a name does not move the globals the moved code reads
**Where:** the plan's Task 2 *Interfaces*, third bullet (:339-340), and behaviour 5 (:351).

`regen-pages.py` would hold `refresh_serve_copy = _server().refresh_serve_copy` and so on. Each bound function still
resolves its globals in the **server's** module. The runner's suite changes three of those globals in its own module:
- `globals()["_IN_SUITE"] = True` (`regen-pages.py:856`);
- `globals()["GIT_GRACE"], globals()["GIT_DRAIN"] = 0.5, 0.5` (`:1275-1277`, restored at `:1294`).

`GIT_GRACE` and `GIT_DRAIN` are read by `_stop_git` (`:187`, `:194`, `:200`). `_stop_git` is on Task 2's move list,
so after the move:
- The runner suite's `_IN_SUITE = True` no longer arms `_suite_may_write` or `refresh_serve_copy`. Within the
  runner's suite, its serve-copy cases call them with the guard **off**.
  - A case that asserts a refusal goes red.
  - A case that expects success writes without the guard. That is the hazard backlog's r2 Codex M2 closed.
- The signal case at `:1268-1296` shortens the grace period in the wrong module. `_git(["fetch"], tmp, 60)`, which
  the runner imports from the server, then waits the real 5 s and 2 s. The timing assertion that follows (it returns
  the elapsed time since the signal) can change verdict, or at least runtime.

The plan's line "Both suites set both flags" does not cover this. It never says the runner's suite must write into
the **server** module (`_server()._COPY_IN_SUITE = True`, and the same for `GIT_GRACE` and `GIT_DRAIN`). Behaviour
5 ("unchanged, through the bound names") asserts exactly what this breaks.

The same applies to any runner case that monkeypatches a moved function by module attribute and then calls another
moved function. The server-side caller resolves the server's global, not the runner's patch. I found none that uses
`globals()[...] =` on a moved function name, but the plan should say it checked.

**Failure scenario:** Step 3 ("both suites rc 0") fails on the runner's serve-copy refusal cases. Or worse, it
passes with the guard silently off inside the runner's suite. The fix that seems obvious is to drop
`_suite_may_write` from those paths, and that weakens the guard. The plan gives no instruction for this case.

**Fix direction:**
- List every module global that the moved code reads and that the runner's suite writes: `_IN_SUITE` (or the
  renamed flag), `GIT_GRACE` and `GIT_DRAIN`.
- Require the runner's suite to set them on the server module.
- Add a behaviour: "the runner suite's grace override reaches `_stop_git`". Its trigger is a 0.5 s grace; it fails
  if the measured wait is about 5 s.

### m1 — MINOR — Task 3 behaviour 13 contradicts Task 2's eager binding
**Where:** the plan's Task 3, behaviour 13 (:431), against Task 2's Interfaces (:339-340).

Behaviour 13 expects `regenerable()` to return the table "without loading the server". Task 2 binds the moved names
at module level (`refresh_serve_copy = _server().refresh_serve_copy`), so importing or running `regen-pages.py`
already executes `explainer-serve.py`.

So behaviour 13 has two possible states:
- It cannot pass, if "loading" means "the server module was executed in this process".
- It cannot fail, if it means only "`regenerable()` itself does not call `spec_from_file_location`".

**Failure scenario:** the implementer writes the case as `"_explainer_serve" not in sys.modules`. It is red against
the correct code, so they either drop the clause or make the binding lazy. The plan chooses neither.

**Fix direction:** choose one of these and say it in Task 2:
- module-level `__getattr__`, or lazy wrappers;
- restate behaviour 13 as "the table is a literal in the runner's own source" (an AST check), which is what cut A
  needs.

### m2 — MINOR — Task 8's harness change is mostly existing behaviour, and behaviour 5's "exits 2" was not shown
**Where:** the plan's Task 8 (from :612).

`check-plan-code.py:control_is_green` (`:1125-1140`) already returns `rc == 0 and summary_total(out) is not None`.
So a control exiting 4 is already not green, and already produces the "CANNOT RUN — control run of {name} did not
prove the suite works" line (`:2504`).

The step that is red first in Task 8 therefore needs a case that is red **today**, or the TDD order is fake. I could
not find where the run turns that line into process rc 2, so behaviour 5's claim that the harness exits 2 is
unverified.

**Failure scenario:** Step 1 (red) is green on master. The implementer then "fixes" nothing, or adds a redundant
branch, and a mutation of that branch survives as the "cannot die" kind.

**Fix direction:** state which part is new (if any), and cite the line that maps CANNOT RUN to rc 2.

### m3 — MINOR — the plan's reading of rc 4 differs from the text of spec §5
**Where:** the plan's *Choices the spec left open*, item 6, against the spec's §5 wave-1-only tree row.

Spec §5 says the server's suite in a wave-1-only tree must "exit 0 with every case run". The plan targets rc 4 and
flags this as its own reading of §8 Q8-A, and spec §6 step 2 supports that reading.

The plan resolves the conflict in its own favour without a written spec amendment. The spec is the human gate, so a
target stated there is the owner's.

**Failure scenario:** the acceptance run (Task 11) records rc 4, and a reviewer checking §5 literally calls done
item 3 unmet.

**Fix direction:** add a one-line spec erratum that cites Q8-A, or make Task 11's FAILS IF quote §6 step 2 as the
governing line.

### n1 — NIT — after the move, `_inside_suite_tmp` and `_suite_owns` are two identical bodies in one file
**Where:** the plan's Task 2.

`_inside_suite_tmp`'s docstring (`regen-pages.py:517-519`) justifies the copy as "an INDEPENDENT copy of
explainer-serve's `_suite_owns`, on purpose": the two lived in different files. After the move they sit next to each
other with the same text.

A later dedup ("one rule, one place") would merge them and remove the independence. The plan should keep the
docstring's reason true: say why both stay, or name the copy so `check-vocabulary-collisions.py` does not invite the
merge.

### n2 — NIT — "the 13 constants they read" is not enumerated
**Where:** the plan's Task 2 *Interfaces* (:335).

The count is asserted, not listed. The constants include at least `GIT_TIMEOUT`, `GIT_GRACE`, `GIT_DRAIN`,
`LOCK_WAIT`, `SERVE_COPY_LOCK_WAIT`, `SERVE_COPY_ENV`, `REMOTE`, `BRANCH`, `SHA` and `REPO_VARS`.

A list would let Step 2's move script be checked, and M2 depends on exactly which of them the runner's suite writes.

## Checked and not refuted
- **Backlog #762 is Task 1.** Task 1's algorithm reproduces the spec's *Today* closure figures on an archive copy.
- **§8 answers.** Q1-A1 (Task 2), Q3-A (Task 6), Q4-A (Task 10), Q7-A (Task 9) and Q8-A (Task 8) each have a
  delivering task.
- **Q2-A.** Task 3 registers a runner and leaves its name out of the server.
- **Post-Plan Gate.** The section exists and names dual review to convergence or the cap, and clearing the sentinel.
- **Mutation manifests.** Task 2 names the 6 moved `regen-pages.json` entries and the server entry it re-binds.
  `fixture_git` is already inside the set (`components.json`, `shared_with` recall and ci-layer), so Task 8's new
  load in `ask_answerer.py` adds no component.

VERDICT: NOT CONVERGED
