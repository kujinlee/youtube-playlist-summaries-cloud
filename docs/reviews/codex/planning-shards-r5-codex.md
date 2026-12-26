<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MINOR — `scripts/ci-capacity.py`, `ci_heavy_jobs` — flagged failure path.** The branch accepts a workflow with no `shard:` line in the mutation-sweep matrix; the base raised `CannotRun`. A local call with `matrix: {os: [a]}` returned `3` on the branch and raised `CannotRun` on the base. The separate `sweep-costs.py --fit` check still checks the workflow shape. To preserve this reader’s former refusal independently, validate the planned matrix expression before counting the ceiling.

**CX-2 — MINOR — `scripts/sweep-costs.py`, `ci_sweep_shape` — flagged failure path.** The branch accepts the planned `fromJSON(...)` shard expression, which the base rejected because it required a literal contiguous `1..N` list. Against the branch’s committed workflow, the base raised `Refused` for zero matching literal shard lines; the branch returned the limits and seed counts. This acceptance is part of the redesign. Preserving the former refusal literally would require rejecting the new expression; retaining an equivalent range guarantee requires validating the planner’s output.

## Held

- **A:** The mutation edit occurs once, and its `expect` exactly matches one self-test case name. Running the mutated self-test produced that case’s `[FAIL]` and exit code 1: splitting at the arithmetic expression’s comma made the seed invalid.
- **B:** I compared removed literal and f-string case names in each changed Python script against the mutation manifests’ expectations for that script. None matched a remaining expectation.
- **C:** The case still exercises the alternate limits and three seeds, including the comma inside arithmetic expansion. Its removed input and expected result are the former shard count.

## Not checked

- **A:** I did not run the mutation harness or a CI shard.
- **B:** The comparison covers removed `case(...)` names, including the changed loop-built f-string name; it does not prove that every unchanged mutation expectation passes.
- **C:** I did not run a full unmutated sweep.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 97454e0febc6: finding: ci_heavy_jobs accepts a mutation-sweep matrix with no shard line
LOOSENING-CHECK 481d0d6c42ca: finding: ci_heavy_jobs accepts a mutation-sweep matrix with no shard line
LOOSENING-CHECK 70e0788a062e: not a loosening
LOOSENING-CHECK f8319fbd5651: not a loosening
LOOSENING-CHECK ef0d5a88abe7: not a loosening
LOOSENING-CHECK a07741e6b959: finding: the planned fromJSON shard expression is accepted where the literal-list reader refused it
LOOSENING-CHECK be588beceb05: finding: the planned fromJSON shard expression is accepted without parsing a literal shard list
LOOSENING-CHECK 78de793b88d3: finding: the planned fromJSON shard expression is accepted without checking a literal 1..N list
LOOSENING-CHECK 82ddff470088: finding: the planned fromJSON shard expression is accepted without checking a literal 1..N list
LOOSENING-CHECK 3eacd15bca27: not a loosening
LOOSENING-CHECK 81b4bc66df0c: finding: the planned fromJSON shard expression is accepted without returning a count parsed from a literal list
LOOSENING-CHECK c9eb10b09358: not a loosening
LOOSENING-CHECK af79ed8184c1: not a loosening
LOOSENING-CHECK 529928359168: not a loosening
LOOSENING-CHECK 79eaec35f36e: not a loosening
LOOSENING-CHECK 66bdf7838c35: not a loosening
LOOSENING-CHECK 6b41578892aa: not a loosening
LOOSENING-CHECK 66757dc2c851: not a loosening
LOOSENING-CHECK f6e92d7a6cd4: not a loosening
LOOSENING-CHECK 30944278c7f5: not a loosening
VERDICT: NOT CONVERGED
