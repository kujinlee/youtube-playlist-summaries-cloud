<!-- codex-review: model=gpt-6.1-terra -->

### CX-1 — MINOR: The Python pin row can pass without disclosing that CI checks provenance

**File and symbol:** [scripts/pre-ci-gates.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:354), `plan`

**Input:** A workflow pins Python to this machine’s version, but configures setup with:

```yaml
- uses: actions/setup-python@v5
  with:
    python-version: '3.14'
    update-environment: false
- name: The Python pin took effect
  run: python3 scripts/check-python-pin.py
```

**What happens:** The plan gives the pin step no advisory because the local version matches a declared pin. The pin checker can pass locally while failing in CI because `pythonLocation` is unset. A passing row therefore does not disclose a CI check that did not take place locally.

**Expected:** The row or closing line should say that the local pass does not verify that the CI setup action supplied the interpreter.

**Evidence:** On this machine’s Python 3.14, I ran the planner on a fixture with a matching pin: the pin row had an empty reason. I also ran the pin checker’s `verdict` function on a single-job fixture with the configuration above: local mode returned `0` and “python pin OK”; CI mode with `pythonLocation` unset returned `1` and “FAILED — `pythonLocation` is unset”. This was a direct function-level comparison, not an execution of the real workflow.

## Held

- The required whole suite ran with a temporary HOME: **113/113 cases passed**. `--list` reported 114 steps that would run and 42 that would not; it ran nothing.
- In direct `python_command` probes, quoted plain arguments were preserved; a script name continuing after `.py`, globs, tilde expansion, variables, redirection and comments were refused.
- Adding a job-level `env:` after a steps list refused the fixture plan and quoted `    env:`. The real workflow produced a plan.
- I applied the last fix’s “pin note does not look at this machine’s Python” mutation to a scratch copy. Its named case went red for the stated reason: the matching version incorrectly received an advisory. The copied suite reported **112/113**.

## Not checked

- I did not exhaust the requested valid-YAML shapes, establish that no step can vanish, or test every sentence of the docstring.
- I did not test a second signal during cleanup, non-UTF-8 filenames, or every write-observation boundary.
- I did not run each mutation added by the last fix, nor assess every self-test for vacuity.
- I did not run the real workflow’s steps or check Linux-specific process behavior.

VERDICT: NOT CONVERGED
