Reviewed head: 871a5ea5107ec91140dba8c88a1d2b71b4aa3395

# fix-1021 (verify split) — round 1 — Claude half

Range: `origin/master...871a5ea51` on branch `fix-1021-verify-split`. Mandate: `prompt-fix-1021-r1-codex.txt`
(shared by both halves). Every claim below was checked by running something; the input is quoted with each.

## Findings

### C1-M1 — MAJOR — `scripts/batch-ci.py:818-819` (`classify`): a TIMED-OUT half now reads as RED and sends the batch to bisect

The builder's audit says `batch-ci` needed no change. It did. `classify` deliberately gives NO VERDICT ("re-run it,
never eject on it") when a red run's only casualties are cancelled/timed-out jobs (R1-F4), and it excludes the
sweep's aggregate `mutation-sweep-complete` from the failed list because that job "fails whenever a shard did not
succeed: it measures nothing itself". The new aggregate `verify` is exactly that kind of job — under `if: always()`
it runs after a half that hit `timeout-minutes` (reported `cancelled`) and FAILS — but it is not excluded. So a
timeout, which used to be NO VERDICT, now names `verify` as a failed job, and `status()` takes the "a job that is
not a sweep shard failed" branch: `bisect`.

Input run (module loaded from the branch):

```
run = {"databaseId":1,"status":"completed","conclusion":"failure"}
classify(run, [{"name":"verify-1","conclusion":"cancelled"},{"name":"verify-2","conclusion":"success"},
               {"name":"verify","conclusion":"failure"}])   -> ('red', ['verify'])
classify(run, [{"name":"verify","conclusion":"cancelled"}])  -> ('none', '... no job FAILED (cancelled or timed out: verify ...')   # old shape
```

This is the very failure #1021 exists for (verify hitting its 30-minute cap), so it is the likeliest way the
regression fires. Fix: treat the aggregate like `SWEEP_AGGREGATE` WHEN at least one half did not succeed (its
failure is then derivative of the half's); keep it as a failed job when every half succeeded (then its own red —
a `split_problems` shape problem — is real and must not be re-run forever). Add a case with the input above.

### C1-M2 — MAJOR — `scripts/gates-for-pr.py:186-197` (`split_problems`): the aggregate can be made green over a failed half by a shape the guard accepts

The docstring's claim is "`[]` when `verify` is an aggregate that can be green ONLY when every half succeeded". The
guard refuses `if:`/`continue-on-error:` on the aggregate and on its results step, but nothing else, so a
softening by SHELL or by a setup step passes all three readers (`split_problems`, `check-plan-code.anchors_ci_problems`,
`compaction-state.ci_runs_real_time`). Each fixture below is ONE edit to the real `ci.yml`:

| Edit | split_problems | anchors_ci_problems | ci_runs_real_time |
|---|---|---|---|
| results step gains `shell: true {0}` (runs `true`, never the script) | `[]` | `[]` | `None` |
| aggregate gains `defaults: run: shell: true {0}` | `[]` | `[]` | `None` |
| results step gains `working-directory: /tmp` (script not found → red, harmless here, but unread) | `[]` | `[]` | `None` |

