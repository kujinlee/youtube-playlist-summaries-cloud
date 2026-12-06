# Round 1 — `explainer-serve-speed` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: explainer-serve-speed
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: shard-merge, disposition: fix}
  - {id: R1-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: dispatch, disposition: fix}
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: dispatch, disposition: fix}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: dispatch, disposition: fix}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: mutation-manifest, disposition: fix}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: shard-lifecycle, disposition: fix}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: price, disposition: fix}
  - {id: R1-CL-I1, severity: Info, aim: deliverable, fix_induced: false, component: shard-merge, disposition: fix}
```

**Both halves found the same dispatch defect (CX-H1 = CL-H1):** `if a.self_test or a.suite_shard:` hides the
plain `--self-test` exit path from `check-plan-code.py`'s #481 adopters case, so `check-plan-code --self-test`
is rc 1 (601/605). Codex's B2 comes from the same shared dispatch: `--self-test --suite-shard 1/100000` returns
rc 0 after one case. One fix covers all three: a plain `if a.self_test: return _self_test()` branch, a SEPARATE
internal shard dispatch, and the combination refused.

**CX-B1:** `merge_shards` accepts impossible per-shard counts (passed > ran, negative, ran > assigned) and lets one
shard's counts cancel another's failing rc. Fix: validate each shard against its own ASSIGNED case set, so that
an impossible count, a zero or unexpected allocation, or a shard rc that its own counts contradict is
CANNOT RUN (rc 2), checked per shard and never summed first.

**CL-H2:** the mutation "a shard runs every index" fails its named case six times, once per shard. The harness
requires exactly one failure, so a sweep that draws it goes red. Fix the case or the manifest so the mutant
fails its case exactly once (for example, the partition check lives in the parent).

**CL-M1:** a shard inside a hung case outlives the harness timeout as an orphan. Fix as the review proposes: a
watchdog thread on the parent pid, plus a case. Backlog #823's shared module will own this later; it is fixed
here because a CI orphan steals the runner from later mutants.

**CL-L1:** state in the price note that the figure assumes at least 6 free cores, and that it is re-priced from
the first nightly CI control timing. **CL-I1:** map a negative (signal) shard rc to 2, print the NOT RUN line on
the problem path, refuse an empty `--suite-shard`.

Phase 6 for this component already ran on PR #702's branch (`architecture-review-2026-12-05-parallel-parts.md`):
no finding here re-opens its design verdict.
