Reviewed head: 16a09587d8380354e5c7a4486b688da5e421928e

Subject: `git diff 8c47ba9b2..HEAD`. All trials ran on scratch copies (`git archive` of both commits, a scratch HOME, a failing `gh`), one suite at a time, with `PLAN_CODE_MUTATION_RUN=1` as in the sweep unless said otherwise. "Old" is the suite at 8c47ba9b2, "new" the one at the head. Unmutated: old 238/238 in 56 s, new 240/240 in 27 s; without the marker, new 242/242 in 33 s.

## Findings

### CL3-1 MINOR: a subagent's child is no longer started as a process, and two mutants the old suite kills pass the new one

**Place:** `scripts/compaction-state.py:2978-2987`, the case "⭐ #1105: a subagent's capture goes to a folder of its own ...", behind the switch to `in_process` above it.

**Claim (A):** no production mutant that the suite at 8c47ba9b2 kills is passed by the new one.

**Instead:** two are.

| Mutant, in production code | Old | New |
|---|---|---|
| A subagent's print child gets 0.04 s: `run_child("--print-child", payload, home, 0.04 if agent else left(aux_timeout), now, child=child)`. Python does not start in that time, so no subagent is ever shown its capture | rc 1, 237/238, the case above fails | rc 0, 240/240 |
| A subagent's print child relies on something the capture child left in memory (`--capture` sets a module global; `--print-child` returns 1 for an `agent_id` when it is missing). Two processes share no memory | rc 1, 237/238, the same case | rc 0, 240/240 |

A third is caught without a name. A subagent's child that leaves with status 1 through `atexit`: old, the same case fails; new, 240/240 passed and exit status 1, because the handler was registered in the suite's own process. The sweep needs a named case.

**Why:** `in_process` times `main` without the interpreter's start, and `own` is one module for all the children. The time limit that round 1 added (CL1-1) sees a child whose `main` is slow, not a limit too short to start one. The main agent's children are still real in the case before it, so only what depends on `agent` is lost. This is not the declined CX1-1 (the entry point): both mutants are in the parent's call or in the child's `main`.

**Severity:** MINOR, as CL1-1 was for the same class. No mutation in the manifest is affected and the product code is unchanged. But backlog #1134's own line says "Fails if: ... a case loses what it checks", and this case does.

**Smallest fix, tried:** put `real_run_capture` back for the subagent's one snapshot and one print in that case, then `in_process` again. Unmutated 240/240 in 24 s; both mutants then fail that case (239/240 each).

### CL3-2 MINOR: `in_process` gives 1 for a print child whose `main` returns None; a real one exits 0

**Place:** `in_process` in `_self_test_body`, the line `rc = rc & 0xFF if isinstance(rc, int) else 1`, and the new case's words "ends as a real one does".

**Claim (B):** `in_process` answers as a real child does.

**Instead:** `end` leaves by `os._exit` for `--capture` only; every other mode uses `sys.exit`, for which None is 0. The real `end` in a real process, against the function's own source:

```
None     real capture 1   real print 0   in_process 1
2**31    real capture 1   real print 0   in_process 0
2**40    real capture 1   real print 0   in_process 0
```

Fourteen other endings were tried (3, 256, True, -1, 2.0, "why", -2**40, six forms of `SystemExit`, a raise). All agree with the real child of both modes, except -2**40, which differs for the capture as 2**40 does.

It errs on the strict side for None: with a print child that returns None, old passes 238/238 and new fails 11 cases, though nothing a user sees is wrong. So it hides nothing; it would send a later reader after a defect that is not there. No line of the script gives any of these today.

**Smallest fix:** treat None as 0 unless `--capture` is in `cmd`, or have the comment and the case say that the mapping of None is the capture's.

### CL3-3 MINOR: "Nothing writes in this folder after this" is false outside a mutation run

**Place:** the last sentence of the docstring of `_light_scripts`.

**Instead:** listing the folder before and after the suite's body, without `PYTHONDONTWRITEBYTECODE`, shows three files written in its `__pycache__`: `check-python-pin`, `compaction-state` and `gates-for-pr`, each `.cpython-314.pyc`. With the variable set, none. They are harmless: the folder is the suite's own, and the one for `compaction-state` is the starter's.

