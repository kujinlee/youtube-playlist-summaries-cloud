Reviewed head: de8c88aeb482c92a407f711131c20b099518042a

Round 3, the only reader. Subject: `git diff 9ec10e250..HEAD`. Every trial ran in a scratch folder outside the repository.

## Findings

### CL3-1 — MAJOR — the growth row is too small, and CI's growth gate refuses this head

- **Place:** `scripts/sweep-growth.jsonl`, last row (`small-defects-1127`, 235 seconds).
- **Claim:** the row states the right numbers for the twenty-one mutations.
- **What is true instead:** the counts are right (compaction-state 203 to 212, agent-watchdog 158 to 168, goal-tree 1212 to 1214: nine, ten, two). The seconds are not. The gate prices an added mutation at the higher of the two sides' prices. For `compaction-state.py` that is 25.0 s (the base), not the 15.0 s in this branch's `sweep-costs.json`. So 9 x 25.0 + 10 x 1.39 + 2 x 12.9 = 264.7 s, about 30 s more than the row.
- **Evidence, this head:** `python3 scripts/check-sweep-growth.py --base origin/master` exits 1:
  `growth 1,917.6 s`, `allowance 1917 s from 19 row(s)`, `REFUSED — ... by 1,917.6 s, 1 s past its allowance`.
- **Evidence, as it will land:** in a scratch clone, this head with `85386b85a` (the head of PR #832) merged in, `--base 85386b85a`:
  `growth 442.5 s`, `allowance 414 s from 3 row(s)`, `REFUSED — ... 29 s past its allowance`; `scripts/compaction-state.py` alone is `+ 225.0 s`.
- CI runs this step on a pull request (`.github/workflows/ci.yml`, line 1247), so the pull request would be red. Major and not Blocker: the gate works and refuses; nothing passes that should not.
- **Smallest fix:** in that row, 265 in place of 235. Tried in the scratch clone: `OK — covered by the allowance` against both bases.

### CL3-2 — MINOR — a window just above the smallest allowed is still printed as the refused one

- **Place:** `scripts/agent-watchdog.py`, `by_name`, `f"{quiet_s / 60:.15g}"`.
- **Claim:** the printed command holds exactly the window that `parse_args` reads back.
- **What is true instead:** 15 digits do not carry every float. `4.500000000000001` is printed as `4.5`, which is refused, and the text then says no builder is left for a by-name command. All 59,549 windows with two decimals from 4.51 to 600 read back equal, so no person will meet this.
- **Smallest fix:** `repr(quiet_s / 60)`, or state the 15 digits as the bound.

### CL3-3 — MINOR — a builder first read at the poll that meets the fault is not named

- **Place:** `scripts/agent-watchdog.py`, `main()`, the CannotRun branch.
- **Claim:** every other builder that was read is named NOT WATCHED.
- **What is true instead:** the ledger gains, between two polls, a readable builder `newer` and a line that cannot be read. The ending report names neither `newer` nor its command. It says only "A builder declared since may be NOT WATCHED." The text is the same at 9ec10e250, so this change did not cause it, and the reader is warned.
- **Smallest fix:** none needed here; or add the readable entries of that last read to the ones left out.

## Held

- **A.** 20,000 random logs, 9ec10e250 against this head: no difference for subjects of normal length; for long ones no difference in the count or in the last id, the kept subject is always a prefix, and no control character is left after cleaning. Real repositories (ordinary, root commit only, empty subject, ESC, latin-1, cuts near 850 to 1100 characters) gave identical lines. Time for one subject of 30 MB: 7.70 s before, 0.33 s now; of 120 MB: 32.32 s and 1.12 s; a failure text of 48 MB: 12.29 s and 0.07 s. One wording differs: a subject that opens with 960 ESC characters now shows as empty. No person will meet it; not a finding.
- **B.** 20,000 random lists of builders: the kept ones and the ones named NOT WATCHED always add up to all that were given, and every kept pair reads back. Exit statuses equal 9ec10e250 in 13 worlds at arming and in one at a later poll. The reasons shown were true in each. 100 builders cost 0.014 s, 200 cost 0.081 s, 400 cost 0.502 s. Exceptions: CL3-2, CL3-3.
- **C.** 53 trials with scratch remotes: five `push.default` values, several `remote.origin.push` mappings, `pushDefault`, and branches named `main`, `--mirror`, `--all`, `--delete`, or holding a quote, `$`, a backtick or a non-ASCII letter. No branch but the named one changed. With `remote.origin.mirror=true` git refuses the command ("--mirror can't be combined with refspecs") and nothing changes.
- **D.** The sentence is true. On a ledger fault a builder with a colon in its path and one with `=` in its id are named NOT WATCHED beside the command; `--from-ledger` with those same two reported both of them (`QUIET build-c`, `QUIET a=b`).
- **E, mutations.** Each of the 12 new ones, applied alone by hand in a scratch copy, turned red every case it names, with printed values that fit its reason. So did the 10 changed ones. `check-plan-code.py --anchors .`: every anchor resolves once, 126 manifests equal their pins. The scratch copies lacked two files, so one case of the watchdog and two of compaction-state were red in every mutated run; the same suites are green in the worktree.
- **E, rows.** Row 1126: with a log of 300,000 commits handed over after 3.95 s, the line took 4.47 s on the merge-base with master (6.54 s in a first run) and 3.99 to 4.00 s now, which agrees with the 4.48 s and 4.04 s it states. Rows 1133 and 1137 agree with B and C. The growth row does not hold: CL3-1.
- **F. Not a loosening.** `scripts/check-idle-stop.py`: docstring only. `scripts/mutations/expected_mutations.py`: three pins, all raised. No mutation is gone from the three manifests. Exit statuses of the watchdog are unchanged. The growth row raises the allowance by recording seconds, as the gate asks.
- Self-tests in the worktree, unchanged: agent-watchdog 176/176, compaction-state 245/245, goal-tree 1211/1211.

## Not checked

- **A.** Nothing left out that I know of.
- **B.** A list of more than 400 builders.
- **C.** Whether the text before this change failed the same way with `remote.origin.mirror=true`. Tags under `push.followTags` were declined in round 2 and not reopened.
- **D.** Nothing left out.
- **E.** The goal-tree mutations ran against the cases of cut 5 only (18 cases), not the whole suite. No unmutated control ran in the scratch copies. CI's own sweep was not run.
- **F.** Only the subject's diff was judged, not the branches under it.

VERDICT: NOT CONVERGED
