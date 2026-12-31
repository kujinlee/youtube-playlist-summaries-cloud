# Explain wave 4, Tasks 3 to 11 joined: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-joined
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the lookup of the default branch
    disposition: fixed
    summary: "The advice printed for an unread default branch fails on a remote just added, until something is fetched, and on an empty one."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the wave 4 rules
    disposition: fixed
    summary: "The docstring of w4_plain_rule asks for every node of the project, and the rule holds one."
```

REVIEW GAP: claude — alternation

Codex on b8f89e8af: NOT CONVERGED, no Blocker.

**CX2-1, fixed.** Round 1's repair of CL1-3 wrote this advice and nobody ran it. It now says to push a branch if the remote is empty, then to fetch, then to set the head. I followed it in a scratch project: no remote and an empty remote are both refused with that sentence; after the push the lookup answers; after the two commands the local record exists. The cases that quote the sentence and one mutation read the new words.

**CX2-2, fixed by the words.** The rule asks whether the plain command built this project's page. That every node is there is the promise of `w4-page-nodes-threads`, and Codex saw that target catch the wrong page. The docstring now says so.

**Is this thrashing?** One finding comes from round 1's repair, in the lookup of the default branch. It is the first such round for that component. A second one in round 3 would be.

**What two rounds have not looked at,** and round 3 is asked to: a wrong product for most of the required targets, the consumers of the changed output, and the joins of the branches.

**Loosening.** Codex answered 36 lines, none a loosening, and says that the flagged lines it left out are unanswered. Round 3 is asked for claim G whole.
