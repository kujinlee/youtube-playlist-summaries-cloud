# Plan-gate marker (backlog #954): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: build-954-plan-converged-record
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: rule-cases
    disposition: fixed
    summary: "no case has a plan outside the main checkout, so reading the root copy or one path per plan stays green and lets an edited worktree plan through"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: rule-cases
    disposition: fixed
    summary: "the off-pattern table never goes through on_master, so a filter on file names there stays green and misses a newer round"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: rule-cases
    disposition: fixed
    summary: "the skill case uses one of the two execution skill names"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: record-reading
    disposition: fixed
    summary: "the list of rounds that are not seen reads as complete and is not, and the folder that is read is not named"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: time-limit
    disposition: fixed
    summary: "the text does not say that the time limit is per git call and that the harness's own limit is not controlled here"
```

REVIEW GAP: codex — alternation

The Claude half ran the suite (104/104, three times), all 105 mutations (each red by its named case) and 54 weakenings of
its own. It read all 1,656 coordinator files of origin/master with the old and the new reader: no difference. **No input was
found that the shipped rule wrongly lets through.** CL-1 and CL-2 are parts of the rule that no case holds in place.

**What the fold must do.**

1. **CL-1.** Cases over a real linked worktree, through the check's own entry point: an edited copy there with a clean copy
   at the root; both armed, in both orders; the worktree removed. One mutation entry for `root / rel` on the disk copy, one
   for one path per plan.
2. **CL-2.** At least two off-pattern files whose header names the subject go through the real hook: one name ends in `.md`,
   one does not. One entry for each of the two filters.
3. **CL-3.** The skill case asks for both names. One entry drops the second.
4. **CL-4.** The sentence says "for example" and names the folder that is read. No new rule.
5. **CL-5.** One sentence in the bounds: each git call has its own limit, a run over several plans can add them up, and what
   the harness does when its own limit expires is not controlled here.

The rule itself does not change. If one of the new cases is red on the product, stop and report it.

**The 33 weakenings that stayed green.** Six opened the gate: five are CL-1 to CL-3, and the sixth skips a clause for a
subject whose record is of an older text while another subject records the plan's present bytes. Four refused the input that
was tried, and 23 were judged by reading. They are listed in the review and are not a claim of cover.

**Next.** Round 4 is the fourth bug hunt, so the round cap applies to it: findings are filed unless one is Blocking.
