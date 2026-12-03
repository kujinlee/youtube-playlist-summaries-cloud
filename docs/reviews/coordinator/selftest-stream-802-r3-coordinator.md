# Round 3 — `selftest-stream-802` — coordinator — CONVERGED; the handler now kills before it writes

REVIEW GAP: codex — alternation (round 2 ran Codex; round 3 runs Claude only).

```yaml
round: 3
fixes_nontrivial: false
subject: selftest-stream-802
halves:
  codex: gap
  claude: ran
findings:
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: interrupt_handler, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: true, component: run_self_test, disposition: fixed}
```

Claude reviewed `02ba5574` (the r2 fold `5680f8f7` plus its landing). Review: `docs/reviews/claude/selftest-stream-802-r3-claude.md`.
VERDICT: CONVERGED. **Held:** `_LIFE_LOCK` is held only across `Popen` (until exec, milliseconds) and a WNOHANG poll; no
XH2/XH3 interleaving was found; `_drain` cannot deadlock and decodes as `communicate()` did; the "NO suite's process group
was killed" line is true. The XH2 and XH3 mutations, applied by hand, each failed only their named case.

- **CM1** (Medium, not fix-induced: r1's handler also wrote first): the handler wrote the names before killing, so a
  full stderr pipe blocked `os.write` and no group was killed. **Fixed:** snapshot, kill, then one write (the no-kill
  line joins the same write). Case `backlog #802 r3 CM1` fills a real pipe and checks the kill already happened while
  the write is blocked: red on `02ba5574` (`got (True, []) want (True, [424242])`), green after. One mutation (writing
  before the kill), pin 50 -> 51.
- **CL1** (Low, fix-induced): reading the pipes ourselves, the success path no longer closed them. **Fixed:** a
  `finally` closes both. No case: it changes no output, only when a file descriptor is freed.

`fixes_nontrivial: false`: a reorder of two existing statements and two `close()` calls, each proven above.
**Thrashing:** round 3 has no High, so Phase 6 does not arm. This is the last round before the cap; the loop stops here.
