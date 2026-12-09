Reviewed head: c4d6c2669f36f57ae1785fbe40998628e43f5e07

# fix-866-874-watchdog-lows — round 1, Claude half

- **Subject:** `git diff 21cc64a0..c4d6c266` (backlog #866, #874): `scripts/agent-watchdog.py`, `scripts/check-idle-stop.py`,
  `scripts/mutations/agent-watchdog.json`, `scripts/mutations/expected_mutations.py`, `docs/backlog.md`.
- **Reviewed at:** c4d6c2669f36f57ae1785fbe40998628e43f5e07, worktree `.claude/worktrees/fix-866-874-watchdog-lows`.
- **Mandate:** try to REFUTE the claim that the change is correct and complete.

## What I ran

| Check | Command | Result |
|---|---|---|
| agent-watchdog self-test, Python 3.14.4 | `python3 scripts/agent-watchdog.py --self-test` | `170/170`, rc 0 |
| agent-watchdog self-test, Python 3.12.9 | `/usr/local/bin/python3.12 scripts/agent-watchdog.py --self-test` | `170/170`, rc 0 |
| check-idle-stop self-test, both Pythons | `<py> scripts/check-idle-stop.py --self-test` | `113/113` on each |
| Declared counts | `python3 scripts/check-selftest-counts.py --only scripts/agent-watchdog.py scripts/check-idle-stop.py` | both verified, rc 0 |
| Fixture variation | `python3 scripts/check-fixture-variation.py scripts/agent-watchdog.py` | OK, rc 0 |
| Every `expect` in the manifest names exactly ONE case | instrumented a scratch copy so `case()` prints every name (170 printed), then substring-matched all 156 entries' expects | **0** unbound or ambiguous; the two renamed names leave no old copy anywhere under `scripts/` or `docs/` |
| Pin vs manifest | `len(agent-watchdog.json)` | 156 = `expected_mutations.py` pin |
| Backlog page | `python3 scripts/gen-backlog-page.py --self-test` | `253/253` |
| Docs | `python3 scripts/check-docs.py` | OK |
| **Sweep growth (PR-only CI gate)** | `python3 scripts/check-sweep-growth.py --base 21cc64a0` | **REFUSED, rc 1** — see M1 |

### Hand mutations (scratch copy of `scripts/` + `docs/process-checklists.md` under the scratchpad; control run of the unmutated copy 170/170)

| Mutation | Result | Cases red |
|---|---|---|
| manifest: #874 L2 `_finite` accepts a bool | RED, 168/170 | both named expects |
| manifest: #874 L3 EPERM read as dead | RED, 169/170 | the L3 case |
| manifest: #874 L4 sweep ignores `rng` | RED, 168/170 | the churn case **and** `main(sweep_rng=…)` (see L1) |
| own: `except (OSError, …)` ordered before `except PermissionError` (EPERM swallowed as dead) | RED, 169/170 | the L3 case |
| own: `_finite` refuses only `True` (`x is True`), so `False` converts | RED, 169/170 | the `_finite` case (its `False` input) |
| own: the sweep draws an extra `rng.randrange(2)` per poll | RED, 168/170 | churn case (draw count) and `main(sweep_rng=…)` |
| own: `fresh_watches` coerces a bool `quiet_min` with `int()` before `_finite` | RED, 169/170 | the #874 L2 heartbeat case |

### The one behaviour change — every `_finite` call site

`grep -n '_finite(' scripts/agent-watchdog.py` finds three production calls: `_beat_young` (`updated_at`, line 597) and
`fresh_watches` (`quiet_min`, `updated_at`, line 777). Nothing outside the file calls it, and no other script reads a
heartbeat's `quiet_min`/`updated_at` (grep over `scripts/*.py`).

- `updated_at` = `true`/`false`: master converted to 1.0 / 0.0 — 56 years stale, so not young (sweepable) and not
  fresh (no cover). Now `None`: not young, no cover. **Identical outcome.**
- `quiet_min` = `false`: master 0.0 fails `0 < q`; now `None`. **Identical.**
- `quiet_min` = `true`: master 1.0 passed `0 < q <= QUIET_MIN` and COVERED; now no cover. **The only change**, and the
  one the row names. The producer writes `quiet_min` from the parsed integer argument, never a bool.

No unintended change found.

### Comments and docstrings against the code

- `_finite` docstring (576-582): matches `if isinstance(x, bool) or not isinstance(x, (int, float))`.
- `fresh_watches` #866 comment (750-766): "the read below runs whatever the probe found; `alive` is tested only after
  it" matches `alive = held(...)`, `between(...)`, `doc = _read_beat(...)`, then `if not (alive and isinstance(doc,
  dict))`. The round-6 bound: "refuses it only if it died, and was reaped, before that check" is a necessary
  condition and holds (`_pid_alive` reads a zombie, and a reused pid, as alive — both already stated in its own
  bounds). "One that STARTS after P is not credited by this pass" holds: `alive` was read False at P. "The NEXT hook
  pass sees the change" holds: the kernel drops the lock at exit, and a sweeper never locks a still-young pair.
- `sweep_beats` L1 wording (642-650): "removed at an examination only when it is no longer young and no Stop hook is
  probing its lock" is a correct necessary condition; "~4 polls" matches `BEAT_SWEEP_MARGIN_S`'s own comment (the
  window is counted from the last `updated_at`, so 150-210 s after the crash; "about" covers that).
- `_Counted` docstring and the churn case's new clause: `draws == m1_poll` holds only if every poll drew exactly
  once from the given rng; the extra-draw and ignore-rng mutations both turn it red.
- L3 case: `_pid_alive` calls `os.kill` through the module attribute, so the stand-in reaches it; restored in
  `finally`.
- `check-idle-stop.py` 70-77: the added pid-alive clause matches `fresh_watches`' `if not pid_alive(stem)`.

## Findings

### R1-CL-M1 (MEDIUM) — the branch fails CI's `check-sweep-growth` gate

```
$ python3 scripts/check-sweep-growth.py --base 21cc64a0
  growth           0.9 s  ...
  allowance        0 s from 0 row(s) this branch adds to scripts/sweep-growth.jsonl
