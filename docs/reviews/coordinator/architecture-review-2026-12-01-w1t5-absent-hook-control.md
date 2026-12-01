# Architecture review (Phase 6) — PR #671, explain wave 1 Task 5: the absent-hook control in `check-regen-features-hook.py`

- **Subject:** `scripts/check-regen-features-hook.py` at `b9916dcc`, the component `absent-hook-control`: case 1's
  nested `main(["--self-test"], _absent)` run (`:136-141`), `_fail_names` (`:86-91`), `CASES` (`:51-56`), the
  `hook == _HOOK` guard and its defaults (`:134-136`). Also its CI-side reader, `hook_suite_rule` in
  `scripts/check-explain-wave1.py` (`:337-339`).
- **Armed by:** THRASHING. Round 2's C1 came from round 1's fold. Round 3's H1 and M1 came from round 2's fold. All
  are in this control (`explain-w1-task5-r{1,2}-coordinator.md`, `claude/explain-w1-task5-r3-claude.md`).
- **Read first:** `CONTEXT.md`, `docs/adr/0014-a-guards-main-is-drivable.md`, `docs/review-method.md` (the stop
  condition, *can a redesign remove it?*, the arming condition), the two coordinator round documents, the five
  review halves of rounds 1 to 3, plan Task 5, and the precedent
  `architecture-review-2026-11-30-w1t1-suite-target.md`.
- **Changed by this review:** this file only. No code and no other document.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted with file:line). **[I]** = inferred.
- **Baseline [M]:** `git archive b9916dcc` in the session scratch directory, made a git repository there, with
  `node_modules` linked from the main checkout. Python 3.14.4. At the head: the hook suite is 4/4, rc 0; with the
  hook deleted it is 0/4, rc 1, four named `[FAIL]` lines; `check-main-drivable.py` is OK (route `param`);
  `check-fixture-variation.py` is OK.
- **NOT RUN by me:** the full mutation sweep, `check-sweep-growth.py` (it needs `origin/master`),
  `check-selftest-counts.py` (I have no result from it), `check-ratchet-contract.py`,
  `check-shipping-sets.py`, CI. Nothing on GitHub was read. Treat each as not run.
- **Instruments:** all on copies, never the worktree. Scratch directory:
  `/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/ca92d502-e60f-45ae-8940-518395e3c285/scratchpad/p6w1t5/`.
  - `tools/mk.py`: builds three prototypes of the script from the head's text (A, B, C below).
  - `tools/attack.py`: applies each mutant to a tree, runs the suite with the hook present and with it deleted,
    and reads the red names with the real `check-plan-code.parse_fail_names`.
  - `tools/own2p.py`: the one mutant that was also run through the real CI target.
  - `protoC.diff`: the recommended prototype, 178 lines, four files.

## Conclusion

**The thrashing is structural, and one redesign removes it: the control must compare the cases' values, and must
stop reading the suite's printed output. Fold it now, together with one clause in the CI-side reader. One measured
mutant passes every gate at the head, both the suite and the CI target, and the fold closes it.**

1. **The thrashing is structural: yes.** The control ran the whole suite and then read what it printed. Printed
   text is written by the code under test, so each round's stronger parse was beaten by a mutant that printed
   more: an rc (round 1), a line count (round 2), the real case names (round 3). The next step, the tally, would
   be beaten the same way. *Can a redesign remove it?* Yes **[M]**: prototype C reads no output, and every mutant
   of rounds 1 to 3 that forges through stdout dies in it by the case its entry names.

