Reviewed head: ee62faefcd3d2ba48153645c6c9cc054daebfd00

# build-481 r1 — Claude adversarial code review (backlog #481, plan Tasks 1-2)

Subject: `git log origin/plan-481..ee62faef` (347fb8fc, 5fc890d4, e3c087d5, ee62faef), reviewed at
`ee62faefcd3d2ba48153645c6c9cc054daebfd00`.
Scope: `scripts/suite_stop.py` with its suite and manifest, and the early-stop judgement in
`scripts/check-plan-code.py` (opt-in, probes, `--suite-stop` with a nonce, D4, D7). Plan
`docs/superpowers/plans/2026-12-03-mutation-early-stop.md`.

Method. I drove the real `run_mutations` on a toy guard that opts in. The toy has four cases, goes through
the real `suite_stop.py` and `fixture_git.py`, and runs once with the stop (the guard opts in) and once FULL
(the constant renamed, so the harness gives no stop). I applied all 17 subject manifest rows and all 21
`suite_stop.json` rows by hand to `git archive` copies outside the repository. The attack driver is at
`/Users/kujinlee/.claude-tmp/claude-501/-Users-kujinlee-code-agentic-ai-docs-youtube-playlist-summaries-cloud/ca92d502-e60f-45ae-8940-518395e3c285/scratchpad/r481_attack.py`
(cases A–D).

## Findings

### H1 (High). `STOP_NAMES` does not list the `os.exec*` family. A later case that replaces the process gives a false KILLED (demonstrated)

- **Where:** `scripts/check-plan-code.py:2730` (`STOP_NAMES`), used by `stop_routing` at :2823.
- **Evidence (attack A).** On the toy guard, one entry has two edits:
  - `f` returns 2, which turns the named case `f returns one` red;
  - `g()` becomes `os.execv('/usr/bin/true', ['true'])`.

  `stop_routing` returns `None`, because no member of `STOP_NAMES` is spelled. The two runs disagree:
  - STOPPED harness: `ok=True`, evidence `(caught=True, early_stop=True)`, which is **KILLED**;
  - FULL harness on the same mutant: `mutation SURVIVED — A: the suite stayed green …`.

  Exactly this shape, a stopped KILLED where the full run says SURVIVED, is what D7's by-name rule exists to
  prevent. D7 routes "every entry that SPELLS such a call". `os.execv` ends the process without raising, the
  same as `os._exit`. It is spelled in the edit and still is not routed, because the list is incomplete.
  `kill` without the `os.` prefix (`from os import kill`, or `subprocess.run(["kill", …])`) also gets past
  the list.
- **Why High and not Blocking.** No guard opts in on this branch, so no verdict in today's manifest changes.
  The plan accepts the row-2 class for exits that are NOT spelled. This exit is spelled, and the list misses
  it. It must be fixed before Task 3 makes any guard opt in.
- **Fix:**
  1. Add `"os.exec"`, `"execv"`, `"execl"`, `"kill"` (this also covers `os.kill`, `killpg` and `pkill`),
     `"ctypes"` and `"faulthandler"` to `STOP_NAMES`.
  2. Add one case-19 iteration per new member. The loop over `STOP_NAMES` does this by itself.
  3. Add a real-harness case like attack A that asserts the entry is routed (`early_stop_reason` set) and is
     judged SURVIVED by the full rule.

### H2 (High). CI is red at this tip: `check-selftest-counts` refuses `suite_stop.py`

- **Where:** `.github/workflows/ci.yml:806` runs `check-selftest-counts.py --jobs 4`, and the
  `POPULATION` set is at `scripts/check-selftest-counts.py:123`.
- **Evidence:**

  ```
  python3 scripts/check-selftest-counts.py </dev/null   → rc 1 (352 s)
    ✗ suite_stop.py: declares a case count but is not in POPULATION, so nothing checks it. Add it.
  ```

  The same line appears with `--only check-plan-code.py`, because the POPULATION ratchet is never scoped.
- **Fix:** add `"suite_stop.py"` to `POPULATION`, then re-run the check. The rows it needs are in its
  docstring.

### H3 (High). CI is red at this tip: `check-inventory` (live) is CANNOT RUN, rc 2

- **Where:** `.github/workflows/ci.yml:940-945`. Only rc 3 is tolerated there. The component entry was added at
  `docs/marketplace/components.json` (id `suite-stop`, commit e3c087d5).
- **Evidence:**

  ```
  python3 scripts/check-inventory.py </dev/null   → rc 2
    CANNOT RUN: scan-2026-11-21.json has no entry for component 'suite-stop' in components.json.
  ```

  Deviation 7 added the component to satisfy other gates but did not add the scan row that
  `check-inventory.py:612` requires. `origin/plan-481` has no `suite-stop` component, so this branch
  introduced the failure.
