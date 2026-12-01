# Round 1 — `explain-w1-task5` — coordinator — the absent-hook control now counts its red lines; one Low fixed

Subject: plan Task 5 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (the /features regen hook's
cases move to `scripts/check-regen-features-hook.py`, backlog #762), PR #671, branch `explain-w1-s4-hook-cases`.
Reviewed head 87f9ef42.

- Codex: `docs/reviews/codex/explain-w1-task5-r1-codex.md`. No findings. CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task5-r1-claude.md`. 1 Medium, 1 Low (M1, L1). NOT CONVERGED.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task5
halves:
  codex: ran
  claude: ran
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: hook-suite, disposition: fixed}
  - {id: L1, severity: Low, aim: instrument, fix_induced: false, component: fixture-variation-exemptions, disposition: fixed}
```

**M1 (Medium): the in-suite absent-world control asserted only the nested run's rc.** That rc 1 is guaranteed by the
nested case 1 alone (an absolute temp path never equals `HOOK_REL`), so cases 2–4 could PASS over a missing hook and
the suite stayed green. Fix: case 1 captures the nested run's output and asserts a fifth element, `(red lines, red
lines naming the absent path)` = `(4, 4)`, counting only lines that start `[FAIL] ` at column 0. The case count
stays 4. Red → green, each in a `git archive HEAD` copy with the hook present, mutant = `_run_hook`'s absent branch
returning `"rc=0"`:

- at 87f9ef42: rc 0, `4/4` — the mutant survives;
- at the fold: rc 1, `3/4`, case 1 red with `got (…, 1, (2, 1)) want (…, 1, (4, 4))`;
  `check-plan-code.parse_fail_names` reads exactly `['the hook this suite runs is present — …']`, its `expect`.

Control the other way: the fold's suite with the hook deleted is still rc 1 with four `[FAIL]` lines, each naming
`.claude/hooks/regen-features-page.sh` (what `check-explain-wave1.hook_suite_rule` counts). The mutant is the third
entry of `scripts/mutations/check-regen-features-hook.json`; pin 2 → 3 in `expected_mutations.py`; the hand-timed
cost row's count 2 → 3; a new `sweep-growth.jsonl` row (+12 s, one mutation at the base's default per-mutation price).

**L1 (Low): the `main.argv` EXEMPT reason claimed a second suite-driving call site would recurse.** False: only a run
over the real hook nests (`if hook == _HOOK`), and a nested run over `_absent` returns. The reason now says that, and
gives the true justification: the only argv that drives the suite is `--self-test`, so the argv decides only whether
the suite runs at all. The comment above the nested drive in the suite said the same false thing ("would otherwise
drive itself again without end") and was corrected with it.

Next: round 2, one half by alternation (Codex), the other `REVIEW GAP: claude — alternation`.
