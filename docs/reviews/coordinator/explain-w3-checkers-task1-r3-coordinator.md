# Explain wave 3 checkers, Task 1: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w3-checkers-task1
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: wave 3 world
    disposition: fixed
    summary: "The world the suites run in has no mkdir, so two shipped cases of the page suite that must run there cannot pass."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: situations and suite rules
    disposition: fixed
    summary: "No case covers the exit 0 line openings of W3_ANSWER or the longest-name choice of _not_run_told."
```

REVIEW GAP: codex — alternation

Claude read `7f6f0affd..d14a2cd4b` and took claim C first, which round 2 had not checked.

**CL3-1, to be fixed.** Checked in the code: `WAVE3_ALLOW` is `python3`, `git`, `node`, `sh` and `cp`, and `gen-features-page.py` prints `mkdir -p <docs> && cp …` when a project has no `docs` folder. Two shipped cases run that command. Its comment says the list is there for the refusal's own command, so the list was one program short. The fix is in the list, not in the fetch, because the acceptance run builds its world from the same list.

**CL3-2, to be fixed.** Two clauses that no case holds. One observation for each in the existing cases, and a mutation for each.

Both are small and stated exactly by the reviewer. `fix_induced` is false for both: the list is older than this work, and the reviewer traced the first clause of CL3-2 to round 1's fold as a missing case, not as a defect that fold made.

The bet for this round (no Blocker, at most one finding about a right output that a rule refuses) held: CL3-1 is that one.
