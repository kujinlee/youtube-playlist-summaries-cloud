# Backlog #1033, #1034 and #1035 (report gaps): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1033
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: argument-parsing
    disposition: declined
    summary: "an unknown argument holding a runner command is printed as typed by argparse, at the start of a line"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MAJOR). It ran the three suites, all green: 129 of 129, 391 of 391, 376 of 376. This is the
fourth bug hunt, so the round cap applies, and nothing here is a BLOCKER.

- CX-1: declined. The behaviour is real, and the module's docstring already states it as a bound: what `argparse` prints
  is not covered. The rule protects a CI log from text a suite prints, which a branch controls through its files. An
  argument is not such text: the only two CI callers are `.github/workflows/ci.yml` with the fixed arguments
  `--jobs 4` and `--self-test`. Whoever can change those can write any runner command into the workflow itself, so
  escaping argparse would close nothing.

Not checked by this round, in Codex's own words: all 27 partial `neutral` replacements and every mutation the branch adds.
The round 3 fold ran those replacements and each went red; CI's sweep runs the mutations on the pull request.

Thrashing or prose floor? Neither in this round: the finding is in code no fold touched. The thrashing of rounds 2 and 3, in
the self-tests, was answered by `docs/reviews/architecture-review-2026-12-24-fix-1033-self-tests.md` (KEEP), and this
round found nothing there.
