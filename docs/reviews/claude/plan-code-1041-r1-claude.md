Reviewed head: abd5c8aff199a0b015603f6076796b6f5b07b481

Scope: `git diff fc265cafb..HEAD` (backlog #1041 and #1049). No Blocker, no Major, 4 Minor.

## Findings

### CL-1 — MINOR — `scripts/check-plan-code.py`, new case "#1041: pins that are handed in replace this process's own, ..." (line 11226)

- **Claim:** the new case goes red by name when `pin_drift` is wrong.
- **True instead:** it indexes `_d[0]` and `_d[-1]` without a guard. When `pin_drift` returns an empty list, the case raises and ends the whole suite.
- **Evidence:** I put the re-anchored manifest entry "a manifest with no declared count stops being reported (r1 F5c)" in a staged copy and ran the whole self-test once. It exited 1 after `[FAIL] a manifest with NO declared count is named, not silently accepted`, then `[FAIL] the suite ended early: a raise outside any case: got RAISED IndexError: list index out of range at check-plan-code.py:11227`. No `N/M passed` line was printed, and no later case ran.
- **Why not Major:** the named case is printed once, before the crash. By reading, the first-run path of `run_mutations` credits a kill on rc 1 plus exactly one red case equal to `expect`; it asks for no summary line. Only the re-run path (`rerun_kill`) does. So CI's sweep should credit this entry. I did not run the sweep itself on it.
- **Fix:** use slices, which cannot raise: `[_l.split(":")[0] for _l in _d[:1]]` and `[_l.split(" — ")[0] for _l in _d[-1:]]`, with the expected value changed to match.

### CL-2 — MINOR — `scripts/check-plan-code.py`, `pin_drift`

- **Claim:** a pin that does not match ROOT's manifests is reported.
- **True instead:** a pin of `0` for a target with no manifest passes, because `counts.get(target, 0) == 0`. `--anchors` then prints the all-clear.
- **Evidence:** a scratch ROOT with `"scripts/gone.py": 0` added gave rc 0. Calling the function directly, the new and the base version both return `[]`, so the slice did not cause this. No pin in the real file is 0.
- **Fix:** report any pin below 1 as a pin that declares no coverage, with a case and a mutation; or file it as a row.

### CL-3 — MINOR — `.claude/hooks/block-implementation-before-plan-gate.sh`, `cannot_tell`

- **Claim (message text):** "a plan is still waiting for its review".
- **True instead:** the hook has not established that. The marker stays after the plan converges, so the message can be false.
- **Evidence:** in a scratch world with one plan recorded converged, a build dispatch naming the plan returned rc 0. The input `nope` in the same world returned rc 2 with "BLOCKED: a plan is still waiting for its review, and the input of this call is not the JSON object that the hook reads."
- **Fix:** say what is known, for example "the plan gate is armed, and this hook cannot tell whether this call is allowed: ...".

### CL-4 — MINOR — same file, the advice for unreadable input

- **Claim (message text):** "give the call a tool_input that is an object, then send the call again".
- **True instead:** that fits only one of the inputs that reach this branch. Input that is not JSON, is not valid UTF-8, starts with a BOM, or is raw UTF-8 under `PYTHONIOENCODING=ascii` gets the same advice, and it cannot help there.
- **Evidence:** each of those inputs returned rc 2 with this text.
- **Fix:** name both causes, or say only that the input could not be read as a JSON object with an object `tool_input`.

## Held

- **A.** `--anchors ROOT` compares with ROOT's own pins. An empty set of pins and `None` are told apart. Pins with conflict markers, a BOM, stray backslashes or 5000 nested parentheses gave rc 2, CANNOT RUN.
- **B.** Drift gives rc 1, unreadable pins give rc 2, and neither prints the all-clear.
- **C.** `.githooks/pre-push` and `ci.yml` read only the exit code. On the real tree: rc 0, 126 manifests, 11189 entries, also from another folder. No slowdown: user CPU was 7.5 and 7.4 s for the base version, 6.8 and 7.8 s for the new one, run in turn. In `scripts/batch-ci.py`, a fixture still holds the old anchors wording; with today's longer line put in, its hit ends at character 433 of the first 1000 kept, so the behaviour it tests is unchanged.
- **D.** Missing or failing `python3` with 3 MB of input: rc 2 and a clean message. Review calls of 3 MB and 20 MB, odd Unicode, `LC_ALL=C`, noise on stderr, deep nesting, and a Skill call without args: rc 0. Settings send only `Agent|Skill` calls to this hook. A JSON object whose `tool_name` is missing, null or a list is still let through (rc 0); I found no way for Claude Code to send that, so I make it no finding.
- **E.** The message holds no input, no marker path and no word about deleting the marker.
- **F.** The marker suite is 118 of 118 in the worktree and in a staged copy. New cases drive the real hook text in a scratch world. I found no older case that now passes for another reason.
- **G.** All 10 new #1049 mutations are killed by the case they name, against a green control. All 7 new #1041 mutations and the two `declared_total` entries are killed by name in a slice that runs only the pin and anchor cases. Every anchor matches once. Manifest lengths 570 and 120 equal their pins. `check-sweep-growth.py --base fc265cafb`: growth 565.0 s, allowance 565 s. The two backlog closings say `PR #NNN`, to be filled in when the PR exists.
- **H.** The changed comments in `.githooks/pre-push`, `ci.yml` and `docs/process-checklists.md` match what the code does.

## Not checked

- **A.** A write to `EXPECTED_MUTATIONS` below its display in ROOT is ignored by `--anchors` (rc 0). This is the documented bound of the reader; I did not look further.
- **B, D, E, H.** Nothing further known to be open.
- **C.** Not run through a real push or on CI.
- **F, G.** No full clean run of `check-plan-code.py --self-test`: its one allowed run went to CL-1's mutant. The docstring's 786 cases is therefore confirmed only by counting the 9 cases the diff adds to 777. The #1041 mutations were not run against the whole suite.
- **Independence.** I did not open the Codex review, but a session handoff shown to me named its one finding (a pin of 0 without a manifest) before I wrote this file. My own rc 0 run of that input, CL-2, was made earlier.

VERDICT: CONVERGED
