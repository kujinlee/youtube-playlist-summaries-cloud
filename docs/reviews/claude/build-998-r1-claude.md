Reviewed head: 181f98db04652baf6f65a53d7759c1760fcafb6e

# Backlog #998, slice B (owner stop names its ask): adversarial review, round 1 (Claude half)

Subject: `git diff origin/master...HEAD` on `build-998-owner-stop`, against plan
`docs/superpowers/plans/2026-12-22-status-followups-997-999.md` Tasks 4 to 6. The Codex half was not read.
All experiments ran on a `git archive HEAD` copy outside the repository.

## Findings

### CL-1 — MAJOR — on a RE-FIRED stop the guard states a false cause, and its first remedy bypasses the owner

`scripts/check-owner-stop.py:89-93` (`judge`, the answered branch).

**Input:** the real tree, with one id removed from both lists of `checkpoint_answer.fired_over` in
`docs/marketplace/inventory.json` (the shape of "a phase-1 component joined after the answer"), and an ANSWERED
`docs/asks/2026-11-23-marketplace-d1-checkpoint.md` from the earlier firing.

**Observed:** `check-inventory` rc 3, correctly saying the answer "was given over a different checkpoint: phase-1 rows
now also: agent-watchdog". `check-owner-stop` rc 1 with: "its ask docs/asks/2026-11-23-marketplace-d1-checkpoint.md IS
answered, but the gate still stops: the answer is not recorded where the gate reads it. Record it there, or open a new
ask".

The cause is false: that answer IS recorded; the checkpoint moved. The first instruction, "Record it there", means
editing `fired_over` to the new population under the old answer. That turns both gates green with the owner never asked,
which `check-inventory.py`'s docstring names as the thing it cannot detect ("An edit to `fired_over` alone re-answers
it"). This is not a rare state: once one ask under this slug has been answered, EVERY later re-fire reaches this
branch, and the last firing on record was a re-fire (`docs/asks/2026-12-19-d1-answer-over-backlog-vocab.md`, 33 to 34
rows). The guard also discards the gate's own accurate explanation, because it quotes the child's output only on
code 2 (`:143-145`).

The exit code is right; the instruction is what is wrong. MAJOR because following it defeats the guard's purpose.

**Expected:** the line does not claim to know which of the two happened.

**Proposed fix:** word both cases: "either that answer is not yet recorded where the gate reads it (record it), or the
stop fired AGAIN after it (then the old answer does not cover it: open a new ask)". Also print the child's output for a
fired stop with code 1, so the gate's reason sits beside the verdict. Add a case with an answered ask that asserts both
halves. Plan Task 5 row 5 specified the narrower wording, so the plan's row is what missed the re-fire.

### CL-2 — MINOR — an empty or lost `STOPS` is a silent green, and no case reads `STOPS` at all

`scripts/check-owner-stop.py:38`, `:131`, `:150`.

**Input:** `STOPS = ()`. **Observed:** the live command prints nothing and exits 0; the self-test still exits 0, 16/16.
Making `main` replace the default table with `()` also survives. Every case passes its own fixture table, so the one
registration that makes the guard mean anything is unpinned: it can be dropped in a refactor with CI green.

**Expected:** a check over nothing is CANNOT RUN, and the shipped registration is asserted.

**Proposed fix:** exit 2 when `stops` is empty; one case that `STOPS` contains
`("scripts/check-inventory.py", "OWNER_STOP")` as an independent literal and that it reads as a valid declaration; a
mutation for each.

### CL-3 — MINOR — for a second ask on the same day, the printed name is a file that already exists

`scripts/check-owner-stop.py:92-93`, `scripts/check-inventory.py:886`, `.agents/skills/needs-you/SKILL.md:31-32`.

**Input:** null answer, and an ANSWERED `docs/asks/2026-12-23-marketplace-d1-checkpoint.md`, on 2026-12-23.
**Observed:** "open a new ask, docs/asks/<YYYY-MM-DD>-marketplace-d1-checkpoint.md". Today's date gives the answered
file; asks are append-only (F1), so it cannot be reopened. The `-<n>` form the guard accepts is printed by neither
script, and the skill sentence says the name is the one "the gate prints, never one you choose" and that the check
"matches the slug exactly", which leaves no legal name as documented.

**Proposed fix:** in the answered branch print "(or `-2.md` when that date is taken)"; add the same clause to the skill.

