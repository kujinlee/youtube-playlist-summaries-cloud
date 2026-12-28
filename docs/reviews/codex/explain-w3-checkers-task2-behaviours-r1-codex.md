<!-- codex-review: model=gpt-6.1-terra effort=high -->

**The behaviour list is incomplete.** The target rules exercise behaviours that L1–L10 do not name, including both goal-name readers and several refusal paths. I found no contradiction that makes the described cut itself impossible to implement.

**CX-1 — MAJOR — Task 2 case table, C2 rows 11–20.** L2 checks only that sound goal-tree files do not produce `no goal tree`; it does not establish that either file is read and validated. An implementation that skips both name checks whenever both files exist can pass L1–L10, but fails C2. In a scratch copy, today’s checker exited 1 and named `nonexistent` for an unknown threads heading and, separately, for an unknown answers `goal:` key. It exited 2 for a directory or invalid UTF-8 at either path, and for an empty answers file; empty threads plus a valid `done:` line refused for lack of a heading.

Add these rows:

| Case | Input | Expected |
|---|---|---|
| L11 | Both files present; threads names an unknown node; then answers names an unknown node | Each exits 1 and names that node and the relevant file. |
| L12 | Both present; in turn, answers is invalid JSON, JSON without an `answers` list, invalid UTF-8, or a directory; then threads is invalid UTF-8 or a directory | Each exits 2 with the relevant file and refusal reason; no `no goal tree`. |
| L13 | Empty threads and valid empty answers; first a sound tree, then a well-formed `done:` | Exit 0 without `no goal tree`; then exit 2 naming the missing `## GOAL` heading. |
| L14 | Empty answers file and sound threads | Exit 2 naming answers and `is not JSON`. |

L11 catches the skipped-reader implementation. L12–L14 catch treating unreadable or empty files as absent or sound.

**CX-2 — MAJOR — Task 2 L6 and the presence rule.** L6 probes a dangling link only at the threads path. A wrong implementation could use `lexists` for threads but `exists` for answers, pass L1–L10, and call a dangling answers link “no goal tree.” Today, with a dangling answers link and no threads file, the checker exits 2 for the missing threads file; it does not say `no goal tree`. Sound links at both paths passed in the scratch run.

Add:

| Case | Input | Expected |
|---|---|---|
| L15 | A dangling link at answers, no threads; then sound links at both paths | First exits 2 and does not say `no goal tree`; second follows the links, exits 0, and does not say `no goal tree`. |

**CX-3 — MAJOR — Task 2 L1/L8, C1(b).** Neither case checks the node count or varies the tree. A checker that always prints a fixed count and `no goal tree` passes the listed cases but fails `w3-no-goal-tree`, which compares the count with the parsed tree on two runs.

Add:

| Case | Input | Expected |
|---|---|---|
| L16 | No goal-tree files; run the sound fixture, then append one valid node and run again | Both exit 0 with exactly one `feature map: ` line containing `no goal tree`; each count equals the fixture’s node count, and the second is one higher. |

**CX-4 — MAJOR — Task 2 case table, C2’s other report paths.** L9 covers a duplicate area, but no listed case requires the other faults or the refusals preceding the goal-tree reads to survive the cut. For example, an implementation could suppress a malformed `done:` fault when both files are absent and still pass L1–L10; C2 row 6 would fail. The target’s situation table separately requires those paths.

Add:

| Case | Input | Expected |
|---|---|---|
| L17 | With neither file and then with both sound, separately introduce an unclaimed backlog area, invalid state, missing `for:`, malformed `done:`, unreadable backlog row, nonexistent parent, duplicate node name, and missing ADR number with another ADR present | Each exits 1 and names its planted fault; the no-file runs also print the specified note, and the both-file runs do not. |
| L18 | With neither file and then with both sound, separately remove features, remove backlog, remove all nodes, remove all backlog areas, and reference an ADR when there are no ADR files | Each exits 2 with its existing refusal only; no `no goal tree`. |

L17 catches suppressed fault collectors; L18 catches moving the no-tree success ahead of the existing refusals.

**CX-5 — MINOR — Task 2 L9, “as today.”** The row says the `FAILED —` line and fault are printed “as today” with neither goal-tree file. The scratch run instead exited 2 and printed only the missing-threads refusal. With both files sound, the same planted duplicate area exited 1 and printed the fault.

Change L9’s expectation to:

| Case | Input | Expected |
|---|---|---|
| L9 | Neither file, an area claimed twice, no `done:` line | Exit 1; print the same `FAILED —` line and area fault that today’s checker prints **with both files sound**; then print one `note — ` line with the specified sentence, compared whole. |

## Held

- **A.** The code has three relevant reads: the lazy threads read in `done_problems`, the unconditional threads-name read, and the unconditional answers-name read. The findings above identify the missing cases for them. L4 and L5 cover the lazy read’s missing-file refusal and its precedence over a fault.
- **B.** Apart from L9’s inaccurate “as today” wording, I found no listed expected output that the described cut cannot print or that contradicts the cited situation rows.
- **C.** For the states I ran, Step 2’s classification holds: L1 and L9 fail today; L2–L6 and L10 hold. L7 fails as a four-state case: today’s script ignores the flag and, with both files absent, names only threads. L8 has the same absent-files outcome as L1. Scratch fixtures were removed.
- **E.** The named G2 mutation anchors the exact line that the proposed guard re-indents; its replacement must also be re-indented so the mutant remains valid Python. The G9 call-site mutation anchors a substring of the unchanged `done_problems` call, so the described cut does not by itself move that anchor or its named case.
- **F.** CI runs both the plain checker and its self-test. The page-generator self-test runs the checker with both goal files, and the wave instrument runs it for its wave-2 epic check and checker targets. `check-plan-code.py` reads `[FAIL]` lines, while self-test count and fixture-variation checks inspect the suite. The proposed unchanged failure line and unchanged both-files plain output preserve those observed interfaces; I found no consumer that requires passed cases to remain silent.

## Not checked

- **A/D.** I tested invalid UTF-8 and directories as read failures, not an OS permission-denied file. The proposed L12 should include a controlled permission-denied case where the test environment can enforce it.
- **C.** I did not invoke N-F1 separately: today’s `check` source prints only failures, so it cannot print the required passed line. The initial scratch copy lacked a sibling dependency and produced tracebacks; those results were discarded and the runs above used a complete sibling-script copy.
- **E.** I did not apply the proposed mutation or run its suite, so the re-bound mutant’s attributed failure remains to be demonstrated during implementation.
- **F.** This was a repository text and call-site review, not an execution of every consumer or external integration. The concurrent edits to `check-explain-waves.py` were not treated as Task 2 changes.

## Loosening answers
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
VERDICT: NOT CONVERGED
