# Explain wave 3 Task 4: round 7 ruling (coordinator)

```yaml
round: 7
fixes_nontrivial: false
subject: explain-w3-task4
halves:
  codex: ran
  claude: alternation
findings: []
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the failure names its fix: one self-test case read this checkout's git index, which the mutation harness's copy of the tree does not have

**The loop is closed at 5bb568325.** Six mutation sweep shards of PR #808 refused to start: their control run of `scripts/check-explain-waves.py --self-test` failed
in one case, the held-words case that round 1 added. The case now copies the map's files, commits them in its own folder and builds its pages from there.

Codex refuted none of the five claims. It ran the suite in this checkout and in the harness's staged copy (358 of 358 in both), and it added a sentence to the
generator's footer, which turned the case red by name.

**Why six rounds and the local gates missed it:** each of them ran the suite inside a git checkout. Only the harness runs it in a copy git does not know.
Task 5's thirteen acceptance cases had the same fault, and are changed the same way on their own branch.

Not run: the older mutations and the whole of each wave, which CI runs.
