# CI capacity hook: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: ci-capacity-948
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: how long the hook reads a long command
    disposition: filed
    summary: "When the time limit ends before the starts are read, an override on another part of the command admits a start that has none."
```

REVIEW GAP: claude — alternation

Codex on 5c2c46f1f: NOT CONVERGED, one Major, which comes from the repair of round 3.

**CX4-1 is right, and is filed as backlog #1138.** It is no BLOCKER by the three tests of `docs/review-method.md` §0 Q4c: it was shown with limits of 0.001 s and 0.05 s, and no input is known under which the change as merged, with its 50 seconds, admits such a start. It is no loosening against master either: there a command that slow is let through whatever it holds, because the hook outlives its 60 seconds.

**Its five flagged ids** (ce3a3674db63, 28c10c99c678, 54e18fa63539, e4b39f603c51, 892d03cc82d0) all name this one finding. The other seventeen are answered as not a loosening.

**Thrashing or prose floor? Neither.** Three of the four rounds had a finding on how long the hook takes. CX1-1 and CL3-1 are two slow steps that the change of backlog #948 made reachable; the redesign of round 3 ended that class with one limit. CX4-1 is the first finding on the limit itself, and its repair is one condition.

**This round was short** (four minutes), and by its own list it left much unread: rings during the reservation, the processes left behind, and the eight new cases one by one. The builder ran all fourteen mutations through the cases they name. CI's sweep runs them again. The coordinator reads every remaining flagged line before the merge.

**The architecture review** (`docs/reviews/architecture-review-2026-12-31-hook-time-limit.md`) answers REDESIGN, its design (b): the time-out reads a variable of its own. It closes backlog #1138 in this branch.

REDESIGNED → ci-capacity-948-redesign
