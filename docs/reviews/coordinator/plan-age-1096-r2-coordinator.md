# Backlog #1096, the stale plan warning: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: plan-age-1096
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: merges_since
    disposition: fixed
    summary: "A range of more than 50 rows is read as its two ends, and the docstring promises each row between."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: plan clock
    disposition: declined
    summary: "A reader in another time zone gets a wrong age, since the stamp holds no zone."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: stale-plan note
    disposition: fixed
    summary: "The limit of 300 characters holds for each field and not for the note's line, and nothing says so."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: stale-plan note
    disposition: fixed
    summary: "No case holds that a finished plan gives the note no subject, since round 1's fold dropped the mutation that did."
  - id: CX2-5
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: stale-plan note
    disposition: fixed
    summary: "A comment and a mutation's name still describe the text-reading implementation."
```

REVIEW GAP: claude — alternation

Codex alone read the round 1 fold at `eb799c156`: not converged, two Major findings and three Minor.

**CX2-1, fixed by stating the bound.** The limit is on purpose: a mistyped `#1-#99999999` must not build a hundred
million rows. In master's own subjects I counted sixteen ranges written with `#` at the front; the widest is `#1021 to #1037`,
seventeen rows, so 50 is well above what is written here. The docstring promised every row between and must not. It now
says that a wider or a backwards range is read as its two ends, and that a merge named only by a row inside one is then
called unnamed. It also says that a range whose second number has no `#` (`#92-94`, PR #221) gives its first row.

**CX2-2, declined; the bound is written down.** Every stamp in the goal tree, not only the plan's, is a local minute with
no zone, and one machine both writes and reads the log. An offset on this one stamp would make it the only one that
differs, and every comparison with a merge's local minute would need the same change. No such move of the clock has been
seen here. The docstring of `plan_minutes` now says that a reader in another zone is wrong by the difference.

**CX2-3, fixed by stating the bound.** Each field is shaped and cut at 300 characters, which is what stops one field from
flooding the note. The line around it adds under a hundred. The docstring says so.

**CX2-4, fixed with a case and a mutation.** It is right, and it is the fold's loss: the fault it injected left the suite
green. The new case gives the hook a plan whose every step is done, and asks for no fact at all. The new mutation is
that same fault.

**CX2-5, fixed.** Two texts.

**Loosening answers:** none names a loosening.

**Thrashing or prose floor?** Neither yet. Three findings come from round 1's fold, none from an earlier fold's fold, and
no rule's code changes here.

FOLD: coordinator — each finding names its fix, no rule's code changes, and the next round is Codex's.
