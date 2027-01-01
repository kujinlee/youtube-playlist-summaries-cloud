<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1031/scripts/ci-capacity.py:9229) — Claim D, loss of tie coverage.** The replacement case does not exercise two runs created in the same second where the lower ID succeeded and the higher ID failed. A scratch mutation that treats the lower-ID success as decisive for exactly that combination passed the new targeted part:

```text
$ python3 ci-capacity.py --self-test --part t6
14/14 self-test cases passed
```

Applying the equivalent defect to the base version made its old tie case fail:

```text
$ python3 ci-capacity.py --self-test --part t6
[FAIL] T6 r1 tie: ... got (1, 1, 1, 1), want (0, 0, 1, 1)
13/14 self-test cases passed
```

The injected defect would give “merge it first” advice despite the listed failure. Add the success-then-failure same-second pair in both listing orders to the new case.

**CX1-2 — MINOR — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1031/scripts/ci-capacity.py:9239) — Claim D, the positive control can pass for the wrong reason.** The new case counts queue-rule lines without checking that the two-success control produced the advice. I changed the scratch copy to return `CI capacity: queue rule NOT RUN — merge-tree failed.` after the conclusion check, then invoked `_task6_cases` with a reporting callback:

```text
T6 rows 3-4: ... FAIL ([(False, False, False)], ['CI capacity: queue rule NOT RUN — merge-tree failed.'])
backlog #1031: ... PASS [[('ADMIT', 0), ('ADMIT', 0)], ..., [('ADMIT', 1), ('ADMIT', 1)]]
```

The other case detects this particular defect, but the new case’s named positive control passes on a NOT RUN line. Assert the actual “merge it first” advice for the two-success control.

## Held

- **A:** The inspected rule requires at least one matching current-head `CI` pull-request run and rejects any whose conclusion is not `success`. In a scratch comparison, an older failed run and a later successful run produced advice on the base and no advice on this branch, in both listing orders. Thus a truly green later run can lose advice while the earlier failure remains listed; this is the explicitly documented tradeoff. I did not establish how often it occurs in an ordinary week.
- **B:** The changed production code is in advice generation; I found no direct change to the capacity decision. This was not an exhaustive comparison of every command.
- **C:** Scratch trials returned incomplete reasons with the supplied counts for short pages, and unparseable reasons for missing, string or negative counts, excess entries and invalid JSON. Zero with an empty list remained a whole list. A short page containing `null` remained incomplete and `green_sweep_status` returned `cannot`; a whole page containing `null` also returned `cannot`.
- **D:** `python3 scripts/check-plan-code.py --anchors .` reported that all 11,681 anchors resolve exactly once and all 126 manifest counts match their pins. The changed CI mutations and both new marker mutations I exercised failed their named cases; the rebound short-page mutation also failed its named case. The coverage defects above remain.
- **E:** The scratch session suite reported `222/222 self-test cases passed`, matching its docstring. The growth row accounts for the replacement and two additional marker mutations.
- **F:** The rewritten tie test loses the guard demonstrated in CX1-1. The marker length check retains refusal for short and overlong pages, and the new marker case checks the replacement wording.

## Not checked

- **A:** Every permutation, attempt history and ordinary-week frequency.
- **B:** Verdict equivalence for every possible command.
- **C:** Every external reader of the rendered text and every damaged-entry shape.
- **D:** Linux, root and loaded-machine execution; the full CI suite; every mutation and every named expected case. The targeted CI part and session suite ran from a scratch copy without a `.git` directory.
- **E:** The full CI docstring count and the measured growth seconds; the historical GitHub measurements in the backlog rows.
- **F:** The second flagged list includes master-relative changes outside the specified `w4-t13-and-defects...HEAD` subject. I did not review those paths sufficiently to assert that master refused nothing the branch now permits. Their answers are therefore absent below and remain on HOLD.

The scratch directory was deleted. No GitHub workflow was started, cancelled or merged.

## Loosening answers
LOOSENING-CHECK 2b2328349bd1: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK b5b7eec2b60d: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 3e5a30bba213: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK f87c6e435367: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK e559b3f3448c: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 998d005f01fb: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 2e09a20ae366: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 580e3de4af87: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 14d44e4c6dfc: finding: the rewritten tie test permits advice when same-second runs have an earlier success and a later failure
LOOSENING-CHECK 7fecaf926958: not a loosening
LOOSENING-CHECK 339cff510ed9: not a loosening
LOOSENING-CHECK c9601067c4d3: not a loosening
VERDICT: NOT CONVERGED
