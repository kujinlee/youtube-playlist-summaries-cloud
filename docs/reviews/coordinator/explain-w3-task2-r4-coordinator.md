# Explain wave 3 Task 2: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-task2
halves:
  codex: ran
  claude: alternation
findings: []
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the change under review was written by the coordinator between rounds 3 and 4, because CI failed on the closed tree: one rule in the wave 1 checks, its case, two mutations, one moved anchor, the counts and a cost row

**No findings; the loop is closed at 45bb0f2c7.** CI's required wave 1 step had read NOT MET over a run in which 574 of 574 cases passed. Task 2 prints each passing
case by name, and some names hold the words the wave 1 rule refuses. A line that starts with exactly the passing prefix is now left out of that search.

**The bound Codex names is accepted.** Any text after that prefix is exempt, so the rule trusts the suite to print it for passing cases only. The exit code, the
tally on the last line and the declared count are still checked, so a case that failed or never ran is still seen by those.

**Run by the coordinator:** the suite passes (354); all three mutations of the rule die on 45bb0f2c7, each by the case it names; `server-suite-wave1-only`,
`w2-suites-fresh` and `w3-suites-fresh` read MET. Not run here: the older mutations and the whole of each wave, which CI runs.