**Smallest fix:** "after this only Python writes here, bytecode of what the suite loads".

### CL3-4 MINOR: the row of backlog #1134 counts one new case; there are two

**Place:** `docs/backlog.md`, row 1134: "with the same 240 cases and one more".

**Instead:** the suite prints 242/242. Round 1's fold added the decorator case and round 2's the eight endings; the row was not changed after the second.

**Smallest fix:** "and two more".

## Held

- **A, the rest.** 26 mutants, none of them from round 1's list. Thirteen of the first 22 fail on the new suite or do not get through it, by name except where said:
  - the subagent's print looks in the main agent's folder; a good capture not set aside by the print; a failed set-aside not said;
  - a subagent's child that returns 256 with nothing written, returns 2 after its text is written, or prints its text in place of writing it;
  - the child reads its payload from standard input (15 cases); the nonce dropped; an automatic capture that writes nothing; the child's status hidden by `run_capture`; the reason of a failed capture dropped;
  - `end` without its capture branch; `end` with the branch the wrong way round (the suite itself ends early, status 1, no case named).
  - The first form of CL3-1's short limit, 0.12 s, is a race and is not counted: a child of the light script can start within it.
  - Of the later four, a status given as text for an automatic capture fails 6 cases.
- **A, seven that neither suite kills**, so nothing was lost: the entry point drops the status; the child started in `/`; the child's environment cut to PATH; `--main` not used by the child; the folder named in the text without the agent's part; a subagent's calls in groups of their own; a subagent's capture told it has no time left.
- **B, the second instance's `main`.** It is put back before `case(...)` is called, so a failing case leaves it as it was. With the `& 0xFF` line taken back, that one case fails and the other 239 pass. The restore is not in a `finally`; only something `in_process` does not catch (Ctrl-C) can skip it, and that ends the suite.
- **B, the decorator case.** With `start = body.lineno` in place of the `min(...)`, that one case fails and no other.
- **B, the clean-up.** After more than 40 runs, red ones included, no `compaction-light-*` folder was found in the temporary folder, three levels deep.
- **C.** By a script, over base 02e051ed6, parents 7cbacd11f and 92f053ca3, and the join. For the five Python suites and the five manifests that changed, the join is the base plus what each side added: 0 lost, 0 extra, 0 doubled. The head adds one case. Line by line over the 71 files changed, the only line in the join that is in neither parent is row 1134, reworded from "the same 240 cases" and "12 s" to "and one more" and "15 s". `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin.
- **D, the rest.** The growth rows: 5 x 13.63 + 2 x 0.329 = 68.8, given as 69; 8 x 13.63 = 109.04, given as 110. The pins: 290 + 5 + 8 = 303 and 89 + 2 = 91. The price note: 23.6/56.1 = 0.42, x 25 = 10.5 s; 0.57 x 25 = 14.3 s, and round 1's Claude half gives that ratio. The case counts in the docstrings, 242, 392 and 122, are what the suites print. My own times, 56 s and 27 s, fit the row's medians.
- **E. Not a loosening of a gate, with one small loss in a self-test.** No mutation was removed, no pin lowered, and no limit or refusal in production code of `compaction-state.py` changed. The price in `scripts/sweep-costs.json` goes down, which sizes shards and refuses nothing. `row_gives` in `scripts/check-compaction-boundary.py` was ruled not a loosening in round 1 of small-defects-1123, and I found nothing against that. The loss is CL3-1, at `scripts/compaction-state.py:2978-2987`.

## Not checked

- The sentence "all 203 mutations die through the case they name": not run, as the brief says.
- The self-test's time on a CI runner. The row's condition is at most 12 s and the price is 15 s, so the branch's own sweep has to show it.
- Row 1076's counts of servers left behind, and the transcript counts in row 1124: not measured again.
- `check-stalled-work.py` and its new cases: read, and the suite run (392/392), but no mutant tried by hand; four rounds covered it.
- Whether the "2 re-bound" in the note on `check-stalled-work.py`'s pin is right.

VERDICT: CONVERGED
