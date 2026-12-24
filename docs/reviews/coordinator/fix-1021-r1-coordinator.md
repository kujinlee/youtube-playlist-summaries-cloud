# Round 1 — `fix-1021` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1021
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1-M1, severity: Major, aim: deliverable, fix_induced: false, component: batch-ci-classify, disposition: fixed}
  - {id: C1-M2, severity: Major, aim: deliverable, fix_induced: false, component: split-guard, disposition: fixed}
  - {id: CX-F1, severity: Major, aim: deliverable, fix_induced: false, component: split-guard, disposition: fixed}
  - {id: CX-F2, severity: Minor, aim: deliverable, fix_induced: false, component: split-guard, disposition: fixed}
  - {id: C1-N1, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
```

Both halves on head `871a5ea51` (Codex `docs/reviews/codex/fix-1021-r1-codex.md`; Claude
`docs/reviews/claude/fix-1021-r1-claude.md`, commit `631aacfc6`).

**Held (both):** every check step of master's `verify` appears exactly once across the halves, byte-identical; only
setup steps repeat; cross-step hand-offs and ffmpeg stay in `verify-1`; `--results` passes only when every half is
`success` (8 NEEDS inputs); NEEDS reaches the script as an env var, so job outputs cannot inject; removing
`if: always()` is caught inside a half too. Self-tests alone all green; gates-for-pr mutation slice 23/23 killed and
attributed (Claude ran it; Codex's local run was refused by the 10-minute budget).

**Findings.**
- **C1-M1** — `batch-ci.py` `classify`: a half that times out is `cancelled`, the aggregate then FAILS, and
  `classify` names `verify` as a failed job ⇒ `bisect`, where the one-job shape gave NO VERDICT (re-run). Fix: exclude
  the aggregate like `mutation-sweep-complete` when any half did not succeed; keep it as failed when every half succeeded.
- **C1-M2 + CX-F1** (one root cause) — `split_problems` refuses only `if`/`continue-on-error`; `shell: true {0}` on the
  results step, `defaults: run: shell:` on the aggregate, `working-directory:`, and `uses:` steps with `with: ref:` all
  pass every reader. Fix: an ALLOW-list for the aggregate (the W-1 precedent, backlog #790 r2 CL2-L3).
- **CX-F2** — the setup exemption from the duplicate-step check matches by NAME only; a check renamed `Install
  dependencies` passes. Fix: exempt by name AND command.
- **C1-N1** — ci-capacity case names still say 121.

**Route: ACCRETE** (round 1, local fixes). **Parallel red** under `check-selftest-counts --changed` (different suites
each run, all green alone) is inferred load flakiness, not this branch — unproven against master.

Round 2 is the Claude half's (rounds 2+ alternate).
