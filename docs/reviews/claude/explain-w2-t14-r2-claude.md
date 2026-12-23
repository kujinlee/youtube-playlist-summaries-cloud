Reviewed head: 48ae66bb01253a38daba34df25defe315b1b0b66

# explain-w2-t14 — review round 2, Claude half (Codex sits out by alternation)

Scope: the round-1 fold, `git diff 2cb1f42ee HEAD`. Context: the whole task, `git diff fa54a7f0e HEAD`.
- `git log --oneline fa54a7f0e..HEAD` gives 48ae66bb0, 2cb1f42ee, 3de83676e, 39cd1fe33.
- Worlds were built from `git archive HEAD` under `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/t14r2/`.
- No tracked file was edited.

## Checked

1. **`python3 scripts/check-regen-backlog-hook.py --self-test`** (worktree): all nine lines `ok`, `9/9 self-test cases passed`, rc=0.

2. **Each round-1 red, reproduced against the real hook path** (`.claude/hooks/regen-backlog-page.sh`). Each world is an archive copy with that hook edited.

   | World | Observed |
   |---|---|
   | CX-L1: 0xff byte in a comment | `CANNOT RUN: … is present but is not valid UTF-8 (byte 22: invalid start byte) — … No case judged.` rc=2. No traceback. |
   | CL-L3: hook chmod 000 | `CANNOT RUN: … is present but cannot be read (PermissionError: Permission denied) — … No case judged.` rc=2. It no longer claims the line is missing. |
   | CL-L2: the bare line `echo "$OUT" \| awk` | `CANNOT RUN: … holds the line \`echo "$OUT" \| awk\` with no program after it …` rc=2 |
   | CL-L2: the same line ending in a tab | Same sentence as the bare line, rc=2 |
   | CL-L2: a tab BEFORE the real program | 9/9, rc=0. The program is read. |
   | CL-L1: `'/^⚠/ {p=1; print; next'` (awk rejects it) | All four awk cases `[FAIL]`. Each got opens `AWK FAILED: awk exited 2 on …'s program: awk: syntax error at source line 1 …`, the two negative cases included. `5/9`, rc=1. |
   | Hook path is a directory | Treated as absent: the five original cases FAIL, `4/9`, rc=1 |

3. **Plan behaviour 2 / FAILS IF (hook-less tree):** an archive copy with `.claude/` removed.
   - The five original cases are `[FAIL]`. Every line names `.claude/hooks/regen-backlog-page.sh`, the two negative cases included.
   - The four r1-fold cases pass, because they build their own worlds.
   - Tally `4/9`, rc=1.
   - So "any of the five cases passes in a tree without the hook, or the suite exits anything but 1 there" is still NOT met. The clause holds exactly.

4. **Plan behaviour 4.** The fold renders the "holds no line starting" sentence from `awk_program`'s `(None, why)`, and `_self_test_body` still refuses BEFORE any case. Case 1's nested drive `main(["--self-test"], _no_awk)` still reads rc 2, as part of case 1's `(1, 2)` want, which is green.

5. **The `_DRIVING` guard** (`refused`, `_self_test_body`), read and traced.
   - It is a module-level list. `refused` appends before driving and pops in `finally`, so a raise out of `main` still pops it.
   - At top level the list is empty, so the guard can never short-circuit the top-level suite. It is only consulted inside `refused`, and only the r1-fold cases call `refused`.
   - When it does short-circuit (inside a drive), it returns a string that never equals the `(rc, bool, bool)` want. That inner run is therefore red and the outer case sees rc 1: fail-closed.
   - On the unmutated suite every driven world is refused (rc 2) before any case runs, so the guard is never reached. "Removing it changes nothing on the unmutated suite" is true, and it explains why it has no mutation.
   - Case 1's own drives (`main` over `_absent` and `_no_awk`) are not under `_DRIVING`. They are bounded instead by `if hook == _HOOK`.
   - Inside the absent-hook drive the r1-fold cases do drive one more level. Each of those worlds refuses at rc 2, so the depth is bounded at 2. No loop.

6. **The unreadable case over a root runner** (code read only; I cannot run as root here).
   - When `os.access(_unreadable, os.R_OK)` is true, the got is the `WORLD NOT BUILT: …` string. It is never `(2, True, True)`, so the case FAILS.
   - The same holds on a filesystem that ignores mode bits.
   - Fail-closed, not fail-open. Mode 0o644 is restored in `finally`.
   - The mode-000 file lives under `fixture_git.isolated()`'s per-block `TMPDIR`, which is removed on exit (`fixture_git.py`, the `isolated` docstring, backlog #512).
   - `ls $TMPDIR/regen-backlog-hook-ctl-*` after runs: 0 left.

7. **`python3 scripts/check-plan-code.py --anchors .`**: `every mutation anchor resolves exactly once — 122 manifests, 9699 entries`, rc=0.

