# Explain plugin wave 5, the goals page: round 3 ruling on the draft spec (coordinator)

REVIEW GAP: codex — alternation: round 3 is the Claude half alone, round 4 is the Codex half.

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w5-spec
halves:
  claude: ran
  codex: gap
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: G7
    disposition: fixed
    summary: "The suite is never observed in a project whose data file has its own roots, and one cause of today's failure is missing."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: G8
    disposition: fixed
    summary: "The page root of the comparison leaves out the backlog page, so a right build loses a link and fails."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: G5 cut I
    disposition: fixed
    summary: "Dead links to the backlog page are not named or observed."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: section 1
    disposition: fixed
    summary: "The table leaves out the done and was lines and one state."
  - id: CL3-5
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: G3
    disposition: fixed
    summary: "A pull request on documents of both nodes makes a right build fail."
  - id: CL3-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: G4
    disposition: fixed
    summary: "The footer may go on naming a check that fails in a new project."
  - id: CL3-7
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: section 6
    disposition: fixed
    summary: "Fourteen hours is called a floor while its rate includes laptop sleep."
  - id: CL3-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: records
    disposition: fixed
    summary: "A backlog row counts the rounds wrong and one citation shows something else."
```

The Claude half on cd5201a46: NOT CONVERGED, one Major and seven Minors. It built the worlds and ran the rows; most of the spec held (its section *Held*).

**The bet is lost by its second clause.** There is no Blocker and one Major, but a right build fails two done items (CL3-2, CL3-5).

**Thrashing or prose floor?** The signs of thrashing are there: rounds 2 and 3 both found faults in done items that the fold before had written (CL3-2 sits in round 2's own line on G8). So the done items were looked at as a whole before any fix, as round 2's ruling promised. CL3-1, CL3-2, CL3-3 and CL3-5 have one cause: **each done item described its own test project in its own words**, and each left out something another item had: the backlog page, a data file with roots, a pull request on two nodes. One more patch per item would have kept that.

**What changed instead.** Section 3 now describes the worlds once, in one table: bare, bare with the smallest data file, used 1, used 2 and here, and a page root that is absent, empty or full. G2, G3, G5, G7 and G8 name them. So a used project, which no item but G3 had, is now the place where G5 and G7 are observed too.

**The architecture review, and a correction of the paragraph above.** `check-review-decision.py` answered ARCHITECTURE_REVIEW for G3, so a fresh reader held the three rounds' findings against the new table ([review](../architecture-review-2027-01-01-explain-w5-done-items.md)). "One cause" is half right: CL3-5 is no fault of a test project, and the table removes the cause of neither finding that armed the review. The second cause is that G3 copied section 1's column by hand. Its design (b) is taken: G3 is split into G3a (the conventions page) and G3b (the cards), G3b cites the column and holds no list, and the start states stand in the worlds table. Two words were added to its text: the last row of the column, the links between the pages, is left to G5, since it cannot differ between two worlds; and an earlier page needs a page root that exists.

**The other four** are one-place corrections: the table of section 1 gains the done and was lines; G4 takes in the footer's promise for answer B of question 2; section 6 says what pushes the hours up and what pushes them down; the two records are right.

**Round 4 is the cap.** It reads the new table and the items that name it. Only a Blocker is fixed after it; anything else goes to the plan's first task or to the backlog.
