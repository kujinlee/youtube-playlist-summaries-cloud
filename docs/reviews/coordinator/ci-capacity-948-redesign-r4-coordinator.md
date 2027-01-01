# CI capacity hook, the redesign of its time limit: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: ci-capacity-948-redesign
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the case of a home clone that cannot be read
    disposition: fixed
    summary: "The case fails when the temporary folder lies inside a git repository."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the case of a home clone that cannot be read
    disposition: fixed
    summary: "The control accepts an empty answer, so a hook that does nothing passes it."
```

REVIEW GAP: claude — alternation

The round exists because CI's shard 63 showed a mutation surviving: its text matched a handler that the time limit work had added, and no case covered that handler.

- CX4-1: given as a Blocker, ruled a Major: the case goes red in such a folder, it never passes wrongly, and CI has no such folder. Fixed: the unreadable home holds a `.git` file that names a folder that is not there, so git stops at it. Run with the temporary folder inside a repository: 62 of 62 in the block.
- CX4-2: fixed: the case now also asks for the reservation, which a start that reached the capacity check leaves (1) and a refused or overridden one does not (0).

Thrashing or prose floor? Neither: both findings are about one new case, and no production line changed in this round.
