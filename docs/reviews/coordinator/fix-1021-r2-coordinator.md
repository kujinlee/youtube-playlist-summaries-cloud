# Round 2 — `fix-1021` — coordinator — ⟳ NOT CONVERGED (Claude half); ACCRETE, the step opener accepts a bare dash

REVIEW GAP: codex — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1021
halves:
  codex: skipped
  claude: ran
findings:
  - {id: C2-1, severity: Major, aim: deliverable, fix_induced: false, component: workflow-step-reader, disposition: fixed}
  - {id: C2-2, severity: Low, aim: deliverable, fix_induced: false, component: aggregate-check, disposition: fixed}
  - {id: C2-3, severity: Low, aim: deliverable, fix_induced: true, component: batch-ci-classify, disposition: fixed}
```

Claude half on head `1792820d7` (`docs/reviews/claude/fix-1021-r2-claude.md`, commit `7f8856b54`).

**Held:** every self-test (gates-for-pr 66/66, batch-ci 249/249, compaction-state 135/135, ci-capacity 900/900,
check-shipping-sets 241/241); anchors; growth 706.9 s within allowance; selftest counts; 4 hand-kills; ~25
aggregate edits refused by all three readers (dash variants, `|| true` continuations, flow steps, extra keys,
CR endings, a step moved from a half); the round 1 fold's own lines.

**C2-1 — the root cause is in a shared reader, not in the round 1 fold.** The step opener in
`scripts/check-python-pin.py` is `^(\s*)-(\s.*)$`: a dash followed by end of line is not a step start, and the
next line closes the previous step, so a bare-`-` step is invisible to `split_problems`, `anchors_ci_problems`
and `ci_runs_real_time` while YAML parsers read it as a step. It breaks the round 1 guarantee (every aggregate
step is a pinned `uses:` or the results step). **Route:** make the opener accept a bare dash
(`^(\s*)-(\s.*)?$`) AND make the aggregate check fail closed on any line at the step-dash indent that did not
open a recognised step; a case in each reader.

**C2-2** (placement): `--results` should refuse workflow-level `defaults`/`env`, a duplicated job and a second
`jobs:` key itself rather than rely on `--anchors` in `verify-2`. **C2-3**: the skipped-half message reads
"cancelled or timed out: none" — say "skipped".