- **Fix:** add the `suite-stop` row to the current scan file, using the inventory's own producer and not a hand
  edit if one exists. Then run `check-inventory.py` and confirm rc 0 (or 3).

### M1 (Medium). Routing by place reads the CLEAN source's FIRST occurrence, not where the harness actually applies a later edit (demonstrated)

- **Where:** `scripts/check-plan-code.py:2850` (`at = clean_src.find(find)`).
- **Evidence (attack B).** `run_mutations` applies edits one after another, and its uniqueness and presence
  tests (:2956/:2964) run on the INTERMEDIATE text. Take an entry whose edit 1 rewrites the first occurrence of
  `"ZZZ"` (in production function `h`). Its edit 2, find `"ZZZ"`, then lands on the only remaining occurrence,
  inside `_self_test`, which is on the exit path. `stop_routing` returns **`None`** because it located
  `"ZZZ"` at `h` in the clean source. Through the harness the entry ran stopped (`early_stop=True`) with an
  edit in the entry function.

  Deviation 3 handles a find text that is ABSENT from the clean source. It does not handle one that is present
  at a different place. Both mean the same thing: the edit's place cannot be read from the clean text.
- **Fix:** in `stop_routing`, apply the edits in the same order the harness does. Route FULL when any edit
  after the first has a find text whose `clean_src.count(find) != 1`, or simply when `clean_src.count(find)`
  is not 1 for any edit. Add a case using the attack-B shape.

### M2 (Medium). A mutant that reads `sys.argv` gives a false KILLED, and the docstring's reassurance that F5 covers it is wrong (demonstrated)

- **Where:** the `stop_routing` docstring at `scripts/check-plan-code.py:2838-2839`:

  > "a mutant can read the stop from `sys.argv` … It is not routed; whatever it does, a kill still needs the
  > token with this run's nonce (F5)."
- **Evidence (attack D).** The edit is `def f(): return 2 if len(sys.argv) > 2 else 1`, and it spells no
  member of `STOP_NAMES`. The two runs disagree:
  - STOPPED harness: **KILLED** (`caught=True, early_stop=True`);
  - FULL harness: **SURVIVED**.

  The token is no defence here. `suite_stop`'s own hook prints it legitimately, so F5 is satisfied. The
  mutant does not forge anything. It only behaves differently when the stop is in argv.
- **Bound.** The edit is contrived: a mutation whose behaviour depends on the harness's argv. The red probe
  does catch CLEAN code that is sensitive to argv length, because it runs FULL with the flag in argv and that
  code then fails a second case. So this is Medium, not High.
- **Fix:**
  1. Correct the docstring. A mutant that reads argv can change which cases fail in the stopped run only, and
     F5 does not see it.
  2. Route by name any edit whose find or replacement text spells `argv`. That costs nothing measurable,
     since `argv` rarely appears in mutation edits.

### L1 (Low). Case 15 no longer tests the behaviour the plan names

- **Where:** `scripts/check-plan-code.py:3955-3959`.
- **Evidence.** Plan behaviour 15 is about a MUTANT-dependent later duplicate, where the early and full
  verdicts should be equal (KILLED). The case puts the duplicate into the CLEAN fixture, so what it proves is
  that F1b refuses a guard with a duplicate name. The mutant-dependent equality is covered only at module
  level, by `suite_stop` case 10: the duplicate prints as `duplicate case name: X`, so `fails.count(X)` stays
  1 in a full run. I checked by reading, not by running: the full rule and the stopped rule then agree.
- **Fix:** add a real-harness case where the clean body is unchanged and the mutant appends a later
  `st.record("f returns one", True)`. Assert KILLED in both modes.

### L2 (Low). `exit_path_lines` does not see aliased calls

- **Where:** `scripts/check-plan-code.py:2803`, which matches only `suite_stop.run` written as `Name("suite_stop")`.
  Entry calls are matched only as bare `Name`s.
- **Evidence.** These forms are not seen: `import suite_stop as ss; ss.run(...)`, `from suite_stop import run`,
  and `mod._self_test()`. Today the adoption template uses the plain form, so this is a template dependence
  and not a live hole.
- **Fix:** add a `check-fixture-git-isolation`-style ratchet, or a load problem in `opts_in`, that refuses an
  opted-in source unless it has exactly one `suite_stop.run` call in the plain form.

### L3 (Low, informational). F3 ("stop swallowed") only fires when nothing records after the swallow

