Reviewed head: f58eaff50ee312946ba06eaae0ebe2ca78d358f3

# Round 3 — `sweep-headroom-754` — Claude — the runtime fit reads a limit the same shell writes

Subject: backlog #754 (stated headroom in the mutation sweep's shard cut), PR #672, branch `sweep-headroom-754`.
Reviewed head f58eaff5; the r2 fold under review is 78317d31. Adversarial mandate: refute the r2 fold.
REVIEW GAP: codex — alternation (round 3 runs one half; Claude this round).

```yaml
round: 3
subject: sweep-headroom-754
findings:
  - {id: F1, severity: High,   fix_induced: true,  component: ci-sweep-shape}
  - {id: F2, severity: Medium, fix_induced: true,  component: ci-sweep-shape}
  - {id: F3, severity: Low,    fix_induced: true,  component: ci-sweep-shape}
```

## ⚠ THRASHING — Phase 6 arms

Round 2's C1 (High) was fix-induced in **ci-sweep-shape**, and so are this round's F1 and F2, in the same component.
That is two CONSECUTIVE rounds with fix-induced findings in one component: by `docs/dev-process.md` → *the arming
condition*, Phase 6 (architecture review) ARMS. The pattern is one class moving between readers: r1's fold added a
text rule (no other line names `SEEDS`), r2 walked past it with shell indirection, r2's fold moved the check to run
time, and r3 (F1) walks past that through the runtime check's OTHER input, which the same shell writes. The question
for Phase 6 is not another reader. It is the threat model: is a deliberately obfuscated `ci.yml` edit in scope for
this gate at all? If it is, no reader that trusts the step's own environment can close it. If it is not, the right
fix is a stated BOUND, not more code.

## Findings

### F1 (High) — the runtime fit trusts `SWEEP_TIMEOUT_MINUTES`, which the same shell can rewrite

`scripts/check-plan-code.py:8724` — `sweep_fit_refusal(..., seeds, int(os.environ[LIMIT_VAR]))`. The
`sweep_fit_refusal` docstring (`scripts/check-plan-code.py:1936-1944`) calls the limit "the job's real limit
(`LIMIT_VAR`, already validated by `ci_deadline`)". `ci_deadline` (`scripts/check-plan-code.py:1367-1379`) checks only
that it is a whole number; it has no upper bound and nothing ties it to the job's evaluated `timeout-minutes`. The
runner exposes no such value. The env alias `SWEEP_TIMEOUT_MINUTES: *sweep-limit` is pinned only by the text reader
`sweep_limit_pin`, which has the same blindness to indirection that r2 C1 proved against the `SEEDS` reader.

**Failure scenario (replayed).** Codex's r2 edit sets the seeds by indirection, `printf -v "$var" 0,1,2`. Add the
same thing for the limit (`v=SWEEP_TIMEOUT_; v+=MINUTES; printf -v "$v" 999; export "$v"`) and the schedule runs 3
seeds under a 125-minute job. The runtime gate then passes, because its budget is 59,820 s. This was replayed in a
`git archive HEAD` copy with `CI=true GITHUB_EVENT_NAME=schedule SWEEP_JOB_START=now`, running
`check-plan-code.py --mutate . --shard0 0/38 --seeds 0,1,2`:
- `SWEEP_TIMEOUT_MINUTES=125` → rc 2, `CANNOT RUN — this sweep does not fit … 10625 s predicted, against a 7380 s
  budget`. This is the control: the gate works on honest input.
- `SWEEP_TIMEOUT_MINUTES=999` → no "does not fit" line. The run printed `TIME BUDGET — 59820s` and the PARTITION line
  and went on into `mutate_delivered`. It stopped only because this copy has no `node_modules`.

On CI the job is then killed at 125 min. The `ci_deadline` budget stop also believes 999, so it never fires first, and
the evidence goes unprinted. That is the exact outcome #754 exists to prevent, and the r2 fold's commit message says it
was closed ("refuses rc 2 before any suite runs").

**fix_induced: true, component ci-sweep-shape.** The defect is the r2 fold's own claim. Its answer to C1 reads two
inputs, and one of them is as shell-writable as the input it replaced. (The `ci_deadline` trust in `LIMIT_VAR`
predates this PR. What is new is resting the indirection fix on it.)

