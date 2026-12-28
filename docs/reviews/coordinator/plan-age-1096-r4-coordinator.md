# Backlog #1096, the stale plan warning: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: plan-age-1096
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL4-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan rule text
    disposition: fixed
    summary: "The backlog row says every plan over 24 h old is called stale, and leaves out the finished and the expired plan."
  - id: CL4-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: stale-plan note
    disposition: filed
    summary: "No case of the hook's suite has two late merges, so a note that names only the first one stays green."
```

REVIEW GAP: codex — alternation

Claude alone read the edit that the architecture review asked for, `45b7a4720`: converged, two Minor findings. This is the
fourth bug hunt, so by the round cap (`docs/review-method.md` §0 Q4c) a finding that is no Blocker is not folded into code.

**CL4-1, fixed in the row's own words.** `plan_overage` gives no age for a finished or an expired plan, and the page says
those in other words. The row now says so, and that a line names eight merges and counts the rest. The sentence is the
first build's (`918d524bf`), not a fold's.

**CL4-2, filed as backlog #1103.** The code is right; a case with two late merges and one mutation are missing.

**What held:** the edit changes no production statement; the stand-in case still goes red alone; the finished-plan mutation
now turns only its named case red.

**Thrashing or prose floor?** Neither finding comes from a fold. Rounds 2 and 3 armed the design review, which was held
(`architecture-review-2026-12-28-stale-plan-note.md`) and found the note's design sound. No code is changed here, so no
further round is owed.
