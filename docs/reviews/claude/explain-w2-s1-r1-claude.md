Reviewed head: cc5ad5517c8e6c90cb3af4756e337a693ac43461

# explain-w2-s1 — review round 1, Claude half

Subject: slice S1 of the explain-plugin wave 2 plan (`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`,
Task 5) — `scripts/check-explain-wave1.py` renamed `scripts/check-explain-waves.py`, run by `--wave N`.
Diff: `git diff origin/master...HEAD`, commits `a7f16b963` and `cc5ad5517` (branch `explain-w2-s1`).
Mandate: try to REFUTE that the change is correct.

## What was run (on HEAD `cc5ad5517`, this worktree)

| Check | Result |
|---|---|
| `python3 scripts/check-explain-waves.py --self-test` | 181/181 passed (46 s) |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves once — 120 manifests, 9482 entries |
| `python3 scripts/check-shipping-sets.py --self-test` | 241/241 passed (the new pin `449 / 04630bc04ad1eb16` holds) |
| `check-shipping-sets.branch_edges` over every tracked `.py`, against the merge base | 6 gained, 6 lost; each lost edge's twin is the same edge with `check-explain-wave1.py` → `check-explain-waves.py`; no other end changed |
| `python3 scripts/check-fixture-variation.py scripts/check-explain-waves.py` | OK — 69 parameters examined, 131 exempt |
| `python3 scripts/check-selftest-counts.py --changed` | rc 0 (`check-explain-waves.py` verified by running it) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | rc 0: base and branch both 166,604.9 s predicted; growth 2,039.7 s; allowance 2040 s |
| `python3 scripts/check-diff-coverage.py` | 21 changed decision lines no mutation edits (see M1) |
| CI `--require` list, master vs branch, extracted from each `ci.yml` | byte-identical, 18 ids |
| `python3 scripts/check-explain-waves.py --wave 1 --run --require <the 18 ids from ci.yml>` | see *Behaviour 1* below |
| CLI probes: `""`, `--run`, `--acceptance`, `--wave`, `--wave 1`, `--wave 2 --run`, `--wave x --run`, `--wave 1 --bogus`, `--run --wave 1`, `--wave 1 --self-test`, `--self-test --wave 1`, `--wave 0x1 --run`, `--wave -1 --run`, `--wave 1.0 --run` | every one rc 2 |
| `git grep` for `check-explain-wave1` / `wave1_tree` over the whole tree, `.github/` included | only history: `docs/reviews/**`, `docs/backlog.md` rows, merged plans/specs, two dated explainers, `docs/marketplace/wave-1-acceptance.md`'s recorded command, `sweep-growth.jsonl` past lines, and one historical comment in `scripts/mutations/expected_mutations.py` (the `⟳ … re-anchored to wave1_tree` note). No live reader. |

### Hand mutations (scratch copy `git archive HEAD` under the session scratchpad, `w2rev/`, never the repo)

| # | Mutation | Result |
|---|---|---|
| M1 | bare `--run` runs wave 1 instead of refusing | RED — behaviour-3 case |
| M2 | an unknown wave falls back to wave 1 | RED — behaviour-4 case |
| M3 | `--wave x` returns 0 instead of 2 | RED — behaviour-4 case |
| M4 | `wave_tree` accepts an unknown `n` | RED — the WAVES / wave_tree case |
| M5 | `ci.yml`'s W-4 step drops `page-root-per-project` | RED — the W-3/W-4 pin case |
| M6 | `docs/roadmap-to-launch.md` names the old script again | RED — behaviour-5 case |
| M7 | `ci.yml`'s W-4 step replaced by `run: "true"` with the real command kept as a `# run: …` comment | **GREEN — survives** (see L1) |

## The builder's four divergences

1. **Edge pin re-pinned `0e1c9083f78d7ebf` → `04630bc04ad1eb16`, count 449.** CORRECT. Measured independently
   (`branch_edges`): exactly six edges moved, each a rename pair; the comment at the pin states it accurately.
2. **Three `check-fixture-variation` exemptions (`main.argv`, `main.root`, `main.targets`) deleted.** CORRECT. Their
   written premise ("main() has ONE call site in the suite") is false now that `main_io` calls `main` with its own
   argv, root and targets; the checker passes over the file with them gone, so they would have been stale text.
3. **A `sweep-growth.jsonl` row of 2040 s for a rename whose total is unchanged.** CORRECT, and required. The
   ratchet prices per target path and, by design (`check-sweep-growth.py` docstring, r1 Claude m1), credits a
   removed target only at the defaults while charging a new one at the higher price — "a rename nets to no
   credit". The measured growth is 2,039.7 s and the row covers it exactly; the reason says why. Not renaming the
   `sweep-costs.json` row instead would have priced the suite at the defaults, which is false.
