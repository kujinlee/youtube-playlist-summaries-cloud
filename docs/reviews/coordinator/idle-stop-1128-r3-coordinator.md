# Backlog #1128, the Stop hook keeps time for the heartbeats: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: idle-stop-1128
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "One command serves all seen builders, so a path with a colon or an id with an equals sign ends the watch of the others."
  - id: CL3-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "No fresh heartbeat names the worktree is said while one names it that does not count: a 60 minute window, or a dead process."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "The ledger remedy has no way out when a listed worktree is gone."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "The ledger remedy points at a relative path that does not exist in a linked worktree."
  - id: CL3-5
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the table case of the refusal
    disposition: fixed
    summary: "No case covers the words that say when to use the correction."
  - id: CL3-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The advice to end the turn accepts a watchdog whose window the hook does not count."
  - id: CL3-7
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "The filled-in --done fails for an id that begins with a dash."
```

REVIEW GAP: codex — alternation

Claude alone, on the redesign of round 2: NOT CONVERGED. The decision holds: 855 states compared with master, and the only 44 stops that are newly let through are the defect this row repairs (slow clock, whole ledger, a live fresh heartbeat for every builder). The time bound holds under load, 3.71 s at most. All seven findings are about words.

**Thrashing: YES.** Round 2 had findings caused by the fold of round 1 in the refusal's text, and round 3 has CL3-1 caused by the fold of round 2 in the same text. By the rule, and by what round 2 announced, a Phase 6 review of the refusal's text is owed. No words change before it. Its question: what must the refusal say at all, and which part of it belongs to `agent-watchdog.py`, which already answers for each worktree that it cannot watch.

**The findings** are accepted and are answered by the design that the review gives; each is either met by it or is named there with a reason. CL3-1 is rare in practice (`session-state.py` accepts such a name without a word, and nobody has used one); it stays a Major because it takes the watch from a builder that has nothing wrong.

**Loosening.** Not a loosening; agreed.

Round 4 reads the words that the review gives. From round 4 on a finding is filed unless it is a Blocker.
