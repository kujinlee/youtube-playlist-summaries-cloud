# Delete hook, the session's own scratch folder (backlog #1051): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1051-scratch-delete
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: find-exemption
    disposition: fixed
    summary: "a find with a relative start is exempted although the hook has the working directory wrong"
  - id: CL-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: find-exemption
    disposition: fixed
    summary: "a brace list with a quoted closing brace hides an outside start or an -exec"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: find-exemption
    disposition: fixed
    summary: "three GNU find forms that write or run outside count as plain"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: quoted-rm-refusal
    disposition: fixed
    summary: "harmless commands that were allowed are refused"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: hook-text
    disposition: fixed
    summary: "docstrings and messages say more than the code does"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: hook-text
    disposition: filed
    summary: "older gaps in both versions, added to backlog #1068"
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: quoted-rm-refusal
    disposition: fixed
    summary: "a find that only prints text naming an rm is newly refused"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: hook-text
    disposition: fixed
    summary: "the suggested command loses the quotes a path with a space needs"
```

Both halves ran and both say NOT CONVERGED. The two BLOCKERs let a delete reach files outside the scratch folder, which the owner's
permission excludes.

**The rule after the fold.** The new verdict differs from the old one only for a plain `find` whose every start is an absolute literal
path inside this session's scratch folder. Every other command gets the old verdict. That closes CL-1 and CL-2 by what is
accepted, not by listing the ways to move a shell. The new refusals of quoted text (CL-4, CX-1) go: they changed commands outside the
owner's permission, and the gap they aimed at is backlog #1068.

**Asked of the fold:** whether plain `rm` with a relative operand has CL-1's fault in today's folder.

FOLD: coordinator — every finding names its fix, the scope is what they name, the anchors are resolved again, and round 2 is Codex's.
