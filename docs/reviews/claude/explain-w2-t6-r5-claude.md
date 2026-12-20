Reviewed head: b5dd81ca66198588238a16075cc6e0f32a64c495

# explain-w2-t6 — review round 5, Claude half (bug hunt scoped to the round-4 folds)

Subject: `git diff 4e2378d23..b5dd81ca6` (26cefcb18 R13, b5dd81ca6 R15), worktree head b5dd81ca6.
Codex sits out this round (alternation). Round cap: from round 4 a finding is FILED unless it is a BLOCKER.

## What was run (against b5dd81ca6)

| Check | Result |
|---|---|
| `python3 scripts/check-explain-waves.py --self-test` | `233/233 self-test cases passed`, rc 0 |
| `python3 scripts/check-explain-waves.py --wave 2 --run` | `5 met, 8 not met, 0 not run`, rc 1 (as expected). `w2-g3-still-reads` MET: `control rc 0, planted ROOTS key + DEPENDS root rc 1, named w2-stale-root, w2-stale-dep-root`. `w2-goals-refuses-missing` NOT MET, naming BOTH single-key inputs (rc 0, silent `wrote fragment`) |
| `python3 scripts/check-plan-code.py --anchors` | every anchor resolves exactly once (121 manifests, 9615 entries) |
| manifest length vs `EXPECTED_MUTATIONS["scripts/check-explain-waves.py"]` | 163 == 163 |
| 7 new + 3 re-bound mutants, each applied in memory (source compiled from the edited string, `__file__` the real path, `--self-test`; no `--allow-long-local`) | all 10 killed; each one's `expect` case is among its `[FAIL]` lines. Entries 136, 143, 152 (re-bound), 156–160 (R13), 161–162 (R15) |
| check-anchors' own `audit` over the REAL generator text with the plant and with the decoy applied | plant: `_depends_roots` → `('987654', 'w2-stale-dep-root')`, `ROOTS_KEY` → `w2-stale-root`, and `audit` reports `ROOTS key \`w2-stale-root\` is not a node…` and `DEPENDS #987654 root \`w2-stale-dep-root\` is not a node…`. Decoy: the same two lines for `w2-decoy-root` / `#987655 w2-decoy-dep-root` |

## The five questions

**(1) DEPENDS plant shape.** The planted line `    987654: ("survives", "w2-stale-dep-root", "w2"),` goes right after
`DEPENDS: dict[int, tuple[str, str, str]] = {` (gen-backlog-page.py:647), the first line beginning `DEPENDS`, so it
sits inside the block `_depends_roots` (check-anchors.py:221) slices from `"\nDEPENDS"` to `"\n}\n"`, and
`DEPENDS_ROOT` (:88) matches it (measured above). The row key is a digit and the ROOT is not, so the
`not root.isdigit()` skip at :280 does not apply: G3 judges it. Nothing else in check-anchors reads that line, and
check-anchors does not execute the generator, so the refusal is G3's alone. The data-file form
`"987654": ["survives", "w2-stale-dep-root", "w2"]` meets plan Task 8's loader contract (decimal-string row key,
length-3 value, `survives` ∈ `RELATIONS` at gen-backlog-page.py:636); the loader as specified has no cross-key check
(the `not in ROOTS` check is `validate_depends`, gen-backlog-page.py:676, a page-build check that check-anchors never calls).
No slug is a substring of another (`w2-stale-root` / `w2-stale-dep-root` / `w2-decoy-root` / `w2-decoy-dep-root`), so
naming one cannot satisfy or trip a check meant for another.

**(2) Decoys.** At stage "data", with the literals present, a literal-reading G3 reaches both decoys (measured with
the real `audit` above). The new stand-in case shows a G3 taking DEPENDS from the literal and ROOTS from the file is NOT
MET by the DEPENDS decoy, and the existing stage case covers the reader that takes both from the literal. The control
names nothing planted: in the real run, control rc 0 and no `control already names`. Walking the tasks: **Task 8**
(stage literals, both locations): the plant goes into the literal and the file, and today's check-anchors names both slugs, so
MET. **Task 9** (stage data): file plant plus the two literal decoys. A G3 that left either loop on the literal names a decoy
and is NOT MET, and a G3 that dropped the DEPENDS loop misses `w2-stale-dep-root` and is NOT MET. **Task 10** (stage data,
literals gone): file plant only, no decoy. A G3 still reading text finds `ROOTS_KEY` empty and `_depends_roots` `[]`, names
nothing and is NOT MET, which closes the CX4-B1 vacuity. A skipped flip is `FORGOTTEN_FLIP`.

**(3) R15.** `refuses_edits(tree, drop)` removes only `drop` from an existing data file and empties only `drop`'s literal
(`_emptied(drop.upper())`), so the other key survives in both locations (self-test case "r1 R2 / r4b R15" pins all
four states). Task 9: the file exists, so the input is a real single-key-missing file, and a correct reader (Task 8's
`PageDataError` "naming the file and the key") refuses each input. A reader that refuses only when both keys are missing
is NOT MET (stand-in, and mutant 161 killed). A non-refusing reader cannot pass, because it needs rc ≠ 0, no traceback, and a line
naming the key, the data file and a negation. Task 10: `has_literal` is false, so only the file edit happens, and the input is still well formed.

**(4) Stand-in readers.** `g3_out` emits only the slugs, not check-anchors' exact sentence. The rule only
substring-matches slugs, and the real run shows the real sentence satisfies it. `reader_run` reads the data file's
keys, which is what a Task 9 loader reads, and its refusal sentence is the form plan Task 9's note gives
(`docs/backlog-page.json lacks roots`-shaped). It is exercised only in the "file only" state, while the per-state input
contents are pinned by the separate case. No stand-in imagines a contract the real reader contradicts.

**(5) Re-verify.** See the table: 233 cases, 163 mutations, anchors resolve, all 10 named mutants die via their named case.

## Findings

### L1 — LOW: a NOT MET reason says "(depends kept)" or "(roots kept)" while the data file it wrote holds neither key (states before Task 8)
`scripts/check-explain-waves.py:2118` with `:2155`. When no data file exists (today, Tasks 6–7), `refuses_edits` writes
the file from `DATA_WITHOUT_ROOTS`, which lacks BOTH `roots` and `depends`. The kept key survives only in its literal.
`goals_refuses_each_rule` still labels each input `without \`roots\` (depends kept)`. Today's `--wave 2 --run` prints
exactly that while the written file holds no `depends` (self-test case "r1 R2 / r4b R15" expects `others` with no
`depends` for the literals-only state). The `refuses_edits` docstring states this, and a pre-Task-8 reader reads the
literals, where the label is true. So it affects only how the diagnostic reads; no verdict changes. It cannot matter at Tasks 8–10,
because the file exists then. Verified by running the self-test and reading the run's output. FILE (round cap).

No BLOCKER, HIGH or MEDIUM. Neither fold repeats the pattern this task has shown, a finding caused by the previous fix: the
DEPENDS plant is read by the real G3 loop for the right reason, and both decoys can be reached at stage "data". Each R15 input keeps
the other key in both locations, and the guards hold at Tasks 8, 9 and 10.

VERDICT: CONVERGED
