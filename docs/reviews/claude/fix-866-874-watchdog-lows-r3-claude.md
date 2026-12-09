Reviewed head: 58bdabf8be57e1382c3dfb97306dc7ada0593584

# fix-866-874-watchdog-lows — round 3, Claude half

- **Subject:** the whole branch `git diff 21cc64a0..58bdabf8`; the round-2 fold is `git diff 67549da1..58bdabf8`
  (`scripts/agent-watchdog.py` docstring of `sweep_beats`, and backlog row #874 in `docs/backlog.md`).
- **Mandate:** try to REFUTE that R2-CX-L1 is fixed (the docstring and row #874 state exactly what the code enforces),
  that every round-1 finding is still fixed, and that the gates pass.

## Gates (run in the worktree at 58bdabf8, tree clean)

| Command | Result |
|---|---|
| `python3 scripts/agent-watchdog.py --self-test` (Python 3.14.4) | 170/170 passed |
| `/usr/local/bin/python3.12 scripts/agent-watchdog.py --self-test` | 170/170 passed |
| `python3 scripts/check-idle-stop.py --self-test` | 113/113 passed |
| `python3 scripts/check-docs.py` | `Documentation integrity OK`, rc 0 |
| `python3 scripts/check-ratchet-contract.py` | `ratchet contract OK`, rc 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/agent-watchdog.py` | verified, rc 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/check-idle-stop.py` | verified, rc 0 |
| `python3 scripts/check-sweep-growth.py --base 21cc64a0` | growth 0.9 s, allowance 1 s, `OK — covered by the allowance.`, rc 0 |
| `python3 scripts/gen-backlog-page.py --self-test` | 253/253 passed, rc 0 |

## R2-CX-L1 — the `sweep_beats` bound against the code

Each condition the docstring (`scripts/agent-watchdog.py:643-662`) states, against the code (`:663-705`):

- "no longer young": `if _beat_young(_read_beat(directory, f"{pid}.json"), wall_now): continue` before the lock, and the
  same test again under the lock. Enforced.
- `_open_regular(lock_path)` returns an fd: `if fd is None: continue`. Enforced.
- `flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)` not refused: `except OSError: continue`. Enforced.
- `os.path.samestat(os.fstat(fd), os.lstat(lock_path))`: `continue` on False or OSError. Enforced.
- the heartbeat and lock unlinks leave nothing; `_unlink_entry` swallows `OSError` and returns 0 (`:601-610`, quoted:
  `except OSError: pass` / `return 0`); `removed += 1` follows the three calls unconditionally. All true as stated.
- the temp unlink is best-effort, normally finding nothing because `os.replace(tmp, path)` consumes it (`write_beat`,
  `:481`). True.
- Row #874 (`docs/backlog.md:852`) carries the same list: young, probed, lock opens/locks/same file, the json and lock
  unlinks leave nothing, the tmp unlink best-effort. It matches the docstring.

The R2 fix itself holds. One sentence next to it does not:

### R3-CL-L1 (LOW) — "a pair whose ... heartbeat cannot be opened ... is never removable" is false: it is removed

`scripts/agent-watchdog.py:656-658`: "A pair whose lock or heartbeat cannot be opened or unlinked (a permissions fault)
is never removable". The heartbeat is only ever OPENED by `_read_beat`, which returns `None` when `_open_regular` fails,
and `_beat_young(None, …)` is False — so an unopenable heartbeat is treated as not young and the pair goes on to be
locked and unlinked (`os.unlink` needs the directory's write permission, not the file's). Reproduced (script at
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r3/probe.py`): a stale `999999.json` with mode 000
beside a `999999.lock`, then `sweep_beats(d, os.getpid(), 10**9)`:

```
heartbeat readable: None
removed: 1 left: []
```

So the sentence states a condition the code does not enforce (the opposite holds: it is removable, and it was removed).
The REMOVABLE definition just above it is right; only this summary sentence over-reaches. The round-2 fold sharpened
the base's "whose files cannot be opened" to "whose lock or heartbeat cannot be opened", which names the heartbeat case
explicitly. Fix: "A pair whose lock cannot be opened, or whose heartbeat or lock cannot be unlinked (a permissions
fault), is never removable; an unreadable heartbeat is not young, so it does not stop the sweep." Doc-only; no row #874
change needed (the row does not carry this sentence).

### R3-CL-L2 (LOW, pre-existing on the base, wording only) — the product bound is not a probability when N_i < BEAT_SWEEP_MAX

`scripts/agent-watchdog.py:661`: "left with probability at most the product of (1 - BEAT_SWEEP_MAX / N_i)". The
sentence above it says each name is examined with probability `min(1, BEAT_SWEEP_MAX / N)`; the product drops the
`min`, so a poll listing fewer than BEAT_SWEEP_MAX names contributes a NEGATIVE factor (the code examines the whole
listing then: `range(min(len(names), BEAT_SWEEP_MAX))`). The base had the same formula (`git show 21cc64a0:scripts/agent-watchdog.py`,
line 645), so this is not caused by the branch; it is in the paragraph R2-CX-L1 asked to state exactly. Fix:
`(1 - min(1, BEAT_SWEEP_MAX / N_i))`. File it if the fold is not reopened.

## Round-1 findings — still fixed

- **R1-CL-M1:** `check-sweep-growth.py --base 21cc64a0` passes; the row (`scripts/sweep-growth.jsonl:134`) has a real reason.
- **R1-CL-L1:** the L4 mutation's `expect` (`scripts/mutations/agent-watchdog.json`, last row) names the churn case and the
  `main(sweep_rng=…)` case; row #874 says the base already killed it.
- **R1-CL-L2:** `scripts/check-idle-stop.py:70-80` reflowed, no ragged lines.
- **R1-CX-L1:** see R2-CX-L1 above.
- **R1-CX-L2:** the lock-probe comment (`scripts/agent-watchdog.py:775-780`) now says the next pass "CAN see the change,
  but is not certain to", naming `if spent(): return set()` and the BEAT_MAX_FILES cap. Both are in the code (`:754-756`,
  `:789-790`).

## Regression check over the whole branch

- `_finite`: `isinstance(x, bool) or not isinstance(x, (int, float))` — bool refused, ints and floats unchanged.
- The #874 L2 case passes `held=yes` and leaves `pid_alive` at its default; it runs at `:2725`, BEFORE
  `globals()["_pid_alive"] = real_pid_alive` (`:2730`), so the stand-in "alive" applies and the synthetic pids 6150/6151 do
  not make it host-dependent (checked: `ps -p 6151` finds nothing, and the case still passes).
- The #874 L3 case swaps `os.kill` and restores it in a `finally`; it runs after `:2730`, so it exercises the real
  `_pid_alive`.
- The L4 counting rng (`_Counted`) asserts `m1_rng.draws == m1_poll`; the mutation `start = random.randrange(` makes
  draws 0, red as expected.
- `expected_mutations.py`: 153 -> 156 with three new manifest rows; `check-selftest-counts` agrees.

No defect in the code; two LOW wording findings in the docstring R2-CX-L1 governs, one of them caused by the round-2
fold's sharpened wording.

VERDICT: NOT CONVERGED
