Reviewed head: f2e550e7bbfa2ed1b27c16a22d5ef8f2f8888b1a

# Round 4 — `explain-w1-task1` — Claude half (fallback for the failed Codex run)

Subject: Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762), the whole task
`0c059222..f2e550e7`, with attention on the round-3 fold `7004c257..f2e550e7`. Past the round cap: only a BLOCKER is
fixed.

## What was run (worktree at f2e550e7, rc read directly, never after a pipe)

| Command | rc | Result |
|---|---|---|
| `check-explain-wave1.py --self-test` | 0 | 80/80 self-test cases passed (declaration says 80) |
| `check-explain-wave1.py --run` | 1 | 2 met, 11 not met, 2 not run — the wave-1 behaviours are not built yet, so NOT MET is the expected state at Task 1 |
| `check-shipping-sets.py --self-test` | 0 | 202/202 (the 373 / `d67e7aa947b5b0dd` pin holds on this tree) |
| `check-plan-code.py --self-test` | 0 | 506/506 |
| `check-selftest-counts.py` | 0 | 98 scripts, every declared count verified by running it |
| `check-fixture-variation.py` | 0 | OK (one unrelated `⭐` ratchet hint on `codex-review.py`) |
| `check-plan-code.py --mutate . --only scripts/check-explain-wave1.py`, on a `git archive HEAD` copy (node_modules symlinked) | 0 | 18 mutations, 18 killed, 18 attributed to the case each names, 0 survivors (a diagnostic slice, not the gate) |
| `explainer-serve.py --self-test` on the real tree | 0 | exactly one line, `self-test: 343/343 passed`, empty stderr |

## Did the round-3 fold open a hole?

- **The 373-edge re-pin.** The pin is a count plus a hash of the whole sorted edge list; `check-shipping-sets.py
  --self-test` is 202/202 on this head. No hole: any further edge change moves the hash.
- **Case-insensitive refusals.** `SUITE_REFUSED` lower-case, matched against `obs["out"].lower()`
  (`scripts/check-explain-wave1.py:345`, `:355`). Each of the four refusals is killed by its own mutation. The real
  server's passing output contains none of the four in any case, so nothing false-refuses today. One side effect,
  below (N2). Note `cannot run` contains `not run`, so a `CANNOT RUN` line is refused too — correct.
- **`_borrowed`.** `scripts/check-explain-wave1.py:101-108`: a missing or non-callable `count_drift` raises a named
  `ImportError`; the case and the mutation both bite.

## Does any target report MET when its behaviour is absent, or NOT MET for the wrong reason?

Today's `--run`: every NOT MET / NOT RUN names the absence it is about (start rc 0 under a bad registration; the
generator suite 62/66 without the hook; the hook script absent; the server suite's `FileNotFoundError` on a wave-1-only
tree). No MET was found standing on an absent behaviour.

## Findings

| Id | Sev | fix_induced | Finding | Where | Failure scenario |
|---|---|---|---|---|---|
| N1 | NIT | false (r2 fold added the call; r3 only renamed the exception) | A rule that RAISES is not caught: `t.rule(obs)` runs in the `else:` branch outside the `try` that turns a crashing fetch into NOT RUN, so `_borrowed`'s `ImportError` (or `check-plan-code.py` going missing: `FileNotFoundError` from `exec_module`) aborts the whole `--run` with a traceback, and later targets print nothing | `scripts/check-explain-wave1.py:527-534`, `:92-98` | Rename `count_drift` upstream, run `--run --require all`: rc 1 with a traceback instead of `NOT RUN: server-suite-wave1-only — …re-point the borrow` plus the other targets' lines. Loud, never a false pass, so not a BLOCKER |
| N2 | NIT | true (r3 N2 lower-cased the match) | The refusal `skip` is now a bare case-insensitive substring over stdout+stderr merged (`run_child`, `stderr=STDOUT`), so any word containing `skip` (a warning, `skipping cache`, a path) in an otherwise all-passing run reads NOT MET as "output has skip" — NOT MET for a reason other than the one it names. Before r3 only upper-case `SKIP` matched | `scripts/check-explain-wave1.py:345`, `:355`, `:207` | The server, or a Python `DeprecationWarning` on stderr, prints a line containing "skip" during a 343/343 run → the target reads NOT MET. Not reachable on today's output (one line, empty stderr), so no target is wrong on this tree |

No BLOCKER: every gate named in the brief is green on this head, the mutation slice has 0 survivors, and no target
reports the wrong answer on this tree.

VERDICT: CONVERGED
