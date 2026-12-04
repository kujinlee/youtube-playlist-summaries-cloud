# Round 2 — `concurrency-spec-811` (backlog #811) — coordinator — Codex half NOT CONVERGED; folded

```yaml
round: 2
fixes_nontrivial: true
subject: concurrency-spec-811
halves:
  codex: ran
  claude: skipped
findings:
  - {id: X2-1, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-2, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-3, severity: High, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-4, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-5, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-6, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-7, severity: Medium, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
  - {id: X2-8, severity: Low, aim: deliverable, fix_induced: false, component: concurrency-spec, disposition: fixed}
```

REVIEW GAP: claude — alternation (rounds 2+ run ONE half; round 3 is the Claude half).

Subject: the spec and walkthrough page at `21529563` (round 1 folded at `79072072`).

- Codex half: `docs/reviews/codex/concurrency-spec-811-r2-codex.md` (findings 1-8, recorded here as X2-1..X2-8): 3 High,
  4 Medium, 1 Low. NOT CONVERGED. Every round-1 fix was checked first; the Highs are at the BOUNDS of the round-1 design
  (commands hidden in wrappers, reruns, a long silent holder), not in its shape.

The fold (a fresh agent, `87d470ba`) states the capacity hook as a best-effort choke point with its bound, adds GitHub's
own `concurrency:` group behind it as option D of owner Q1, counts workflow runs rather than PRs, and never re-grants a
ticket on a clock. The bet in the decision log (r2 finds no High) LOST: three Highs, none fix-induced.

## Dispositions

| Finding | Severity | Disposition |
|---|---|---|
| **X2-1** | High | FIXED. Hook stated as a best-effort choke point that reads the outer command only; uncovered routes named (a push inside another script, alias, git hook, web page, other clone, schedule). `batch-ci.py` (its batch push and its PR-head refresh push) calls `ci-capacity.py` itself. New §5.5: GitHub's concurrency group BEHIND the gate as the server-side complement, own falsifier, gated on a probe; slice S1b; Q1 option D, now recommended. "every command" / "no run is started beside another" withdrawn. |
| **X2-2** | High | FIXED. Gate counts workflow RUNS of `ci.yml` (pull_request event or batch push, queued or in progress; re-runs count), not pull requests. A push at the limit is allowed only when every heavy run in flight is one that push's own event cancels. One limit for PR and batch runs together (round 1 allowed one of each). Nightly sweep, master push, `strace-measure.yml`, `schema-gates.yml` named as unlimited and printed. |
| **X2-3** | High | FIXED. A ticket is never re-granted on a clock. Only: release; a script holder proven gone (pid + process start time); or the coordinator's `ticket.py revoke` (refused from a subagent, refused while a script holder's process runs). Cost stated: a dead agent blocks its resource until a revoke. Falsifier seeds a holder still running past its stale time. Withdraws round 1's expiry-plus-last-seen re-grant. |
| **X2-4** | Medium | FIXED. The false "0 files" replaced by the measured 222 lines in 163 files (154 under docs/reviews), with the command; they break after the cutover and are not rewritten. |
| **X2-5** | Medium | FIXED. §2.4's rows labelled MODELLED; the 6 described as "backlog conflict AND a common changed row", not a same-row conflict. Page chart title, caption and slice table say modelled. |
| **X2-6** | Medium | FIXED. Appendix A measures only the pre-migration shape; the post-migration replay is a deliverable of S2 and S3 with its path rule stated; §3.1, §3.3, §8, §10 name it. |
| **X2-7** | Medium | FIXED. Reader query stated and re-run: 35 lines in 11 files, 31 in seven readers, the other 4 classified as non-readers. "7 content readers" is a lower bound. `sweep-costs.py`'s writer instruction and the three pin-file readers listed. `strace-measure.yml` in the capacity tables. |
| **X2-8** | Low | FIXED. Appendix A says it changes no tracked file, ref or working tree, and that `merge-tree --write-tree` writes unreferenced tree objects. |

Round 3: the Claude half (the Codex half is skipped by alternation). From round 4, findings are filed unless Blocking.