### CL-4 — MINOR — a stop script that hangs hangs the guard; it never reports CANNOT RUN

`scripts/check-owner-stop.py:136`, `subprocess.run` with no `timeout`.

**Input:** a registered stop that sleeps 600 s. **Observed:** no output at all; killed by my own 20 s alarm. In CI it
would hold `verify` until the job's 30 minute limit and end as a cancelled job, naming no stop. The claim "fails loudly
as CANNOT RUN when it cannot tell" does not hold for this input, and BOUNDS does not state it. Today's one stop takes
under a second.

**Proposed fix:** a `timeout`, with `TimeoutExpired` raised as `CannotRun`, and a case; or state the bound.

### CL-5 — MINOR — two registered stops may declare one slug, and one open ask then satisfies both

`scripts/check-owner-stop.py:130-150`; docstring of `ask_fits` (`:49-51`).

**Input:** two entries, steps H9 and H10, both `ask: "bar"`, both firing; one open `2026-12-23-bar.md`.
**Observed:** two `ok` lines, exit 0. The docstring's "no stem fits two registered slugs" assumes the slugs are
distinct, and nothing checks that. Unreachable with today's single stop.

**Proposed fix:** refuse a repeated slug across `stops` with exit 2, or state it under BOUNDS.

### CL-6 — NIT — `max` is pinned against "first" but not against "last"

`scripts/check-owner-stop.py:150`. `return codes[-1]` survives the whole suite (the only two-stop case is ordered 1
then 2). With an rc 1 stop followed by an ok stop it would exit 0. Also surviving: dropping `cwd=root`, and printing
`ok` on failing lines. **Proposed fix:** run the two-stop case in both orders, and assert `FAIL` in the first case.

## Held

- **Synthesised replay (plan Task 6 row 1), real scripts:** today rc 0 / rc 0; `checkpoint_answer: null` with no ask
  rc 3 / rc 1; with an open ask rc 3 / rc 0.
- **Ask shapes while the stop fired:** empty file, symlink and directory: rc 2. Answered: rc 1. `## Answer` only inside
  a fence: still open, rc 0, the store's own rule. A one-line `# x` and the name `2026-99-99-…` pass; both are valid
  open asks to `check-ask-store.py` and so are shown to the owner, and name-not-content is a stated bound.
- **One definition of "open":** the guard calls `read_asks` / `read_answered_asks`; it has no parser of its own.
  Reading the store from the guard's tree instead of `--root` is caught by five cases.
- **Honest states:** the PR that adds the ask is green (rc 0). The PR that answers it is green when the inventory
  records the answer in the same PR, or first. Answering alone is red, as the plan states. A store problem cannot turn
  the guard red while no stop fired.
- **Gate failure codes:** 1, 2 and an undeclared code give rc 2; a misspelt or missing declaration gives rc 2.
- **Discovery:** only `STOPS`; an unregistered rc 3 gate is not seen, and this is stated in the docstring, the
  checklist row and the plan.
- **CI:** both new steps are bare commands directly after `check-inventory (live)`, whose rc 3 handling is unchanged.
- **Mutations:** all 12 owner-stop entries and the 3 new inventory entries, applied by hand on a copy, go red, and each
  `expect` matches exactly one failing case. `--anchors .` resolves all 9857 entries.
- **Self-tests and gates run in the worktree, rc 0:** `check-owner-stop` 16/16, `check-inventory` 376/376,
  `check-ratchet-contract`, `check-docs`, `check-python-pin`, `check-fixture-variation`, `check-main-drivable`,
  `check-ask-store`, `check-sweep-growth --base origin/master`.
- **Plan divergence:** none found in Tasks 4 to 6 beyond the additions (rc range, step check, import-exit handling),
  which are stricter. Backlog #998 is still `open`; its tick is marked [COORDINATOR] in the plan.

## Not run

- `check-plan-code.py --mutate . --only scripts/check-owner-stop.py`: CANNOT RUN on the copy (no `node_modules`). The
  manifest was applied by hand instead, as above.
- `check-selftest-counts.py`: stopped by my 100 s limit, no verdict. Both stated counts were checked by running the suites.
- `check-shipping-sets.py --self-test`: no result inside 240 s, so its new edge pin (464) is NOT VERIFIED here.
- The two pre-existing `check-plan-code.py` pin lists were read, not re-measured.

VERDICT: NOT CONVERGED
