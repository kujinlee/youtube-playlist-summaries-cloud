Reviewed head: dfe948d63b0ea1f93ccd5339ec4ea7059e0c3f4f

# goal-tree true status S2, Task 8, round 1: the Claude half

Scope: `git diff 43c7a8e88 dfe948d63`. I checked it against plan Task 8 (rows 1-8, steps 1-4) and against Task 7's UNREAD_AUDIT, MARK_WORLDS row 3a, the collect tap (row 3b) and `_seal_marks`.

## What was run (evidence)

| Check | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` (worktree) | `979/979 self-test cases passed`, rc 0 |
| same, in a `git archive HEAD` copy with no `.git` | `979/979 self-test cases passed`, rc 0 |
| `check-fixture-git-isolation.py` | `ok — 127 --self-test script(s) run inside fixture_git.isolated()` |
| `check-plan-code.py --anchors .` | `every mutation anchor resolves exactly once — 121 manifests, 9813 entries` |
| Mutation spot-check on the archive copy (each manifest edit applied, then the named case function run) | **7 of 7** new T8 mutations go red on their `expect` case. Before fetch → row 1 red (plus the variant, row 6 and row 4). Failed count read as 0 → row 3 red. `--first-parent` dropped → the variant red (`[False]`). `main` does not print → row 1 red. `derive` copies `behind` → row 7 red (`d0 == d3` False). `behind_line(None)` returns None → row 8 red. The behind world breaks nothing → T7 row 3a red, naming `behind_error`. Unmutated: 9/9 T8 cases green. |
| `--first-parent` exclusion semantics (scratch repo, git 2.49) | A feature branch that has merged master in reads `0` with `--first-parent HEAD..master`, and `1` after one more master commit. The exclusion side walks every parent, so a branch that merged master in is not miscounted. |
| Deadline headroom (the real main checkout, filesystem reads plus `git worktree list` only, no fetch) | Listing took 0.09 s and the measure 6.63 s, leaving 13.28 s of the 20 s `MEASURE_BUDGET_S`. The count took 0.04-0.08 s. On a timeout `_SS._run(…, 0.01)` returns `(124, 'timed out after 0.01s')`, so it reads NOT READ, never 0. |

### Judging the builder's departures

1. **The count runs after the listing and the measure.** Sound. The total bound does not change: listing, measure and count together stay within one `MEASURE_BUDGET_S`. `asks_deadline` starts after the count, so a hung count cannot eat the asks pass's clock. If the measure spends the whole deadline, the count gets `max(0.01, …)`, times out with rc 124, and that is said.
2. **Task 7 changes: a `print` branch in row 1, row 4 skipping `print`, a level count in `_mark_worlds`.** Sound. Row 1's `print` branch checks the seam's return, and checks that the reason is absent from `text_of`/`html_of` of a `world()` with `src["behind_error"]` set. `main`'s printing of the mark is covered by T8 rows 3 and 4. Row 4's read control for the `print` row is T8 row 2, through a real repository. The level answer `(0, "0\n")` keeps the control world mark-free. In both `_mark_worlds` and `_t8_fake_world`, the `--count` key sits before the generic `("git","rev-list")` key, so prefix matching resolves it.
3. **Row 7 without the regeneration-clone environment.** Sound. `REGEN_MAIN_CHECKOUT` changes only how the main checkout is named, which affects the label. P12 depends on `derive` not copying the keys, and that does not depend on the environment. The `derive`-copies mutation kills row 7.
4. **A `⚠` in front of every behind line.** Sound. Each line still contains the plan's literal sentence.

### Specific refutations tried, all failed to refute

- **Silent, or a number when unread.** Ruled out. `behind_line` returns None only when `behind` is an int and equals 0. An error, a non-int, or `src is None` all produce a NOT READ sentence (rows 3, 4, 8).
- **Stale ref.** Ruled out. The count runs after the one fetch, which uses refspec `+refs/heads/*:refs/remotes/origin/*`. A failed fetch short-circuits to NOT READ, naming the fetch. The before-the-fetch mutation is killed by a real fixture whose tracking ref is stale until fetched.
- **Leaking into the page, snapshot or fingerprint.** Ruled out. `derive`'s `cannot` is built from `src["errors"]` only. `behind_error` is a `src` key, so a failed count neither blocks the log nor reaches the page. Row 7 checks `derive` equality, fingerprint equality, and a `main --page` file without the sentence.
- **`behind_error` escaping 3a, 3b or the seal.** Ruled out. It is listed in UNREAD_AUDIT (src, `print`), it has its MARK_WORLDS world, and `observed_marks` sees it. Every pre-Task-8 fake `run` that answers the generic `rev-list` with `""` now yields a set `behind_error`, and none of them trips the seal (979/979).
- **Linked worktree mislabelled.** Ruled out. The label compares `realpath(root)` with `realpath(main)`. Row 5 builds a real `git worktree add` and reads `this checkout (wt)`.
- **Fixture isolation.** Row 1 uses `dict(os.environ, …)` rather than calling `fixture_git.isolated()` itself. Its `os.environ` is read at call time inside `_self_test`'s `with fixture_git.isolated()`, so no caller's `GIT_*` reaches the fixture, and the isolation guard passes.

## Findings

- **CL-1 LOW. The standard `/goal-tree` path now always prints a NOT READ warning whose remedy is wrong for that path.** Location: `.claude/commands/goal-tree.md:12` together with `scripts/goal-tree.py` (`behind_line`, the `src is None` branch).
  - Evidence: the command runs `regen-pages.py --page goal-tree; goal-tree.py --print`. The second call is a bare `--print`, so every `/goal-tree` now starts with `⚠ distance from origin/master NOT READ (this run read no source — add --snapshot)`. In this path the snapshot was taken from a fresh `origin/master` clone, so it is level by construction. Following the remedy (`--snapshot`) would instead collect from this possibly stale checkout, which is exactly what the command doc says it avoids (backlog #408). The doc also tells the reader to copy the output unchanged and says nothing about this line.
  - This matches the plan: row 8 and *Bounds* fix the sentence, so it is not a defect in Task 8's code.
  - Fix: file it. Add a line to `.claude/commands/goal-tree.md` saying the bare `--print` NOT READ line is expected after `regen-pages` (that file is outside Task 8's file list), or let `regen-pages` pass the distance through. Not blocking.
- **CL-2 LOW. The remedy `git merge --ff-only origin/master` fails for the commonest non-main reader.** Location: `scripts/goal-tree.py`, `behind_line`'s last `return`.
  - Evidence: for a linked worktree on a feature branch (the `this checkout (<dir>)` label), `--ff-only` refuses because the histories diverged. The house rule there is to merge master in.
  - Plan row 6 names this exact remedy, so it is plan-conformant.
  - Fix: file it. When `behind_label` is not `main checkout`, say "merge origin/master in" instead. Not blocking.
- **CL-3 LOW (coverage note, no change needed this round).** Location: `scripts/mutations/goal-tree.json`, the T8 entries.
  - Row 3's non-numeric branch (`re.fullmatch(r"[0-9]+", …)`) has no mutation that reads it as 0. Only the rc ≠ 0 branch is mutated.
  - The case is green and would go red, but no manifest entry proves it.
  - Fix: optionally add a mutation that replaces the non-numeric `return None, …` with `return 0, None`, expecting row 3.

## Verdict

All 8 rows are implemented as the plan specifies. The 7 manifest entries each go red on their named case, the suite is 979/979 both in the worktree and in a copy with no `.git`, and every refutation the brief asked for failed. The three findings are LOW, plan-conformant or coverage notes, and should be filed rather than folded.

VERDICT: CONVERGED
