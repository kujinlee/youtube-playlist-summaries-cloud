# Round 1 — `fail-printers-798` — coordinator — the case must drive the RUNNER that prints, not a wrapper beside it

```yaml
round: 1
fixes_nontrivial: true
subject: fail-printers-798
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: process, fix_induced: false, component: decision-log, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: backlog-row, disposition: fixed}
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: fixture_git.raised, disposition: fixed}
  - {id: CM2, severity: Medium, aim: deliverable, fix_induced: false, component: suite-runners, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: recall-llm, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: fixture_git.raised, disposition: filed}
```

- **XH1** (Codex): the branch had dropped the parent's `fail-shape-655-775` decision-log row. Fixed by merging the parent
  in (`ccf833e4`).
- **XM1** (Codex): row 798 said fixed while its FAILS-IF still fails at `explainer-serve.py:7483`, which another PR is
  changing. The row is OPEN again (🟡, layer 1 fixed). The layer-2 BOUND, about 60 helper returns, is filed as backlog #803
  with the structural fix in `parse_fail_names`.
- **CM1** (Claude): `fixture_git.raised` broke the delimiter up only inside the message, so its own `": "` followed by a
  message starting `got` re-formed it. It now breaks up the joined text. A case round-trips `got 3 want 4`, `got `, `got`
  and `x: got` through the real `parse_fail_names`. `peer-sites._raise_line` reprs the message, so it has no such hole.
- **CM2** (Claude): each suite's case and mutation exercised the `_raised` wrapper, not the runner line. Now each of the 22
  suites drives its REAL runner through `fixture_git.runner_attributes_raise`, and each mutation restores the old f-string
  AT THE RUNNER. batch-ci, page_chrome, prune-merged-worktrees and check-test-counts each gained a small runner function so
  the case can drive it.
- **CL1** (Claude): recall-llm's fragment-mismatch line keeps its whole message again. The 200-character cut was not needed
  for attribution.
- **CL2** (Claude, pre-existing): `str(exc)` is unguarded. Left as it is, because a `__str__` that raises is out of scope.

Fold commit `4bd52197`. Landing: fixture_git pin 31 → 32 and a +1 s sweep-growth row.
