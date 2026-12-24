<!-- codex-review: model=gpt-6.1-terra -->

**The review did not converge.** Both required suites passed, but a valid job-header comment crashes `ci_runs_real_time`, and the shared `needs:` parser refuses several valid YAML forms. The change also rejects an ordinary job display name without explaining why.

### CX-1 — MAJOR — `scripts/compaction-state.py`, `ci_runs_real_time`

**Input:** Add a YAML comment to the first needed half’s header:

```yaml
  verify-1: # comment
```

**What happens:** `split_problems` returns `[]`, but `ci_runs_real_time` raises `TypeError: list indices must be integers or slices, not NoneType`. `verify_halves` finds the job, while `job_at` does not recognize its commented header; the resulting `None` reaches `_self_test_step`.

**What should happen:** The reader should recognize the valid header or return a refusal, never crash.

**Evidence:** Ran both readers against the live workflow with that single replacement. The crash occurred on the new reader.

### CX-2 — MINOR — `scripts/gates-for-pr.py`, `verify_halves`

**Input:** Replace the aggregate’s `needs:` with any of these YAML forms:

```yaml
    needs: [verify-1, verify-2] # comment
```

```yaml
    needs: ['verify-1', 'verify-2']
```

```yaml
    needs:
      - verify-1
      - verify-2
```

**What happens:** Both readers refuse each form with “not a one-line list of job names.” The first two are one-line lists; the diagnostic also treats the comment as part of the value.

**What should happen:** Read these YAML forms as their two job IDs, or explicitly describe the supported subset without calling a valid one-line list something else.

**Evidence:** Ran both readers against each replacement in the live workflow. All refusals were loud. A single bare ID is parsed by `verify_halves`, though the split guard separately requires at least two halves. I did not establish an exhaustive list of every GitHub-accepted form.

### CX-3 — MINOR — `scripts/gates-for-pr.py`, `minutes_problems`

**Input:**

```yaml
    timeout-minutes: 5 # comment
```

on the aggregate.

**What happens:** `split_problems` refuses it as “not a plain number of minutes,” although the YAML value is the integer `5`. `ci_runs_real_time` accepts it without checking the timeout.

**What should happen:** A trailing YAML comment should not change the value or produce a misleading diagnostic.

**Evidence:** Ran both readers against that replacement in the live workflow.

### CX-4 — MINOR — `scripts/gates-for-pr.py`, `workflow_problems`

**Input:** Add a display name to the existing unrelated job:

```yaml
  mutation-sweep:
    name: Sweep
```

**What happens:** Both readers refuse the workflow because `name:` is outside the job allow-list. The message lists allowed keys but does not explain that *all* job names are prohibited to prevent a second `verify` check.

**What should happen:** At minimum, the refusal should explain the restriction where a developer encounters it.

**Evidence:** Ran both readers against the live workflow with the added line. The rationale appears in a source comment, but not in the emitted diagnostic.

### CX-5 — MINOR — `scripts/compaction-state.py`, `ci_runs_real_time`

**Input:** Add a comment to the second half’s header:

```yaml
  verify-2: # comment
```

**What happens:** The old reader refuses it as an undefined needed job. The new reader returns `None` because the first half contains the self-test and the loop stops before consulting `job_at` for the second half.

**What should happen:** The reader should consistently recognize commented headers or refuse them. This is a demonstrated acceptance of an input the old path refused, although the comment itself is valid YAML.

**Evidence:** Loaded the `origin/master` version and the changed version and ran each against the same modified live workflow. Old: “needs `verify-2`, which the workflow does not define”; new: `None`; `split_problems`: `[]`.

## Held

- The live workflow read cleanly: `split_problems` returned `[]` and `ci_runs_real_time` returned `None`.
- The required suites ran sequentially with a temporary `HOME`: `gates-for-pr.py --self-test` passed **90/90**; `compaction-state.py --self-test` passed **142/142**.
- An added `steps: []` on a half was loudly refused in the probe. The explicitly stated bound for keys on individual steps remains applicable.

## Not checked

- I did not complete the requested adversarial matrix of keys, aliases, merge keys, scalar swallowing, duplicate jobs, matrix and reusable-workflow check names, timeout spellings, case variants, or other half-like names.
- I did not run the individual mutations on scratch copies, establish which named cases remain green when their named behavior is broken, or verify the ledger’s claim that each mutation turns only its named case red.
- I did not verify every changed behavioral comment and docstring, or establish that the stated single-file bound is complete.
- No GitHub execution or network access was used; GitHub’s handling of check-name collisions was not observed.

## Loosening answers
LOOSENING-CHECK 5a36cb6b31cc: finding: the new path accepts a needed half header `verify-2: # comment` that the old path refused as an undefined job
LOOSENING-CHECK 4ec62987b7ef: finding: the new path accepts a needed half header `verify-2: # comment` that the old path refused as an undefined job
LOOSENING-CHECK dfc963c611f9: finding: the new path accepts a needed half header `verify-2: # comment` that the old path refused as an undefined job
VERDICT: NOT CONVERGED
