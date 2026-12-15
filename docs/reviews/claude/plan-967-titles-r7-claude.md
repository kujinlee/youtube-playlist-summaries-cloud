Reviewed head: 903857e15eb8cf2e44551275fd79757851f872ee

# Round 7 (Claude half, a scoped re-check): backlog #967 plan, the round-6 fold

**Subject:** `git diff 4cb18fe47 903857e15 -- docs/superpowers/plans/2026-12-15-transcript-titles.md` only —
`end_pass`'s two-consecutive-empty-scan rule (the `empty` counter), cases P18/P19, mutation T4al with T4ai/T4aj
re-bound, the reworded Linux paragraph (r6 L1), and the counts (121 cases, Task 4 112, pin 117).
Context read: `docs/reviews/codex/plan-967-titles-r6-codex.md`,
`docs/reviews/coordinator/plan-967-titles-r6-coordinator.md` (its pre-committed rule, lines 31-32: a further
finding in `end_pass`/`_group_has_live` is FILED, not folded, and the build proceeds).

Line numbers below are of the plan at 903857e15.

## What was run (macOS, this machine, 2026-12-15; synthetic fixtures and fake binaries only)

| Check | Result |
|---|---|
| The plan's blocks assembled from the committed plan (`git show 903857e15:…`) by the fold's assembler (`fold-967-r6/assemble2.py`) onto `base.py` (= `master:scripts/transcript_browser.py`, `cmp` equal) | byte-identical to the fold's tested copy `fold-967-r6/new.py` (`cmp`) |
| That file's `--self-test` in a fresh scratch copy of `scripts/` (`scratchpad/r7-967/rt`) | **121/121, rc 0, 32.0 s**; P18 and P19 green |
| Tasks 1-4 alone, the same assembler with `upto=4` | **112/112, rc 0** |
| Mutant T4al (`if empty == 2:` → `if empty == 1:`) | red: P18 and P19 (119/121) |
| Mutant T4ai (`if empty == 2:` → `if False:`) | red: P18 and P19 (119/121) |
| Mutant T4aj (the count goes up on `not (stats and _group_has_live(p.pid, stats))`) | red: P18 and P19 (119/121) |
| Mutant NOT in the manifest: the live scan does not reset (`… is False else 0` → `… else empty`) | red: **P19 only** (120/121) |
| Arithmetic | pin 44+7+8+11+38+9 = **117**; Task 4 pin 70 → 108; cases 48+10+7+14+33+9 = **121** (58, 65, 79, 112, 121); mutations 73 new + 2 re-bound = **75**. No stale 120/116/111 left in a current-tense sentence (grep) |

