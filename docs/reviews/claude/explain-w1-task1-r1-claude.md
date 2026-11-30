Reviewed head: 9cc227ad3b980482adcdd5a85060642feeb80063

# Round 1 — `explain-w1-task1` — claude half (adversarial)

Reviewed head: 9cc227ad
Diff: `git diff 0c059222..9cc227ad` (branch `explain-w1-s1-instruments`). Plan Task 1 of
`docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`; spec `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

## What was run (at 9cc227ad, in the worktree, read-only)

| Check | Result |
|---|---|
| `check-shipping-sets.py --self-test` | 202/202, rc 0 |
| `check-explain-wave1.py --self-test` | 62/62, rc 0 (about 10 s locally) |
| `check-explain-wave1.py --run --require closure-brief-compose,refresh-everything-present` | rc 0; 2 met, 11 not met, 2 not run. Every R target NOT MET with the plan's *Today* observation; 10 and 12 NOT RUN for the reasons the plan names; 4 and 18 MET |
| `--component-closure` by hand, targets 1–4 | 22 / 15.75 h with 14 `outside:`; 20 / 14.75 h; 20 / 14.75 h; 3 / 1.5 h rc 0 — equal to the spec's *Today, measured* column (spec §5 table) |
| Inventory sums of each target set | 8 → 4.25 / 19.75 h; 6 → 3.25; 9 → 6.25; 19 → 14.25 — every MET summary the rules pin is reachable |
| Control for target 11 (`generator-suite-without-hook`) | `tracked_tree` WITH the hook: `gen-features-page.py --self-test` 66/66 rc 0; WITHOUT: 62/66 rc 1, the four hook cases. Red for the stated reason, not an ambient one |
| `check-sweep-growth.py --base origin/master` | growth 131.7 s, allowance 132 s, OK — the row's figure is right |
| Mutation harness on a `git archive` copy, `--only scripts/check-explain-wave1.py` | 4 killed, 4 attributed, 0 survivors |
| The 4 new `check-shipping-sets.json` entries, applied by hand on a copy | each anchor resolves once; each goes red through the case it names |
| My own mutations of `check-explain-wave1.py` on a copy (below) | 2 of 6 survive with consequence |

## Findings

### M1 — MAJOR — `scripts/check-explain-wave1.py:347`: target 10's fetch can stop making the registration bad and nothing goes red

`fetch_stop_under_bad` overwrites the registration with the bad runner (line 347), then runs `--status` and `--stop`.
Deleting line 347 leaves the self-test at 62/62 (measured on a copy). The stand-in server's `--status`/`--stop`
never read the registration, so the only fetch case ("two runs, each --status 0, --stop 0, the port closed") passes
whether or not the registration was ever made bad.

Failure scenario: in S3 the real server's `--stop` validates the registration and refuses under a bad one (exactly
the defect spec §5 names: "With either bad registration, `--stop` does not stop a running server"). If a later edit
drops or misplaces the overwrite (wrong path, written before start, written to the source tree), target 10 is MET
over a GOOD registration and the defect ships green. Fix: make the stand-in's `--stop` (planned variant) refuse —
or record that it ran — under a bad registration, so the fetch case only passes when the bad file is really in place;
or add a fetch case whose stand-in refuses `--stop` under a bad file and must read `stop_rc != 0`.

### M2 — MAJOR — `scripts/check-explain-wave1.py:323`: the "runner was started" observation of target 7 cannot be true in any case

`fetch_refresh` reports `runner_started` from `tree / "runner-started"`. Replacing it with a constant `False` leaves
the self-test at 62/62 (measured on a copy). The stand-in server never runs the runner, so no fetch case ever sees
`runner_started: True`; only the rule is driven at True, with a hand-written observation.

Failure scenario: spec §5's FAILS IF for target 7 ends "…, or the runner is started". If the fetch observes the
wrong place (e.g. a later refactor of the tree layout, or the real runner writing relative to its cwd where the
stand-in writes relative to `__file__`), a server that starts the runner on a 404 is MET. Fix: give the planned
stand-in a variant that does execute the registered runner, and assert the fetch reports `True` for it.

### N1 — MINOR — `scripts/check-shipping-sets.py:953` (`file_edges`) duplicates the Markdown-read loop of the existing reach code at `:1071`

The loop `normpath(join(here, tok) if tok.startswith(("./","../")) else tok)` + `startswith(SOURCE_SKILLS)` + `is_file()`
now exists twice; the three re-bound mutations in `check-shipping-sets.json` (anchors extended with
`source_path(rel)`) are the evidence — the text became ambiguous because it was copied. The two copies already
differ (`dirname(rel)` vs `dirname(source_path(rel))`). The plan prescribed this block, so it is not contrary to the
plan, but a fix to one read rule will not reach the other (one rule, one place). Scenario: the closure validator's
read rule is widened (say, to follow `docs/` reads a skill needs); `--component-closure` keeps the old rule and the
wave-1 targets measure a different closure from the one the gate ships.

### N2 — NIT — `scripts/check-explain-wave1.py:94`: the `free_port` case cannot fail

Mutating `if port != LIVE_PORT:` to `if True:` leaves 62/62: the case asserts a random ephemeral port is not 7391,
which it almost never is. The exclusion is untested. Inject a binder that returns 7391 first.

### N3 — NIT — `scripts/check-explain-wave1.py:270`: `bool(obs) and` is unreachable from the fetch

Removing it leaves 62/62; `BAD_RUNNERS` is a two-element constant, so an empty observation cannot arise. Harmless;
either drive the rule at `[]` or drop the guard.

### N4 — NIT — `scripts/check-explain-wave1.py:382`: `closure-skill` alone pins public hours (19.75 h)

The other closure targets pin only components and next-project hours, and the spec's target is "8 components,
4.25 h". Spec §2 already says one row's public price changes in wave 1; re-pricing any of the 8 inventory rows turns
target 1 NOT MET for a reason unrelated to the closure. The plan's row 1 does print 19.75, so this follows the plan.

## On the earlier rejection of F3 (bad registrations)

**The rejection holds.** Plan Task 3's behaviours table carries every clause Codex named as a case of the
server's suite at the `start()` call site (behaviour 7: not JSON, a list, an extra key, `"a/b.py"`, `"../x.py"`,
`"x.sh"`, empty — each `start()` rc 2, one `FAIL:` line; behaviour 9: marker `= 1`, marker in a function; behaviour
10: `REGENERABLE` value `"../x.py"`, non-literal and empty tables), and spec §5's FAILS IF names exactly the two
registrations target 9 runs. The cases assert at `start()`, the same seam target 9 observes, so they do not suffer
the unit-does-not-compose gap. Caveat: those are plan rows, not code yet; the rejection is only as good as Task 3
delivering them with the Step 5 mutations.

## Not found

No contradiction with the spec, `CONTEXT.md` or an ADR in the diff. The `--component-closure` algorithm is the
plan's block verbatim; its figures equal the spec's. The ratchet, `--only`, NOT RUN-as-rc-2 and the "a crashing
fetch is NOT RUN" paths are each covered and the shipped mutations kill. The CI steps match Step 7.

VERDICT: NOT CONVERGED
