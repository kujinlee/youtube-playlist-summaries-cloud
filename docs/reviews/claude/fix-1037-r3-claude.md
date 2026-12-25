Reviewed head: e39d4a2e9ce6365ece768e71466bbfbcad966a1d

# fix-1037: round 3, Claude half

Subject: backlog #1037, `origin/master..e39d4a2e9`; main subject the round 2 fold, `eece61a7e..e39d4a2e9` in `scripts/`.
Every probe of `main` ran with a fake `gh` first on PATH, checked with `shutil.which`. Every edit was made on a copy
outside the repository, beside an unedited control passing 65/65.

## Findings

### CL-1: MINOR: a `run:` continued on the next line keeps the ci.yml case green

`scripts/sweep-red-alert.py`, `alert_wiring`, `if ALERT_RUN not in [line.strip() for line in step.body]`

- Input, in a copy of `ci.yml`:

  ```yaml
          run: python3 scripts/sweep-red-alert.py
            --self-test
  ```

- What happens: Ruby's YAML reads `python3 scripts/sweep-red-alert.py --self-test`. The whole suite still passes 65/65.
  In CI that step would run the cases and never file, so every red would lose its issue. With `|| true` as the second
  line, also 65/65, a failed `gh` call would leave the step green. The same words on one line are red (`ValueError`).
- What should happen: red. The docstring says the step is the one whose `run:` is `ALERT_RUN`; here it is not.
- Why the suite misses it: the reader compares one line of the step and does not look at the next. `step_run_block`
  also returns only the first line, so the behaviour cases run the unbroken command.
- A related gap in the cases: replacing the test with a substring match (`any(ALERT_RUN in line ...)`) survives, 65/65.
  Nothing pins that the `run:` must be exactly the command.
- False sentence: the round 2 ruling's bound "When no step's `run:` is exactly `python3 scripts/sweep-red-alert.py`, the
  suite stops with an error" is false for this input.
- Caused by the round 2 fold? The escape, no: the reader at `eece61a7e` also keeps it green, and `step_run_block` is
  older than this branch. The false sentence, yes. The fold closed this same continuation for `env:` and not for `run:`.
- MINOR because it needs an unlikely edit; today's file is right.
- Proposed fix: accept the line only when it is at `step.indent + 2` and the next non-blank line of `step.body` is not
  deeper than that. Tried on copies: it is red for `--self-test`, `|| true` and a continuation after a blank line, and
  green for today's `ci.yml` and PR #797's. One case with the argument on the same line and on the next would pin both.

### CL-2: NIT: the docstring says every other form reads as nothing, and a continued `needs:` does not

`scripts/sweep-red-alert.py`, `alert_wiring` docstring: "only the forms understood whole are read, and any other reads as
NOTHING, so the case over it goes red".

- Input: `needs: mutation-sweep`, then a deeper line `extra`. YAML reads `mutation-sweep extra`; the suite is 65/65 green.
- The behaviour is a bound the ruling states, and it is harmless, since no job has that name. Only the docstring's
  absolute sentence is false. Caused by the round 2 fold (the sentence is new).
- Proposed fix: name the exception in the docstring, or refuse a deeper line after `needs:`.

## Held

1. **The refusal.** 15 direct calls with an empty, blank, non-breaking-space or unknown value: exit 2 and 0 `gh` calls in
   each. They cover none set, each of the four unset, seven bad SWEEP values, and a blank EVENT, SHA and RUN_URL.
   `failure` and `skipped` still file. `EVENT=pull_request` makes no `gh` call and is unchanged. `ci.yml` is not in the
   diff, and its step sets all four values.
2. **The accepted forms of `needs:` and `env:`.** Three random-edit runs over the two regions of a cut-down `ci.yml`, about
   57,000 distinct variants, each one the reader kept green checked with Ruby's YAML. 52 of those were valid YAML with
   broken wiring. 49 were two shapes GitHub's workflow schema should reject, by my reading and not tested: `run:` indented
   into `env:` (a step with neither `run` nor `uses`), and a key such as `env:with:`. The other 3 were CL-1. No comment,
   quote, bracket, nesting or duplicate step got through in a form GitHub should accept.
3. **Finding the step.** Today's `ci.yml` and PR #797's (`origin/fix-1021-verify-split`) both read as wired. A copied step
   and a `run: |` step are red; a comment naming the script stays green.
4. **Cases and mutations.** 65/65. The manifest holds 60 entries with distinct names. All 23 `#1037` entries applied on
   copies: 23 killed, each `expect` matching one failing case. That includes the 4 new and 6 re-bound ones.
   Of 13 breaks of my own, 9 were killed. The 4 survivors: the substring match (CL-1); an unmatched quote in a `needs:`
   name (not valid YAML anyway); `needs:` accepted at any indent; and a SWEEP with spaces around a real word accepted
   (GitHub never sends one). The last three are not worth a case.
5. **Sentences and gates.** The counts agree (65, 60, 56 -> 60, 23 entries). `--anchors .`, `check-selftest-counts --only`,
   `check-sweep-growth` (43 s allowed) and `check-docs` pass. No other false sentence found beyond CL-1 and CL-2.
6. **Is the reader past its worth?** I think so, as advice and not a finding. The simpler check: keep the
   one-mention count, `job_blocks` and `_steps`, and compare literally (a) the job's `needs:` line with any deeper lines
   after it, against `    needs: mutation-sweep`, and (b) the alert step's 11 non-blank, non-comment lines against a
   literal copy. Tried on copies: green for today's file and PR #797's, red for all 8 broken edits I gave it, both
   findings here included. It also covers the step's `if:`, which the reader does not. It would drop `NEEDS_NAME`,
   `ENV_LINE`, the quote and space rules, and most of the reader's cases and mutations. The cost: harmless edits
   (spaces, quotes, a list) go red, loudly, and round 1 chose to keep those green. That choice is what needs a reader.

For the thrashing question: CL-1's escape was not made by the round 2 fold; only the sentence claiming otherwise was.

## Not checked

- The full `--mutate`, and the 37 older entries beyond their anchors.
- GitHub's own workflow validation: the "should reject" claims in Held 2 are from its documented schema, not run.
- A live run of the alert step on GitHub, or anything against the real `gh`.
- `check-python-pin.py`'s readers beyond the inputs above.

VERDICT: NOT CONVERGED
