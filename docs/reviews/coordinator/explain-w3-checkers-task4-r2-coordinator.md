# Explain wave 3 checkers, Task 4: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-checkers-task4
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: real-tree cases
    disposition: fixed
    summary: "The place of the decorated row is found by number over the whole file, so a table before Items with the same number is taken."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: drive world
    disposition: fixed
    summary: "A comment says no project numbers its ADRs as high as the case does, which nothing establishes."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: mutations
    disposition: declined
    summary: "One new mutation turns a second case red beside the one it names."
```

REVIEW GAP: claude — alternation

Codex alone read head `67d697ca6`: one Major and two Minors, all three in lines the round 1 fold wrote.

FOLD: coordinator — both fixes are named by the findings and change one helper, one comment, one fixture and its mutation.

**CX2-1, fixed.** `_first_item` asked the page's parser for the first Items row and then looked for that row's number in
the whole file. A row counts now only when the parser, given the file up to that line, has read an Items row. That asks
the one parser where the section is, and adds no second reading of headings. A fixture with the same number in an earlier
table holds it, with a mutation that takes the question out.

**CX2-2, fixed.** The comment says what tells the two folders apart: the third run cites an ADR its folder does not hold.

**CX2-3, declined.** The harness asks that the case an entry names goes red exactly once, and it does. The second case
is the real half of the same reader, so it is right that it goes red too. The same answer was given in Task 3, round 3.

**Loosening answers.** Two name the plain run that passes with no goal tree: that is the approved spec's C1, brought by
Task 2. One names the spelling of row 381, ruled in round 1 (CX-2). Four name CX2-1, fixed here.

**Thrashing or prose floor?** Neither yet. This is the first round with a finding caused by a fold; a second in the
same component arms the architecture review.
