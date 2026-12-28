<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — Task 4 real-file table, first and third rows.** The table treats several mixed cases as though their whole point were either a rule or a real file. The scratch run recorded the reads, and the case bodies show assertions with different purposes:

- `rules: every current slug follows the slug grammar` checks seven invalid and three valid fixture inputs **as well as** the live tree. Flagging the whole case NOT RUN loses the fixture grammar checks in a new project.
- `grammar: a slugless trunk yields no node` checks the transformed live tree as well as a small fixture.
- `G6: a goal- slug with no partner passes` checks two fixtures and asserts that the live tree has no ID collision.
- `G9: no done line needs no threads file` checks a fixture and separately asserts that the live tree needs no threads read. Its point is `done_problems`, not `main`.
- `G2: a request quoting a retired slug is not read` checks fixtures and also checks the actual threads against the actual tree.

Converting those last four wholesale loses their live-tree assertions; flagging the whole slug-grammar case loses its fixture assertions. **Change those five table entries to split the fixture and real-tree assertions**, retaining a must-run fixture case and a separately named real-file case. The decorated-backlog case is genuinely about the real table; the other cases in the table’s second row can use fixtures without losing their stated `main` behavior.

**CX-2 — MAJOR — N-F3, Task 4.** N-F3 says it poisons every path but omits `ADR_DIR`. `main` reads `adr_numbers(ADR_DIR)` independently of `DOCS_DIR`; the scratch trace also recorded real ADR documents during `main` calls. A converted driver can therefore continue depending on the repository’s ADR directory while N-F3 passes. **Add `ADR_DIR` to N-F3’s poisoned paths** and require the converted driver to provide its own ADR directory when its fixture needs one.

**CX-3 — MAJOR — N-F2 and the suite rows, Task 4.** They do not exercise a failing case together with a NOT RUN case, or verify that the suite’s own tally and exit code reflect both. A runner that reports a skipped case and returns 4 even when another case failed can pass N-F2’s recorder probe and both all-passing suite rows. `fixture_git.suite_rc` explicitly returns 1 when failures and skips coexist. **Add a case driving the suite’s actual runner with one passing, one failing, and one skipped case:** assert the named `[FAIL]` and NOT RUN lines, the ran-only total, and exit 1. Add the adjacent all-passing-plus-skipped input with exit 4. Capture the reporter’s output and use a separate recorder so this test does not alter the outer suite’s tally.

**CX-4 — MAJOR — N-F2, Task 4.** Testing one selected real-file case does not establish that every listed case fails when its required file is absent here. An implementation could correctly guard the selected case, but silently report another missing real-file case as passed; the normal here and world rows would not exercise that missing-file state. **Change N-F2 to iterate over every real-file case and each file it requires**, checking the named NOT RUN outside the source repository and a named failure with the source marker present and that file missing.

## Held

**A. Measured inventory.** I copied `scripts` and `docs` to one temporary folder, set `HOME` and `TMPDIR` inside it, instrumented file opens and subprocess calls, ran the copied suite, and deleted the folder. It exited 0 with **132/132** cases. The traced real-data dependencies match the table’s 15 case names; there is no omitted sixteenth name or wrongly included name on the criterion of *any* real-data dependency. In groups:

- Real backlog: `a decorated row inside a copy of the REAL …`.
- Live `features.md` value read before the cases: `grammar: a slugless trunk yields no node`; `G6: a goal- slug with no partner passes`; `rules: every current slug follows the slug grammar`; `G9: no done line needs no threads file`; `G2: a request quoting a retired slug is not read`. The last also directly reads real `goal-threads.md`.
- `main` drivers: the three `G9: … threads file is CANNOT RUN` cases; the two `main: … anchored document …` cases; `explain wave 2 Task 7 (moved): a tree with no node is CANNOT RUN …`; `summary line names no anchor count`; `main: G2 reads the threads file`; and `G2: an unreadable answers file is CANNOT RUN`. Depending on the input and early returns, those drivers read real backlog, features, goal threads, answers and/or documents under `docs`; the ADR directory is also inspected.
- No real-repository git read was recorded. The scratch copy had no `.git`; the relevant called paths use file reads and directory scans.

**B. Classification.** The nine `main`/rule-oriented cases not identified as mixed in CX-1 can be converted to purpose-built fixtures. The five mixed cases need the split described in CX-1. The decorated real-backlog case should remain a real-file case. Thus the first row’s slug-grammar case is the NOT-RUN entry that has a convertible fixture portion.

**C. Count.** The present count is 132, so its one-in-ten cap is 13. Task 2 adds N-F1 and L1–L10; Task 4 adds N-F2 and N-F3: absent other additions or splits, that is **145**, with a cap of **14**. Splitting the mixed cases changes the final count. The prediction of 2–6 NOT RUN names is not a measured result: preserving the distinct live assertions in CX-1 already calls for six real-file portions, including the decorated backlog case, and further changes could move that number.

**E. Mutation bindings.** The current entries naming cases slated for conversion are:

- the G6 prefix-ban mutation;
- the G9 unnecessary threads read, unreadable-threads fail-open, raw-read crash, undecodable-threads crash, and missing-heading mutations;
- the empty anchored-set mutation;
- the G2 quoted-request, missing `main` threads-name read, and unreadable-answers mutations;
- the wave-2 empty-tree/no-node mutation.

That is **11 entries**, with two naming the unreadable-threads case. A faithful fixture conversion can still kill each: none is necessarily unkillable merely because its input is converted. The G6 fixture must retain a valid `goal-` slug, and the G2 fixture must retain a quoted former slug. Task 4’s prescribed individual mutation demonstrations and CI sweep are needed to establish that the actual conversions preserve those kills. Separately, the first-row slug-grammar case has its own mutation; its fixture portion must keep that mutation’s expectation effective.

**F. Exit and totals.** Yes. For example, with 145 written and six listed NOT RUN, print 139 distinct passed names, six named `NOT RUN` lines with reasons, `6 cases NOT RUN`, and a final `139/139 … passed`; `suite_rc(139, 139, 6)` returns 4. Here, print all 145 passed names, no NOT RUN count, and `145/145 … passed`; `suite_rc(145, 145, 0)` returns 0. Both target rules accept that shape, subject to their other list and file checks.

## Not checked

**A–B.** The trace measured opens and the named cases’ dependencies; it did not simulate every possible file deletion or a future Task 2 implementation.

**C.** The final post-split count and NOT-RUN list cannot be measured until those cases are specified.

**D.** The proposed additions were assessed against the current helper and target rules; no Task 4 implementation exists to run them against.

**E.** I did not apply and run all 11 mutations in scratch. The conclusions about their survival are conditional on preserving their distinguishing fixture inputs.

**F.** The example checks the helper and current rule logic; it is not an execution of a built Task 4 suite.

## Loosening answers
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
VERDICT: NOT CONVERGED