2. **The redesign to fold now** is prototype C (`protoC.diff`), in two files of code.
   - **`scripts/check-regen-features-hook.py`** (172 lines to 167):
     - **Added:** `hook_cases(h)`, a function inside the suite body that returns the three hook-running cases as
       `(name, got, want)` values. The suite loops `check` over `hook_cases(hook)`.
     - **Changed:** case 1 asserts, over `hook_cases(_absent)`, that the list of cases whose got equals their want
       is empty, and that the cases whose got names the absent path are exactly `CASES[1:]`. The second clause is
       what stops an emptied `hook_cases` passing "none pass".
     - **Deleted:** `_fail_names`, the stdout capture that was parsed, `_want_nested`, `_nested_named`, and the
       defaults that equalled the want.
     - **Kept, and narrowed:** one drive of `main(["--self-test"], _absent)`, for its exit code alone, with its
       output discarded unread. Its default is `None`, which is not the want, so skipping the branch is red. It
       stays because ADR-0014's guard needs it: without any drive, `check-main-drivable.py` goes red **[M]**.
     - **Not `hook_cases(h, broken)`:** a second parameter is refused by `check-fixture-variation.py` as never
       varied **[M]**. The closure form passes that guard with no exemption edited **[M]**.
   - **`scripts/check-explain-wave1.py`, `hook_suite_rule`** (round 3's L1, decided: fold now, not file):
     - **Added:** the last non-blank line must be `0/4 self-test cases passed`, beside rc 1 and four `[FAIL]` lines.
     - **Why now:** the in-suite control runs over a path the case built. The CI target is the only witness over
       the REAL hook path, and it is the last reader of printed text in this component. Mutant own 2' passes the
       suite 4/4 and reads MET at the head; with the clause it reads NOT MET **[M]**.
     - **Its suite stays at 80 cases:** one existing case's input gains the tally, and another gains a third element.
   - **Mutations** (`scripts/mutations/check-regen-features-hook.json`, 4 to 5; the pin in
     `expected_mutations.py` and the count in `sweep-costs.json` and its note follow):
     - **Entries 1 to 3: unchanged.** Their anchors still resolve, and each dies by the case it names **[M]**.
     - **Entry 4 (the fake path-naming `[FAIL]` line): deleted.** No reader of printed lines is left, so it is
       entry 3 again with a print that nothing reads. It still dies by case 1 **[M]**, but it proves nothing new.
     - **New entry: `hook_cases` returns nothing.** It dies by case 1, through the `CASES[1:]` clause **[M]**.
     - **New entry: the drive of `main` is skipped (`if False:`).** It dies by case 1, through the `None`
       default **[M]**. This is round 3's M1, mutant B.
     - **One new entry in `check-explain-wave1.json`:** the tally clause removed. It dies by the case
       `hook-suite-without-hook: rc 1 with three [FAIL] lines is NOT MET` **[M]** (79/80).
     - **Sweep cost:** one more mutation at this target's 1 s row and one more at the wave-1 target's 33 s row.
       Both need growth rows. I did not run `check-sweep-growth.py`.
   - **Comments to correct in the fold:** the `CASES` comment (`:49-50`) and the `check` comment (`:110-111`,
     "counts exactly those lines") describe the old readers. The prototype rewrites the first only.

3. **To the backlog, one row each:**
   - *A suite whose exit code ignores its failures survives its own mutation sweep.* `return 1 if failures else 0`
     turned to `return 0` leaves rc 0 with a `[FAIL]` line printed, and the harness reads rc. Head and prototype
     alike **[M]**. Only the CI target's `rc == 1` sees it. This is a bound of the harness, not of this script.
   - *`check-regen-features-hook.py`: `main` dropping its world dies by a crash, not by a named case.*
     `self_test(hook)` turned to `self_test()` recurses until `OSError: File name too long`. Head and prototype
     alike **[M]**. Red, but unattributable.
   - *Other suites that read their own nested `--self-test` output have not been searched.* A grep for
     `main(["--self-test"]` names seven scripts **[I]**: I did not open them.

4. **Round 4 is owed, and it is the cap.** The fold rewrites the control, so it gets one review half. By
   alternation that half is Codex, with `REVIEW GAP: claude — alternation`. Its findings are FILED unless a
   BLOCKER. It should check:
   - that no line of the suite reads printed output any more, and that `_fail_names` has no caller left;
   - the hook-deleted tree: rc 1, `0/4`, four `[FAIL]` lines, one per `CASES` name, each naming the path;
   - each of the five entries dies by the case it names, read from the harness's own report;
   - `check-main-drivable.py`, `check-fixture-variation.py`, `check-selftest-counts.py` and
     `check-sweep-growth.py` on the fold's tree, since I ran only the first two;
   - `--run --only hook-suite-without-hook` reads MET on the fold's tree.
   - ⛔ **The brief must name the two survivors below as the known floor**, or the round reports them again.

**The floor: what survives the prototype, and why no reshaping removes it [M].**

| Survivor | What it is | Seen by |
|---|---|---|
| own 1: the control's filter `if got == want` turned to `if False` | an edit of the assertion itself | nothing |
| r3 C: the `main` drive replaced by `_nested_rc = 1` | an edit of the observation itself | nothing |
| own 2, own 2': the absent branch passes only for the REAL hook path | the control's world is not the real one | the CI target, with the tally clause |
| own 6: the suite's rc ignores failures | the harness reads the rc the mutant broke | the CI target's `rc == 1` |

The first two are one class: an assertion edited into its own expected constant. Every assertion has that point.
Prototype A has one such point, prototype C has two, and the head had four (the branch, the defaults, the parse
and the redirect). This is the stop condition's second row: the same finding survives every reasonable reshaping,
so it is not a mechanism defect.

**The observations that would make this conclusion wrong:**

- **A mutant in the code under test that passes prototype C with the hook present, and also reads MET on a tree
  without the hook.** I found none in 13 attacks. Thirteen is my corpus, not a rate.
- **A reader outside these two scripts that depends on the nested run's printed lines.** A search of `scripts/`
  for `_fail_names` found only this file **[M]**.
- **A second line after the tally on a hook-deleted run.** The tally clause would then read NOT MET. The real
  target reads MET on the prototype tree **[M]**, on Python 3.14.4 only.

## 1. The finding chain

| Round | Finding | What the control read | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r1 M1 | rc 1 is guaranteed by the nested case 1, so cases 2 to 4 could pass unseen | the nested rc | no | **yes** | mechanism |
| r2 C1 | a fake path-naming `[FAIL]` line makes four | the count of red lines | **yes** (r1 counted) | **yes** | mechanism |
| r3 H1 | fake lines carrying the real case names make the right set | the names on red lines | **yes** (r2 named) | **yes** | mechanism |
| r3 M1 | `if hook == _HOOK:` turned to `if False:` passes, because the defaults equal the want | nothing | **yes** (r2 set the defaults) | **yes** | mechanism |
| r3 L1 | `hook_suite_rule` counts red lines | the count of red lines, in CI | no | **yes** (the tally) | mechanism |

Each fold answered its finding correctly and each made the parse stronger. None changed what was parsed.

## 2. The candidates

| | What it is | `check-main-drivable.py` | `check-fixture-variation.py` | Points where one edit deletes the control |
|---|---|---|---|---|
| head | nested run, output parsed by case name | OK **[M]** | OK **[M]** | 4 |
| **(A)** round 3's proposal | values only, no drive of `main` | **red**: `no suite call reaches main()` **[M]** | not run | 1 |
| **(B)** A plus the rc drive, `hook_cases(hook, broken)` at module level | values, plus `main` for its rc | OK **[M]** | **red**: `hook_cases(broken=…)` never varied **[M]** | 2 |
| **(C)** B with `hook_cases(h)` a closure of the suite body | the same | OK **[M]** | OK **[M]** | 2 |

- **(A) is the cleanest control and cannot land as it is.** It would need a new `MAIN_DEBT` pin, which loosens a
  ratchet and sets aside an accepted ADR. ADR-0014 is not re-litigated here.
- **What the rc drive in (C) claims, exactly:** `main`, pointed at a world the case built, returns 1. It cannot
  see whether cases 2 to 4 passed (round 1's M1), and it no longer needs to: the values see that. Its comment in
  the prototype says so.
- **An alternative I considered and did not build:** harden the parse once more by requiring the nested tally
  `0/4`. It beats round 3's mutant A and loses to a mutant that prints a tally. It is round 4 of the same chain.

## 3. The mutant table

Each cell is `rc / tally / red cases as parse_fail_names reads them`, with the hook present. Case numbers index
`CASES`. **Killed** means rc is not 0 and the red names include the case the entry names (case 1, or case 2 for
manifest 2). All **[M]**, by `tools/attack.py`.

| Mutant | Head `b9916dcc` | Prototype A | Prototype C |
|---|---|---|---|
| none | 0 / 4/4 / none | 0 / 4/4 / none | 0 / 4/4 / none |
| manifest 1: `_present` returns True | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed |
| manifest 2: `_warned` accepts a silent rc 0 | 1 / 3/4 / 2: killed | 1 / 3/4 / 2: killed | 1 / 3/4 / 2: killed |
| manifest 3 = **r1 M1**: the absent branch returns `rc=0` | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed |
| head's manifest 4 = **r2 C1**: a fake path-naming line | 1 / 3/4 / 1: killed | 1 / 3/4 / 1 and two `fake:` names: killed | 1 / 3/4 / 1 and two `fake:` names: killed (on B, same code) |
| **r3 A**: fake lines with the real names | **0 / 4/4: SURVIVES** | 1 / 3/4 / 3, 4, 1: killed | 1 / 3/4 / 3, 4, 1: killed |
| **r3 B**: the guard turned to `if False:` | **0 / 4/4: SURVIVES** | no such line | 1 / 3/4 / 1: killed |
| **r3 C**: the nested run replaced by rc 1 and four printed fakes | **0 / 4/4: SURVIVES** | no such line | **0 / 4/4: survives** (the floor) |
| own 1: the control's filter turned to `if False` | no such line | **0 / 4/4: survives** (the floor) | **0 / 4/4: survives** (the floor) |
| own 2: the absent branch passes only the real path | **0 / 4/4: SURVIVES** | **0 / 4/4: survives** | **0 / 4/4: survives** |
| own 2': own 2 plus a fake named `[FAIL]` line | **0 / 4/4: SURVIVES** | **0 / 4/4: survives** | **0 / 4/4: survives** |
| own 3: `hook_cases` returns `[]` (new manifest 4) | no such line | 1 / 0/1 / 1: killed | 1 / 0/1 / 1: killed |
| own 4: `hook_cases` drops the empty-stdin case | no such line | 1 / 2/3 / 1: killed | 1 / 2/3 / 1: killed |
| own 5: the CANNOT RUN sentence stops naming the path | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed |
| own 6: the suite's rc ignores failures | **0 / 3/4 / 1: survives** | **0 / 4/4: survives** | **0 / 3/4 / 1: survives** |
| own 7: `main` drops its world | 1 / no tally / none: a crash | **0 / 4/4: survives** | 1 / no tally / none: a crash |
| own 8: the control runs the real hook, not the absent path | no such line | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed |
| own 9: the absent branch passes empty stdin only | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed | 1 / 3/4 / 1: killed |

The mutation harness itself, `check-plan-code.py --mutate . --only scripts/check-regen-features-hook.py` **[M]**:

| Tree | Manifest | Result | rc |
|---|---|---|---|
| prototype B | the head's four entries | 4 mutations, 4 killed, 4 attributed, 0 survivors | 0 |
| prototype C | the proposed five entries | 5 mutations, 5 killed, 5 attributed, 0 survivors | 0 |

## 4. The hook-deleted tree, and the CI target

The suite with `.claude/hooks/regen-features-page.sh` deleted **[M]**:

| Tree | rc | Tally | Red lines |
|---|---|---|---|
| head | 1 | 0/4 | four, one per `CASES` name |
| prototype A | 1 | 0/4 | four, one per `CASES` name |
| prototype C | 1 | 0/4 | four, one per `CASES` name |

The real target, `check-explain-wave1.py --run --only hook-suite-without-hook` **[M]**:

| Tree | Suite, hook present | The target reads | rc |
|---|---|---|---|
| prototype C with the tally clause, no mutant | 4/4 | MET: `rc 1, 4 [FAIL] lines — 0/4 self-test cases passed` | 0 |
| head with own 2' | 4/4 | **MET**: `rc 1, 4 [FAIL] lines` (two of the four are fakes; two cases passed) | 0 |
| prototype C with the tally clause, with own 2' | 4/4 | NOT MET: `rc 1, 4 [FAIL] lines — 2/4 self-test cases passed` | 0 |

The middle row is the escape at the head: a tree without the hook passes two of its four cases, the suite is
green where the hook is present, and CI's target reads MET. `check-explain-wave1.py --self-test` on the
prototype is 80/80, rc 0, 35 s **[M]**.

## 5. What I did not establish

- **The sweep cost of the fold.** Two new mutations, about 1 s and 33 s by the cost rows. The allowance was 73 s
  against 71.8 s measured in round 3, so new growth rows are needed. Not run.
- **`check-selftest-counts.py` on the prototype.** The pinned count stays 4 by reading **[I]**: the suite still
  runs four `check` calls. I have no result from the guard itself.
- **Whether own 6 reads NOT MET through the real target.** The rule requires `rc == 1` and the mutant returns 0
  on the hook-deleted tree **[M]**, so it follows **[I]**. I did not run the target over it.
