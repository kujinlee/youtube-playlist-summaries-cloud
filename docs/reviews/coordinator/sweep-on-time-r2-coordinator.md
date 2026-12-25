# Full sweep started at night (backlog #1070): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: sweep-on-time
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: start-full-sweep.py due()
    disposition: declined
    summary: "an unreadable run listed after a readable green or running one is never read"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: refuted
    summary: "said to describe the file-open audit as built"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: declined
    summary: "the shape reader accepts the dispatch condition: that is the intended change"
```

REVIEW GAP: claude — alternation

**No code changes. This round is not taken as convergence: its `## Held` leaves most claims "not established", so round 3 (Claude half) is asked
for exactly those.**

**CX-1.** One readable run of the last 12 h that is green or unfinished settles "is a sweep due?" with no; no other entry can change that. Refusing
there would report CANNOT RUN on a night that is covered. An unreadable entry met before any such run is still refused.

**CX-2.** The sentence begins "The real fix is a committed re-measure" and ends "filed as backlog #979", which is open. It names work that is not built.