**Fix options (a decision, not a mechanical choice — see THRASHING above):**
- (a) State the bound. The runtime check catches indirection on `--seeds` ALONE, and an edit that also rewrites
  `SWEEP_TIMEOUT_MINUTES`, `CI` or the argv passes. Correct the `sweep_fit_refusal` docstring ("the job's real
  limit") and the commit/coordinator claim to match.
- (b) Cap `LIMIT_VAR` at runtime against a constant that fails loudly when stale. For example, refuse any limit above
  the committed `&sweep-limit` arm for that event. That needs the committed values at runtime, which the 2026-11-08
  architecture decision (no ci.yml read at run time) forbids, so it is a Phase-6 question.

### F2 (Medium) — the new step-timeout reader is a second copy of an existing rule, and it already drifted: a quoted key passes

`scripts/sweep-costs.py:460` — `_ANY_TIMEOUT = re.compile(r"(?<![A-Za-z0-9_-])timeout-minutes\s*:")`. A quoted key
puts the quote between the word and the colon, so `"timeout-minutes": 1` and `'timeout-minutes': 1` do not match.
`check-plan-code.sweep_limit_pin` (`scripts/check-plan-code.py:1427`) already counts the same thing with
`(?:^|[\s{,])["']?timeout-minutes["']?\s*:` and catches them.

**Failure scenario (replayed** with `ci_sweep_shape` and `sweep_limit_pin` over the committed ci.yml, adding one line
under the sweep step's `- name:`):

| added line | `sweep-costs --fit` reader | `sweep_limit_pin` |
|---|---|---|
| `"timeout-minutes": 1` | **shape OK** (125/65) | refused: 2 timeout-minutes |
| `'timeout-minutes': 1` | **shape OK** (125/65) | refused |
| `timeout-minutes: 1` | refused | refused |

GitHub's YAML accepts quoted keys. So `--fit` alone returns rc 0 over a step that dies after one minute. The step was
exactly r2 C2's scenario, and the C2 fix does not close it. The combined CI gates still go red, because
`sweep_limit_pin` runs in check-plan-code's self-test, so the exposure is `--fit`'s own contract, as with C2. The real
defect is structural: one rule ("ONE timeout-minutes in the sweep job") now has two implementations, and they
disagreed on the day the second was written.

**fix_induced: true, component ci-sweep-shape.** The regex is the r2 fold's.
**Fix:** `fit()` already loads `cpc` (`_load_cpc`). `ci_sweep_shape` should refuse on `cpc.sweep_limit_pin(text)`'s
problems, or import its pattern, rather than keep its own `_ANY_TIMEOUT`. Add a quoted-key case that names this.

### F3 (Low) — the runtime fit prices setup at the modelled 60 s while holding the measured elapsed time

`scripts/check-plan-code.py:8723-8724` → `sweep-costs.fit_refusal` → `need_s` adds `SETUP_S = 60`. At that point
`main()` has already called `ci_deadline`, which knows the real seconds since `SWEEP_JOB_START`. Say setup is slow, for
example a cold `npm ci` cache at 4 minutes on a nightly with ~4% to spare (`--fit`: 7104 s of 7380 s). The runtime
check then passes a run that its own model, fed the observed setup, would refuse. The `ci_deadline` budget stop still
ends the run with evidence printed, so this is not a kill. It is a prediction that ignores data it holds.
**fix_induced: true** (new code in the r2 fold), **component ci-sweep-shape**. On its own it would not be decisive for
thrashing. **Fix:** at run time, price setup as `max(SETUP_S, elapsed)`, or compare `need_s - SETUP_S` against the
remaining budget.

## Focus questions, answered

1. **One inequality?** Yes. `fits` (`scripts/sweep-costs.py:546`) is the only `need <= budget` comparison. Both
   `fit_verdicts` and `fit_refusal` call it, and the runtime check imports `fit_refusal` from the sibling file rather
   than copying it. The worst shard at run time is cut the way the run cuts it (`sweep_plan` → `sweep_partition` over
   `sweep_pool`, the same call `mutate_delivered` makes at `scripts/check-plan-code.py:2470-2475`). **But** a schedule
   CAN run more than `--fit` prices and still pass: F1 (limit by indirection). Round-robin shards are also unpriced,
   which is a stated bound. I checked whether the runtime check falsely refuses pull requests: over 300 random target
   selections of the 109 targets, cut into 38 at 65 min with one seed, **0 refusals**, and no subset's worst shard
   exceeded the full manifest's 1612 s.
2. **Step-level timeout refusal sound?** No. Quoted keys pass (F2). It catches a bare or `- `-prefixed key and a flow
   mapping. It falsely refuses the text `timeout-minutes:` inside a `run:` script line, but `sweep_limit_pin` already
   refuses that too, so the committed ci.yml cannot hold it. That case is noted, not filed.
3. **Fix-induced?** F1, F2 and F3 are all fix-induced, all in ci-sweep-shape. With r2 C1, that is **THRASHING:
   Phase 6 arms.**
4. **Mutations.** All 375 check-plan-code and 80 sweep-costs mutation anchors resolve exactly once in their files.
   sweep-costs: 80/80 killed, each by the case it names. check-plan-code: the 5 new r2 mutations were each applied in
   a separate `git archive` copy. Each made the self-test rc 1 with its named `expect` case among the `[FAIL]` lines.
   The unmutated copy fails 3 cases on a missing `node_modules`, which is environmental and present in every copy, and
   the named case is not one of them. The full 375-mutation check-plan-code sweep was **NOT RUN** (~375 × 35 s). Only
   the 5 mutations the r2 fold added were verified.

## Commands run

| command | rc | result |
|---|---|---|
| `python3 scripts/sweep-costs.py --self-test` | 0 | 66/66 passed |
| `python3 scripts/sweep-costs.py --fit` | 0 | schedule 7104 s / 7380 s (4% spare); other 3582 s / 3780 s (5%) |
| `python3 scripts/check-plan-code.py --self-test` | 0 | 509/509 passed, 35 s |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/sweep-costs.py` | 0 | 80 mutations, 80 killed, 80 attributed, 0 survivors (a diagnostic slice) |
| the 5 new check-plan-code mutations, each in a `git archive` copy + `--self-test` | 1 ×5 | each killed by its named case |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-plan-code.py` | — | **NOT RUN** (cost); see Q4 |
| anchor-uniqueness probe over both touched manifests | — | 0 non-unique anchors (375 + 80) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | growth 846.4 s, covered by an 847 s allowance |
| F1 replay: `check-plan-code --mutate . --shard0 0/38 --seeds 0,1,2`, CI=true schedule, limit 125 / 999 | 2 / past gate | 125 refused; 999 passed the fit gate into `mutate_delivered` |
| F2 replay: `ci_sweep_shape` vs `sweep_limit_pin` on quoted-key variants | — | table above |

VERDICT: NOT CONVERGED
