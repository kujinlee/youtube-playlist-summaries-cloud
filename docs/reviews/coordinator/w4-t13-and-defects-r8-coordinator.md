# The joined tree with the guard defects: round 8 ruling (coordinator)

```yaml
round: 8
fixes_nontrivial: false
subject: w4-t13-and-defects
halves:
  claude: alternation
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation

Codex on 481a933ae: CONVERGED, no finding. The change it read is one `expect` in `scripts/mutations/agent-watchdog.json`, which now names its case by the whole name. In a scratch copy the mutation turned the suite red through exactly that case. Every other `expect` this branch adds or changes names a whole case too.

**Why there was a round 8.** CI's sweep on head e49c51188 went red in one shard, because that `expect` held only the start of the case's name.

**Nine flagged ids are answered "finding:" in this half. None is new.** Codex repeats its own round 5 wording for them and says so. They are two accepted facts, ruled in round 5 as CL5-1 and CL5-2:

- CL5-2: a git log, or a commit time, that holds 1,000 blanks or digits and then junk is read where master raised an error: b104a1ab0c82, b49c0478aa76, ecb79877c548;
- CL5-1: a suite stays green when a signal arrives a few seconds late through a loop of short sleeps: b590b1f19b3c, c9b6bdf3c022, 32e8dc209d8c, cdac8ed8d78d, 5bf7abcfca68, a3e933bccd0b.

Round 7 read the later tree and answered each of them "not a loosening". The ruling stands.

**Not covered by this round:** the other mutations were checked for whole case names, not run. CI's sweep runs them.

**The bet before this round** is won.

**Thrashing or prose floor?** Neither: the round has no finding.
