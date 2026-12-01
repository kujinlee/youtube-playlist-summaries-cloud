Reviewed head: 86bb59e4d94bd76c659b024c77cbf30db4544bd2

# Merge-resolution review: PR #673 (explain wave 1 S5, plan Task 6), merge 86bb59e4 of origin/master 4f787f39 (PR #671, S4)

Claude half, adversarial. The goal was to refute the claim that the conflict resolution is correct. Parent 1 is 532d85d3, the branch. Parent 2 is 4f787f39, master.
Every experiment ran on a `git archive HEAD` copy. That copy had `node_modules` symlinked in, because the closure quote check needs markdown-it. No tracked file was edited.

## Per-file result

| File | Nothing dropped? | Derived value recomputed | Result |
|---|---|---|---|
| `.github/workflows/ci.yml` | Yes. Master's `check-regen-features-hook` step is kept. The branch's `--subset explain-wave-1` step is kept. | The `--require` list is the union of master's 14 targets and the branch's 2, so 16 in all. `--run --require <that list>` gives rc 0 and `16 met, 1 not met, 0 not run`. The one NOT MET target is `server-suite-wave1-only`, which neither parent requires. | holds |
| `scripts/check-shipping-sets.py` | Clean auto-merge. Master's live-set pin (371 / 9a002bafc42842be) is in, and so is all of the branch's subset code. | `--self-test` passes 213/213, so the 371 pin holds with S5's code. Each closure command CI runs exits 0: `--closure`, `--closure ... --subset explain-wave-1` and `--map` | holds |
| `scripts/mutations/check-explain-wave1.json` | All 21 entries are present: 18 from the base, 1 from S4 r3 L1 and 2 from S5. | Every anchor across all manifests resolves exactly once against the merged scripts (0 mismatches over the whole corpus). The sweep `--mutate . --only scripts/check-explain-wave1.py` killed 21 of 21, all 21 attributed to the case each names, with 0 survivors. | holds |
| `scripts/mutations/expected_mutations.py` | Both comment histories are kept. | I counted the manifests for every target and compared each count with its pin: there were 0 mismatches. `check-explain-wave1.py` = 21, `check-shipping-sets.py` = 229, `check-regen-features-hook.py` = 5 | holds |
| `scripts/sweep-growth.jsonl` | Master's 4 S4 rows come first, then the branch's 2 S5 rows. | `check-sweep-growth.py --base origin/master` in the worktree measures growth of 153.3 s against an allowance of 154 s. It exits rc 0 with `OK` | holds |
| `docs/backlog.md` | Rows 777-779 (S4) come before 780-781 (S5). | No duplicate row ids. `gen-backlog-page.py --self-test` passes 253/253 | holds |
| `docs/reviews/decision-scheme/decision-log.jsonl` | Both of master's `explain-w1-task5` rows are kept, followed by the branch's `explain-w1-task6` row. | `check-decision-scheme.py` exits rc 0. Its WARN lines all concern older units. | holds |

## Findings

No BLOCKER, High or Medium.

- **Low L1**, `scripts/sweep-growth.jsonl:27` (the S5 r1-fold row): the reason text says `check-explain-wave1.py` went "19 -> 20". On the merged tree that step is 20 -> 21, because S4's r3 L1 mutation landed first.
  - The seconds are not affected: one mutation at the 33 s row either way. The measured growth of 153.3 s is inside the 154 s allowance.
  - The pin comment in `expected_mutations.py` was re-sequenced ("merged after S4"). This ledger row was not.
  - It is an append-only ledger, so this is informational. Leave it as is, or note it in the next row.
- **Info I1**, `scripts/sweep-costs.json` (not a conflicted file): the `mutations` field for `check-explain-wave1.py` reads 19. The pin is 21.
  - Nothing in `scripts/*.py` reads that field. My grep found only `sweep-costs.py:254`, which writes it.
  - 11 targets already disagree with their pins on master, so this is not a merge defect and the resolution does not need to fix it.

## rc table

| Command (merged tree copy unless noted) | rc | Output |
|---|---|---|
| `check-shipping-sets.py --self-test` | 0 | 213/213 |
| `check-shipping-sets.py --closure shipping-sets.json components.json --subset explain-wave-1` | 0 | 0 gaps |
| `check-shipping-sets.py --closure shipping-sets.json` | 0 | 0 gaps |
| `check-shipping-sets.py --map components.json` | 0 | 0 gaps |
| `check-explain-wave1.py --self-test` | 0 | 89/89 |
| `check-explain-wave1.py --run --require <ci.yml's 16>` | 0 | 16 met, 1 not met (not required), 0 not run |
| `check-regen-features-hook.py --self-test` | 0 | 4/4 |
| `check-plan-code.py --mutate . --only scripts/check-explain-wave1.py --allow-long-local` | 0 | 21 killed, 21 attributed, 0 survivors |
| manifest-count against pin, and anchor resolves-once, over all manifests (inline script) | n/a | 0 mismatches, 0 anchors resolving other than once |
| `check-sweep-growth.py --base origin/master` (worktree) | 0 | 153.3 s growth, within the 154 s allowance |
| `check-decision-scheme.py` | 0 | WARNs on older units only |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| `check-selftest-counts.py` | (rc read through a pipe, not trustworthy) | "99 script(s) declare a count, every one verified" |

## NOT RUN

- `check-plan-code.py --self-test`, the full harness suite. It is long, and the merge did not touch `check-plan-code.py`'s logic.
- The mutation sweep of `check-shipping-sets.py` (229 mutations) and of `check-regen-features-hook.py`. Their anchors were verified to resolve once, and the shipping-sets self-test passed, but no mutant of either was run.
- The rc of `check-selftest-counts.py`, which was read through a pipe. Treat its rc as NOT RUN; only its printed line was seen.

VERDICT: CONVERGED
