# Backlog 1087, record files as data: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: record-paths-1087
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the DATA declarations' staleness pin
    disposition: fixed
    summary: "a single file's key pinned only the quoters of its name, so a new target walking docs was left out with no stale line; every key now holds the quoters and walkers of the top folder"
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the backlog row
    disposition: fixed
    summary: "the before figures used a decision-log path that does not exist; measured again with the real one and the key named"
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the case names
    disposition: fixed
    summary: "a case and its mutation said 77 manifests, measured 78"
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checker's own suite
    disposition: fixed
    summary: "same finding as CX-1: a link under docs/reviews reds the suite"
  - id: CX-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: the checker's own suite
    disposition: fixed
    summary: "a linked folder under docs/reviews made the expected list differ from the walk under test; the case follows links too, and the comment and row now say TEXT only"
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: PR 809's acceptance
    disposition: declined
    summary: "about code of PR 809 and not of this change; it is examined there before that pull request merges"
```

FOLD: coordinator — every finding names its fix; the changes are one pin rule, its fixtures, one case, one walk that follows links, and corrected figures

**Not converged.** CL-1 is real: the failure this change must not have, for three keys. The fix is one rule for all kinds of
key instead of a special one for files, so `NAMED_FILE_HOLDERS` is gone and `docs/backlog.md`'s key (backlog #978) gains the
same protection. That widens its pin from the quoters of the file's name to `DOCS_HOLDERS`, a superset (checked for all nine keys).

**CX-1 was rated a blocker and is not one:** the suite it reds runs in CI on every pull request, so the failure is loud, not
silent. The suite and the wording are fixed all the same.

**Evidence, run in a scratch clone.** With the new rule limited to folder keys again, the new case and seven older ones go
red. With a linked folder added under `docs/reviews/`, the case CX-1 names passes; the clone's only failures are three that need
`node_modules`, which it lacked. In the tree itself: 739 of 739, and every mutation anchor resolves once.

**No new mutation:** the re-bound mutation of backlog #980 r2 severs the same line for every kind of key.
