Reviewed head: 87f9ef42c7840f4980bddd9022f1c92766f9449d

# Explain wave 1, plan Task 5, review round 1 — Claude half (adversarial)

Subject: PR #671, branch `explain-w1-s4-hook-cases`, plan Task 5 "`check-regen-features-hook.py`" (slice S4, backlog
#762, spec §5 row 4, cut D). The change is `git diff origin/master...HEAD`, the merged master excluded: the new suite
and its manifest, the four hook cases removed from `gen-features-page.py`, and the pins in `components.json`,
`shipping-sets.json`, `check-fixture-variation.py`, `check-plan-code.py`, `check-selftest-counts.py`,
`check-shipping-sets.py`, `expected_mutations.py`, `sweep-costs.json`, `sweep-growth.jsonl` and `ci.yml`.

Read: plan Task 5 (interfaces, behaviours 1–5, Steps 1–5, FAILS IF); the whole diff; the new script in full;
`check-explain-wave1.py` `hook_suite_rule`, `suite_passes_rule` and the four targets; `fixture_git.isolated`;
`check-sweep-growth.py`'s pricing of a target with no base row.

## What was run (experiments in `git archive` copies under the scratch dir; nothing changed in the worktree)

| Check | Where | Result |
|---|---|---|
| `check-regen-features-hook.py --self-test` | worktree, HEAD | rc 0, `4/4` — behaviour 1 **holds** |
| same, hook deleted | `git archive HEAD` copy | rc 1, `0/4`; four `[FAIL]` lines at column 0, each naming `.claude/hooks/regen-features-page.sh` — behaviour 2 **holds** |
| `gen-features-page.py --self-test`, hook deleted | same copy | rc 0, `72/72` — behaviour 4 **holds** |
| Coverage moved, not lost (behaviour 5) | diff vs origin/master | the four cases are present under their old names; 76 − 4 = 72, + 4 in the new suite. Cases 3 and 4 are byte-identical apart from the `hook` argument; cases 1 and 2 are strictly stronger (a control is added to each). No mutation in `gen-features-page.json` named a moved case. The generator no longer contains `regen-features-page`, `claude/hooks`, `_HOOK` or `_run_hook`. **Holds** |
| Mutation `the presence case passes when the hook is absent`, applied by hand, reds read with `check-plan-code.parse_fail_names` | copy | rc 1, reds `['the hook this suite runs is present — …']` = its `expect`. **Dies by the named case** (via the `_present(_absent)` element) |
| Mutation `the warned case accepts a silent exit 0`, applied the same way | copy | rc 1, reds `['an unreadable payload is WARNED about, and still exits 0']` = its `expect`. **Dies by the named case** (via the `_broken` stand-in) |
| Step 1 red at origin/master: `check-explain-wave1.py --run --only closure-generator,closure-runner,generator-suite-without-hook,hook-suite-without-hook` | `git archive origin/master` copy (git-initialised) | NOT MET (names `hook-regen-features-page`, 20 components), NOT MET (1 outside), NOT MET (`72/76`), NOT RUN (script absent) — exactly the plan's Step 1 |
| `check-explain-wave1.py --self-test` | worktree | rc 0, `80/80` |
| `check-explain-wave1.py --run --require <the CI list, with the four new ids>` | worktree | rc 0, `14 met, 0 not met, 1 not run`; the NOT RUN is `server-suite-wave1-only` (240 s timeout on this loaded host), which is not in the required list. All four new required ids MET (`hook-suite-without-hook — rc 1, 4 [FAIL] lines`) |
| `check-shipping-sets.py --self-test` (holds the 371 / `9a002bafc42842be` edge pin and the 111 count) | worktree | rc 0, `202/202` |
| `check-fixture-variation.py --self-test` | worktree | rc 0, `67/67` |
| `check-selftest-counts.py --self-test` | worktree | rc 0, `60/60` |
| `check-main-drivable.py --self-test` | worktree | rc 0, `462/462` |
| Recursion (brief: can case 1 recurse or pass vacuously?) | code + the mutation runs above | it does not recurse: nesting happens only when `hook == _HOOK`, and the nested call passes `_absent`. Nested `isolated()` blocks restore correctly (outermost restores last); `_ctl` lands inside the block's `TMPDIR` and is removed with it. Not vacuous for the rc clause, but see M1 |
| `sweep-growth.jsonl` row (49 s) | `check-sweep-growth.py` | a new target is charged at least the BASE's defaults (its own case "a new target hand-priced cheap is charged at least the base's defaults"): 2 × 11.868 + 24.278 = 48.0 s, so 49 s covers it. The 1 s hand-timed row is 0.28 s × 1.44 = 0.40 rounded up; I re-measured the suite well under 1 s. **Holds** |

