# Round 1 — `comp-suite-s3-types` — coordinator — NOT CONVERGED (3 HIGH, 2 MEDIUM across both halves)

Subject: slice S3 of the comprehensibility suite (Tasks 7–10), the four commits on `comp-suite-land-s1s2`
(`git diff 3c69b829..580d2a55`). Both halves ran concurrently on head `580d2a55`.

```yaml
round: 1
fixes_nontrivial: true
subject: comp-suite-s3-types
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-H1, severity: High, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: X-H2, severity: High, aim: deliverable, fix_induced: false, component: send-gate, disposition: fixed}
  - {id: X-H3, severity: High, aim: deliverable, fix_induced: false, component: send-gate, disposition: fixed}
  - {id: X-M4, severity: Medium, aim: deliverable, fix_induced: false, component: approval-endpoint, disposition: fixed}
  - {id: CL-H1, severity: High, aim: deliverable, fix_induced: false, component: approval-endpoint, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: approval-reader, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: status-paragraphs, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: send-gate, disposition: fixed}
  - {id: CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: approval-endpoint, disposition: fixed}
```

Dispositions are what the r1 fold is briefed to do; the fold's commit records what it did, and r2 checks it.

**Codex** (gpt-6.1-terra; self-tests 58/300/509/231 green):
- **X-H1** `check-goal-status.py:401` — `approval()` reads a quoted or negated sentence as approval
  (`do not write "APPROVED by the owner 2026-12-03" until review` → approved); the banner shows and cards close.
- **X-H2** `brief-compose.py:1530` — a failed approval fetch sets `exApproval = 'unread'`, which the send gate lets
  through: an approved document whose fetch fails still takes an answer. ⚠ The Claude half states the opposite
  ("`unread` is never shown as `open`"; "a click before the verdict arrives cannot get past it"). Prefer the
  reviewer that reports the finding until traced: the fold TRACES it and either fixes it with a case that goes red
  first, or refutes it with the trace.
- **X-H3** `explainer-serve.py:3308` — the verdict is fetched once at load; an approval made while the page is
  open does not stop a later click (same as CL-L4).
- **X-M4** `page_markup.py:934` — a served root outside `<project>/docs/explainers` falls back to the server's own
  checkout, so a same-named document there answers for another project.

**Claude** (Opus; self-tests green, 4 mutations re-proved by hand):
- **CL-H1** `explainer-serve.py:3463`, `:3470` — `/_approval` reads page and spec from the working tree, while the
  page itself may be served from master's copy when the checkout is behind (`decide`, `:3013`): before a
  fast-forward the seven pages read `none` (no banner, cards "closed — the document is none"); in the other mix
  an approved document reads `unread` and cards send. Case 9.12's fixture is not in a git checkout, so it misses it.
- **CL-M2** `check-goal-status.py:401` — four false approvals, measured: `**not** APPROVED…`, `not *APPROVED…*`,
  a backticked example, "approval WITHDRAWN (was APPROVED…)". `NEGATED` only fires when `not` is adjacent. Goal
  tree shares the check (same root as X-H1: fixed together).
- **CL-L3** three rewritten Status paragraphs contradict themselves (wave 1 "shipped" + "Nothing here is
  implemented"; concurrency "nothing here is built yet" with S1/S1b merged; wave 2 "no plan is written" with its
  plan merged in PR #727). Fix the stale clauses, marking each with ⟳.
- **CL-L4** = X-H3.
- **CL-L5** a server started before this merge never sets the verdict: every card on the seven pages says
  "checking…" forever (fails closed). Fix: the page says a stale server is the likely cause after a bounded wait.
