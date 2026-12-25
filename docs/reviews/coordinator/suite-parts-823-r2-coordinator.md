# Backlog #823 slice 1 and #824 (one runner for a suite split into parts): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: suite-parts-823
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-callers
    disposition: fixed
    summary: "ci-capacity prints one line for each case a part claims as NOT RUN, with no limit and after the deadline"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-callers
    disposition: fixed
    summary: "the suite's own stop and its fatal record are relayed as an extra red case, so the summary disagrees"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: fixed
    summary: "a part reaped by a SIGCHLD handler while record runs is still signalled by its number when record raises"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-cases
    disposition: fixed
    summary: "the growth row grants 1971 s and its checker wants 1973 s from the base before the feature"
  - id: CX-5
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-callers
    disposition: declined
    summary: "an exception whose own str raises is not relayed as a red case; the run still exits 2 and shows the part's output"
  - id: CX-6
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-callers
    disposition: fixed
    summary: "the comment in _count_tail says exit 4 without the case where nothing ran, and names an old case count"
  - id: CX-7
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: fixed
    summary: "the reaping waits 0.1 s for each part after its 5 s are over, so 5 s in all is not true"
```

REVIEW GAP: claude — alternation

Codex ran twice on the same code. The first pass (commit b8bc4e666) said itself that it had not finished; the second tested
every claim, ran all 60 and 9 mutants alone and loaded, and replaces it. No false green was found, and nothing of ours was
left alive outside the stated bounds. The six unrelated `T5` reds the builder saw did not occur in a complete copy with no git
repository (1120/1120), so the missing repository was not their cause; they came from that builder's own partial copy or its load, which of
the two is not known.

**What to do, one point each. Keep each small; if one needs a new mechanism, stop and report it.**

1. **CX-1.** Two rules in the runner, none in the caller. A summary number above a stated limit (a named constant, 100,000) is refused
   where a negative one is, for all four positions. A part whose result cannot be used adds nothing to `not_run`, since its
   count is not believed either. Then the caller's loop is bounded by 100,000 times the number of parts, and only for a part
   that is consistent with itself. Drive: a huge number in each position; a part that is a problem and claims 3 NOT RUN.
2. **CX-2.** The catch in `_self_test.body` lets `suite_stop.Stopped` and `suite_stop.Fatal` through as they are: both mean that a
   red case was already recorded. One case for each, through the real child side, asserting the exact records the parent gets.
3. **CX-3.** `_end` asks the kernel before the first signal, with `_exited`, which already marks a part that something else reaped,
   and signals only the parts that are still ours afterwards. No other mechanism. What remains, a handler that reaps between that question and the
   signal, goes into the stated bounds. The docstring sentence *so its number cannot be another group's* must be true with it. Drive it
   with the injected `kill`, never a real one.
4. **CX-4.** Last of all, when code and prices are final: the row's seconds are what
   `python3 scripts/check-sweep-growth.py --base a03ef0a22` asks for, and it exits 0.
5. **CX-6.** The comment says what `fixture_git.suite_rc` does, with no number that can go stale.
6. **CX-7.** Wording only: the bound says 5 s, and 0.1 s for each part that is still not reaped by then. The loop stays: a part
   that ended late must still be reaped.

**Declined.** CX-5: no exception in this repository raises from its own `str`. The run is not green, and the part's traceback is
printed. A second fallback for formatting would be code that nothing uses.

**Thrashing or prose floor?** Not yet either. CX-1, CX-2 and CX-6 were caused by round 1's points 9 and 10, in `suite-parts-callers`; that is the
first round with a finding its own fix caused. If round 3 finds one caused by this fold in the same component, it is two in a row and the
architecture review is owed before another fix.
