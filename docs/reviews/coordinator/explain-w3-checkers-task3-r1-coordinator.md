# Explain wave 3 checkers, Task 3: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task3
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: suite list rules
    disposition: fixed
    summary: "A new or renamed case in check-anchors.py turns CI red with a message that names the case and not the list to edit."
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: shipped data case
    disposition: declined
    summary: "A project that holds docs/marketplace/components.json is taken for this repository, so the shipped-data case runs there."
```

Both halves read `04d95f654`. Claude converged with one Minor; Codex did not, with one Major.

**CX-1, declined; its sentence is corrected.** The run is right: a project that holds a file at `docs/marketplace/components.json` is read as this repository. That marker is `fixture_git.SOURCE_MARKER`, settled in wave 1 and shared by every shipped suite. It is this repository's own list of what the plugin ships, the plugin does not ship it, and a project gets one only by making a file at that exact path. A second way to know the repository, in one suite, would let the suites disagree about where they are. What was wrong is the docstring of `_shipped_case`, which says NOT RUN *whatever file it holds*: it now names the marker as the one thing that decides.

**CL-1, fixed.** When a suite and its written lists disagree, on a name or on the number, both rules now say where the lists are. The existing cases hold the new words; no case, mutation or count is added.

**Loosening answers (Codex).** Three name the pass where a project keeps neither goal-tree file. That is Task 2's change, which this branch is stacked on, and spec C1 asks for it.

FOLD: coordinator — CL-1 names its exact fix and CX-1 leaves one sentence to correct; nothing else is touched. Round 2 goes to Codex.
