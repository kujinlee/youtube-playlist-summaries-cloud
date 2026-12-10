# Round 1 — `fix-790-anchors-only` — coordinator — ⟳ NOT CONVERGED (two fail-opens in what #790 adds)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-790-anchors-only
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-H1, severity: High, aim: deliverable, fix_induced: false, component: anchors-check, disposition: fixed}
  - {id: X-H2, severity: High, aim: deliverable, fix_induced: false, component: pre-push-hook, disposition: fixed}
  - {id: X-M3, severity: Medium, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: anchors-check, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: anchors-check, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: pre-push-hook, disposition: fixed}
```

Both halves reviewed head `a7c75cef`. The halves agree on the first three; severity is the higher of the two (Codex HIGH,
Claude MEDIUM), since each is a fail-open in the check backlog #790 exists to add.

- **X-H1 (Codex H1 = Claude M1), `check-plan-code.py:2341`.** A target that cannot be read (mode 000) or is not UTF-8
  becomes `None`, which `anchor_problems` skips: `--anchors` returns rc 0 and "every mutation anchor resolves" while the
  harness refuses or crashes on the same manifest. Both reproduced. Fix: such a target is a problem (rc 1) or CANNOT RUN
  (rc 2), with a case each.
- **X-H2 (Codex H2 = Claude M2), `.githooks/pre-push:15-22`.** The skip on a missing `scripts/mutations/` lets the push
  through; Claude reproduced it in THIS repo via `git --git-dir=… push` from outside the tree (`--show-toplevel` is the
  cwd). Fix: resolve the tree from the git dir, and refuse (not skip) when the directory is absent in this repo.
- **X-M3 (Codex M = Claude L1), `check-plan-code.py:9921-9926`.** The wiring cases grep for a string: the CI step moved out
  of `verify`, `if: false`, `continue-on-error`, or the hook call `|| true` / in the `else` branch all stay green, and
  nothing runs the hook's blocking branch. Fix: parse the workflow structurally; run the hook against a temp repo with a
  dangling anchor and assert it blocks.
- **CL-L2** `bad = list(problems)` → `[]` and the rc-2 branch for an unreadable manifest have no case; **CL-L3**
  `--anchors` silently overrides `--mutate`/`--only` (refuse the combination); **CL-L4** the hook reads the WORKING TREE,
  so an uncommitted manifest edit can block a clean push — document the direction (or read the pushed tree).
