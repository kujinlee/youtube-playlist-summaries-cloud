# Round 6 — `transcript-page` — coordinator

REVIEW GAP: claude — alternation

```yaml
round: 6
fixes_nontrivial: true
subject: transcript-page
halves:
  claude: gap
  codex: ran
findings:
  - {id: R6-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: module-loader, disposition: out-of-scope}
  - {id: R6-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: true, component: module-loader, disposition: out-of-scope}
  - {id: R6-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: module-loader, disposition: intended}
```

**Subject:** `git diff c5a8d10f 4fb39f7c` (the CI fix plus its round-5 fold). Codex only, NOT CONVERGED. Both
round-5 hand reverts went red; the wave-1-only install starts and answers 404; nonce, Origin, DNS-prefetch and
ignored-output properties hold.

- **R6-CX-B1:** the round-5 containment check is still check-then-load: a swap to an outside symlink between
  `_resolved_inside` and the loader's open runs outside code (explainer-serve.py ~1566).
- **R6-CX-B2:** the loader consults Python's bytecode cache, so a symlinked `scripts/__pycache__` with a matching
  `.pyc` runs outside bytecode (~1577).
- **R6-CX-L1 (loosening):** a registration with BOTH `runner` and `transcripts` now passes where master refused
  the extra key.

## THRASHING — Phase 6 convened

Two consecutive rounds (r5 on the CI fix, r6 on the r5 fold) carry findings caused by the previous round's own fix,
in ONE component (`module-loader`). That is the arming condition (`docs/dev-process.md`, Phase 6). No further
point-fix fold is dispatched; the architecture review decides the design (and the threat model it answers to)
first, and the fold follows its recommendation.

## Phase 6 outcome (1cb179a0) — verified by the coordinator

`docs/reviews/architecture-review-2026-12-04-transcript-page-module-loader.md`: **no BLOCKER under a stated threat
model.** Both R6 inputs need a same-user writer of `scripts/`, who can already edit the server. Verified by hand:
the server's own sibling imports (`explainer-serve.py:124-127`, plain `import` after `sys.path.insert`) carry the
same symlink and `__pycache__` exposure and predate this PR; the page runner's identical check-then-exec race is an
ACCEPTED RESIDUAL with the same reasoning (`:3144-3146`). The BLOCKER definition in the r5/r6 briefs named no
actor — the coordinator's error, not the code's.

- **R6-CX-B1, R6-CX-B2 → out of scope.** No loader redesign. The fold writes the threat model into the server
  (module docstring) and widens the residual comment in `_transcript_module` to match the runner.
- **R6-CX-L1 (both LOOSENING-CHECK lines) → intended:** one registration may carry both a runner and transcripts;
  cases exist (`:5180-5181`).
- **Falsifier:** any principal able to write under `scripts/` or its `__pycache__` who cannot write the server's
  own files (a request route that writes there, a shared install, a server run by another account).