4. **The CI step is `--wave 1 --run --require <18 ids>`.** CORRECT. The id list is byte-identical to master's; the
   step still fails on an unmet target because `run()` is unchanged and still returns 1 for NOT MET and 2 for a
   required NOT RUN (its existing fake-target cases cover both).

## Findings

### Medium

**M1 — the new refusal logic has no mutation in the manifest; the sweep cannot defend it.**
`scripts/check-explain-waves.py:193-194` (`wave_tree`'s unknown-wave `NotRun`), `:728-730` (bare mode refused),
`:733-736` (non-number), `:737-739` (unknown wave), and the W-3/W-4 pin case. `scripts/mutations/check-explain-waves.json`
is the old manifest with `file` re-pointed and two names re-worded: still 108 entries, `expected_mutations.py` still
108. `check-diff-coverage.py` warns on these lines ("a changed DECISION line no mutation edits"). Failing scenario: a
later edit weakens the behaviour-4 case (say, asserts only `rc != 0`) and then a change makes `--wave x` return 1, or
makes an unknown wave fall through to wave 1's targets in a way that still exits non-zero; the nightly sweep is green
because nothing enumerated those lines. The cases CAN fail today — M1–M5 above each went red by hand — so this is a
recording gap, not a dead case. Fix: add the five mutations M1–M5 (each names the case that kills it), bump
`expected_mutations.py` 108 → 113, and append the sweep-growth row (5 × 30 s = 150 s). If the slice deliberately
leaves them out, say so with a backlog row.

### Low

**L1 — the W-3/W-4 pin is a substring match, so a disabled step stays green.** `scripts/check-explain-waves.py:2050`
(`w3`, `w4`, and the case after them). M7: replacing the step's `run:` with `run: "true"` and keeping the real
command in a YAML comment (`# run: python3 scripts/check-explain-waves.py --wave 1 --run --require …`) leaves the
case green, because the comment still contains the pinned text. The case's "control" — `pin in wf.replace(pin, "")`
— is always False by construction, so it witnesses nothing (the comment above it claims it shows "the same text with
the command taken out is red"). The plan's pin definition ("fails when the step's command string is absent") is met
literally, and the same pattern already exists in `scripts/check-spend-log.py` case 13 (W-2), so this is a class
finding. Fix: match the pin only on a non-comment line whose stripped form starts `run: ` (or read the `verify`
job's steps), and replace the tautological second element with a real negative (e.g. the workflow with that line
commented out → False). File it for W-2 too if not fixed here.

**L2 — behaviour 5's "no live file names the old instrument" reads a hand-written list of 12 files.**
`scripts/check-explain-waves.py:2031` (`old_name_in`). A new live reader added elsewhere (a skill under `.agents/`,
a hook, another workflow) would escape it. Today the whole-tree grep is clean, and the plan scopes behaviour 5 to
"the live files listed above", so this meets the plan; noted because the case's name reads broader than what it
checks. Fix (optional): name the bound in the case title ("none of the twelve files the plan lists …").

### Info

**I1 — `int()` is permissive.** `scripts/check-explain-waves.py:733`. `--wave ١ --run` (an Arabic-Indic digit),
`--wave " 1"` and `--wave 0_1` all parse as wave 1 and run it. Harmless — they name wave 1 — but `str.isdigit()` +
ASCII check would make "not a number" mean what it says. No action needed.

**I2 — `Wave.tree` is never read.** `scripts/check-explain-waves.py:1348`. Only `subset`, `targets` and `accept` are
used; `tree` exists because the plan's *Interfaces* names it. Expected to gain a reader in Task 6; no action.

## Behaviour 1 (wave 1 unchanged across the rename)

HOLDS. `python3 scripts/check-explain-waves.py --wave 1 --run --require <the 18 ids read from ci.yml>` on HEAD
`cc5ad5517`, locally: **18 met, 0 not met, 0 not run, rc 0** — every target MET, as CI requires on master.

## Counts

BLOCKER 0 · High 0 · Medium 1 (M1) · Low 2 (L1, L2) · Info 2 (I1, I2).

NOT CONVERGED on M1 alone: the rename itself is correct (no live reader of the old path, the same 18 ids, every
refusal rc 2, every new case can fail), but the new decision lines are not enumerated in the manifest.

VERDICT: NOT CONVERGED