8. **Sliced mutation run**, in an archive copy (`git init` snapshot, `node_modules` symlinked): `python3 scripts/check-plan-code.py --mutate . --only scripts/check-regen-backlog-hook.py` gave `OK — … 14 mutation(s), 14 killed, 14 attributed to the case each names, 0 survivor(s)`, rc=0.
   - The five new entries each name the r1-fold case that kills them. I traced each:
     - The `"replace"` decode makes the bad-utf8 world judged: rc 1, not 2.
     - The reworded `OSError` reason makes "cannot be read" absent from the output.
     - `if not prog` set to `False` lets awk run with an empty program, so the bare world is judged.
     - The `split("awk ", 1)` regression raises `IndexError` for the bare line, and also for the tab-before-program world, through `_safe_hook_cases`.
     - Dropping the rc/stderr check lets the two negative cases pass over the broken program.
   - **The retargeted behaviour-4 entry** (`if prog is None:` set to `if False:`) still removes the one refusal. Every present-but-programless hook is then judged, case 1's `_no_awk` drive returns rc 1 instead of 2, and case 1 is red. It tests what it did before. The refusal now merely covers four reasons instead of one.
   - `expected_mutations.py` pins 14, and `sweep-costs.json` `mutations` reads 14.

9. **`python3 scripts/check-sweep-growth.py --base fa54a7f0e`**: growth **183.7 s**, allowance **184 s** from 1 row, `OK — covered by the allowance.`, rc=0.
   **`--base origin/master`**: growth **553.7 s**, allowance **555 s** from 3 rows, `OK`, rc=0.
   - 553.7 − 183.7 = 370.0 is Task 13's growth, against its 246 + 125 = 371. The Task 14 row now stands on its own: 184 ≥ 183.7.
   - Round-1 M1 is fixed. Landing Task 13 first no longer exposes it.

10. **`python3 scripts/check-explain-waves.py --self-test`**: `246/246`, rc=0. The W-6 pin is unchanged by the fold.

11. **`python3 scripts/check-selftest-counts.py --only scripts/check-regen-backlog-hook.py`**: `1 of 109 pinned suite(s) verified by running them`, rc=0. It reads the docstring's `# 9 cases` against the observed 9.

12. **`python3 scripts/check-fixture-variation.py scripts/check-regen-backlog-hook.py`**: `fixture variation OK — 3 parameter(s) examined …`.
    - The rewritten `main.argv` exemption ("THREE call sites") matches the code: case 1's two drives plus `refused`.
    - The rewritten `awk_program.hook` reason lists the r1-fold worlds, which matches the code.

13. **Consumers of the 5 → 9 count.** `grep -rn regen-backlog-hook` over `scripts/`, `.github/` and `docs/marketplace/`, excluding the suite and its manifest, finds these consumers:
    - `check-explain-waves.py` W-6: the pin reads only the step's command text.
    - `ci.yml`: the step runs `--self-test` and reads its rc.
    - `check-selftest-counts.py`: reads the declared count, which is now 9 and verified.
    - `check-shipping-sets.py` edge pin, `shipping-sets.json`, `components.json`: file membership only.
    - `check-plan-code.py`: list membership and comments.
    - `check-fixture-variation.py`: exemptions.

    None parses "5/5" or a five-case tally. No consumer is harmed by the deviation. The plan's W-6 row carries no `--require`, so no case-name requirement is pinned.

## Findings

**L1 — LOW — plan line 1182 and the Task 14 behaviour table (`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Task 14), and the `ci.yml` step comment above `check-regen-backlog-hook self-test`. VERIFIED.**
- The fold's summary says "the plan's 'five cases / 5/5' now reads 9/9", but the plan file is not in the fold's diff. It still says "five cases" under **Interfaces → Produces**, and behaviour 1's Expected is still `5/5`. The `ci.yml` comment still says "the /backlog regen hook's five cases".
- The deviation is stated only in `docs/reviews/coordinator/explain-w2-t14-r1-coordinator.md`.
- Failure scenario: a later task, or the wave-2 acceptance reader, checks behaviour 1 against the plan, sees `9/9` where the plan says `5/5`, and has to find a review document to learn why.
- No machine consumer reads it (item 13), so this is documentation only.
- Fix, if wanted: amend behaviour 1 to "9/9 (the five moved cases plus four r1-fold refusal/awk cases)", or note the deviation in the PR body.

**Not findings, recorded as bounds (UNVERIFIED):**
- **The new stderr check, `if r.returncode != 0 or r.stderr`, has only run under macOS's BWK awk (`awk version 20200816`).** gawk and mawk are not installed here.
  - On `ubuntu-latest`, `awk` is gawk or mawk.
  - The real program has no escapes and no locale-sensitive construct that either is known to warn on, so I expect no stderr.
  - If one did warn, the result would be a red CI step, fail-closed, not a silent pass.
- **The unreadable case cannot pass under root:** item 6 shows it fails there. A root CI or acceptance runner would therefore show a red case rather than a green one. That is the stated bound, and it is fail-closed.

No BLOCKER, HIGH or MEDIUM.
- All four round-1 LOWs and the shared M1 are fixed, each reproduced in a world.
- The plan's FAILS IF holds exactly: rc 1, with the five original cases red, in a hook-less tree.
- `_DRIVING` can never skip a top-level case.
- 14/14 mutations are killed and attributed.
- The growth figures are the guard's own.

VERDICT: CONVERGED
