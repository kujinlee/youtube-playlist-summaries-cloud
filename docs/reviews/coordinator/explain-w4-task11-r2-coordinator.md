# Explain wave 4, Task 11: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-task11
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "Where git cannot name the main checkout, its workflow is not asked for and both lines go."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: cases of cut 8
    disposition: declined
    summary: "A reading of yml and yaml files alone passes every case."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: cases of cut 8
    disposition: fixed
    summary: "The new worktree cases wait for a real git under a 10 s bound, so load can turn them red."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: nightly sweep signal
    disposition: fixed
    summary: "Two sentences say that a workflow shows or uploads the marker, where its text or an unreadable entry is enough."
```

REVIEW GAP: claude — alternation

Codex read the tree after `4d8f8ce4a`: NOT CONVERGED, one Blocker, three Minors.

**CX2-1, fixed.** When git gives no main checkout, the report falls back to the running tree and says that the ledger may be the wrong one. It says nothing of the sweep. An unknown main checkout is an unknown sweep, so both lines stay, as for a folder that cannot be read. The hole was in the first version too, and round 1 did not name it.

**CX2-2, declined.** GitHub reads a workflow from a `.yml` or `.yaml` file only, so a reading of those alone would be right as well. The case for `.yaml` is there.

**CX2-3, fixed.** The cases take the main checkout's answer from the stand-in. This may be what turned `check-selftest-counts.py` red once on a loaded Mac; its output was lost, so that is not known.

**CX2-4, fixed in words.**

**Loosening.** Codex names the condition itself: a project without the workflow gets no lines. That is what the approved specification asks for, and no gate reads the lines. Its answers on the goal tree page are about Task 2, ruled there.

A fresh agent writes the fix. Round 3 goes to Claude, on this fold.
