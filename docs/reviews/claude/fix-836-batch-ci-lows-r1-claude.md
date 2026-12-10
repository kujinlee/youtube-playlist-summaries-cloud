Reviewed head: aee1f50a31d9a4e3689e850b3577f19aedbf9765

# fix-836-batch-ci-lows, round 1, Claude half

Scope: `git diff f80fc68e..aee1f50a`. No HIGH or MEDIUM finding. Four LOW, none a BLOCKER. The other half's output was
not read.

## Findings

### CL1-L1 — LOW. BLOCKER: no. Caused by this branch: yes. The override does not get past a renewal whose release cannot run

`scripts/batch-ci.py:1234` (`renew`) and `:1428` (`_give_up`).

Input: `ALLOW_CI_OVER_CAPACITY=1`, `land --land`. Land's first ask is admitted with an id, and the reservation file is
corrupt by the time of the renewal. Run through the real gate over a temporary directory.

Observed: gate calls `--ask`, `--release`, `--release`; no push; rc 2, "could not release ... to renew it". The gate's
override turns a CANNOT RUN into an admit for `--ask` only (`ci-capacity.py`, `_cannot`), so a failed `--release` stays
rc 2 and `_give_up` raises before the ask that the override would have admitted. At f80fc68e the same input pushes the
refresh and prints a warning about the bind.

It fails closed, and a re-run gets through: with the file already corrupt at the first ask, the override admits with no
id, nothing is released, and the refresh is pushed (run and observed). Hence LOW.

Fix: when the override is set, let a failed release go on to the ask; or name the re-run in the CANNOT RUN text.

### CL1-L2 — LOW. BLOCKER: no. Caused by this branch: yes. A reservation that is still live is given up, and can be lost, when no renewal was needed

`scripts/batch-ci.py:1234-1237`.

Input A: land's reservation is 5 s old; another session asks between land's `--release` and its second `--ask`.
Observed: the other ask is admitted, land's is refused, nothing is pushed, rc 1. f80fc68e pushes under its live
reservation.

Input B: the reservation is 5 s old and a heavy run appeared during the check (a start made with the override, or
outside the gate). Observed: refused at the renewal, rc 1. f80fc68e pushes.

Input C: the reservation is live and the second ask is CANNOT RUN. Observed: rc 2, nothing pushed. f80fc68e pushes.

The harm is a STOP between two members, which can be re-run. If master moves while waiting, the batch must be
re-assembled. The window in A is about one gate start-up. This does not outweigh the defect fixed: with the reservation
expired, f80fc68e pushed with none live, or while another session held the slot (both observed).

Fix, if wanted: a gate mode that replaces an id with a fresh one under a single lock. Accepting it is reasonable; the
docstring already says the renewal can be refused.

### CL1-L3 — LOW. BLOCKER: no. Caused by this branch: yes. The branch is deleted by name, not at the commit this run made

`scripts/batch-ci.py:1057-1058`. The comment argues that the branch is this run's because the name did not exist
before. That covers who created it, not what it holds when the push fails.

Input: while the push runs, another session adds a worktree on the `batch/` branch, commits, and removes the worktree;
then the push fails. Real git, fixture repository.

Observed: the local branch is gone, and no branch holds the other session's commit. At f80fc68e the branch is kept with
that commit on top.

It is not marked BLOCKER because it needs a hand commit on a generated branch within the seconds of one push, and the
commit object itself is not removed by `branch -D`.

Fix: delete only when `refs/heads/<branch>` still equals `tip`, which `plan` already has.

### CL1-L4 — LOW. BLOCKER: no. Caused by this branch: yes. No case covers a renewal whose ASK cannot run, or one that starts with no id

`scripts/batch-ci.py:1234-1237`, the block of backlog #836 cases in `_e2e_body`. The code is right on both paths (run
in the probe); only the tests are missing. Three mutants I made left all 96 `_e2e_body` cases green. That function
holds every case that lands a batch; the rest of the suite was not run on these three.

- The renewal's `CannotRun` from `_ask` is swallowed and the refresh is pushed with no reservation. This is the one
  that matters: it is a fail-open of exactly the claim this branch makes.
- `if rid:` becomes `if True:`, so an override admit with no id tries to release `None`.
- `rid = None` is dropped. The effect is only a spurious warning when the second ask cannot run.

