# Explain wave 4, Task 3: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task3
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the backlog page compared
    disposition: fixed
    summary: "A row's age changes at the time of day of its last commit, not at midnight, so the required target can go red with no change to the page."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: rules of the served page
    disposition: fixed
    summary: "The status of the page's own request is dropped: a 500 with ok true is MET. CX-1 is the same."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: features links rule
    disposition: fixed
    summary: "The four links are not held to the project's own nodes."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: shape of an observation
    disposition: fixed
    summary: "A run with an exit code and no output field is accepted."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: rules of the served page
    disposition: fixed
    summary: "A gh call that the server makes is not read."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the backlog page compared
    disposition: fixed
    summary: "The Built stamp is not found where the zone's short name is a number."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words of the checker
    disposition: fixed
    summary: "A case name says waves 2 and 3 and holds four waves."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: pin W4-2
    disposition: declined
    summary: "The pin stays green when its job is switched off or its step moves to another job. CL-3 is the same."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: rules of the served page
    disposition: declined
    summary: "The server's claim folder is made in the temp folder and not in the run's scratch folder."
```

Both halves read the tree at `979c0d3b3`: NOT CONVERGED, no Blocker.

**CL-1, fixed.** The age's words are set aside in both pages as a third stamp. The time that the age is made from stays compared. The second build at midnight goes, since no difference is left for it to answer.

**CL-2, CX-1, fixed.** The specification says 200 (P5 (c)).

**CX-2, fixed.** The observation carries the project's nodes, and the four links name exactly those.

**CX-3, fixed.** The plan's Global Constraints ask for an exit code and text. A run without the text is NOT MET.

**CL-4, fixed.** Today's request makes no such call, but the plan promises that one would be named.

**CL-5, CL-6, fixed.**

**CX-4, CL-3, declined here.** Every pin of this script has that bound. It is stated in the reader's docstring and is open as backlog #1005, whose own architecture review chose what to do. Wave 4 adds a pin of the same kind, and does not claim more for it.

**CX-5, declined.** `served` is the helper of waves 1 to 3. Its folder is its own by design, outside the tree and the page root, has a name that no other run shares, and is removed on every exit path. Neither the plan nor the specification asks for another place.

**Loosening.** Not one. CX-4 is a gap in a new pin, not a step back from an old one.

A fresh agent writes the fix.
