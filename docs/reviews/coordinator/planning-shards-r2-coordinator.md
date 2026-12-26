# CI shard plan (backlog #1071): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: planning-shards
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 2 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: ci-capacity.py
    disposition: fixed
    summary: "a digit after the closing quote of the ceiling was still read as the ceiling, in both readers"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.py
    disposition: fixed
    summary: "the capacity reader accepted a second matrix dimension that the cost reader refuses"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — both findings name their fix, the change is a longer literal in two scripts and one matrix check, and no choice was left open.
Round 3 therefore goes to Codex, the half that did not write it.

**Severity.** Codex filed both as MAJOR; I rule them MINOR. Neither lets a selected mutation go unrun. CX-2's edit is already refused by
`sweep-costs.py`'s reader of the same file. CX-1 needs a digit typed after a closing quote, an edit no one makes by
accident, and both readers state that they are for honest edits. They are fixed because each costs a line.

**CX-2, the duplicate plan job: declined.** GitHub refuses a workflow that defines a job twice, so no run could start from that text.

**The loosening answers** name one thing: a list read from the plan job where master required a written one. That is the change itself. What
replaces the written list is the ceiling, the pinned command and output, and the required check's count of records.

Red first: the three new texts were accepted before the change. Both self-tests, the anchors and `--fit` pass after it.
