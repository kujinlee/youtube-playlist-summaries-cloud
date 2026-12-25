# Plan-gate marker (backlog #954): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: build-954-plan-converged-record
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: rule-cases
    disposition: filed
    summary: "no case fails when the hook that arms the marker skips plan paths that contain the word draft; filed as backlog #1056"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: record-reading
    disposition: filed
    summary: "a malformed record is matched by the plan's base name, so an unrelated subject's bad line refuses a finished plan of the same name; filed as backlog #1056"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: record-reading
    disposition: filed
    summary: "one round file whose name is not UTF-8 stops every plan, and the bounds do not say so; filed as backlog #1056"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: checklist-text
    disposition: filed
    summary: "the checklist says the sentinel stops blocking after a fetch, which holds only when every named plan is finished; filed as backlog #1056"
```

REVIEW GAP: claude — alternation

This is the fourth bug hunt, so the round cap applies: findings are filed unless one is Blocking. None is. Codex called
one MAJOR and three MINOR, and ran the suite (109/109).

**CX-1 is not Blocking.** The shipped hook arms the marker for a draft like for any other plan. The finding is that no
case would catch an edit which stopped that. Medium: the edit does not exist, and it would pass through a review.

**CX-2 and CX-3 refuse too much, never too little.** Each refusal names the file at fault. CX-3's refusal is the recorded
decision; only its reach is missing from the text.

**The two loosening lines.** `c648ae32c940` and `87d62672d29a` are answered "finding", because a dispatch now passes while
the marker exists if every named plan has a record of its present bytes on origin/master. That is what backlog #954 asks
for, and it is the purpose of the change, so it is not a defect. It does loosen a gate, so the pull request is a HOLD and
the coordinator verifies it line by line before a merge.

**Not checked by this half:** it finished fewer weakenings independent of the manifest than it was asked for, and did not
follow every marker state's instructions. Round 3's Claude half ran all 105 mutations of that time and 54 weakenings.

**Thrashing or prose floor?** Neither. No finding was caused by round 3's fold, and the rule itself did not change.
