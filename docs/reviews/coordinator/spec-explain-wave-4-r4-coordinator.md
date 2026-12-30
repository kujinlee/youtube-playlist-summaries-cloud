# Explain plugin wave 4, the goal tree: spec, round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: spec-explain-wave-4
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: filed
    summary: "None is defined as no page, but a page built before stays where it was."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: filed
    summary: "The sentence that sums up the table contradicts rows R3 and R12, and a malformed answers file, which gives a new page, has no row."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: filed
    summary: "P4 (d) looks for two phrases and a file time, not for the content of the earlier snapshot; P4 (b) does not look for this run's data."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: filed
    summary: "P4 (e) only forbids two strings, so a check that is skipped in silence passes."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: filed
    summary: "F7 quotes the login message as gh pr list exited 4; the program prints gh: gh pr list: exited 4."
```

REVIEW GAP: claude — alternation

Codex alone read `30e62c521`. NOT CONVERGED: no Blocker, five Majors. This is the 4th bug hunt, so each finding is FILED unless it is a BLOCKER.
None is: nothing in a spec merges as a false green, lost data or a security hole. The coordinator accepts all five as true and ran none of them.

**Where they are filed:** row #1115, whose plan starts from section 5 of the spec. CX-3 and CX-4 are details of a case and belong to the plan. CX-1, CX-2
and CX-5 are false sentences in a text the owner is asked to approve, so they are not left standing for the plan.

Thrashing or prose floor? **The gate fires again, and it is not argued away.** Round 3 (CL-1) and round 4 (CX-1, CX-2, CX-4) each hold a finding in
`done-items` that the fold before caused. The coordinator's own reading is that all four are missed cases and one stale sentence, which no reshaping
of the table removes. But the architecture review of round 3 wrote down what would show it wrong, and two of its four points are touched: a cell found
false (CX-1), and an unreadable answers file outside the table (CX-2, though it is not a refusal). So a second, narrow architecture review decides, with a
fresh reader: whether the done items hold more detail than a spec should, and the exact text to land.

## After the second architecture review (`architecture-review-2026-12-29-wave-4-done-items-2.md`)

Verdict: LAND WITH A NAMED EDIT, no redesign. Its edit is landed word for word; the coordinator added only the Status line and one word in section 5,
item 5. All five findings are answered in the text. The gate is answered by that review, not overridden: it found the cause of rounds 3 and 4 in two
sentences that were written and never run, and each replacing sentence comes from a run.

**No fifth round reads this edit.** The cap allows one only after a folded BLOCKER, and there was none. The owner is told so on the walkthrough page.
**This would show the decision wrong:** the plan's review finds a false cell in the table of section 2, or a part of P4 that cannot fail.
