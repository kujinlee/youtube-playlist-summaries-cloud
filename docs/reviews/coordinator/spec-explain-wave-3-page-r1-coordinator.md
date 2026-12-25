# Explain plugin wave 3, page spec: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: spec-explain-wave-3-page
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut J says the server's Refresh knows the page in a new project, and Refresh answers 400 there because the page runner is not in the subset"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cuts J, K and M name no mutation list, no file of pinned counts and no growth line, so the scope and the price leave them out"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "F7 pastes 89 anchor headers and the reviewed head prints 90"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: definitions
    disposition: fixed
    summary: "the Page root definition says every page is written there after this wave, and the goals and goal-tree generators still write to the old place"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "no CI step runs the wave 3 items again, and the answer to risk 1 relies on such runs"
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P8 fails the composer in one way only, so an existing tray lost to any other failure would pass"
```

**Route: fold.** The split did what it was for: the Claude half ran all 49 fact rows and looked for an untrue sentence
about present behaviour outside the table, and found none. The Codex half ran 44 of the 49 and says that its review is
not complete; the Claude half ran the five it left out.

What the fold must do:

- **CL-1.** The cell says what happens: the button is there and answers that no page runner is registered. Whether the
  subset should also hold the runner changes what the owner approves, so it is a priced line in Q5a with that observed
  outcome, and the recommendation stays the smaller subset. A done item presses Refresh and checks the stated answer.
- **CL-2.** The cuts name the files, and the hours include them. **CL-4** says which generators write to the page root.
  **CL-5** adds the CI step to the scope and its price. **CL-3**: as in the checkers ruling.
- **CX-1.** P8 has a second failure that has nothing to do with the seed or the other pages with a tray, and the old
  page and its tray must still be there.