Fix: one case where the second `--ask` answers rc 2 (nothing pushed, rc 2, nothing held, no warning), one where the
override admits both asks without an id, and a mutation for each.

## The claims, one by one

(a) Reservation state at the end of `land`. Two members, the first merged, the second needing a refresh; the real gate.

| Path | Pushed | Held afterwards |
|---|---|---|
| admitted, first reservation live or expired | yes, under one live reservation | one, bound to the pushed branch |
| expired, slot taken by another | no, rc 1 | only the other's |
| second ask cannot run | no, rc 2 | none |
| limit reached, override used | yes, under one live reservation | one, bound |
| push fails, raises OSError, or Ctrl-C | push attempted | none |
| Ctrl-C in the release, before or after it took effect | no | none (a spurious warning in the second case) |
| Ctrl-C in the second ask, before the gate wrote | no | none |
| Ctrl-C in the second ask, after the gate wrote, before its id was read | no | one, until its 600 s expiry |

The last row is also true of the first ask at f80fc68e, so it is not filed. With several members a refresh always ends
the run, so there is at most one renewal. The squash merge of an earlier member does not refuse the renewal: `is_heavy`
counts pull request runs and `batch/` pushes, not master pushes. "Never pushes without a live reservation" has one
intended exception, the override admitting a CANNOT RUN, which reserves nothing.

(b) See CL1-L2. The release must come first at a limit of 1, or land is refused by its own reservation (mutation 111).

(c) See CL1-L3. A push that reached GitHub but reported failure: the local branch goes, the remote branch stays with the
batch, and `status` and `land` read the remote, so nothing is lost. A branch checked out in a worktree: git refuses the
delete and the branch stays, silently. A name that already exists is refused before anything is created.

(d) Safe. The match also needs rc 1. The gate prints that text at one place only, when the id is not among the live
reservations; its CANNOT RUN is rc 2. Rewording it in a copy of the gate turned four backlog #836 cases red.

(e) All 11 new mutations and the 5 changed entries were killed by the case each names, and the observed values match
the behaviour named. Mutation 128 (backlog #839) now turns exactly one case red.

(f) Nothing that still matters was dropped. The new "row 6" case compares the whole ordered list of gate calls and the
push, which is stricter than the old counts. "Not asked again" is what backlog #836 set out to change. The ask before
the first merge keeps its own case.

(g) Honest. The row says the price is scaled, that the machine was loaded, and that the two pairs disagree (1.31 and
0.96). The sum is right: 171.1, allowance 172. An independent check gave 3,290 child processes against 3,008 (1.09) and
110.0 s CPU against 102.3 s (1.08), so 1.12 is slightly high, the safe direction. `sweep-costs.json` keeps `samples: 6`
beside a scaled price, as the earlier build-811-s1-t7 row did.

## Commands run

- `python3 scripts/batch-ci.py --self-test`: rc 0, 219/219, 154 s elapsed.
- The base and head suites again in a scratch copy, counting child processes: 211/211 and 219/219.
- `python3 scripts/check-sweep-growth.py`: rc 0, growth 171.1 s, allowance 172 s.
- `python3 scripts/sweep-costs.py --fit`: rc 0, fits.
- All 143 manifest entries: each edit's anchor occurs exactly once in `batch-ci.py`.
- Mutations 111, 112, 114, 128 and 131 to 142 (zero-based), applied by my own driver, which runs `_e2e_body` only:
  16 of 16 killed by the named case; the unmutated control had 96 passes and no failure.
- Three mutants of my own: all survived (CL1-L4). The gate's text reworded: 4 cases red.
- A landing probe (19 scenarios with the real gate; 18 also run against f80fc68e) and a plan probe (4 scenarios with
  real git, each against both versions): results above.

## Not run

- `check-plan-code.py --mutate`, and the 127 unchanged mutations.
- `check-selftest-counts.py`, `check-fixture-variation.py`, `check-reference-namespace.py`, `check-ratchet-contract.py`,
  `check-docs.py`.
- A real Ctrl-C signal: it was simulated by raising `KeyboardInterrupt` at the call.
- Anything against GitHub, and any real `plan --push` or `land --land`.

VERDICT: CONVERGED
