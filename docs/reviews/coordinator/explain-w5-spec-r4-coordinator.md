# Explain plugin wave 5, the goals page: round 4 ruling on the draft spec (coordinator)

REVIEW GAP: claude — alternation: round 4, the cap, is the Codex half alone.

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w5-spec
halves:
  claude: gap
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G3b
    disposition: filed
    summary: "A value that both nodes share is required on both cards and forbidden on each."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G2 start states
    disposition: filed
    summary: "An absent page root cannot hold the earlier page that the item asks for."
  - id: CX4-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: section 1
    disposition: filed
    summary: "Milestone states are drawn as colours, and the text calls them words."
  - id: CX4-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: section 1
    disposition: filed
    summary: "Commits with one pull request number are listed once, and the text says each commit."
  - id: CX4-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: G2
    disposition: filed
    summary: "The item does not say which build the cards are compared with."
  - id: CX4-6
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: G4 and G5
    disposition: filed
    summary: "G4 names no world, and G5 forgets the topic page in the page root."
```

Codex on 5db88c178: NOT CONVERGED, four Majors and two Minors, no Blocker. It built two projects and ran the suite three times; round 3's three causes of G7 came out as written.

**This is the cap: filed, not patched.** All six are true; I read `prs_from_log`, `thread_prs` and the milestone marks in `scripts/gen-goals-page.py` for CX4-3 and CX4-4. They are written into section 9 of the spec, each with what holds instead, and the plan's first task applies them. So the owner approves a text that names its own faults, and no fold of this round goes unreviewed in silence.

**Thrashing or prose floor?** Prose floor. Each of the six is one sentence that is wider or looser than its table; none asks for another test project, another done item or another decision. CX4-1 and CX4-2 sit in the redesigned text: CX4-1 is a slip inside one sentence, which the architecture review said no design removes. CX4-2 is a start state, the kind it said would show its verdict wrong; the table does name the state, and G2 reads it too widely, so the table stands. One more such finding in the plan's review and its design (c) is next.

**The bet:** no Blocker came, so its first clause holds. The second, no world that two items describe differently, is lost by CX4-6 (G5 and the table on the topic page).