- **Where:** `scripts/suite_stop.py` `State.record` (the sticky re-raise) and `_collect`.
- **Evidence.** Suppose a body swallows `Stopped` with `except BaseException` and later calls `st.record`
  again. The sticky re-raise then reaches `run`, and the result is rc 5, not 2. Code on the `except` branch
  runs in stopped mode only. I found no false KILLED through this path, because the full-run verdict does not
  depend on that branch. Still, D2 item 6 ("a swallowed stop is CANNOT RUN") is stronger than what the code
  does.
- **Fix:** keep the code and adjust the D2 wording, or record `fired_count` and return 2 when `Stopped` was
  raised more than once.

## The deviations

1. **TDD order.** Acceptable. Every case in the subject manifest was run red against its mutant (below).
2. **Exit constants restated.** Safe:
   - the case at `check-plan-code.py:3961-3964` compares all four values with the module (by import, not by
     path as the landing note says);
   - `STOP_FLAG` is not compared, but a drift between it and `stop_arg`'s literal turns real-suite case 5 red,
     because `_es_fixture` dispatches through `suite_stop.stop_arg`.

   Nothing can drift silently.
3. **An absent find text is routed FULL.** Safe for that case: a FULL run is the reference. It is incomplete,
   though. See M1 for a present find text at the wrong place.
4. **Three planned cases were not written.**
   - Case 12, the tail that reads a later `.md`: the mechanism is that a tail is never consulted after a
     failure. `suite_stop` case 9 covers it, and the mutant "call the tail after a recorded failure too" is
     killed. Acceptable.
   - Case 18(i), the conditional wrapper: `suite_stop` case 21 covers it (the process rc is the module's rc).
     Acceptable.
   - Case 18(ii), routing by place: case 20 covers it. Acceptable.
5. **Case 15 asserted through F1b.** See L1. The behaviour the plan meant is covered only at module level.
6. **The `F1:` and `F1b:` prefixes.** Fine.
7. **The new component and the EXEMPT/pin entries.** They left two CI gates red (H2, H3).

## Mutation rows: each one dies on its named case

I applied each row to a `git archive` copy outside the repository and ran `--self-test` plainly, without
`mutation_env`. In every copy, three cases went red for an ambient reason: they need a git tree, and a
`git archive` copy has none. They are "every HARNESS_TREE entry is present …", "a complete stage reports no
problems" and "…and every entry actually arrives…". They are not counted as kills.

| Manifest | Rows | Result |
|---|---|---|
| `check-plan-code.json`, `backlog #481:` rows | 15 | 15/15 rc 1, each named case red exactly once, each named case's subject matches the edit |
| `check-plan-code.json`, the two re-bound `#495 r1 B1` rows | 2 | 2/2 rc 1. The anchors now carry `its one re-run went red` / `which is not a kill`, so they land in `rerun_kill` and not in `stopped_kill` |
| `suite_stop.json` | 21 | 21/21 KILLED on their named cases |

## rc table

| Command | rc | Note |
|---|---|---|
| `python3 scripts/suite_stop.py --self-test` | 0 | 30/30 |
| `python3 scripts/check-plan-code.py --self-test` | 0 | 565/565, 35 s |
| attack A (os.execv), stopped vs full | — | KILLED vs SURVIVED (H1) |
| attack B (multi-edit), `stop_routing` | — | `None` for an edit in `_self_test` (M1) |
| attack C (token forged with `os._exit`) | — | routed by name, full rule: no false kill |
| attack D (argv length), stopped vs full | — | KILLED vs SURVIVED (M2) |
| `check-ratchet-contract.py` | 0 | |
| `check-guard-coverage.py` | 0 | |
| `check-fixture-git-isolation.py` | 0 | |
| `check-fixture-variation.py` | 0 | |
| `check-shipping-sets.py --map` / `--closure` / `--subset explain-wave-1` | 0 | 0 gaps, each |
| `check-python-pin.py` | 0 | |
| `check-selftest-counts.py` | **1** | H2 |
| `check-main-drivable.py` | 0 | |
| `check-inventory.py` | **2** | H3 |
| `check-docs.py` | 0 | |
| `check-producer-enumeration.py` | 0 | |
| `check-vocabulary-collisions.py` | 0 | |
| `check-canonical-source.py` | 0 | |

## NOT RUN

- `--mutate . --only scripts/check-plan-code.py` (about 399 min; forbidden by the brief). The rows were applied
  by hand without `mutation_env` and without the harness's control and re-control.
- The PR-only gates: `check-sweep-growth.py`, the namespace and fixture-variation PR modes, and
  `check-merge-ready.py`.
- The remaining CI steps I did not list above, including `test:unit` and `tsc`. This branch does not touch app
  code.
- Any real guard opting in (Tasks 3–8). Every attack ran on a toy guard.
- The Codex half (not my half).

VERDICT: NOT CONVERGED
