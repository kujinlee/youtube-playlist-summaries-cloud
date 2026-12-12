Reviewed head: 6493004c37c611433f15ad9ed9ebf0aab820b6f3

# fix-942-usage-pace-parallel — round 1, Claude half (adversarial)

Subject: `git diff origin/master...HEAD` (89e8fe63c, 6493004c3), backlog #942.

## What was run

| Check | Result |
|---|---|
| `python3 scripts/check-usage-pace.py --self-test` (branch HEAD, idle) | rc 0, last line `447/447 self-test cases passed` (28.7 s wall) |
| New mutant `_two_five = 82.5` -> `75.1`, run by hand in a scratch copy of `scripts/` + `.claude/hooks` | rc 1, `446/447`; the ONLY red is `⭐ backlog #942: …and still attaches it when the hook evaluates 300 s after the reading was stamped` (the case the manifest names) |
| Probe mutant: `read_payload(..., deadline: float = 5.0)` on the branch | rc 1, `445/447`; red ONLY on the two `run-hook: … stdin writer stays OPEN …` cases, each `got (0, False, …)` — rc 0 and the deny/CANNOT RUN correct, only the timing conjunct fails |
| Probe mutant: `read_payload(..., deadline: float = 2.2)` on the BRANCH | rc 0, `447/447` — survives |
| Same 2.2 s probe on `origin/master`'s `check-usage-pace.py` | rc 1, the same two `stays OPEN` cases red (`got (0, False, 'deny')`, `got (0, False, True)`) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | rc 0: growth 11.1 s, allowance 12 s from 1 row |
| Manifest length `scripts/mutations/check-usage-pace.json` | 224, matches `expected_mutations.py` pin 224 |

## Refutation items

1. **process_time on the parse case — not refuted.** `day_start` (scripts/check-usage-pace.py:398) is pure: no I/O, no
   child, no sleep; its loop is in-process Python string work, and `meter_row` is a pure memoised JSON parse. The
   regression the case names (19.3 s, r3 C1) was parsing every blank line as JSON, which is CPU in this process, so
   `time.process_time()` (whole-process CPU, all threads) still counts it. The case was already a weak witness before
   this branch (the comment beside it says memoisation made timing unable to tell the skip's removal apart; the
   counted `meter_row` spy is the real witness), and no mutant names it before or after. Nothing lost.
2. **Differential bound — partly refuted; see CL1-M1.** A hook that blocks on open stdin to the 10 s kill still fails
   by rc (`"alive past 10 s"`), and the closed-stdin baseline is representative of start-up (the hook compiles a fresh
   temp copy of the guard each run via `usage-pace-run.sh`, so the baseline warms no cache the held run reuses). But
   subtracting start-up while keeping the same 1.5 s margin widens what the case admits by the start-up itself:
   a hook that ignores the 1 s deadline and waits 2.2 s was red on master and is green here (measured above).
3. **"No mutants for the load fixes" — true as worded (old vs new form), incomplete in substance; see CL1-L1.** All
   four existing r4 X1 mutants on these cases die by rc or decision, not by timing (daemon=False and the two
   no-deadline reads hang to the 10 s kill; the subagent-report one changes the decision). The new 75.1 mutant dies by
   exactly the case it names.
4. **Pin/count/sweep-growth — accurate.** 446 -> 447 cases (self-test prints 447), 223 -> 224 mutations (manifest
   length 224), sweep growth 11.1 s within the 12 s row. The backlog closure note has one figure that disagrees with
   the code comment (CL1-L2).

## Findings

### CL1-M1 (Medium) — the held-open-stdin bound got looser by the hook's start-up, undisclosed

`scripts/check-usage-pace.py:2998` and `:3004` now assert `took_h - base_h < READ_DEADLINE_S + 1.5`. On master the
assertion was `took_h < READ_DEADLINE_S + 1.5`, and the 1.5 s margin then had to cover the hook's start-up (0.5 s
idle, per the comment at :2957-2959) as well as slack. Subtracting start-up and keeping 1.5 s widens the admitted
read-wait from about 2.0 s to about 2.5 s on an idle machine.

Evidence: changing `read_payload`'s default to `deadline: float = 2.2` (the hook waits 2.2x its contract) leaves this
branch at `447/447`, while the same edit on `origin/master`'s file is red on both `stays OPEN` cases. So this fix
lets through a defect that master catches, and nothing records the change. The comment at :2962 says only that
"every r4 X1 mutant stays red", which is true, but those mutants all hang to the 10 s kill. The case titles still say
"within the deadline + 1.5 s".

Fix, either: (a) shrink the margin to match what was subtracted (for example `READ_DEADLINE_S + 1.0`), after checking it
under the same load harness that gave 0 of 16 red; or (b) keep 1.5 s and STATE the bound in the comment and the case
title (the hook's read-wait beyond its own start-up may reach about 2.5 s before the case goes red), with CL1-L1's
mutant pinning that edge.

### CL1-L1 (Low) — the timing conjunct of the two `stays OPEN` cases has no mutant; one can be written that dies

`scripts/mutations/expected_mutations.py:2681-2684` says the load fixes have no mutation because "no deterministic case
can tell them apart". That is true of old form vs new form. It is not true of the timing conjunct itself: the probe
`read_payload(..., deadline: float = 5.0)` is red ONLY by that conjunct (rc 0, decision correct, `got (0, False, …)`)
on both cases, with a 2.5 s margin of its own to the bound and 5 s to the 10 s kill. Without such a mutant, an edit
that makes the conjunct vacuous (an inflated `base_h`, or a `startup()` that times the wrong call) survives the whole
manifest, because every existing r4 X1 mutant dies by rc. This was already true on master (the fixed bound had no
witness either), so it is not a regression. Suggest adding the 5.0 s deadline mutant naming both `stays OPEN` cases
(about 12 s of sweep time).

### CL1-L2 (Low) — backlog closure note and code comment give different figures for the held-open hook under load

`docs/backlog.md:920` says "the two held-open-stdin hooks under 2.5 s (2.38–3.02 s …)", while
`scripts/check-usage-pace.py:2960` says the held-open run "measured 2.76–3.02 s". A 2.38 s reading would have passed
the old bound, so the two ranges describe different sets (perhaps the backlog one covers both hooks and the comment
one only the wake). Make one of them name its set, or make them agree.

### CL1-L3 (Low) — the baseline and held-open timers start at different points

`startup()` (:2963-2967) starts its clock before `subprocess.run`, so it includes fork/exec of bash. `held_open()`
(:2974) starts its clock after `Popen` returns, so spawn cost is not included. The difference is therefore understated
by the spawn cost. That is milliseconds when idle and larger under load, and it loosens in the same direction as
CL1-M1. Start `held_open`'s clock before `Popen`, or note the asymmetry.

VERDICT: NOT CONVERGED