The `uses:` steps are not read either: `actions/checkout@v4` with `with: ref: <another sha>` runs another commit's
`gates-for-pr.py` and `ci.yml`. This is the same class the project already closed for W-1 (#790 r2 CL2-L3: `shell:
true {0}`, `defaults:`), whose fix was an ALLOW-list. Fix: hold the aggregate to an allow-list — job keys
`needs, if, runs-on, timeout-minutes, steps`; the results step `name, env, run`, its `env:` exactly the one NEEDS
line; the `uses:` steps exactly the two pinned actions with no `with:` other than `python-version` — and add a case
per row above. (Severity: it needs a deliberate edit, but it falsifies the guard's own stated claim, and the
project rated the identical W-1 hole a ⭐.)

### C1-N1 — NIT — `scripts/ci-capacity.py:3925`

The case name still reads "verify + ci.yml's shard list is 121" while it now asserts 122; the row-9 case names
further down still say "re-check the 121" / "a table whose 121 became 122". A reader of a red case is told the wrong
number. Fix: update the case names.

## Checks run, and what they showed (the claims I could NOT refute)

1. **Every check step appears exactly once, unchanged.** Both `ci.yml`s loaded with js-yaml (node_modules), steps
   compared as sorted JSON: all 149 steps of origin/master's `verify` are present; the 3 `uses:` steps, `The Python
   pin took effect` and `Install dependencies` in BOTH halves; every other step in exactly one half, byte-identical
   (name, `run`, `if`, `env`, `id`, `timeout-minutes`, `continue-on-error`). No step in either half is new or
   altered. The other jobs (`mutation-sweep`, `mutation-sweep-complete`) and every top-level key are unchanged.
   Cross-step dependencies (`steps.*`, `id:`, `GITHUB_ENV/OUTPUT/PATH`, `/tmp` hand-offs, ffmpeg) all stay inside
   `verify-1`; nothing in `verify-2` needs ffmpeg (only the unit tests and `check-docs.py` mention it, both in
   `verify-1`). Checkout options are identical in both halves.
2. **`--results` over NEEDS.** Run against the real `ci.yml`: both `success` (with `outputs`) → rc 0; a half
   `cancelled` → rc 1; `skipped` → 1; one half missing → 1; `{}` → 1; empty → 1 (NOT RUN); `[]` → 1; an extra key
   → 1. NEEDS reaches the script as an env var, never interpolated into the shell, so job outputs cannot inject;
   the halves declare no outputs.
3. **GitHub semantics.** With `if: always()` the aggregate runs after a cancelled or failed half (and after a run
   cancel) and goes red, never skipped-green. If the aggregate itself is cancelled or never starts, `verify` is
   not `success`, so the required check blocks. Removing `if: always()` is caught in a HALF, not only in the
   aggregate: `check-plan-code anchors` (in `verify-2`) applies `split_problems` to the real file, and the
   `gates-for-pr` self-test asserts `split_problems(real ci.yml) == []`. `if: ${{ always() }}` and `'always()'` are
   refused (stricter than needed, fail-closed).
4. **Self-tests**, each alone: gates-for-pr 53/53; compaction-state 134/134; check-plan-code 706/706; ci-capacity
   900/900; check-python-pin 111/111; check-merge-ready 474/474; goal-tree 902/902. `check-python-pin.py` over the
   real file: rc 0.
5. **Mutations.** `check-plan-code.py --anchors .`: every anchor resolves exactly once (122 manifests, 9766
   entries). `--mutate . --only scripts/gates-for-pr.py`: 23 mutations, 23 killed, 23 attributed to the named case,
   0 survivors (356 s).
6. **Other readers of `verify`** (grep of `scripts/`, `.claude/hooks/`, `.github/`): check-ci-watched, session-state,
   check-merge-ready, ci-durations, sweep-costs, check-review-recorded, check-selftest-counts, check-explain-waves,
   check-spend-log, regen-skills-doc, goal-tree read `verify` only in fixtures, comments or as a check NAME the
   aggregate still carries — no change needed. **batch-ci is the exception (C1-M1).**
7. **The builder's parallel red.** `check-selftest-counts.py --changed` here (757 s, Codex running concurrently)
   was red on ONE suite, `goal-tree.py` ("--self-test exited 1"); run alone it is 902/902 in 37 s, and goal-tree
   reads none of the files this branch changes (its one mention of `ci-capacity` is a comment). The set that goes
   red differs run to run (the builder saw four). I read that as load/timing flakiness, not this branch —
   inferred, not proven: I did not run the same command on origin/master.

## Not verified

- Whether the two halves each fit 30 minutes on a real runner (`verify-1` keeps ffmpeg, tsc, the unit suite and ~77
  checks; `verify-2` ~58 checks). Needs a CI run.
- GitHub's live behaviour (an `always()` job after a `gh run cancel`, and what branch protection shows for a
  cancelled aggregate) — reasoned from the documented semantics, not observed.
- The mutation slices for compaction-state, check-plan-code and ci-capacity (only gates-for-pr's was run, as the
  mandate asked); their anchors resolve.
- Whether `check-selftest-counts --changed` is also red on origin/master under the same load.

## Verdict

Two MAJOR findings: a timed-out half now sends a batch to bisect (C1-M1, batch-ci was in the "no change needed"
list), and the aggregate's guard accepts a shell/defaults softening that makes it green over a failed half (C1-M2).

VERDICT: NOT CONVERGED
