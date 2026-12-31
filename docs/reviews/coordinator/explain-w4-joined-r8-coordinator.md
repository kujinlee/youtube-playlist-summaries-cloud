# Explain wave 4 joined: round 8 ruling (coordinator)

```yaml
round: 8
fixes_nontrivial: false
subject: explain-w4-joined
halves:
  codex: ran
  claude: alternation
findings: []
```

REVIEW GAP: claude — alternation

Codex on 62da5ef5a, the repair of the second CI run of PR #832 (the project of row R7 under git 2.56): CONVERGED, no finding. All 49 flagged places answered, each not a loosening.

**Claim D, that no other target or case of the wave depends on the git version, was read in part only.** Three suites and the default-branch cases passed under git 2.56 in the review. The next CI run, which has git 2.56, runs the rest: its job verify-2 is required before the merge.
