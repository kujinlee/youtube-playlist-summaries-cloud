# Round 1 — `fix-888-serve-teardown` — coordinator — ⟳ NOT CONVERGED (the deferral is untested; two teardown steps still interruptible)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-888-serve-teardown
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-H1, severity: High, aim: deliverable, fix_induced: true, component: reap-child, disposition: fixed}
  - {id: X-H2, severity: High, aim: deliverable, fix_induced: false, component: end-shards, disposition: fixed}
  - {id: X-M3, severity: Medium, aim: deliverable, fix_induced: false, component: interrupt-cases, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: interrupt-cases, disposition: fixed}
```

Both halves reviewed head `08033963` (design O2 of backlog #888). **Held, by Claude:** 501/501, no stray process or
claims root after the run; E2 red 5/5 on master and green 10/10 at head; a held-off SIGINT is delivered exactly once;
nested deferrals unwind; the retired mutations were retired honestly. The halves agree on all three main findings;
severity is the higher of the two.

- **X-H1 (Codex H1 = Claude F2), `explainer-serve.py:3708`/`:3721`.** `reap_child` also runs from `after_fork`, outside
  `interrupts_deferred`; the removed `except BaseException` arm used to cover that call. A SIGINT during a timed-out
  start whose child ignores SIGTERM escapes without SIGKILL and wait: an unclaimed server leaks. `fix_induced`: the arm's
  removal is this branch's. Fix: wrap `after_fork`'s failure tail in `interrupts_deferred()`, correct the docstring, add a case.
- **X-H2 (Codex H2 = Claude F4), `:6005-6006`.** `end_shards` is the only teardown step that can still be interrupted; a
  second SIGINT skips the SIGKILL of stuck shards, and a shard can write a claim after the sweep listed the directory.
  Master behaves the same (not a regression), but #888 claims the teardown is complete. Fix: defer it (its wait is at most 3 s).
- **X-M3 (Codex M = Claude F1), `:9303`, `:6008`, `:2016`, `:2007`.** E3/E4 raise `KeyboardInterrupt` from a stub, which
  passes through a deferral exactly as without one. Claude removed the deferral at three of four sites: still 501/501.
  With a REAL SIGINT mid-sweep and two claimed servers, the copy without it left both alive. Fix: cases that send a real
  SIGINT (via `os.kill(os.getpid(), SIGINT)` inside the guarded step), plus a mutation removing each deferral.
- **CL-L3 (Claude F3).** No mutation names E3; the old r2 "interrupted end keeps its claim" case lost its only mutation
  and duplicates the claim-lifecycle case — give it one, or retire it with a reason.
