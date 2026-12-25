# Plan-gate marker, recorded convergence (backlog #954): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-954-plan-converged-record
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: refusal-text
    disposition: fixed
    summary: "the by-hand steps delete a marker whose only line is of an unknown kind"
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: rule-cases
    disposition: fixed
    summary: "a shipped mutation stays green because a new check refuses its world for another reason"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: git-reading
    disposition: fixed
    summary: "with the remote-tracking ref absent, a local branch or tag of that name stands in for it"
  - id: CL-3
    severity: High
    aim: deliverable
    fix_induced: true
    component: rule-cases
    disposition: fixed
    summary: "six more weakenings that open the gate leave the suite green, five of them in the rule the fold added"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: refusal-text
    disposition: fixed
    summary: "the same as CX-1"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: record-reading
    disposition: fixed
    summary: "the bounds do not say that an off-pattern file in another spelling is missed"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: record-reading
    disposition: fixed
    summary: "a fence line with words after it cuts the header short unseen"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: git-reading
    disposition: fixed
    summary: "two file names that are not UTF-8 collapse into one"
```

Both halves ran the suite (100/100). The Codex half answered in about a minute and says itself that it tested few of the
claims, so the Claude half was run in this round too; there is no alternation gap.

**CX-1 and CL-4 are one defect: High.** Round 1's CX-2 named one kind of line. The rule must name what may be left, not
what may not.

**CL-1: High, accepted, fix-caused.** The gate is right; the case passes for a reason that is not in its name.

**CL-2: High, accepted.** It meets the letter of the bet's failure observation. It is not Blocking for round 1's reason:
it needs an absent remote ref and a branch or tag named `refs/remotes/origin/master` by hand.

**CL-3: High, accepted; five of the six are fix-caused.** The shipped rule is right in all six. Two rounds running, cases
written for reported examples left their neighbours open, so the fold varies each property by itself in a table and does
not add one more example.

**What the fold must do.**

1. The refusal text and docs/process-checklists.md say: delete the file only when no line is left but `armed: ` and
   `clears when: `. A line of any other kind is resolved as an unreadable one is. The text also names a plan that was
   deleted or renamed. Correct every other copy of the instruction.
2. The commit is read once by its exact name (`git show-ref --verify`), and that commit id goes to `ls-tree`. Worlds: the
   remote ref absent with a branch, with a tag, and with a `refs/refs/...` ref of that name; the remote ref present and
   without a record while a local branch named `origin/master` holds one. All refuse.
3. EVERY case that expects a refusal asserts the reason that its name gives, and not only exit 2. List the cases that did
   not. The entry of CL-1 goes red again.
4. The off-pattern rule gets a table of worlds in which ONE property varies and the rest is neutral: the file's name
   (begins with the subject, does not), its folder (top, below), its header's round (lower, equal, higher, none). For an
   unplaceable round, each of its candidates is asked. The six edits of CL-3 each become a mutation entry.
5. The bounds say in one sentence which spellings of an off-pattern header are not seen.
6. A closing fence with anything but blanks after it on its line refuses.
7. A file name under the rounds that is not UTF-8 refuses, with the name escaped in the reason.
8. All 91 old entries and the new ones are run by hand on small copies after the change, each red by its named case.

Nothing else changes. If a point needs a rule that this list does not have, stop and report it.

**Loosening.** Both flagged lines (c648ae32c940, 87d62672d29a) are the change that backlog #954 asks for, as in round 1.

**Not verified by either half:** git alternates and include files; what the harness does when the dispatch hook runs out
of its own time.
