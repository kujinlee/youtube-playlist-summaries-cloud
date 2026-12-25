Reviewed head: 6174a7cd7e0ddbc726752b6776238b2136faa23c

# fix-1037-literal, round 3 (Claude): the retreat, and `main`'s refusal

## Findings

### CL-1 — MINOR — the NOT CAUGHT list stops at the alert's own job

- **Where:** `scripts/sweep-red-alert.py`, the comment beside `ALERT_STEP`, the bullets "the job's other lines ... its
  other steps, the workflow's triggers" and "what GitHub puts in an expression".
- **Input**, each applied to a copy of ci.yml, each accepted by Ruby's YAML parser, both cases green:
  1. `continue-on-error: true` on the `mutation-sweep` job (its sweep step is the same class);
  2. a second sweep job, `mutation-sweep-b`, that the alert job does not name in `needs:`;
  3. a workflow-level `defaults: run: working-directory: web`.
- **What happens:** in 1 and 2 a shard can be red while SWEEP arrives as `success`, so no issue is opened. In 3 the
  step cannot find the script. The list names neither the sweep job, nor other jobs, nor workflow-level keys other
  than the triggers.
- **Why not MAJOR:** 1 and 2 are covered by a generous reading of "what GitHub puts in an expression": the step gets a
  true `needs` result, and the result does not mean what the reader assumes. 3 would also turn the pull request that
  adds it red, because the same step runs there. The code does what the retreat says; only the list is short. If the
  coordinator reads the severity rule by its letter ("not on the list"), this is the finding to rule on.
- **Should be:** the list says that nothing outside the two literals is read.
- **Proposed fix (comment only):** replace the triggers bullet with "anything else in ci.yml: the job's other lines (its
  `if:`, `permissions:`) and steps, the sweep job (a `continue-on-error:`), a second sweep job this one does not need,
  and the workflow's own keys (triggers, `defaults:`)".

### CL-2 — MINOR — the ALERT_STEP case does not ask about GH_TOKEN

- **Where:** `scripts/sweep-red-alert.py`, `_self_test_body`, the name of the ALERT_STEP case.
- **Input:** delete `GH_TOKEN: ${{ github.token }}` from the alert step.
- **What happens:** the case goes red, correctly. Its name asks the editor to check that the step runs, with no
  arguments, and gets SWEEP, EVENT, SHA and RUN_URL. All of that still holds. The editor then updates ALERT_STEP as told,
  and the suite is 56/56 green. The fake `gh` needs no token, and a pull request makes no `gh` call, so nothing before
  the nightly run shows the loss. There the real `gh` would have no token, the call raises, and no issue is opened.
- **Why not MAJOR:** the edit is caught, and the step goes red on the night rather than passing silently. It is still a
  gap: the last bullet of the list covers an editor who skips the check, not one who does it in full.
- **Should be:** the name lists every value the alert needs.
- **Proposed fix:** "and gets GH_TOKEN, SWEEP, EVENT, SHA and RUN_URL" in the case name. No mutation's `expect` names
  this case, so nothing else changes.

## Held

- **CAUGHT.** On ci.yml: every line of the step removed, given a trailing space, given a trailing comment, indented by
  one, extended by a letter, or with its first `:` changed; a blank line, a comment or a key added after each line but
  the last; each neighbouring pair of lines swapped; the `needs:` line removed or changed in five ways. None was missed.
- **NOT CAUGHT, listed.** Both cases stayed green, as stated, for: a continued command, an added key, a deeper line
  under `needs:`, a comment after a no-break space (Ruby reads it into the command), the step's text inside a string,
  the `needs:` text in another job, a second step, and a changed job `if:`.
- **The other two workflows.** Both cases are green on this head's ci.yml, on origin/master's (122b38170) and on
  origin/fix-1021-verify-split's (8fcbbffba). Each holds the `needs:` line exactly once.
- **`main` and the kept cases, against 52b02817c.** Every top-level function except `_self_test_body` has the same AST;
  only `alert_wiring` is gone. In `_self_test_body` the kept statements are identical and in the same order. Both suites
  were run with every case's values recorded: 65 and 56 cases, 54 in common, and all 54 have the same value and the same
  expected value. The 11 that went all tested `alert_wiring`.
- **Mutations.** The 48 kept entries equal their 52b02817c entries as parsed JSON, and the 12 removed ones were all
  about `alert_wiring`. No entry on master was removed. I applied all 48 by hand to a copy: each turned red the case
  its `expect` names, the 11 that guard #1037 included.
- **Case names.** A changed line, a renamed step and a changed `needs:` each print the case naming the right constant.
  A rename prints it before the suite stops on the `StopIteration`, and updating STEP_NAME alone makes it 56/56 again.
- **`main` outside CI.** With a verified fake `gh`: nothing set, `--help`, any of the tested values blank or missing,
  `' success'` and `'Failure'` all exit 2 with no `gh` call. `EVENT=pull_request` alone exits 1 with no `gh` call. A
  caller that sets all four reaches `gh`, as the docstring says.
- **`main` in CI.** The four results GitHub documents for `needs.<job>.result` all pass the refusal and reach `gh`. The
  other three values come from `github.*` fields that every run has. I found no real CI input that is refused wrongly.

## Not checked

- GitHub itself: no workflow ran. That a job-level `continue-on-error` makes `needs.<job>.result` read `success`, and
  that `gh` fails without a token in the runner, are from knowledge, not observed.
- Whether GitHub accepts the edited files: only Ruby's YAML parser (Ruby 2.6) read them.
- `check-plan-code.py --mutate`, `--anchors`, and the other repository gates were not run; the mutations were applied by
  my own script, which requires each anchor to occur exactly once.
- The architecture review was read in section 4 only.

Both findings are wording. Neither needs a change to what the script does.

VERDICT: CONVERGED
