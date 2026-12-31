# Wave 4 Task 13 and the small defects as one tree: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: w4-t13-and-defects
halves:
  claude: ran
  codex: ran
findings:
  - id: CL1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: the threads file of the goal tree
    disposition: fixed
    summary: "Eleven added lines have a relation that does not exist, so the goal tree refuses the whole file and builds no page."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the threads file of the goal tree
    disposition: fixed
    summary: "Backlogs 1136, 1124 and 1076 are not in the refs of any thread."
```

Codex on ee81b899e: no defect, verdict NOT CONVERGED because it left parts unread. Claude on ee81b899e: NOT CONVERGED, one Blocker and one Minor.

**CL1-1, fixed.** The coordinator wrote the eleven lines by hand, with the relations `part of` and `follows`, and ran no check that reads them: `check-features.py --goal-tree` exits 0 over such a file. The lines are deleted. The thread of backlog #1115 was already in the file, and a second one with the same relation and refs is refused as declared twice.

**CL1-2, fixed** in the refs of the thread of backlog #1123.

**Read again after the fix, on the committed tree:** `w4-clone-runner`, `w4-clone-command` and `w4-mutations-grew` are MET, and `goal-tree.py --self-test` prints 1212/1212.

**Why this fix counts as trivial:** it deletes data lines and extends one; no script changed, and the reader that refused the file now reads it whole.

**Codex said that the threads file had no added lines. That was wrong,** and Claude's half is the reader whose finding was traced. The seven flagged ids it answered are not loosenings; the rest are read line by line at the merge.

Still to be read from CI: the true time of the wave 4 step. The formula gives 1494 s with the seconds this round measured, 6 s under the cap of 1500 s.
