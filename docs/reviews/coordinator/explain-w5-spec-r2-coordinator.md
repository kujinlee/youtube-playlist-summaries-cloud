# Explain plugin wave 5, the goals page: round 2 ruling on the draft spec (coordinator)

REVIEW GAP: claude — alternation: round 2 is the Codex half alone, round 3 is the Claude half.

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w5-spec
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: G6 R13
    disposition: fixed
    summary: "R13 does not say that the project's own missing docs/explainers is made and not refused."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G3
    disposition: fixed
    summary: "A build that drops a second pair or a document name passes the item."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G7
    disposition: fixed
    summary: "A suite that runs every case and exits 0 fails the item."
  - id: CX2-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G8
    disposition: fixed
    summary: "The comparison does not say which pages are in the page root, so a right build can differ by the links it leaves out."
```

Codex on 767ffacfa: NOT CONVERGED. It took two minutes and says itself that most of the claims were not worked through: no page was built, no done item tried. Round 3 is the Claude half and gets them all.

**CX2-1, lowered from Major to Minor.** There is no contradiction in the code: `served_root` in `brief-compose.py` returns the project's own `docs/explainers` when it is missing, and the composer makes it; any other absent folder is refused. Codex read the refusal and not the exception above it. Row R13 left the exception out and says it now.

**CX2-2, CX2-3, CX2-4, fixed in the words of the three items.** G3 compares whole sets. G7 takes exit 0 when every case ran, and exit 4 only for the two named cases. G8 builds both pages into one page root that holds the other pages.

**The bet** (no Blocker, at most two Majors) is lost by one: three Majors stand.

**Thrashing or prose floor?** Neither yet. All four sit in lines that round 1's fold wrote, which is one round of fix-made findings. If round 3 finds more of the same kind, that is thrashing, and the done items are looked at as a whole before any fix.