Not run: the whole-repository `check-fixture-variation.py` and `check-selftest-counts.py` (no `--self-test`) were
started but had not finished when this was written; the self-tests and the CI-form target run above cover the pins.
I did not run the `check-plan-code.py --mutate` harness itself. Both manifest anchors occur exactly once in HEAD's
file (asserted by the script that applied them).

## Findings

### M1 — Medium — the in-suite absent-world control cannot see cases 2–4 PASS over a missing hook

`scripts/check-regen-features-hook.py:113-123` (the `_nested_rc` drive and case 1), `:61-65` (`_run_hook`'s absent
branch).

The comment above case 1 says the nested run of the whole suite over `_absent` is this suite pointing `main` at a
world it built (ADR-0014), and the FAILS IF in the docstring begins "the hook is absent: every case fails". The only
assertion on that nested run is `_nested_rc == 1`. That rc is guaranteed by the nested case 1 alone, because
`_rel(_absent)` is an absolute temp path and never equals `HOOK_REL`. The nested run would be red even if the three
hook-running cases PASSED over an absent hook, which is the property the control claims to witness.

**Failure scenario, measured.** Change `_run_hook`'s absent branch to `return "rc=0"`, which is the "a missing hook
reads as a silent pass" defect the CANNOT RUN sentence exists to prevent. Then:
- at HEAD with the hook present: `4/4`, rc 0. The suite is green and no manifest entry kills the mutation;
- in a copy without the hook: rc 1 with only **2** `[FAIL]` lines. Cases 3 and 4 pass over a hook that is not there.

Only CI's `hook-suite-without-hook` target catches it, through `hook_suite_rule`'s count of exactly four. The
mutation sweep does not, and neither does the suite that claims the property. This coverage was not lost in the
move: master's version had the same gap, since its case 1 was `_HOOK.is_file()` alone. But the new nested control
claims the property and does not test it, and nothing in the sweep would notice it degrading.

**Control.** Red at HEAD: the mutation above survives the suite (`4/4`). Green with the defect absent: assert on the
nested run's captured output instead of only its rc. It should have exactly four lines starting `[FAIL] `, each
containing `_rel(_absent)`. Equivalently, add `_run_hook("", _absent).startswith("CANNOT RUN")` to case 1's tuple.
Then the mutation goes red by case 1's name. Add it to the manifest as a third entry: "the absent branch of
`_run_hook` reads as a silent pass", with `expect` set to case 1.

### L1 — Low — the `main.argv` EXEMPT reason's last clause is false

`scripts/check-fixture-variation.py:1508`: "…and a second suite-driving call site would recurse". It would not. The
guard at `check-regen-features-hook.py:116` (`if hook == _HOOK`) nests only from the outermost run, so a second call
`main(["--self-test"], <any non-real path>)` returns without recursing. Only passing the REAL hook recurses, and that
is the `main.hook` entry's reason, which is true. The `main.argv` reason should give its real justification: the only
other argv is the usage branch (rc 2), which reads no world. Better still, that branch could get a case, since today
no case covers it.

**Control.** Read the guard at line 116. A second nested call over `_absent` makes `self_test(_absent)` take the
`hook != _HOOK` path and return.

### Observation (not a finding)

The recursion guard depends on `main` forwarding `hook` into `self_test`. A mutant `return self_test()` would
recurse until `RecursionError`. That fails loudly with a traceback, not vacuously, so it is acceptable as written.

## Verdict on the brief's questions

1. Behaviours 1–5 and the FAILS IF: **hold**, measured above.
2. In-case controls: both **work** for the two listed mutations, which die by their `expect`. Case 1's nested drive is
   weaker than its comment claims (M1).
3. Case 1's drive through `main`: it does not recurse. It is not vacuous for the rc-return clause (a
   `return 1 if failures else 0` → `return 0` mutant turns `_nested_rc` to 0). It is vacuous for the "each case fails"
   clause (M1).
4. EXEMPT entries: `main.hook` is true; `main.argv`'s last clause is false (L1).
5. Pins: 111, 371 / `9a002bafc42842be`, `expected_mutations` 2, the 1 s cost row and the 49 s growth row are each
   consistent with the guards that hold them (their self-tests green).
6. `--require` additions: all four MET at HEAD; at origin/master three were NOT MET and one NOT RUN.

VERDICT: NOT CONVERGED
