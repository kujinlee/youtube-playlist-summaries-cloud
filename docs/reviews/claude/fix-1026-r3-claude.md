Reviewed head: 0b6cd1b9173a6177b78b1669c8bde774c2224cd6

# fix-1026, round 3, Claude half

Suites on this head, HOME in a temporary folder: `gates-for-pr.py --self-test` rc 0, **100/100**;
`compaction-state.py --self-test` rc 0, **145/145**. No real-time case went red, so none was rerun.

In short: I found no workflow that `split_problems` wrongly accepts, outside the stated bounds. Two mutations in the
compaction-state manifest now SURVIVE; each was killed before a fold of this branch. A third PR gate is red on the growth ledger.

## Findings

### CL-1 (MAJOR) The new `if: always()` refusal unbinds an existing mutation, which now survives

- **Where:** `scripts/compaction-state.py`, `ci_runs_real_time`; `scripts/mutations/compaction-state.json`, "#1021: any `if:`
  on the aggregate passes, so `if: false` on the required check is accepted".
- **Input:** that manifest entry, unchanged: `if k and k != ("if", "always()"):` becomes `if k and k[0] != "if":`.
- **What happens:** the suite stays green, rc 0, 143/143 (two cases are not run under the mutation marker). `if: false` and
  `if: success()` pass the loosened loop, then the new check `("if", "always()") not in map(key_of, own_keys(...))` refuses
  them. The case records only whether the result `is None`, so it cannot tell the two refusals apart.
- **What should happen:** it turns the case it names red. `check-plan-code.py` reports a green run as `mutation SURVIVED`,
  which is red.
- **Evidence:** run twice on a copy of HEAD, green both times. Control, on the round 1 fold's `compaction-state.py`:
  unmutated 143/143, mutated 142/143 with exactly the named case red (`got [True, True, True, False]`).
- **The mutant is not a hole.** For `if: false`, and for `if: always()` given with `if: false` in either order, the mutant still
  refuses; only the sentence differs. The loop's `if` half is now redundant for acceptance.
- **Fix options:** assert the sentence in the case (`carries `if: false``), or let the loop judge only `continue-on-error` and
  retire or rewrite the entry (with its count in `expected_mutations.py`).
- **Caused by an earlier fix:** yes, the round 2 fold (0b6cd1b91).

### CL-2 (MAJOR) The round 1 fold unbinds another mutation, which now survives

- **Where:** `scripts/compaction-state.py`, `_self_test_step`, called with `job_text(name)`; manifest entry "#407 r1: the
  self-test step is searched for past the end of the required job".