NOT run: Linux (no Docker run in this round; the fold's 18.5 s is its own measurement), the full mutation sweep,
`check-plan-code.py --anchors` (the manifest is not edited in a plan round).

## The questions

**1. Does the counter reset correctly on None and on a live scan?** Yes. `plan.md:1715`
`empty = empty + 1 if stats is not None and _group_has_live(p.pid, stats) is False else 0` is a single
expression: `stats is None` (no /proc), `_group_has_live` None (CANNOT TELL: unparseable line, leader not listed)
and True (a live member) all take the `else 0` arm; only a definite False increments. ESRCH/EPERM still `break`
before the scan, unchanged. P19's two arms drive the live reset and the stats-None reset; the `_group_has_live`
None reset is not driven by P19 but is the same `else` arm (P18's third arm and P17 cover None from the rule).

**2. Can the loop stop with a live member in any ordering of fork/kill/scan?** Under the plan's stated premise,
the two-scan rule closes the r6 H1 ordering (a child forked during scan k after its listing, its parent dead
before its state is read): that child exists when kill k+1 runs, so it is killed or, if still `R` while
dying, listed live by scan k+1, which resets. The docstring's sentence (`plan.md:1698-1700`) is right for every
child forked BEFORE kill k+1. It does not cover a child forked by a member WHILE kill k+1 lands, after scan
k+1's listing — the same fork/kill non-atomicity that the plan's repeated-kill rule is justified by (Phase 6:
26 of 300 single kills left a child). That needs the race to happen twice in a row (scan k fooled, then scan
k+1 fooled by the child of the escaped child), so it is far rarer than r6 H1, and not reproduced. See **L1**.
Separately, and reasoned only (kernel source NOT read in this round): on current Linux a process with a pending
SIGKILL should not complete a `fork`, which would make both the r6 H1 race and L1 unreachable there; on macOS
there is no /proc, so the scan never decides. Either way the rule is never worse than r5.

**3. Is the KILL_DRAIN bound kept?** Yes. The loop guard is unchanged (`while time.monotonic() < give_up`); the
rule only adds a way to stop and never a way to continue, so the worst case is the r5 worst case: KILL_DRAIN plus
at most one iteration's overrun (one `killpg`, one /proc scan, 10 ms), then the KILL_DRAIN reap. The only cost
added in the normal case is one more kill+scan+10 ms per pass (P18: exactly 2 kills), which the fold measured
(Linux 16.9 → 18.5 s). `TITLE_PASS_BOUND` is untouched. The one-iteration overrun past "2 * KILL_DRAIN"
(`plan.md:1702`) predates the fold and is covered by bound (d)'s "not measured" (`plan.md:2392`) — not a new
finding.

**4. Are P19's expected counts derived correctly?** Yes, by hand and by run. `scans19` (`plan.md:1414`) returns
the i-th scan on the i-th call, the last repeated. Arm 1 (dead, live, dead): kill 1 → empty=1; kill 2 → live,
0; kill 3 → 1; kill 4 → dead repeated, 2, stop: **4 kills**. Arm 2 (dead, None, dead): kill 1 → 1; kill 2 →
`stats` None, 0; kill 3 → 1; kill 4 → 2: **4 kills**. The child exited `sys.exit(0)`, so the reap gives rc 0:
`[(4, 0), (4, 0)]`. P18's arms: all-zombie → 2 kills `(True, False, 0)`; live → kills to 0.6 s `(False, True, 0)`;
None → same. The r5 code would give `[(1, 0), (1, 0)]`, matching the fold's stated red.

**5. Counts and pin.** All consistent (table above), including the docstring-count sentence and Task 6's
`expected_mutations.py` line (7, 8, 11, 38, 9).

**The reworded Linux paragraph (r6 L1, `plan.md:2373-2386`).** Accurate: an exited pass starts with a zombie
leader, one killed at the grace or the limit starts live and the first kill makes it a zombie (or leaves it `R`
while dying, which the scan reads live and resets — harmless). "A group that is all zombies takes exactly two
kills (P18)" holds with Linux `killpg` succeeding on zombies.

## Findings

| # | Severity | Finding | Evidence | fix_induced | Disposition (coordinator's r6 rule) |
|---|---|---|---|---|---|
| L1 | Low | The two-scan rule narrows the fork race but, under the plan's own premise that a fork can complete as a group kill lands, does not close it: a child forked by a dying member during kill k+1, after scan k+1's listing, is seen by neither scan (needs the race twice in a row; reasoned, not reproduced). The docstring and *Phase 6: bounds* list (a)-(d) state no such residual, and bound (c) mentions only `setsid`/`setpgid`. Fix when filed: one bound sentence ("two scans close a single fork race, not a repeated one"), or the kernel's fork-vs-SIGKILL rule cited if it makes the premise false on Linux | `plan.md:1698-1700` (docstring), `plan.md:2383` and `2389-2392` (bounds) | yes (the r6 prose) | FILE. Not a BLOCKER: it cannot make the loop worse than r5, and the coordinator's fallback (drop the /proc stop) covers it if it proves real |
| I1 | Info | The rule "a live scan starts the count again" has no manifest mutation. The NORESET mutant (`else 0` → `else empty`) is killed by P19 alone (run: 120/121), so the case holds it; T4ai/T4aj/T4al do not test it. A 76th mutation would make the reset load-bearing in CI | `plan.md:1715`, `plan.md:1978-1980` | yes | FILE (optional), or leave: P19 already goes red on it |

No BLOCKER. No finding contradicts a stated count, an expected case value, or the KILL_DRAIN bound.

VERDICT: CONVERGED
