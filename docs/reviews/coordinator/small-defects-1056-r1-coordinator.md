# Plan gate marker: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1056
halves:
  claude: ran
  codex: ran
findings:
  - id: CL1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: which plan a malformed record is about
    disposition: fixed
    summary: "A malformed record passes the plan it is about when it writes the path in another way: another case, a linked folder, a doubled folder."
  - id: CX1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: which plan a malformed record is about
    disposition: fixed
    summary: "The same hole: a linked folder, and a second path that ends in `.MD`."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: which plan a malformed record is about
    disposition: fixed
    summary: "A record with a comment that names another file refuses every finished plan, which origin/master does not."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which plan a malformed record is about
    disposition: fixed
    summary: "`converged_plan: none`, an empty value or the unfilled template line refuses every plan, and no text says so."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checklist's sentence on the marker
    disposition: fixed
    summary: "A marker with a line that the check does not know keeps blocking after every plan is finished."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the path of an armed plan
    disposition: declined
    summary: "A plan inside a second `docs/superpowers/plans/` folder below the first is judged as the outer plan."
```

Both halves on 5d558bd75: NOT CONVERGED. No flagged id.

**One rule for the four findings on a malformed record.** The branch asked what path the line gives, and trusted the text. The rule is turned round: a malformed line refuses what it refuses on origin/master, a plan whose file name it holds, with ONE exception. It does not refuse when the line holds exactly one path, and that path is, byte for byte, another plan that origin/master has. Every doubtful spelling then falls back to the refusal of today, so the change can let through only a line that names another real plan. And nothing new is refused.

**The stricter half is taken back.** The builder made a line without a readable path refuse every plan, because the coordinator's brief said that this was already so. It was not. A record that names no plan would stop every agent in every thread, which is the fault that backlog #1075 describes, and it protects nothing: the plan still needs a good record of its own.

**CX1-3, a Blocker by Codex, a Major here:** it refuses more, it lets nothing through.

**CX1-2, a Blocker by Codex, a Minor here, declined.** origin/master does the same, and no plan lies in a second plans folder inside the first.

**Thrashing or prose floor?** Neither: this is the first round.