- **Input:** that entry, unchanged: `range(key + 1, steps_end)` becomes `range(key + 1, len(lines))`.
- **What happens:** the suite stays green, rc 0, 143/143. The function now receives one job's lines, not the whole file, so
  running to `len(lines)` can no longer reach another job. The named case ("a self-test step in a job OTHER than the
  required one") cannot see the edit.
- **What should happen:** the entry is killed by a case. The clause still matters: this input separates the two.

  ```yaml
  on: push
  jobs:
    verify:
      runs-on: x
      steps:
        - run: true
      strategy:
        - run: python3 scripts/compaction-state.py --self-test
  ```

  HEAD says there is no such step; the mutant returns None, "CI runs it".
- **Evidence:** same edit on each version, on a copy. Master 137/138 and ae8db3803 139/140, each with the named case red;
  f9c01909a 143/143 green; HEAD 143/143 green.
- **Fix:** add a case for a list under a LATER key of the same job, and point the entry's `expect` and name at it.
- **Caused by an earlier fix:** yes, the round 1 fold (f9c01909a).

### CL-3 (MINOR) `check-sweep-growth.py` refuses this head

- **Where:** `scripts/sweep-growth.jsonl`.
- **Input:** `python3 scripts/check-sweep-growth.py --base origin/master`.
- **What happens:** `REFUSED — this branch raises the sweep's predicted cost by 233.9 s, 6 s past its allowance` (228 s from
  two rows). The round 2 fold added a mutation and no row.
- **What should happen:** a row for the shortfall. Recompute it after CL-1 and CL-2, since both change the manifest.
- **Caused by an earlier fix:** yes, the round 2 fold.

### CL-4 (MINOR) `ci_runs_real_time` does not see a quoted or spaced masking key, and its stated bound does not say so

- **Where:** `scripts/compaction-state.py`, `key_of`, `own_keys`, and the docstring's "Also NOT seen" list.
- **Input:** in the live `ci.yml`, one line above the self-test's `run:`: `"continue-on-error": true`, `'if': false`,
  `if : false` or `continue-on-error : true`. On an unsplit `verify`, `"if": false` or `'continue-on-error': true` at job level.
- **What happens:** returns None in each case. Psych reads `"continue-on-error": true` as the step's key, so a failing
  self-test would not fail the half. `split_problems` accepts the step forms too, which is its own stated bound
  (`half_problems` does not refuse step-level keys). This docstring says the reader checks `if:` and `continue-on-error:` on
  the job or step, and names only a step-level `shell:` (plus the unsplit `defaults` and open-value bounds) as unseen.
- **What should happen:** under the round 1 retreat this is text only a hostile author writes, so one sentence in the bound is
  enough: a key is seen only when written plainly, `key:`.
- **Caused by an earlier fix:** no. Master's reader returns None on the two quoted step forms I ran against it.

### CL-5 (MINOR) A trailing comment is still refused in places, once with an untrue sentence

- **Where:** `gates-for-pr.py` `step_keys` / `aggregate_problems`; `compaction-state.py` `_self_test_step`.
- **Input and result:**
  - Aggregate, both readers: `uses: actions/checkout@v4 # pin` is "not one of the pinned actions"; a comment after the
    `NEEDS:` line or after the results `run:` is refused as well.
  - compaction-state only: a comment after `run: python3 scripts/compaction-state.py --self-test`, or after that job's
    `steps:`, gives "no `run: ...` step", which is untrue. gates-for-pr accepts both.
- **What should happen:** the round 1 ruling drops a trailing comment before a value is read. Apply `drop_comment` here, or
  state that step lines are compared exactly. All of these fail closed and loudly.
- **Caused by an earlier fix:** no; round 1 applied its rule to job keys and job ids only.

## Held

- **Claim 1, against a real parser.** Ruby Psych 3.1.0 as the oracle, two seeds, 31,086 random edits of a split workflow, 4,045
  accepted by at least one reader. Of those, 1,667 agreed with the oracle, 2,319 do not parse in Psych, and 59 disagreed. Every
  disagreement class the run printed was compaction-state's; none was `split_problems`'.
- Those classes are CL-4's quoted key, an unnamed or displaced step, a moved results step, and duplicated job lines.
  compaction-state also accepts an aggregate with no results step, or one that needs only one half; gates-for-pr refuses both by
  name. The code delegates the verdict to gates-for-pr, so I do not file these.
- **Claim 2.** Both readers accept the committed `ci.yml`, and also: a comment after `if: always()`, after a job id, after
  `jobs:`, after the aggregate's `steps:`, `env:` or `with:`; blank and whitespace-only lines; comments at odd indents; a moved
  `needs:`; swapped halves; reordered results-step keys. CL-5 is the exception.
- **Claim 3, unsplit `verify`.** 106,477 random edits read by master's and head's `ci_runs_real_time`: 104,952 agree on accept or
  refuse. In the printed classes, new acceptances are trailing comments (`jobs: # c`, `verify: # c`,
  `continue-on-error: false # c`); new refusals are malformed files (a second or misplaced `verify`, a list item at column 0).
  No crash class was printed.
- **The six inputs of the CL-1 case.** Psych parses each and reads it as its name says: the half really carries
  `continue-on-error: true` or `defaults:`, the aggregate really has no `if:`, `verify-1` really has no `timeout-minutes:`.
  With `open_value_problems` disabled the case goes red.
- **The new refusal.** An aggregate with no `if: always()` is refused by both readers, and its own mutation is killed (141/143).
- **Claim 4.** All 26 new or changed gates-for-pr mutations are killed by the case they name, and so are the 38 unchanged ones.
  Of compaction-state's 10 new or changed entries, 9 are killed; the other is CL-1. Of its unchanged #407/#1021 entries I ran the
  8 that touch this reader: 7 killed, the other is CL-2.
- **Claim 5.** Apart from CL-4 and CL-5, I found no false statement about behaviour in the changed docstrings and messages.

## Not checked

- GitHub's own workflow parser. Psych stands in for it, and they may differ on duplicate keys.
- compaction-state's other unchanged mutations, which do not touch this reader.
- `check-plan-code.py --mutate`, as instructed. The survivors come from applying the manifest's edits by hand on a copy.
- Each new case broken one input at a time. I relied on the mutations, plus three readers disabled whole.
- The full list of fuzz disagreements; the run printed one example per class.
- `batch-ci.py` and `check-plan-code.py` as readers of a split `verify`.

VERDICT: NOT CONVERGED
