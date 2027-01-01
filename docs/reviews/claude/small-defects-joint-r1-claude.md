Reviewed head: bafd6df2f428b52f98d085355ac40c1c6721c18d

Base: origin/master = merge base = `71b7b327429779b96d236ea022a7ec2010c08737`.

## Findings

### CL1-1 — MINOR — `scripts/gates-for-pr.py`, `job_lines` (line 289), against `scripts/check-python-pin.py`, `_jobs_lines`

Claim: the docstring of `job_lines` says it gives every job line under a top-level `jobs:`, and the branch removed the sentence that said `job_blocks` can start a block at a line not read here.

True instead: the two readers now disagree about a line that begins with a tab. The fix of round 1 of backlog #1040 (CL1-5) let such a line pass in `_jobs_lines`; `job_lines` still ends `jobs:` there. Both modules loaded, and origin/master's `check-python-pin.py` beside them, on `jobs:` with the jobs `a` and `b` and a line between them:

```
tab-only line | job_lines ['a'] | HEAD blocks ['a', 'b'] | master blocks ['a']
tab comment   | job_lines ['a'] | HEAD blocks ['a', 'b'] | master blocks ['a']
ci.yml        | the same six jobs from all three
```

So the removed bound is true again for this one shape, and `verify_halves` and the repeat check (line 455) do not see a value or a repeat on a job line after such a line. On origin/master the two readers agreed here. No workflow in the repository has such a line, hence Minor.

Smallest fix: let `job_lines` pass the same first characters, `("", " ", "\t", "#")`, or call the one reader in `check-python-pin.py`.

## Answers by place

- `scripts/check-plan-gate-marker.py`, `lacks` and `names_another` (the line of id 63894ade3bc9): a loosening
- `scripts/check-rm-backup.py`, all changed lines: not a loosening
- `scripts/check-python-pin.py`, `_jobs_lines`, `_job_starts`, `job_blocks`: not a loosening
- `scripts/check-plan-task-order.py`, the repeated key and the exit codes: not a loosening
- `scripts/check-selftest-counts.py`, the resolving of the base: not a loosening
- `scripts/session-state.py`, the short page: not a loosening
- `scripts/codex-review.py`, `PromptFault` and the Codex that cannot start: not a loosening
- `scripts/compaction-state.py`, the three readers and `parse_receipt`: not a loosening
- `scripts/transcript_browser.py`, the unreadable cache: not a loosening
- `scripts/batch-ci.py`, the redacted text: not a loosening
- `scripts/ci-capacity.py`, `_queue_pair`: not a loosening
- `scripts/session-skill-report.py`, all changed lines: not a loosening
- `scripts/check-plan-code.py` and `scripts/check-fixture-variation.py`, the new list entries: not a loosening
- `.github/workflows/ci.yml`, the cap of the wave 4 step: not a loosening

## Held

- A. A script compared, for every file that more than one branch changed (`docs/backlog.md`, the decision log, `expected_mutations.py`, `sweep-growth.jsonl`, `check-fixture-variation.py`, `check-selftest-counts.py`), the lines of HEAD with origin/master plus the sum of the branches' own changes. They are equal apart from the seven lines of the cap commit in `ci.yml` and backlog rows 1134, 1140, 1142 and 1143, all changed on purpose after the joins.
- B. No case name or function of a changed script now stands more often because of the join; the repeats found are shared message texts and one nested helper. No two mutations of one manifest share a name. On the joined tree these self-tests pass: session-skill-report 14, check-python-pin 119, check-plan-task-order 38, check-plan-gate-marker 129, check-selftest-counts 135. The one disagreement found is CL1-1, inside one branch and not between two.
- C. Every pin equals the count of its manifest (11,827 mutations, 0 wrong, no key twice). Every anchor of every manifest stands once in its script, and every new or changed mutation compiles. The growth gate passes: growth 1,573.3 s against 1,746 s allowed by 8 rows. Run in private clones of this tree, 96 mutations go red through the case they name: all 33 of `session-skill-report` and `check-plan-task-order`, and the 63 new or changed ones of `check-python-pin`, `check-selftest-counts`, `check-plan-gate-marker`, `session-state`, `codex-review`, `transcript_browser` and `compaction-state`.
- D. Run 53080945393 (head 65b9d1635, the same tree as origin/master) took 357 s in the wave 4 step; 1.25 x 357 + 240 = 686.25 s, so 12 minutes. One hang of 240 s on top of a normal run is 597 s and still gets its own message. The branch adds one short case to `check-explain-waves.py`, which changes the step very little. The old cap stands only in dated review records.
- E. 1,088 rows, the highest 1143, no number twice; fifteen rows changed to done. Row 1006's statement was run: over the 115 plans the old and the new checker give the same exit codes (45 pass, 4 fail, 66 cannot run). Row 1042's 14 cases and nine mutations are right.
- F. The one loosening is narrow and on purpose. origin/master refused a plan when any malformed record line named its file name; now such a line is passed over if it holds exactly one path and that path is another regular plan file on origin/master. The plan still needs its own good record, so no plan passes without one. The earlier ruling on 63894ade3bc9 is right to call it a loosening, and I agree that it is acceptable. I found no other check that now passes what origin/master refused.

## Not checked

- A. The order of lines: the comparison counted lines and did not compare their order.
- B, C. The long suites were not run whole. The new mutations of `batch-ci` (stopped at the time limit), `ci-capacity`, `check-rm-backup` and `check-explain-waves` were checked for their anchors, not run.
- D. The wave 4 step was not run on this branch's tree; its time there is judged from the diff.
- E. The two measured times in rows 1134 and 1140 were not measured again, nor the 999 heads of row 1031 or the long temp folder of row 1018.

VERDICT: CONVERGED
