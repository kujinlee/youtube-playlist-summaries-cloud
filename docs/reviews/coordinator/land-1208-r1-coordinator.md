# Round 1 — `land-1208` — coordinator — Codex half; NOT CONVERGED (the registry lookup can push the Stop hook past its timeout)

```yaml
round: 1
fixes_nontrivial: true
subject: land-1208
halves:
  claude: gap
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: run-hook-launcher, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: instrument, fix_induced: false, component: row-19, disposition: fixed}
```

REVIEW GAP: claude — this round reviews only how five already-converged fixes COMPOSE on one tree, plus three landing
commits. Each fix had its own dual rounds. The Claude half takes round 2 under alternation.

The subject is `30185e79`. The review is `docs/reviews/codex/land-1208-r1-codex.md`, and Codex ran the suites itself:
ci-capacity 775/775, agent-watchdog 168/168, check-run-hook 235/235, fixture-variation passed, selftest-counts 1 of 102.
It applied both new agent-watchdog mutations, and each went red on the case it names (167/168).

## Decisions — these bind the fold

- **R1-CX-H1 (HIGH).** This is a composition of backlog #829 and the Stop hook's budget. #829 added a
  `git worktree list` to the launcher for every hook that walks the cwd, under `git_clean`'s 5 s alarm. That alarm
  spends the registered hook's timeout before the hook starts: `check-idle-stop.sh` states an 8 s worst case and is
  registered at 10 s, so 5 + 8 = 13 > 10.
  - **Decision:** the registry lookup gets its own alarm, a named value of **1 s**, separate from the 5 s that the
    usage and ci-capacity `rev-parse` calls keep.
  - A lookup that hits the 1 s alarm already takes the safe path: one warning, and the walked checkout's own copy
    runs, as before #829. A shorter alarm costs at most that warning on a very slow machine, never a skipped gate.
  - **Bound to state in the launcher:** the launcher adds at most 1 s for this lookup before any non-usage hook starts.
    Then check every registered hook that goes through `run-hook.sh` with a `timeout` in `.claude/settings.json`:
    its stated worst case plus 1 s must stay within its timeout. If one does not, say so in your report; do not raise
    a timeout.
  - **Case:** the registry lookup is armed at the named 1 s value, and a mutant that restores 5 s must die.
    - Prefer an observation that does not depend on wall-clock time, because the machine has run at load ~230 today.
    - If the case must time something, bound it generously: the 1 s build must finish well under the time the 5 s
      mutant takes, with a margin that survives load.
  - The existing `H1SLOW` case's text says "the 5 s alarm"; correct it.
- **R1-CX-L1 (LOW).** In `scripts/ci-capacity.py`, T11 row 19's fallback when a cut marker is missing counts the whole
  launcher. Codex built a fixture where that count stays green: a renamed `case` marker plus the unreachable call
  removed.
  - **Decision:** a missing or out-of-order marker FAILS the row, with a message naming the marker. Never fall back to
    counting the whole launcher.
  - **Case:** a fixture with the marker renamed. Today it is green, after the fix red.
  - **Mutation:** a mutant that restores the fallback must die.

## Loosening answers — what the next round must settle

Codex answered `41f5df146e3d` `not a loosening`, and the other three as findings. This coordinator's reading is below.
The merge gate reads only a review half's answers, so round 2's prompt carries the flagged block and asks the Claude
half to settle each one with evidence.

- **`aaf31c45917d` and `c07b04ed90c7`.** These cover an exported project, one whose absolute `CLAUDE_PROJECT_DIR` has
  no `.git`. Its usage hook now runs that project's own copy, where master returned NOT RUN. A usage hook's NOT RUN
  exits 0 and gates nothing, so running the hook gates MORE. Expected: not a loosening. This is backlog #829's r2 fold
  R2-CX-M1, which that subject's rounds reviewed.
- **`a5a8bd115fd1`.** A `git_clean` call added in the routing `else` arm no longer reds row 19. That arm cannot run
  for any `ci-capacity*` name: Codex confirmed this, and its fixture moving a counted call into the arm went red. Row
  19 counts what a ci-capacity hook can reach, so a call the hook cannot reach is not its concern. Expected: not a
  loosening.