REFUSED — this branch raises the sweep's predicted cost by 0.9 s, 1 s past its allowance. Top contributors:
  +       0.9 s  scripts/agent-watchdog.py
```

rc 1. `.github/workflows/ci.yml:1177` runs exactly this on every PR (`--base "origin/$GITHUB_BASE_REF"`). The three new
mutations add cost and the branch appends no row to `scripts/sweep-growth.jsonl`. As it stands the PR cannot go
green. Fix: append the row the gate prints (`"subject": "fix-866-874-watchdog-lows", "seconds": 1`) with a real
reason. Alternatively retire the L4 mutation (see L1), which may bring the growth under the allowance without a
row; re-run the gate to check.

### R1-CL-L1 (LOW) — the #874 L4 mutant was already killed on the base; it proves nothing new about the new assertion

I applied the L4 edit (`start = random.randrange(`) to the BASE file (`git show 21cc64a0:scripts/agent-watchdog.py`)
in a scratch copy: `167/168`, red on `#865 r2 M1: \`main(sweep_rng=…)\` reaches the sweep — every poll after the first
… draws its start from the GIVEN rng`. So a pre-existing case already killed this mutant. On the branch it reds
that case as well as the churn case, but its `expect` attributes the kill only to the churn case. The backlog row's
"Three mutations, each red: 153 -> 156" is true, but it reads as three new kills, and this one pays sweep cost (M1)
for a kill master already had. The L4 assertion itself is sound, and the extra-draw mutant shows it bites. Fix:
either drop the mutation, or keep it, add the `main(sweep_rng=…)` case to its `expect`, and say in the row that
the base already killed it.

### R1-CL-L2 (LOW, cosmetic) — `check-idle-stop.py` docstring reflow left a ragged line

`scripts/check-idle-stop.py:77-78` are 51 and 36 characters between lines of about 113
(`sed -n 74,80p scripts/check-idle-stop.py | awk '{print length}'`): `"polling"; watches answers "watching what". No
fact` / `about a process is read from text. A`. Fix: reflow the paragraph.

No BLOCKER or HIGH. The code change is correct, every call site is accounted for, the comments say what the code
does, and every new case is red under its mutation and under an independent mutation of my own. The branch is not
complete only because of M1, which reds a required PR check.

VERDICT: NOT CONVERGED
