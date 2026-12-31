# Backlog #1128, the Stop hook keeps time for the heartbeats: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: idle-stop-1128
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "A ledger that cannot be read as a whole gets the advice --from-ledger, which refuses the same ledger."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the refusal's text
    disposition: fixed
    summary: "One command by name for a seen builder and an unreadable one exits at once and leaves the seen one unwatched."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The advice to end the turn is satisfied by a watchdog of only one of the builders listed."
  - id: CX2-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The text says that no watchdog lives. The hook only knows that no fresh heartbeat names the worktree."
  - id: CX2-5
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the table case of the refusal
    disposition: fixed
    summary: "The case takes the expected command from the constant of the code under test."
```

REVIEW GAP: claude — alternation

Codex alone, on the fold of round 1: NOT CONVERGED. Nothing about which stops are refused. All five findings are accepted; four are about the refusal's text.

**The cause.** The text chooses a remedy for each COMBINATION of facts, and one command serves several builders in different states. Each repair added a combination. Repairing these four one by one would add more. The text is redesigned: a remedy belongs to ONE fact and does not depend on the others.

**The design, which the fold builds.**

1. The remedy `--from-ledger` leaves the refusal. It is the one command whose success depends on the whole ledger (CX2-1), and every builder the hook could read has a name and a path. A watchdog is always advised by NAME.
2. Builders seen in flight: one command by name for all of them. A builder that was NOT MEASURED or NOT READ: a command of its own, apart from the others, with what to do when it answers CANNOT RUN: correct the path (`--set-worktree`) or close the entry (`--done`). So one bad worktree cannot take the watch from another builder (CX2-2).
3. A builder without a worktree: `--set-worktree`, then its own command, as now.
4. A ledger problem of any kind: the text names the problem as it was returned and says to correct what it names, then to read the ledger with `python3 scripts/session-state.py` and to watch by name each builder it lists that is not named here. No attempt to tell the kinds of problem apart by their words.
5. Heartbeats: the text says that no fresh heartbeat names the worktree, or that the heartbeats were NOT READ. It never says that no watchdog lives (CX2-4).
6. The advice to end the turn, given only when unread heartbeats are the one obstacle, asks for a running watchdog that names EVERY builder listed (CX2-3).

The case's expected commands are literals of its own (CX2-5).

**What Codex did not check** (all combinations by hand, the decisions against `49d96eba9`, the timing under load) goes into the brief of round 3.

**Loosening.** Not a loosening; agreed. The redesign changes words only.

**Thrashing or prose floor?** Not yet either: round 1 had no finding caused by a fix, round 2 has three. If round 3 finds one more caused by the fix in the refusal's text, that is two rounds in a row, and an architecture review is owed.
