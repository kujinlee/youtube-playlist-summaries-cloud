# Explain wave 3 Task 3: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w3-task3
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: sweep-growth.jsonl
    disposition: fixed
    summary: "the sweep growth is over its allowance once Task 2 is on master"
  - id: CL-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the rule over added mutations crashes on an entry that names several cases, so the required wave 3 step must fail"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the target for a kept page stays MET when the check for a page without its tray is removed"
```

REVIEW GAP: codex — alternation

FOLD: coordinator — every finding names its own fix; the change is one helper that flattens a field, one file the stand-in composer also writes, their cases, mutations and counts, and a cost row

**CL-1.** One row was added after the other two fixes and the join with Task 2, with the number the checker gave for that tree.

**CL-2.** `expect_names` gives one name for a string and each name of a list. On this tree `w3-mutations-grew` now answers instead of crashing: NOT MET, for cut M
only, which a later task adds. The target is not required yet.

**CL-3.** The stand-in composer now also leaves the fragment the real one leaves. With the tray check taken out of `gen-features-page.py` in a copy, the target
reads NOT MET because the page was replaced; on the real tree it reads MET.

**The tree is also joined with Task 2 after its CI fix.** Four conflicts, all of the keep-both kind: the decision log, the case count (356), the mutation list
(274, with Task 2's changed anchor taken over) and its pin.

**Run by the coordinator on the joined tree:** the suite passes (356) and every mutation anchor resolves once. Not run: the older mutations, the whole of
wave 3, the full gates before a push.

**The next round goes to Codex**, since the coordinator wrote this fold.
